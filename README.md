# 硬盘修复 v1

**硬盘修复** - 硬盘快速扫描工具

🔍 快速扫描旧硬盘中的比特币钱包痕迹 | 只读扫描 | 安全备份 | 报告生成 | 迁移计划

---

## ✨ 项目特点

- ✅ **只读扫描** - 不修改源文件
- ✅ **快速扫描** - 优先扫描常见钱包路径
- ✅ **自动备份** - 发现文件自动备份到隔离目录
- ✅ **详细报告** - 生成 HTML 和 JSON 格式报告
- ✅ **迁移计划** - 生成安全的钱包恢复计划
- ✅ **文本探测** - 在文本文件中查找钱包关键词
- ✅ **安全第一** - 禁用自动转账和广播功能

---

## ⚠️ 安全第一

此工具遵循以下原则：

1. **只读扫描** - 绝不修改源文件
2. **本地操作** - 不上传任何数据
3. **不自动转账** - 所有操作需要手动审查
4. **不自动广播** - 交易需要手动确认
5. **离线优先** - 建议在隔离设备上使用

---

## 🚀 快速开始

### 系统要求

- Python 3.7+
- Windows 10+（主要针对 Windows；也支持 Linux/macOS）
- 足够的磁盘空间用于备份

### 安装

```bash
# 克隆或下载项目
cd btc_wallet_hunter

# 安装依赖
pip install -r requirements.txt
```

### 基础使用

```bash
# 扫描特定驱动器
python main.py --scan C:\

# 扫描特定路径
python main.py --scan "C:\Users\YourName\Documents"

# 扫描所有驱动器
python main.py --scan-all

# 扫描优先路径（默认）
python main.py
```

### 高级选项

```bash
# 指定恢复目录
python main.py --scan E:\ --recovery-dir D:\backup\wallets

# 指定结果输出目录
python main.py --scan E:\ --results-dir D:\backup\results

# 跳过备份
python main.py --scan E:\ --no-backup

# 跳过报告生成
python main.py --scan E:\ --no-report

# 使用自定义配置
python main.py --config custom_config.yaml --scan E:\

# 指定目标地址
python main.py --scan E:\ --target-address bc1qxxx
```

---

## 📁 项目结构

```
btc_wallet_hunter/
├── main.py                 # 主入口程序
├── config.yaml            # 配置文件
├── requirements.txt       # 依赖列表
├── README.md             # 说明文档
│
├── scanner/              # 扫描器模块
│   ├── __init__.py
│   ├── pattern_rules.py     # 模式规则（钱包识别）
│   ├── fast_scan.py         # 快速扫描器
│   ├── disk_scan.py         # 磁盘扫描器
│   └── text_probe.py        # 文本探测器
│
├── backup/               # 备份模块
│   ├── __init__.py
│   ├── copy_wallets.py      # 钱包备份管理
│   └── manifest.py          # 清单管理
│
├── report/               # 报告模块
│   ├── __init__.py
│   ├── report_builder.py    # 报告生成器
│   └── templates/
│
├── migration/            # 迁移模块
│   ├── __init__.py
│   └── migration_plan.py    # 迁移计划生成
│
├── tests/                # 测试模块
│   ├── __init__.py
│   ├── test_suite.py        # 单元测试
│   ├── generate_test_data.py # 测试数据生成
│   └── fake_drive/          # 假驱动器数据
│
├── recovered_wallets/    # 恢复的钱包文件存储
├── runtime/
│   └── results/          # 扫描结果输出
│       ├── report.json
│       ├── report.html
│       ├── migration_plan.json
│       ├── manifest.json
│       └── scan.log
```

---

## 🔍 工作流程

### 1️⃣ 扫描阶段

```
扫描目录 → 模式匹配 → 文本探测 → 风险分类
```

**扫描的关键词**：
- Bitcoin Core: `wallet.dat`, `bitcoin.conf`
- Electrum: `electrum`, `*.wallet`
- MultiBit: `multibit`, `*.key`
- 私钥: `privatekey*`, `*private*`
- 种子: `seed*`, `mnemonic*`

### 2️⃣ 备份阶段

