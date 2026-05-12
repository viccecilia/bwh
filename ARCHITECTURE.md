# BTC Wallet Hunter - 技术文档

## 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                     Main Entry Point                         │
│                      (main.py)                              │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
   ┌────────────┐  ┌──────────┐   ┌──────────────┐
   │  Scanner   │  │  Backup  │   │    Report    │
   │  Module    │  │  Module  │   │    Module    │
   └────────────┘  └──────────┘   └──────────────┘
        │                │                │
        ▼                ▼                ▼
   ┌────────────┐  ┌──────────┐   ┌──────────────┐
   │DiskScanner │  │ Backup   │   │ Report       │
   │FastScanner │  │Manager   │   │ Builder      │
   │TextProbe   │  │Manifest  │   │              │
   └────────────┘  └──────────┘   └──────────────┘
```

## 模块设计

### 1. Scanner Module (`scanner/`)

#### `pattern_rules.py`
- **目的**：定义和管理钱包文件识别规则
- **关键类**：
  - `PatternRules`: 静态规则类
  - `RiskLevel`: 风险等级枚举
  - `WalletPattern`: 钱包模式数据类
- **主要方法**：
  - `get_risk_level(filename)`: 获取文件风险等级
  - `get_wallet_type(filepath)`: 推测钱包类型
  - `is_likely_wallet_file(filepath)`: 判断是否可能是钱包文件

#### `fast_scan.py`
- **目的**：快速扫描目录查找钱包文件
- **关键类**：
  - `ScanResult`: 扫描结果数据类
  - `FastScanner`: 快速扫描器
- **主要方法**：
  - `scan_directory(path, include_subdirs)`: 扫描目录
  - `scan_priority_paths()`: 扫描优先路径
  - `get_results_by_risk(risk_level)`: 按风险等级筛选
  - `get_statistics()`: 获取统计信息

#### `disk_scan.py`
- **目的**：管理多驱动器扫描
- **关键类**：
  - `DiskScanner`: 磁盘扫描器
- **主要方法**：
  - `get_available_drives()`: 获取可用驱动器
  - `scan_all_drives()`: 扫描所有驱动器
  - `scan_specific_drive(drive)`: 扫描特定驱动器

#### `text_probe.py`
- **目的**：在文本文件中探测钱包相关关键词
- **关键类**：
  - `TextProbeResult`: 探测结果数据类
  - `TextProbe`: 文本探测器
- **主要方法**：
  - `probe_file(filepath)`: 探测单个文件
  - `probe_directory(directory)`: 探测目录中的文本文件

### 2. Backup Module (`backup/`)

#### `copy_wallets.py`
- **目的**：管理发现文件的安全备份
- **关键类**：
  - `BackupRecord`: 备份记录数据类
  - `WalletBackupManager`: 备份管理器
- **主要方法**：
  - `backup_file(scan_result)`: 备份单个文件
  - `backup_files(scan_results)`: 备份多个文件
  - `_calculate_sha256(filepath)`: 计算 SHA256
  - `_verify_backup(source, target)`: 验证备份

#### `manifest.py`
- **目的**：管理备份清单和元数据
- **关键类**：
  - `ManifestManager`: 清单管理器
- **主要方法**：
  - `add_record(record)`: 添加备份记录
  - `add_records(records)`: 批量添加
  - `save()`: 保存到 JSON
  - `load()`: 从 JSON 加载
  - `export_csv(output_file)`: 导出 CSV

### 3. Report Module (`report/`)

#### `report_builder.py`
- **目的**：生成 JSON 和 HTML 格式的报告
- **关键类**：
  - `ReportBuilder`: 报告生成器
- **主要方法**：
  - `add_scan_result(result)`: 添加扫描结果
  - `finalize(scan_summary, backup_summary)`: 最终化报告
  - `generate_json_report()`: 生成 JSON 报告
  - `generate_html_report()`: 生成 HTML 报告

### 4. Migration Module (`migration/`)

#### `migration_plan.py`
- **目的**：生成钱包恢复和迁移计划
- **关键类**：
  - `MigrationPlanGenerator`: 迁移计划生成器
- **主要方法**：
  - `add_wallet_plan(scan_result, target_address)`: 添加钱包计划
  - `add_wallets_bulk(scan_results)`: 批量添加
  - `add_next_step(step, priority)`: 添加下一步建议
  - `finalize()`: 最终化计划
  - `save()`: 保存到 JSON
  - `load()`: 从 JSON 加载

## 数据流

```
用户输入
  │
  ▼
主程序 (main.py)
  │
  ├─→ DiskScanner.scan_*() 
  │   └─→ FastScanner.scan_directory()
  │       └─→ PatternRules.is_likely_wallet_file()
  │       └─→ TextProbe.probe_file() (可选)
  │       └─→ ScanResult[]
  │
  ├─→ WalletBackupManager.backup_files()
  │   └─→ BackupRecord[]
  │
  ├─→ ManifestManager.add_records()
  │   └─→ manifest.json
  │
  ├─→ ReportBuilder
  │   ├─→ report.json
  │   └─→ report.html
  │
  └─→ MigrationPlanGenerator
      └─→ migration_plan.json
