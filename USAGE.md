# 硬盘修复 - 使用指南

## 📋 目录

1. [快速开始](#快速开始)
2. [详细命令](#详细命令)
3. [工作流程](#工作流程)
4. [恢复指南](#恢复指南)
5. [安全最佳实践](#安全最佳实践)

---

## 🚀 快速开始

### 第一步：安装和配置

```bash
# 1. 进入项目目录
cd btc_wallet_hunter

# 2. 安装依赖
pip install -r requirements.txt

# 3. 创建测试数据（可选）
cd tests
python generate_test_data.py
cd ..
```

### 第二步：执行扫描

```bash
# 基础扫描（优先路径）
python main.py

# 或扫描特定驱动器
python main.py --scan E:\

# 或扫描所有驱动器
python main.py --scan-all
```

### 第三步：查看结果

生成的文件位于 `runtime/results/`:
- `report.html` - 打开此文件查看可视化报告
- `report.json` - 结构化数据
- `migration_plan.json` - 恢复计划
- `scan.log` - 详细日志

---

## 🔧 详细命令

### 扫描命令

#### 1. 扫描特定路径

```bash
python main.py --scan "C:\Users\Username\Documents"
```

**说明**：扫描指定目录及其子目录

#### 2. 扫描整个驱动器

```bash
python main.py --scan D:\
```

**说明**：扫描整个 D 驱动器（可能很慢）

#### 3. 扫描所有驱动器

```bash
python main.py --scan-all
```

**说明**：自动检测所有驱动器并逐一扫描

#### 4. 只扫描，不备份

```bash
python main.py --scan E:\ --no-backup
```

**说明**：跳过备份步骤，仅生成报告

#### 5. 自定义输出目录

```bash
python main.py --scan E:\ --recovery-dir "D:\MyBackup" --results-dir "D:\Reports"
```

**说明**：
- `--recovery-dir` - 备份文件存储位置
- `--results-dir` - 报告文件输出位置

#### 6. 使用自定义配置

```bash
python main.py --config custom_config.yaml --scan E:\
```

**说明**：加载自定义配置文件

#### 7. 指定目标地址

```bash
python main.py --scan E:\ --target-address bc1qxxx
```

**说明**：在迁移计划中使用此地址

#### 8. 跳过报告生成

```bash
python main.py --scan E:\ --no-report
```

**说明**：仅备份文件，不生成 HTML/JSON 报告

---

## 📊 工作流程

### 场景 1：扫描旧笔记本电脑硬盘

```bash
# 将旧硬盘连接到 USB 适配器，假设挂载为 F:\

# 第一步：扫描
python main.py --scan F:\ --recovery-dir "C:\Recovery" --results-dir "C:\Reports"

# 第二步：检查报告
# 打开 C:\Reports\report.html 查看发现了哪些文件

# 第三步：转移备份
# 将 C:\Recovery 目录复制到 USB 驱动器

# 第四步：离线恢复
# 将 USB 驱动器连接到隔离的离线计算机
# 根据 migration_plan.json 中的步骤操作
```

### 场景 2：扫描多个驱动器

```bash
# 扫描所有驱动器（推荐在有充足时间时执行）
python main.py --scan-all --recovery-dir "E:\AllBackups"

# 这会为每个驱动器创建单独的备份目录
# E:\AllBackups\C_20240101_120000\
# E:\AllBackups\D_20240101_120100\
# E:\AllBackups\E_20240101_120200\
```

### 场景 3：仅生成报告，不备份

```bash
# 如果您只想查看有哪些钱包文件
python main.py --scan F:\ --no-backup

# 然后手动选择哪些文件要备份
```

---

## 🔐 恢复指南

### Bitcoin Core 钱包恢复

**文件特征**：`wallet.dat` 文件

**恢复步骤**：

1. **准备环境**
   - 在离线计算机上安装 Bitcoin Core
   - 确保操作系统完全更新

2. **导入钱包**
   ```
   1. 关闭 Bitcoin Core（如果已运行）
   2. 将 wallet.dat 复制到：
      Windows: %APPDATA%\Bitcoin\
      Linux: ~/.bitcoin/
      macOS: ~/Library/Application Support/Bitcoin/
   3. 启动 Bitcoin Core
   4. 等待区块链完全同步
   ```

3. **查看余额**
   ```
   Bitcoin Core → Window → Console
   输入命令：getwalletinfo
   或使用 GUI：Window → Wallet → Show Addresses
   ```

4. **恢复密钥**
   ```
   如果钱包已加密，需要输入密码：
   Console: walletpassphrase "your_password" 300
   然后导出私钥或种子短语
   ```

### Electrum 钱包恢复

**文件特征**：`*.wallet` 文件或 `electrum` 目录

**恢复步骤**：

1. **下载 Electrum**
   - 从官方网站下载：https://electrum.org/
   - 验证签名（重要！）

2. **导入钱包**
   ```
   1. 启动 Electrum
   2. 选择 File → Open Recent
   3. 或 File → Open 并选择备份的 .wallet 文件
   ```

3. **输入密码**
   - 如果钱包已加密，输入原始密码
   - 如果忘记密码，尝试恢复种子短语

4. **查看地址**
   - Electrum 会显示所有地址和余额
   - View → Show Addresses

### 私钥直接导入

**文件特征**：`privatekey.txt`、`.key` 等

**恢复步骤**：

1. **获取私钥**
   - 从文本文件中提取私钥（通常为 WIF 格式）
   - 示例 WIF：`L1uyy1oN1uXXXX...`

2. **使用在线工具（仅离线设备！）**
   - 不要在连接互联网的设备上这样做
   - 使用 bitaddress.org 或类似工具
   - 扫描 QR 码或手动输入私钥

3. **导入到钱包**
   - Bitcoin Core：`importprivkey "your_wif_key"`
   - Electrum：File → New/Restore → Import private keys

### 种子短语恢复

**文件特征**：`seed.txt`、`mnemonic.txt`

**恢复步骤**：

1. **获取种子短语**
   - 从备份文件中提取 12 或 24 个单词
   - 确保顺序正确

2. **在 Electrum 中恢复**
   ```
   1. 启动 Electrum
   2. 选择 File → New
   3. 选择 "I have a seed"
   4. 输入 12 或 24 个单词
   5. Electrum 会恢复所有相关的地址
   ```

3. **验证地址**
   - 使用区块浏览器（blockchain.com、blockchair.com）
   - 验证地址确实包含比特币

---

## 🛡️ 安全最佳实践

### ✅ 备份前的检查清单

- [ ] 已安装所有系统安全补丁
- [ ] 杀毒软件已更新并已扫描
- [ ] 已断开网络连接（或使用隔离设备）
- [ ] 已启用磁盘加密
- [ ] 已启用 Windows 防火墙或等效安全软件

### ✅ 扫描时的最佳实践

- [ ] 使用只读模式（已默认启用）
- [ ] 将恢复文件备份到多个位置
- [ ] 验证 SHA256 校验和
- [ ] 记录所有操作的日志

### ✅ 恢复时的最佳实践

- [ ] 在完全隔离的离线设备上工作
- [ ] 使用冷钱包或硬件钱包
- [ ] 永远不要在线输入私钥
- [ ] 彻底测试恢复过程（在小额交易上）
- [ ] 保持离线备份同步

### ❌ 危险操作（禁止）

- ❌ 在连接互联网的设备上打开私钥
- ❌ 将私钥或种子短语保存在云端
- ❌ 拍摄私钥的照片
- ❌ 在公共 Wi-Fi 上工作
- ❌ 使用不可信的工具或网站
- ❌ 将私钥告诉任何人（包括技术支持）

---

## 📈 性能优化

### 快速扫描技巧

1. **只扫描必要的路径**
   ```bash
   python main.py --scan "C:\Users\*\AppData\Roaming\Bitcoin"
   ```

2. **先在优先路径上运行**
   ```bash
   python main.py  # 默认仅扫描常见路径
   ```

3. **使用排除模式**
   - 编辑 `config.yaml` 添加排除目录
   - 例如排除 `C:\Windows`、`C:\Program Files`

### 大容量驱动器处理

- 分阶段扫描不同区域
- 使用 `--scan` 指定子目录而不是整个驱动器
- 在非工作时间执行扫描

---

## 🔍 高级用法

### 脚本化自动化

创建 `scan_all.bat`：

```batch
@echo off
cd /d D:\btc_wallet_hunter
python main.py --scan-all --recovery-dir "E:\Recovery" --results-dir "E:\Reports"
pause
```

然后运行：
```bash
scan_all.bat
```

### 远程服务器扫描

```bash
# 扫描网络驱动器
python main.py --scan "\\server\shared_drive"
```

### 创建恢复盘

1. 运行扫描并生成报告
2. 将 `recovered_wallets` 和 `runtime/results` 复制到 USB 驱动器
3. 在隔离设备上使用该 USB 驱动器

---

## 📞 故障排除

### 问题：扫描速度很慢

**原因**：
- 硬盘太大
- 太多小文件
- 网络驱动器延迟

**解决方案**：
```bash
# 指定更小的范围
python main.py --scan "C:\Users"

# 或分阶段扫描
python main.py --scan "C:\Users\User1"
python main.py --scan "C:\Users\User2"
```

### 问题：权限被拒绝

**原因**：
- 某些文件受系统保护
- 权限不足

**解决方案**：
```bash
# 以管理员身份运行
# Windows: 右键点击 cmd → "以管理员身份运行"
# 然后运行 python main.py ...
```

### 问题：报告文件为空

**原因**：
- 没有找到任何钱包文件
- 文件在排除列表中
- 权限问题

**解决方案**：
```bash
# 查看日志
type runtime\results\scan.log

# 尝试不同的扫描路径
python main.py --scan C:\ --no-backup
```

---

## 💡 常用命令速查表

| 任务 | 命令 |
|------|------|
| 扫描 C 盘 | `python main.py --scan C:\` |
| 扫描所有驱动器 | `python main.py --scan-all` |
| 仅扫描，不备份 | `python main.py --scan E:\ --no-backup` |
| 自定义恢复目录 | `python main.py --scan E:\ --recovery-dir D:\backup` |
| 运行测试 | `cd tests && python test_suite.py` |
| 生成测试数据 | `cd tests && python generate_test_data.py` |
| 查看日志 | `type runtime\results\scan.log` |

---

**记住：谨慎行事，安全第一！** 🔒

如有疑问，请重新阅读本指南或查看详细的 README.md 文件。