```
扫描结果 → SHA256 验证 → 复制到隔离目录 → 设置只读
```

**备份目录结构**：
```
recovered_wallets/
├── C_20240101_120000/
│   ├── Users_username_AppData_Roaming_Bitcoin/
│   │   └── wallet.dat
│   └── Documents/
│       └── seed_backup.txt
└── D_20240101_120100/
    └── ...
```

### 3️⃣ 报告生成

```
JSON 报告 (structured data) + HTML 报告 (visual)
```

**JSON 报告包含**：
- 扫描统计信息
- 发现的文件列表
- 每个文件的详细信息
- SHA256 校验和
- 建议操作

**HTML 报告包含**：
- 可视化统计仪表板
- 风险等级图表
- 安全建议
- 下一步操作指南

### 4️⃣ 迁移计划

```
分析钱包类型 → 生成恢复步骤 → 创建安全计划 → 标记为 "需要手动审查"
```

**迁移计划 JSON 包含**：
- 钱包文件路径
- 钱包类型和风险等级
- 分步恢复指南
- 下一步行动
- 安全警告

---

## 📊 输出示例

### 扫描完成后会生成：

```
✅ 扫描完成！
════════════════════════════════════════════════════════
📁 恢复目录: ./recovered_wallets
📊 报告目录: ./runtime/results
📝 日志文件: ./runtime/results/scan.log

⚠️ 下一步:
  1. 查看 report.html 查看详细报告
  2. 查看 migration_plan.json 了解恢复步骤
  3. 将 recovered_wallets 目录转移到安全的离线设备
  4. 使用冷钱包或硬件钱包管理恢复的资金
════════════════════════════════════════════════════════
```

### 生成的文件：

1. **report.html** - 可视化扫描报告
2. **report.json** - 结构化数据报告
3. **migration_plan.json** - 钱包恢复计划
4. **manifest.json** - 备份清单
5. **scan.log** - 详细日志

---

## 🧪 测试

### 创建测试数据

```bash
cd tests
python generate_test_data.py
```

这会创建假的钱包文件在 `tests/fake_drive/` 目录下。

### 运行测试

```bash
cd tests
python test_suite.py
```

### 使用测试数据扫描

```bash
python main.py --scan tests/fake_drive
```

---

## ⚙️ 配置说明

编辑 `config.yaml` 来自定义扫描行为：

```yaml
# 扫描配置
scan:
  priority_paths:
    - 'C:\Users\*\AppData\Roaming\Bitcoin'
    - 'C:\Users\*\AppData\Roaming\Electrum'
    # 添加更多路径...
  
  wallet_signatures:
    filenames:
      - 'wallet.dat'
      - '*.wallet'
      # 添加更多文件名...

# 备份配置
backup:
  recovery_dir: './recovered_wallets'
  auto_backup: true
  verify_method: 'sha256'

# 报告配置
report:
  results_dir: './runtime/results'
  generate_html: true
  generate_json: true

# 安全配置
security:
  read_only: true           # ✅ 只读
  preserve_source: true     # ✅ 保留源文件
  no_write_target: true     # ✅ 不写入目标磁盘
  preserve_files: true      # ✅ 不删除文件
  no_online_check: true     # ✅ 不联网查询
```

---

## 🛡️ 风险等级说明

| 等级 | 符号 | 说明 | 建议 |
|------|------|------|------|
| **CRITICAL** | 🔴 | 包含私钥的文件（wallet.dat、privatekey 等） | 立即转移到隔离设备 |
| **HIGH** | 🟠 | 包含敏感信息（seed、bitcoin.conf 等） | 妥善保管 |
| **MEDIUM** | 🟡 | 相关文件（electrum、multibit 等） | 检查用途 |
| **LOW** | 🟢 | 低风险文件 | 监控 |

---

## 🔒 安全建议

### ✅ 应该做的事

1. ✅ 在隔离的离线设备上执行恢复
2. ✅ 使用冷钱包或硬件钱包
3. ✅ 定期备份恢复的钥匙（到不同位置）
4. ✅ 验证备份的完整性和可读性
5. ✅ 使用强加密和访问控制

### ❌ 不应该做的事