```

## 文件格式

### 1. 报告格式 (report.json)

```json
{
  "scan_info": {
    "start_time": "ISO_TIMESTAMP",
    "scan_mode": "fast",
    "drives_scanned": ["C:", "D:"]
  },
  "statistics": {
    "total_findings": 5,
    "critical_count": 2,
    "high_count": 2,
    "total_size_mb": 1.5
  },
  "findings": [
    {
      "filename": "wallet.dat",
      "filepath": "C:\\...",
      "risk_level": "critical",
      "wallet_type": "Bitcoin Core",
      "suggestions": ["..."]
    }
  ],
  "backup_info": {
    "backed_up_count": 5,
    "backup_records": [...]
  }
}
```

### 2. 备份清单 (manifest.json)

```json
{
  "version": "1.0",
  "scan_date": "ISO_TIMESTAMP",
  "backup_records": [
    {
      "source_path": "...",
      "target_path": "...",
      "file_size": 1024,
      "sha256": "abc123...",
      "backup_time": "ISO_TIMESTAMP",
      "filename": "wallet.dat",
      "risk_level": "critical"
    }
  ]
}
```

### 3. 迁移计划 (migration_plan.json)

```json
{
  "version": "1.0",
  "generated_time": "ISO_TIMESTAMP",
  "security_notes": [...],
  "wallets": [
    {
      "wallet_file": "...",
      "wallet_type": "Bitcoin Core",
      "risk_level": "critical",
      "target_btc_address": "bc1q...",
      "action": "manual_review_required",
      "priority": 0,
      "recovery_steps": [...],
      "auto_broadcast": false,
      "auto_transfer": false
    }
  ],
  "summary": {
    "total_wallets": 3,
    "critical_wallets": 2
  }
}
```

## 关键算法

### 1. 钱包文件识别

```python
# 多层识别策略
1. 通配符匹配 (快速)
   - 精确匹配：wallet.dat
   - 通配符：*.wallet, privatekey*

2. 风险等级分类
   - CRITICAL: 包含私钥的文件
   - HIGH: 种子、配置文件
   - MEDIUM: 钱包应用相关
   - LOW: 辅助文件

3. 文本探测 (深度)
   - 扫描文本文件内容
   - 查找关键词（seed, private, mnemonic）
   - 计算置信度
```

### 2. SHA256 验证

```python
# 块式读取，避免内存溢出
def calculate_sha256(filepath, chunk_size=8192):
    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            sha256.update(chunk)
    return sha256.hexdigest()
```

### 3. 备份路径生成

```
recovered_wallets/
├── C_20240101_120000/           # 驱动器_日期时间
│   ├── Users_username_AppData_Roaming_Bitcoin/
│   │   └── wallet.dat
│   ├── Documents/
│   │   └── seed.txt
│   └── ...
```

## 错误处理

### 1. 权限错误
- 捕获 `PermissionError`
- 记录并继续扫描
- 计数跳过的文件

### 2. 编码错误
- 使用 `chardet` 检测编码
- 尝试多个编码
- 使用 `errors='ignore'` 处理无效字节

### 3. 文件操作错误
- 检查文件是否存在
- 验证文件大小
- 检查磁盘空间

## 性能优化

### 1. 扫描优化
```python
# 优先扫描策略
1. 从优先路径开始（快速命中）
2. 跳过系统目录（C:\Windows）
3. 限制递归深度（如需要）
4. 异步 I/O（未来实现）
```

### 2. 内存优化
```python
# 流式处理大文件
- SHA256 计算：块式读取
- 文本探测：限制大小（10MB 上限）
- 报告生成：分批处理
```

### 3. 缓存策略
```python
# 避免重复操作
- 缓存驱动器列表
- 缓存已扫描的路径
- 缓存计算的 SHA256
```

## 安全特性

### 1. 只读操作
- 不使用 `open(mode='w')`（除了输出文件）
- 不使用 `os.remove()` 或 `os.rmdir()`
- 仅使用 `open(mode='r')` 或 `open(mode='rb')`

### 2. 权限管理
```python
# 备份文件设置为只读
import stat
os.chmod(filepath, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
```

### 3. 完整性验证
- SHA256 哈希验证
- 文件大小检查
- 头部签名识别

## 扩展点

### 1. 添加新的钱包类型
```python
# 在 scanner/pattern_rules.py 中
WALLET_PATTERNS['new_wallet'] = WalletPattern(
    name='New Wallet',
    filename_patterns=['newwallet', '*.new'],
    risk_level=RiskLevel.HIGH,
    ...
)
```

### 2. 添加新的扫描模式
```python
# 在 main.py 中
parser.add_argument('--mode', choices=['fast', 'thorough', 'custom'])
```

### 3. 自定义报告模板
```python
# 修改 report/report_builder.py
# 更新 _generate_html_content() 方法
```

## 测试覆盖

### 1. 单元测试
- 模式识别测试
- 扫描功能测试
- 备份验证测试
- 报告生成测试

### 2. 集成测试
- 完整扫描工作流
- 备份恢复工作流
- 报告生成工作流

### 3. 端到端测试
- 使用假数据驱动
- 验证输出格式
- 检查数据完整性

## 部署考虑

### 1. 独立可执行文件
```bash
# 使用 PyInstaller
pyinstaller --onefile main.py
```

### 2. 便携式版本
- 所有依赖打包
- 无需 Python 安装
- 可在 USB 驱动器上运行

### 3. 版本控制
- 使用语义版本控制
- 维护变更日志
- 标记发布版本

---

## 参考

- Python 文档：https://docs.python.org/3/
- Bitcoin Wiki：https://en.bitcoin.it/
- BIP 标准：https://github.com/bitcoin/bips

---

**最后更新**：2024-01-XX
