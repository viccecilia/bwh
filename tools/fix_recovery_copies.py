#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复脚本：为 recovery_package 补充缺失备份文件，必要时调整源文件权限后重试复制。
"""
import os
import sys
import json
import shutil
import stat

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
results_dir = os.path.join(ROOT, 'runtime', 'results')
if not os.path.isdir(results_dir):
    print('结果目录不存在:', results_dir)
    sys.exit(2)

# 找到 manifest 与 migration_plan 文件（包含 disk id）
manifest_file = None
migration_file = None
# 支持命令行传入 disk_id，优先处理指定磁盘
disk_id_arg = sys.argv[1] if len(sys.argv) > 1 else None
for name in os.listdir(results_dir):
    if name.endswith('_manifest.json'):
        if disk_id_arg and disk_id_arg in name:
            manifest_file = os.path.join(results_dir, name)
        elif not manifest_file and not disk_id_arg:
            manifest_file = os.path.join(results_dir, name)
    if name.endswith('_migration_plan.json'):
        if disk_id_arg and disk_id_arg in name:
            migration_file = os.path.join(results_dir, name)
        elif not migration_file and not disk_id_arg:
            migration_file = os.path.join(results_dir, name)

if not manifest_file or not migration_file:
    print('未找到 manifest 或 migration_plan 文件。')
    print('目录包含:', os.listdir(results_dir))
    sys.exit(3)

print('使用 manifest:', manifest_file)
print('使用 migration_plan:', migration_file)

with open(manifest_file, 'r', encoding='utf-8') as f:
    manifest = json.load(f)
with open(migration_file, 'r', encoding='utf-8') as f:
    migration = json.load(f)

# 推断 disk_id 从文件名
disk_id = None
base = os.path.basename(manifest_file)
# manifest 文件通常形如 DISK_<diskid>_manifest.json
parts = base.split('_')
if len(parts) >= 2:
    disk_id = parts[1]
else:
    disk_id = base

# 找到最新的 recovery_package 目录
package_dir = None
candidates = [d for d in os.listdir(results_dir) if d.startswith(disk_id + '_recovery_package_')]
if not candidates:
    print('未找到匹配的 recovery_package 目录，目录列表：', os.listdir(results_dir))
    sys.exit(4)
# 按名称排序，取最新
candidates.sort()
package_dir = os.path.join(results_dir, candidates[-1])
print('选定 recovery_package:', package_dir)

# 构建备份记录字典，按源或目标 basename 映射
backup_records = manifest.get('backup_records', []) or []
rec_by_basename = {}
for rec in backup_records:
    src = rec.get('source_path') or ''
    tgt = rec.get('target_path') or ''
    for p in (src, tgt):
        if p:
            rec_by_basename.setdefault(os.path.basename(p), rec)

# 遍历 migration wallets，选择需要人工处理（maybe_valid）或全部
wallets = migration.get('wallets', []) or []
needs = [w for w in wallets if w.get('maybe_valid')]
if not needs:
    print('迁移计划中未标记需要人工处理的钱包，退出。')
    sys.exit(0)

results = {'copied': [], 'failed': []}
for w in needs:
    fname = os.path.basename(w.get('wallet_file') or w.get('filename') or 'unknown')
    risk = w.get('risk_level') or 'unknown'
    rec = rec_by_basename.get(fname)
    if not rec:
        print('未在 manifest 备份记录中找到对应记录:', fname)
        results['failed'].append((fname, 'no_record'))
        continue
    src = rec.get('target_path') or rec.get('source_path')
    if not src or not os.path.exists(src):
        print('源文件不存在:', src)
        results['failed'].append((fname, 'src_missing'))
        continue

    subdir = os.path.join(package_dir, f"{fname}_{risk}")
    os.makedirs(subdir, exist_ok=True)
    dst = os.path.join(subdir, os.path.basename(src))
    if os.path.exists(dst):
        print('目标文件已存在，跳过:', dst)
        results['copied'].append((fname, dst))
        continue

    # 确保源文件可读：尝试设置为 0444
    try:
        if os.name == 'nt':
            os.chmod(src, stat.S_IREAD)
        else:
            os.chmod(src, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except Exception as e:
        print('设置源文件为只读失败（忽略）:', e)

    # 复制
    try:
        shutil.copy2(src, dst)
        try:
            if os.name == 'nt':
                os.chmod(dst, stat.S_IREAD)
            else:
                os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        except Exception:
            pass
        print('复制成功:', src, '->', dst)
        results['copied'].append((fname, dst))
    except Exception as e:
        print('复制失败:', src, '->', dst, '错误:', e)
        results['failed'].append((fname, str(e)))

print('\n完成。成功:', len(results['copied']), '失败:', len(results['failed']))
for f in results['failed']:
    print('  失败项:', f)

# 退出码
sys.exit(0 if not results['failed'] else 1)