1. ❌ 不要在连接互联网的设备上打开私钥
2. ❌ 不要使用自动转账功能（已禁用）
3. ❌ 不要在线存储私钥备份
4. ❌ 不要与任何人共享私钥或种子短语
5. ❌ 不要忽视加密和访问控制

---

## 🔄 恢复工作流

### 对于 Bitcoin Core

1. 在离线计算机上安装 Bitcoin Core
2. 将 `wallet.dat` 放入 `%APPDATA%\Bitcoin` 目录
3. 启动 Bitcoin Core 并等待区块链同步
4. 在 GUI 或通过 RPC 查看地址和余额

### 对于 Electrum

1. 下载并验证 Electrum 签名
2. 在离线设备上安装
3. 选择"打开钱包"→选择备份的 .wallet 文件
4. 输入密码（如果有）
5. 查看地址和交易历史

### 对于私钥文件

1. 使用比特币库或工具导入密钥
2. 导出对应的公钥和地址
3. 使用区块浏览器验证余额
4. 选择合适的钱包应用进行管理

---

## 📈 常见问题

### Q1: 工具会修改原始硬盘吗？
**A**: 不会。所有操作都是只读的。原始硬盘上的文件不会被修改或删除。

### Q2: 发现的文件放在哪里？
**A**: 默认在 `recovered_wallets/` 目录下。您可以用 `--recovery-dir` 指定其他位置。

### Q3: 工具会自动转账吗？
**A**: 不会。自动转账和广播功能已被禁用。所有操作都需要手动确认。

### Q4: 我可以在互联网连接的设备上运行吗？
**A**: 可以，但不建议。建议在隔离的离线设备上进行恢复操作。

### Q5: 扫描需要多长时间？
**A**: 取决于硬盘大小和文件数量。快速模式通常需要几分钟到几小时。

### Q6: 备份文件安全吗？
**A**: 备份文件会被设置为只读，但仍然需要额外的加密和访问控制保护。

---

## 🐛 故障排除

### 问题：权限被拒绝错误
```
❌ 无法访问目录: Permission Denied
```

**解决方案**：
- 以管理员身份运行程序
- 检查文件/目录的访问权限
- 在 Windows 上，右键点击 cmd → "以管理员身份运行"

### 问题：找不到 Python
```
❌ 'python' 不是内部或外部命令
```

**解决方案**：
- 确保 Python 已安装并添加到 PATH
- 使用完整的 Python 路径：`C:\Python39\python.exe main.py`

### 问题：缺少依赖
```
❌ ModuleNotFoundError: No module named 'yaml'
```

**解决方案**：
```bash
pip install -r requirements.txt
```

---

## 📝 日志分析

查看详细日志：

```bash
# Windows
type runtime\results\scan.log | more

# Linux/macOS
cat runtime/results/scan.log | less
```

---

## 🤝 贡献

欢迎报告问题和提交改进建议！

---

## ⚖️ 法律声明

此工具仅用于合法目的。用户对工具的使用和恢复资金的安全负全责。

- 💡 了解并遵守所有适用的法律和法规
- 🔒 确保您有权访问和管理发现的钱包
- ⚠️ 本项目不对资金损失承担责任

---

## 📄 许可证

MIT License - 详见 LICENSE 文件

---

## 🙋 作者

**硬盘修复 v1**

专为安全地扫描和恢复旧硬盘而设计。

---

## 📞 支持

如有问题，请：

1. 检查 FAQ 部分
2. 查看日志文件获取详细错误信息
3. 运行测试套件验证安装

---

## 🎯 版本历史

### v1.0 (2024-01-XX)
- ✅ 初始版本发布
- ✅ 快速扫描功能
- ✅ 自动备份功能
- ✅ 报告生成（HTML + JSON）
- ✅ 迁移计划生成
- ✅ 安全特性（禁用自动转账）

---

**⚠️ 重要提示**: 在使用此工具之前，请完全了解您正在做什么。比特币恢复是敏感操作，错误可能导致资金损失。请在安全的离线环境中工作，并始终验证您的操作。

---

**Happy hunting! 🔍 祝您找到丢失的比特币！**
