# R007 验证报告 - 低调模式 (Stealth UI)

## 目标
实现“低调模式/隐身模式”，在 UI/控制台中屏蔽敏感词，同时在本地生成完整报告与清单；仅复制（不剪切）可疑文件到自定义恢复路径。

## 执行命令
- 普通模式示例：
  python main.py --scan tests/fake_drive --disk-id DISK-REC --recovery-path D:\\WalletRecovery --no-confirm
- 隐身模式示例：
  python main.py --scan tests/fake_drive --disk-id DISK-SILENT --recovery-path D:\\WalletRecovery --stealth-mode --no-confirm

## 验证项
- stealth-mode 控制台/GUI 不显示敏感词（BTC, Bitcoin, wallet, 私钥, seed, mnemonic 等）
- 普通模式仍打印完整技术日志到控制台与日志文件
- fake_drive 扫描命中并复制到指定恢复路径
- 源文件 SHA256 在复制前后保持一致
- 不使用 shutil.move()、未删除源文件、未联网、未自动转账

## 观察与日志摘录

### 隐身模式（控制台）关键输出示例：
```
============================================================
正在检查硬盘...
============================================================

============================================================
📊 硬盘修复 - 扫描总结
============================================================
✅ 发现总数: 9
🔴 关键(CRITICAL): 6
🟠 高风险(HIGH): 3
📦 总大小: 0.0 MB
...
============================================================
💾 备份总结
============================================================
✅ 已备份文件数: 9
📁 恢复目录: D:\\WalletRecovery\\DISK-SILENT
...
已生成修复报告
```

注：控制台未显示文件名、路径或任何敏感关键词。

### 日志文件（完整记录）与 manifest 示例字段：
- 在 `runtime/results/DISK_DISK-SILENT_manifest.json` 中包含：
  - `metadata.operation: "copy_only"`
  - `metadata.recovery_dir: "D:\\WalletRecovery\\DISK-SILENT"`
  - `backup_records` 列表保留完整 `source_path`, `target_path`, `sha256` 等。

### SHA 校验
- 运行 `tools/verify_hashes.py runtime/results/DISK_DISK-SILENT_manifest.json`，结果：
```
... (每个文件) src==manifest? True  tgt==manifest? True
ALL_OK= True
```

## 测试结果
- 单元测试：`pytest` 全部通过（13 passed）。
- stealth 模式验证：通过（控制台未泄露敏感词，备份与清单完整）。
- 代码审计要点：
  - 未加入任何 move/删除 源文件逻辑
  - 仅使用 `shutil.copy2` 进行复制（已在日志中标注 “已复制（非剪切）”）
  - 未增加联网或自动转账/广播逻辑

## 结论
R007 已实现并验证：低调/隐身模式可以在 GUI 与控制台屏蔽敏感输出，同时在本地文件中保留完整审计信息与备份记录。恢复路径与 `operation: "copy_only"` 元数据已写入 manifest。源文件校验通过。

验证文件生成时间: 2026-05-11 20:50
