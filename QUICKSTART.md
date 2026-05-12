# 硬盘修复 - 快速参考

## 🚀 三行启动

```bash
pip install -r requirements.txt
python tests/generate_test_data.py
python main.py --scan tests/fake_drive
```

## 📋 常用命令

```bash
# 扫描特定驱动器
python main.py --scan D:\

# 扫描所有驱动器
python main.py --scan-all

# 扫描优先路径（快速，默认）
python main.py

# 自定义输出目录
python main.py --scan D:\ --recovery-dir E:\backup --results-dir E:\reports

# 仅扫描，不备份
python main.py --scan D:\ --no-backup

# 跳过报告
python main.py --scan D:\ --no-report
```

## 📁 输出位置

```
recovered_wallets/        # 备份文件
runtime/results/
  ├── report.html        # 打开此文件查看报告
  ├── report.json        # 数据报告
  ├── migration_plan.json # 恢复步骤
  ├── manifest.json      # 备份清单
  └── scan.log          # 日志
```

## 🔍 扫描的文件类型

| 文件类型 | 风险等级 | 钱包类型 |
|---------|---------|---------|
| `wallet.dat` | 🔴 CRITICAL | Bitcoin Core |
| `*.wallet` | 🔴 CRITICAL | Electrum |
| `privatekey*` | 🔴 CRITICAL | 私钥 |
| `bitcoin.conf` | 🟠 HIGH | Bitcoin Core |
| `seed*` | 🟠 HIGH | 通用 |
| `electrum` | 🟠 HIGH | Electrum |
| `multibit` | 🟠 HIGH | MultiBit |

## 🛡️ 安全要点

- ✅ 仅读取，从不修改源文件
- ✅ 自动备份到隔离目录
- ✅ SHA256 验证
- ✅ 只读文件属性
- ❌ 不自动转账
- ❌ 不自动广播
- ❌ 不联网查询

## 🔐 恢复步骤

### Bitcoin Core
1. 在离线计算机上安装 Bitcoin Core
2. 将 wallet.dat 复制到 %APPDATA%\Bitcoin\
3. 启动并等待同步
4. 查看 → 地址

### Electrum  
1. 下载 Electrum（验证签名！）
2. File → Open 选择 .wallet 文件
3. 输入密码（如果有）
4. View → Show Addresses

### 私钥
1. 从文本文件提取 WIF 格式私钥
2. 使用 bitaddress.org（仅离线设备！）
3. 或导入到 Bitcoin Core：importprivkey "key"

## ⚠️ 禁止事项

1. ❌ 不要在互联网连接的设备上打开私钥
2. ❌ 不要使用自动转账功能
3. ❌ 不要在线存储私钥备份
4. ❌ 不要与任何人共享私钥
5. ❌ 不要忽视访问控制和加密

## 🧪 测试项目

```bash
# 生成测试数据
cd tests
python generate_test_data.py

# 查看测试文件
dir fake_drive

# 扫描测试数据
cd ..
python main.py --scan tests/fake_drive

# 运行单元测试
cd tests
python test_suite.py
```

## 📊 预期输出

```
✅ 发现总数: 8 个文件
🔴 关键(CRITICAL): 3 个
🟠 高风险(HIGH): 2 个
📦 总大小: 2.5 MB
💾 已备份: 8 个文件
📋 迁移计划: 已生成
```

## 🔧 配置自定义

编辑 `config.yaml`：

```yaml
scan:
  priority_paths:
    - 'C:\Users\*\AppData\Roaming\Bitcoin'
    - 'C:\Users\*\AppData\Roaming\Electrum'

backup:
  recovery_dir: './recovered_wallets'

report:
  results_dir: './runtime/results'

security:
  read_only: true
```

## 📞 快速帮助

| 问题 | 解决方案 |
|------|--------|
| 权限被拒绝 | 以管理员身份运行 |
| 缺少模块 | `pip install -r requirements.txt` |
| 扫描太慢 | 指定更小范围或分阶段扫描 |
| 找不到文件 | 检查日志 `runtime/results/scan.log` |

## 🎯 工作流程

```
1. 插入硬盘
   ↓
2. python main.py --scan X:\
   ↓
3. 打开 report.html
   ↓
4. 将 recovered_wallets 转移到 USB
   ↓
5. 在离线设备上使用 migration_plan.json
   ↓
6. 按步骤恢复钱包
```

## 📚 更多信息

- 详细说明：查看 `README.md`
- 使用指南：查看 `USAGE.md`
- 配置说明：查看 `config.yaml`

---

**祝您恢复顺利！** 🚀
