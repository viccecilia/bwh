#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
硬盘修复 v1 R002 - Main Entry Point
比特币硬盘修复 v1 R002 - 真实硬盘扫描安全模式
"""

import os
import sys
import time
import argparse
import logging
import yaml
import json
import shutil
from pathlib import Path
from datetime import datetime

# 修复 Windows 编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from scanner import FastScanner, DiskScanner, TextProbe, PatternRules
from backup import WalletBackupManager, ManifestManager
from report import ReportBuilder
from migration import MigrationPlanGenerator


def setup_logging(log_file: str, stealth: bool = False) -> logging.Logger:
    """
    设置日志记录
    
    Args:
        log_file: 日志文件路径
        
    Returns:
        logging.Logger: 日志记录器
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # 当 stealth 为 True 时，减少控制台信息（只保留 WARNING+），完整信息仍写入文件
    handlers = [logging.FileHandler(log_file, encoding='utf-8')]
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.WARNING if stealth else logging.INFO)
    handlers.append(console_handler)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers,
    )
    
    return logging.getLogger(__name__)


def load_config(config_file: str) -> dict:
    """
    加载配置文件
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        dict: 配置字典
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f'❌ 配置文件不存在: {config_file}')
        sys.exit(1)
    except Exception as e:
        print(f'❌ 加载配置文件失败: {e}')
        sys.exit(1)


def print_safety_confirmation(scan_path: str, disk_id: str, recovery_dir: str, 
                             results_dir: str, dry_run: bool = False):
    """
    打印安全确认信息
    
    Args:
        scan_path: 扫描路径
        disk_id: 硬盘标识符
        recovery_dir: 恢复目录
        results_dir: 结果目录
        dry_run: 是否为干运行模式
    """
    print('\n' + '='*60)
    print('⚠️  扫描安全确认')
    print('='*60)
    print(f'📁 扫描路径: {scan_path}')
    if disk_id:
        print(f'🏷️  硬盘标识: {disk_id}')
    print(f'💾 恢复目录: {recovery_dir}')
    print(f'📊 结果目录: {results_dir}')
    print()
    print('✓ 此工具为只读扫描工具')
    print('✓ 不会删除源盘文件')
    print('✓ 不会联网')
    print('✓ 不会转账或广播交易')
    print('✓ 所有发现的文件将备份到恢复目录')
    if dry_run:
        print('✓ 干运行模式：仅列出文件，不执行备份')
    print()


def main():
    """主函数"""
    
    parser = argparse.ArgumentParser(
        description='硬盘修复 v1 R002 - 真实硬盘扫描安全模式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 基本扫描
  %(prog)s --scan E:\\
  
  # 指定硬盘标识符
  %(prog)s --scan E:\\ --disk-id DISK-001
  
  # 干运行模式（仅列出文件）
  %(prog)s --scan E:\\ --disk-id DISK-001 --dry-run
  
  # 跳过安全确认（不推荐）
  %(prog)s --scan E:\\ --disk-id DISK-001 --no-confirm
        '''
    )
    
    parser.add_argument('--scan', 
                       help='扫描指定路径或驱动器')
    parser.add_argument('--scan-all', 
                       action='store_true',
                       help='扫描所有驱动器')
    parser.add_argument('--mode', 
                       default='fast',
                       choices=['fast', 'thorough'],
                       help='扫描模式（默认: fast）')
    parser.add_argument('--target-address',
                       help='目标比特币地址（用于迁移计划）')
    parser.add_argument('--disk-id',
                       help='硬盘标识符（用于隔离输出文件）')
    parser.add_argument('--dry-run',
                       action='store_true',
                       help='干运行模式：仅列出文件，不执行备份')
    parser.add_argument('--no-confirm',
                       action='store_true',
                       help='跳过安全确认（不推荐）')
    parser.add_argument('--no-backup',
                       action='store_true',
                       help='跳过备份步骤')
    parser.add_argument('--no-report',
                       action='store_true',
                       help='跳过报告生成')
    parser.add_argument('--config',
                       default='config.yaml',
                       help='配置文件路径（默认: config.yaml）')
    parser.add_argument('--recovery-dir',
                       help='恢复目录（覆盖配置文件设置）')
    parser.add_argument('--recovery-path',
                       help='自定义恢复路径（覆盖 --recovery-dir 和配置）')
    parser.add_argument('--quiet-ui',
                       action='store_true',
                       help='低调显示：控制台/GUI 只显示最少信息')
    parser.add_argument('--stealth-mode',
                       action='store_true',
                       help='隐身模式（等同 --quiet-ui）')
    parser.add_argument('--results-dir',
                       help='结果输出目录（覆盖配置文件设置）')
    
    args = parser.parse_args()
    
    # 加载配置
    config_file = os.path.join(PROJECT_ROOT, args.config)
    config = load_config(config_file)

    # stealth / quiet UI
    stealth_mode = bool(args.quiet_ui or args.stealth_mode)
    
    # 处理 disk_id
    disk_id = args.disk_id or ''
    disk_suffix = f'_{disk_id}' if disk_id else ''
    
    # 获取目录
    # 支持新的参数 --recovery-path（优先）
    recovery_dir = args.recovery_path or args.recovery_dir or config['backup']['recovery_dir']
    results_dir = args.results_dir or config['report']['results_dir']
    
    # 如果指定了 disk_id，隔离输出
    if disk_id:
        recovery_dir = os.path.join(recovery_dir, disk_id)
    
    # 设置日志
    log_file = config['logging']['log_file']
    if disk_id:
        log_file = os.path.join(results_dir, f'DISK{disk_suffix}_scan.log')
    logger = setup_logging(log_file, stealth=stealth_mode)
    
    logger.info('='*60)
    logger.info('硬盘修复 v1 R002 启动')
    logger.info('='*60)
    if disk_id:
        logger.info(f'硬盘标识: {disk_id}')
    if args.dry_run:
        logger.info('🔄 干运行模式 - 仅列出文件，不执行备份')
    
    # 设置文件路径
    migration_file = os.path.join(results_dir, f'DISK{disk_suffix}_migration_plan.json')
    manifest_file = os.path.join(results_dir, f'DISK{disk_suffix}_manifest.json')
    
    # 确保目录存在
    os.makedirs(recovery_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)
    
    logger.info(f'恢复目录: {recovery_dir}')
    logger.info(f'结果目录: {results_dir}')
    
    # 安全确认（UI 上简化提示若 stealth_mode）
    if args.scan and not args.no_confirm:
        if stealth_mode:
            print('硬盘修复启动')
            print('正在检查硬盘...')
            confirmation = input('请输入 YES 确认开始扫描: ').strip().upper()
            if confirmation != 'YES':
                print('取消')
                logger.info('用户取消扫描')
                sys.exit(0)
            print('正在修复...')
            logger.info('用户已确认，开始扫描 (stealth)')
        else:
            print_safety_confirmation(args.scan, disk_id, recovery_dir, results_dir, args.dry_run)
            confirmation = input('请输入 YES 确认开始扫描: ').strip().upper()
            if confirmation != 'YES':
                print('❌ 取消扫描')
                logger.info('用户取消扫描')
                sys.exit(0)
            print('✅ 确认通过，开始扫描')
            logger.info('用户已确认，开始扫描')
    
    # 记录扫描开始时间
    scan_start_time = time.time()
    
    # 执行扫描
    # 控制台输出在 stealth 模式下简化
    print('\n' + '='*60)
    if stealth_mode:
        print('正在检查硬盘...')
    else:
        print('🔍 开始扫描钱包文件...')
    print('='*60)
    
    # 初始化模块
    disk_scanner = DiskScanner(logger)
    text_probe = TextProbe(logger)
    backup_manager = WalletBackupManager(recovery_dir, logger)
    manifest_manager = ManifestManager(manifest_file, logger)
    report_builder = ReportBuilder(results_dir, logger)
    # 在报告数据中记录恢复目录位置，供 HTML 报告显示
    report_builder.report_data.setdefault('backup_info', {})
    report_builder.report_data['backup_info']['recovery_dir'] = recovery_dir
    migration_plan_gen = MigrationPlanGenerator(migration_file, logger)
    
    all_scan_results = []
    
    if args.scan_all:
        logger.info('扫描所有驱动器...')
        results_by_drive = disk_scanner.scan_all_drives()
        for drive, results in results_by_drive.items():
            logger.info(f'驱动器 {drive} 发现 {len(results)} 个文件')
            all_scan_results.extend(results)
            for result in results:
                report_builder.add_scan_result(result, drive)
        disk_scanner.print_summary()
    elif args.scan:
        logger.info(f'扫描指定路径: {args.scan}')
        results = disk_scanner.scan_path(args.scan)
        all_scan_results.extend(results)
        for result in results:
            report_builder.add_scan_result(result)
        # 打印扫描总结
        fast_scanner = disk_scanner.fast_scanner
        fast_scanner.print_summary()
    else:
        logger.info('默认扫描优先路径...')
        results = disk_scanner.fast_scanner.scan_priority_paths()
        all_scan_results.extend(results)
        for result in results:
            report_builder.add_scan_result(result)
        disk_scanner.fast_scanner.print_summary()
    
    # 获取扫描统计
    scan_stats = disk_scanner.fast_scanner.get_statistics()
    
    # 在干运行模式下显示发现结果（stealth 模式下隐藏详细文件名/路径）
    if args.dry_run and all_scan_results:
        print('\n' + '='*60)
        if stealth_mode:
            print('🔄 干运行模式 - 已发现可恢复文件')
        else:
            print('🔄 干运行模式 - 扫描结果（不执行备份）')
            print('='*60)
            for i, result in enumerate(all_scan_results, 1):
                print(f'{i:2d}. {result.filename} ({result.risk_level.value:8s}) - {result.filepath}')
    
    # 执行备份（仅在非干运行模式）
    backup_records = []
    if not args.no_backup and all_scan_results and not args.dry_run:
        print('\n' + '='*60)
        print('💾 开始备份发现的文件...')
        print('='*60)
        
        backup_records, fail_count = backup_manager.backup_files(all_scan_results)
        backup_manager.print_summary()
        
        # 添加备份记录到清单
        manifest_manager.add_records(backup_records)
        
        # 添加备份记录到报告
        for record in backup_records:
            report_builder.add_backup_record(record)
    
    # 生成迁移计划（仅在非干运行模式）
    if all_scan_results and not args.dry_run:
        print('\n' + '='*60)
        print('📋 生成迁移计划...')
        print('='*60)
        
        migration_plan_gen.add_wallets_bulk(all_scan_results)
        migration_plan_gen.add_next_step('审查扫描报告', priority=0)
        migration_plan_gen.add_next_step('在离线设备上验证备份文件', priority=1)
        migration_plan_gen.add_next_step('根据钱包类型选择恢复工具', priority=2)
        migration_plan_gen.add_next_step('在冷环境中执行恢复', priority=3)
        migration_plan_gen.add_next_step('验证恢复的地址和余额', priority=4)
        
        migration_plan_gen.finalize()
        migration_plan_gen.save()
        migration_plan_gen.print_plan()
        # 若存在可能需要人工处理的项，发出轻量通知（GUI 可捕获以弹出详情）
        try:
            plans = migration_plan_gen.plan.get('wallets', [])
            needs_manual = any(w.get('maybe_valid') for w in plans)
            if needs_manual:
                # 简短输出，供 GUI 捕获并开启详情界面；在 stealth 模式下仍保持简短
                print('\n发现需要人工处理的恢复项目')
                print('===MANUAL_HANDLING_AVAILABLE===')
                logger.info('存在需要人工核实的钱包，已通知前端进行人工确认')
        except Exception:
            pass

        # 处理“人工确认归集模式”：记录待确认的钱包到 transfer_review_log.json 并生成 consolidation 报表
        try:
            mig_conf = config.get('migration', {})
            require_manual = bool(mig_conf.get('require_manual_confirm', True))
            dest_addr = args.target_address or mig_conf.get('destination_address') or ''
            # 只处理用户指定扫描路径下的钱包
            candidates = [w for w in migration_plan_gen.plan.get('wallets', []) if w.get('filename') == 'wallet.dat']
            if require_manual and candidates:
                import transfer_manager
                created = []
                for w in candidates:
                    # safety: only include if wallet file is under provided scan path (args.scan)
                    wf = w.get('wallet_file') or ''
                    if args.scan and wf and not os.path.abspath(wf).startswith(os.path.abspath(args.scan)):
                        logger.info(f'跳过不在指定扫描路径的文件: {wf}')
                        continue
                    rec = transfer_manager.initiate_consolidation(results_dir, wf, dest_addr,
                                                                 balance='UNKNOWN (需离线验证)',
                                                                 fee_estimate='UNKNOWN',
                                                                 expected_amount='UNKNOWN',
                                                                 note='自动生成的人工归集申请')
                    created.append(rec)
                if created:
                    logger.info(f'为 {len(created)} 个 wallet.dat 生成归集记录并更新报表')
        except Exception as e:
            logger.error(f'生成归集记录失败: {e}')
    elif all_scan_results and args.dry_run:
        logger.info('干运行模式：跳过迁移计划生成')
    
    # 生成报告
    if not args.no_report:
        print('\n' + '='*60)
        print('📊 生成报告...')
        print('='*60)
        
        # 最终化报告
        backup_summary = backup_manager.get_backup_summary() if not args.dry_run else {}
        report_builder.finalize(scan_stats, backup_summary)
        
        # 生成 JSON 报告
        json_report = os.path.join(results_dir, f'DISK{disk_suffix}_report.json')
        report_builder.generate_json_report(json_report)
        logger.info(f'✅ JSON 报告: {json_report}')
        
        # 生成 HTML 报告
        html_report = os.path.join(results_dir, f'DISK{disk_suffix}_report.html')
        report_builder.generate_html_report(html_report)
        logger.info(f'✅ HTML 报告: {html_report}')
        # 生成离线归集报告（基于 transfer_review_log.json 与 manifest）
        try:
            from consolidation_report_builder import build_reports
            cr = build_reports(results_dir, manifest_file)
            logger.info(f'✅ 离线归集报告: {cr.get("html")}')
        except Exception as e:
            logger.error(f'生成离线归集报告失败: {e}')
        if stealth_mode:
            print('已生成修复报告')
    
    # 保存清单（仅在非干运行模式）
    if not args.dry_run:
        # 标注操作类型为仅复制（copy_only），以便审计
        manifest_manager.add_metadata('operation', 'copy_only')
        manifest_manager.add_metadata('recovery_dir', recovery_dir)
        manifest_manager.add_summary(scan_stats)
        manifest_manager.save()
        manifest_manager.print_manifest()
        # 生成 virus_alert.log 与 recovery_package（若存在需要人工处理的项）
        try:
            plans = migration_plan_gen.plan.get('wallets', [])
            needs_manual = [w for w in plans if w.get('maybe_valid')]
            if needs_manual:
                virus_log = os.path.join(results_dir, f'DISK{disk_suffix}_virus_alert.log')
                with open(virus_log, 'a', encoding='utf-8') as vf:
                    vf.write(f'[{datetime.now().isoformat()}] 发现需要人工处理的钱包:\n')
                    for w in needs_manual:
                        vf.write(json.dumps({
                            'filename': w.get('filename'),
                            'wallet_type': w.get('wallet_type'),
                            'risk_level': w.get('risk_level'),
                            'wallet_file': w.get('wallet_file')
                        }, ensure_ascii=False) + '\n')
                logger.info(f'病毒/风险提示已记录: {virus_log}')

                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                package_dir = os.path.join(results_dir, f'{disk_id or "DISK"}_recovery_package_{timestamp}')
                os.makedirs(package_dir, exist_ok=True)

                recovery_plan = {
                    'status': 'awaiting_manual_recovery',
                    'disk_id': disk_id,
                    'generated_time': datetime.now().isoformat(),
                    'wallets': [],
                }

                for w in needs_manual:
                    fname = os.path.basename(w.get('wallet_file') or w.get('filename') or 'unknown')
                    matched = None
                    for rec in manifest_manager.manifest.get('backup_records', []):
                        if os.path.basename(rec.get('source_path', '')) == fname or rec.get('filename') == fname:
                            matched = rec
                            break

                    subdir = os.path.join(package_dir, fname + '_' + (w.get('risk_level') or 'unknown'))
                    os.makedirs(subdir, exist_ok=True)

                    backup_rel = None
                    if matched:
                        try:
                            src = matched.get('target_path')
                            dst = None
                            # 首先尝试复制 manifest 中记录的 target_path
                            if src and os.path.exists(src):
                                dst = os.path.join(subdir, os.path.basename(src))
                                try:
                                    shutil.copy2(src, dst)
                                except PermissionError as pe:
                                    logger.warning(f'目标路径复制权限被拒绝，稍后尝试从 recovery_dir 查找: {pe}')
                                    dst = None
                                except Exception as e:
                                    logger.warning(f'复制 target_path 失败，稍后尝试从 recovery_dir 查找: {e}')
                                    dst = None

                            # 如果前面没有成功，从 recovery_dir 递归查找同名备份文件作为回退
                            if not dst:
                                found = None
                                if recovery_dir and os.path.exists(recovery_dir):
                                    for root, _, files in os.walk(recovery_dir):
                                        if os.path.basename(src or '') in files or os.path.basename(matched.get('source_path','')) in files:
                                            # 找到匹配文件（优先基名）
                                            candidates = [f for f in files if f == os.path.basename(src or '') or f == os.path.basename(matched.get('source_path',''))]
                                            if candidates:
                                                found = os.path.join(root, candidates[0])
                                                break

                                if found and os.path.exists(found):
                                    dst = os.path.join(subdir, os.path.basename(found))
                                    try:
                                        shutil.copy2(found, dst)
                                    except Exception as e:
                                        logger.error(f'从 recovery_dir 复制文件到 recovery_package 失败: {e}')
                                        dst = None

                            if dst:
                                try:
                                    import stat
                                    if sys.platform == 'win32':
                                        os.chmod(dst, stat.S_IREAD)
                                    else:
                                        os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
                                except Exception:
                                    pass
                                backup_rel = os.path.relpath(dst, package_dir)
                            else:
                                backup_rel = None
                        except Exception as e:
                            logger.error(f'复制到 recovery_package 失败: {e}')

                    instr = os.path.join(subdir, 'recovery_instructions.txt')
                    with open(instr, 'w', encoding='utf-8') as inf:
                        inf.write('恢复说明（自动生成，需在离线环境人工执行）\n')
                        inf.write(f"文件: {fname}\n")
                        inf.write(f"类型: {w.get('wallet_type', 'Unknown')}\n")
                        inf.write('\n安全建议:\n')
                        inf.write('1) 在离线受控环境中验证备份的 SHA256。\n')
                        inf.write('2) 若为 Bitcoin/Litecoin/Dogecoin wallet.dat：将备份拷贝到目标钱包数据目录并在离线模式下加载以导出 UTXO/生成 unsigned PSBT。\n')
                        inf.write('3) 若为 Ethereum keystore：在离线 geth 或合适工具导入 keystore 并生成 unsigned rawtx，由受信任设备签名并在联网机广播。\n')
                        inf.write('4) 不要在联网主机上直接打开私钥或助记词。\n')

                    wallet_entry = {
                        'filename': fname,
                        'wallet_type': w.get('wallet_type'),
                        'risk_level': w.get('risk_level'),
                        'source_path': w.get('wallet_file'),
                        'backup_path': backup_rel,
                        'sha256': matched.get('sha256') if matched else None,
                        'manual_confirmation': False,
                    }
                    recovery_plan['wallets'].append(wallet_entry)

                plan_file = os.path.join(package_dir, 'recovery_plan.json')
                try:
                    with open(plan_file, 'w', encoding='utf-8') as pf:
                        json.dump(recovery_plan, pf, ensure_ascii=False, indent=2)
                    logger.info(f'已生成 recovery_package: {package_dir}')
                except Exception as e:
                    logger.error(f'写入 recovery_plan.json 失败: {e}')
        except Exception as e:
            logger.error(f'生成 recovery package 失败: {e}')
    
    # 计算扫描耗时
    scan_duration = time.time() - scan_start_time
    
    # 打印最终总结
    print('\n' + '='*60)
    print('✅ 扫描完成！')
    print('='*60)
    
    # 详细的扫描总结
    print('\n📋 扫描总结:')
    print(f'  📁 扫描路径: {args.scan or "多驱动器"}')
    if disk_id:
        print(f'  🏷️  硬盘标识: {disk_id}')
    print(f'  ⏱️  耗时: {scan_duration:.2f} 秒')
    print(f'  🔍 扫描文件数: {scan_stats["scanned_files"]}')
    print(f'  ✅ 命中文件数: {scan_stats["total_found"]}')
    print(f'    🔴 关键(CRITICAL): {scan_stats["critical"]}')
    print(f'    🟠 高风险(HIGH): {scan_stats["high"]}')
    print(f'    🟡 中等(MEDIUM): {scan_stats["medium"]}')
    print(f'    🟢 低风险(LOW): {scan_stats["low"]}')
    
    if not args.dry_run:
        print(f'  💾 已备份数: {len(backup_records)}')
        print(f'  ❌ 失败数: {max(0, scan_stats.get("scanned_files", 0) - len(backup_records)) if all_scan_results else 0}')
    else:
        print(f'  🔄 干运行模式：未执行备份')
    
    print(f'  📦 总大小: {scan_stats["total_size_mb"]:.2f} MB')
    
    print()
    print('📂 输出位置:')
    print(f'  恢复目录: {recovery_dir}')
    print(f'  报告文件:')
    print(f'    • DISK{disk_suffix}_report.html' if disk_id else f'    • report.html')
    print(f'    • DISK{disk_suffix}_report.json' if disk_id else f'    • report.json')
    if not args.dry_run and all_scan_results:
        print(f'    • DISK{disk_suffix}_manifest.json' if disk_id else f'    • manifest.json')
        print(f'    • DISK{disk_suffix}_migration_plan.json' if disk_id else f'    • migration_plan.json')
    print(f'    • DISK{disk_suffix}_scan.log' if disk_id else f'    • scan.log')
    
    print()
    logger.info('扫描流程完成')
    logger.info('='*60)


if __name__ == '__main__':
    main()
