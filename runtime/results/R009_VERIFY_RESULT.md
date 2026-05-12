# R009 验证结果

 Recovery package: `./runtime/results/DISK-R009_recovery_package_20260513_065332`

操作记录:
1. 运行: `python main.py --scan tests/test_extra_coins --disk-id DISK-R009 --recovery-path ./recovered_wallets --no-confirm`
2. 生成报告/清单并保存到 `./runtime/results/`
3. 运行: `python tools/verify_hashes.py ./runtime/results/DISK_DISK-R009_manifest.json` → ALL_OK = True

备注:
 - recovery_package 已生成（包含说明与 recovery_plan.json），部分文件复制在当前环境上因权限问题被拒绝，程序已回退并尝试从 `recovered_wallets` 目录收集备份作为回退。备份本身已成功并保存在恢复目录（`recovered_wallets/DISK-R009`），可直接从该目录获取完整备份文件。
- 本次流程为离线、只读、复制操作；不包含任何自动转账或广播功能。
