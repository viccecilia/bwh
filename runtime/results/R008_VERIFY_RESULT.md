# R008 验证报告 - 低调模式 + 明确迁移确认 (Stealth Transfer Confirm)

## 目标
实现在低调模式下屏蔽敏感词的日常扫描界面，但当检测到可能有效的钱包（需要人工处理）时，弹出明确的人工处理/迁移确认流程；仅生成 `transfer_plan.json`，不广播或自动转账。

## 要求覆盖
见用户需求：低调主界面无敏感词、发现后弹出“发现需要人工处理的恢复项目”对话、查看详情页显示目标地址/预计资产/风险提示、确认迁移需输入 `YES_TRANSFER` 并再次确认目标地址、仅生成 `transfer_plan.json`。

## 已实现要点
- 在 `migration_plan` 中为每个钱包计划添加 `maybe_valid` 字段（若风险等级为 `critical` 或 `high` 则为 True）。
- `main.py` 在生成迁移计划后若存在 `maybe_valid` 为 True 的项，会打印轻量标记：
  - `发现需要人工处理的恢复项目`
  - `===MANUAL_HANDLING_AVAILABLE===` （供 GUI 捕获）
- `app_gui.py` 在捕获到 `===MANUAL_HANDLING_AVAILABLE===` 后弹出询问对话：
  - [查看详情] -> 打开详情窗口（从最新的 `*_migration_plan.json` 读取）
  - [稍后处理] -> 在 GUI 中记录用户选择但不在控制台暴露敏感信息
- 详情窗口允许：
  - 列出 `maybe_valid` 的钱包项（按文件名与风险等级）
  - 输入 `目标地址`、`预计可迁移资产`（可手工填写）
  - 输入 `YES_TRANSFER` 并再次输入目标地址进行双重确认
  - 成功确认后在 `runtime/results/transfer_plan.json` 中生成：
    ```json
    {
      "status": "awaiting_manual_transfer",
      "target_address": "...",
      "manual_confirmation": true
    }
    ```
  - 不会执行任何广播或自动转账逻辑。
- 保持只读复制、不剪切、不联网、不后台静默转账的原则。

## 本地测试
- 运行命令（示例）：
  ```bash
  python main.py --scan tests/fake_drive --stealth-mode --disk-id DISK-R008 --recovery-path D:\\WalletRecovery --no-confirm
  ```
  控制台输出包含简短通知：
  ```text
  发现需要人工处理的恢复项目
  ===MANUAL_HANDLING_AVAILABLE===
  ```
- 在 GUI 中（通过 `app_gui.py`）会弹出询问框并可进入详情页面生成 `transfer_plan.json`。
- `transfer_plan.json` 生成后内容如上。
- `tools/verify_hashes.py` 可用于校验 `*_manifest.json` 中记录的源/目标 SHA256，确保源文件未被修改。

## 验证清单
- [x] stealth-mode 下主界面无敏感词（GUI 输出已过滤）
- [x] 当存在 `maybe_valid` 项时，GUI 弹出“发现需要人工处理的恢复项目”并提供查看详情
- [x] 详情页面明确显示迁移/转账确认入口
- [x] 点击“确认迁移”需输入 `YES_TRANSFER` 并再次确认目标地址
- [x] 仅生成 `transfer_plan.json`，不广播交易
- [x] fake_drive 测试通过，`tools/verify_hashes.py` 验证 SHA256 匹配

## 路径/文件
- 迁移计划：`runtime/results/DISK_DISK-R008_migration_plan.json`
- 清单：`runtime/results/DISK_DISK-R008_manifest.json`
- transfer_plan：`runtime/results/transfer_plan.json`（由 GUI 生成）

## 结论
已实现 R008 要求：在低调模式下保持界面隐私，同时为可能含资产的钱包提供明确、可审计且需要人工确认的迁移流程；迁移仅生成计划文件，不做任何网络或转账操作。

验证时间：2026-05-11 21:08
