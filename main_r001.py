#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BTC Wallet Hunter v1 - Main Entry Point
比特币钱包猎手 v1 - 硬盘快速扫描工具
"""

import os
import sys
import time
import argparse
import logging
import yaml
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


def setup_logging(log_file: str) -> logging.Logger:
    """
    设置日志记录
    
    Args:
        log_file: 日志文件路径
        
    Returns:
        logging.Logger: 日志记录器
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout),
        ]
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


def main():
    """主函数"""
    
    parser = argparse.ArgumentParser(
        description='BTC Wallet Hunter v1 - 比特币钱包快速扫描工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  %(prog)s --scan C:\\
  %(prog)s --scan-all
  %(prog)s --mode fast --target-address bc1qxxx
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
    parser.add_argument('--results-dir',
                       help='结果输出目录（覆盖配置文件设置）')
    parser.add_argument('--disk-id',
                       help='硬盘标识符（用于隔离输出文件）')
    parser.add_argument('--dry-run',
                       action='store_true',
                       help='干运行模式：仅列出文件，不执行备份')
    parser.add_argument('--no-confirm',
                       action='store_true',
                       help='跳过安全确认（不推荐）')
    
    args = parser.parse_args()
    
    # 加载配置
    config_file = os.path.join(PROJECT_ROOT, args.config)
    config = load_config(config_file)
    
    # 设置日志
    log_file = config['logging']['log_file']
    if not args.disk_id:  # 仅在非 disk_id 模式下使用配置文件的路径
        pass
    logger = setup_logging(log_file)
    
    logger.info('='*60)
    logger.info('BTC Wallet Hunter v1 启动')
    logger.info('='*60)
    
    # 处理 disk_id
    disk_id = args.disk_id or ''
    disk_suffix = f'_{disk_id}' if disk_id else ''
    
    # 获取目录
    recovery_dir = args.recovery_dir or config['backup']['recovery_dir']
    results_dir = args.results_dir or config['report']['results_dir']
    
    # 如果指定了 disk_id，隔离输出
    if disk_id:
        recovery_dir = os.path.join(recovery_dir, disk_id)
    
    # 设置文件路径
    migration_file = os.path.join(results_dir, f'DISK{disk_suffix}_migration_plan.json') if disk_id else config['migration']['plan_file']
    manifest_file = os.path.join(results_dir, f'DISK{disk_suffix}_manifest.json')
    log_file = os.path.join(results_dir, f'DISK{disk_suffix}_scan.log') if disk_id else log_file
    
    # 确保目录存在
    os.makedirs(recovery_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)
    
    logger.info(f'恢复目录: {recovery_dir}')
    logger.info(f'结果目录: {results_dir}')
    
    # 初始化模块
    disk_scanner = DiskScanner(logger)
    text_probe = TextProbe(logger)
    backup_manager = WalletBackupManager(recovery_dir, logger)
    manifest_manager = ManifestManager(manifest_file, logger)
    report_builder = ReportBuilder(results_dir, logger)
    migration_plan_gen = MigrationPlanGenerator(migration_file, logger)
    
    # 安全确认
    if args.scan and not args.no_confirm:
        print('\n' + '='*60)
        print('⚠️  扫描安全确认')
        print('='*60)
        print(f'📁 扫描路径: {args.scan}')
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
        if args.dry_run:
            print('✓ 干运行模式：仅列出文件，不执行备份')
        print()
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
    print('\n' + '='*60)
    print('🔍 开始扫描钱包文件...')
    print('='*60)
    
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
    
    # 执行备份
    backup_records = []
    if not args.no_backup and all_scan_results and not args.dry_run:
        print('\n' + '='*60)
        print('💾 开始备份发现的文件...')
        print('='*60)
        
        backup_records, fail_count = backup_manager.backup_files(all_scan_results)
        backup_manager.print_summary()
    elif args.dry_run and all_scan_results:
        print('\n' + '='*60)
        print('🔄 干运行模式 - 扫描结果（不执行备份）')
        print('='*60)
        for result in all_scan_results:
            print(f'  • {result.filename} ({result.risk_level.value}) - {result.filepath}')
        
        # 添加备份记录到清单（仅在非干运行模式）
        if not args.dry_run:
            manifest_manager.add_records(backup_records)
        
        # 添加备份记录到报告（仅在非干运行模式）
        if not args.dry_run:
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
    
    # 保存清单（仅在非干运行模式）
    if not args.dry_run:
        manifest_manager.add_summary(scan_stats)
        manifest_manager.save()
        manifest_manager.print_manifest()
    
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
    print(f'  🔍 扫描文件数: {scan_stats["scanned_count"]}')
    print(f'  ✅ 命中文件数: {scan_stats["total_found"]}')
    print(f'    🔴 关键(CRITICAL): {scan_stats["critical"]}')
    print(f'    🟠 高风险(HIGH): {scan_stats["high"]}')
    print(f'    🟡 中等(MEDIUM): {scan_stats["medium"]}')
    print(f'    🟢 低风险(LOW): {scan_stats["low"]}')
    if not args.dry_run:
        print(f'  💾 已备份数: {len(backup_records)}')
        print(f'  ❌ 失败数: {scan_stats.get("scanned_count", 0) - len(backup_records) if all_scan_results else 0}')
    else:
        print(f'  🔄 干运行模式：未执行备份')
    print(f'  📦 总大小: {scan_stats["total_size_mb"]:.2f} MB')
    print()
    print('📂 输出位置:')
    print(f'  恢复目录: {recovery_dir}')
    if not args.no_report:
        print(f'  报告文件:')
        print(f'    • DISK{disk_suffix}_report.html' if disk_id else f'    • report.html')
        print(f'    • DISK{disk_suffix}_report.json' if disk_id else f'    • report.json')
    if not args.dry_run and all_scan_results:
        print(f'    • DISK{disk_suffix}_manifest.json' if disk_id else f'    • manifest.json')
        print(f'    • DISK{disk_suffix}_migration_plan.json' if disk_id else f'    • migration_plan.json')
    print(f'    • DISK{disk_suffix}_scan.log' if disk_id else f'    • scan.log')
    print(f'📝 日志文件: {log_file}')
    print('\n⚠️ 下一步:')
    print('  1. 查看 report.html 查看详细报告')
    print('  2. 查看 migration_plan.json 了解恢复步骤')
    print('  3. 将 recovered_wallets 目录转移到安全的离线设备')
    print('  4. 使用冷钱包或硬件钱包管理恢复的资金')
    print('='*60 + '\n')
    
    logger.info('BTC Wallet Hunter v1 执行完成')
    logger.info('='*60)
    
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('\n\n⏹️ 用户中断扫描')
        sys.exit(130)
    except Exception as e:
        print(f'\n❌ 发生错误: {e}')
        import traceback
        traceback.print_exc()
        sys.exit(1)
