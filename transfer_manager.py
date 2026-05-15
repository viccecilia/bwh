#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Transfer manager (安全占位实现)

职责：
- 接受用户确认后记录归集请求到 `runtime/results/transfer_review_log.json`。
- 生成 `runtime/results/consolidation_report.html`（供人工审计）。
- 不进行任何自动转账或网络广播。
"""
import os
import json
from datetime import datetime
from typing import Dict, Any, List


def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)


def record_transfer_request(results_dir: str, entry: Dict[str, Any]) -> None:
    """将单次归集请求追加到 transfer_review_log.json"""
    log_file = os.path.join(results_dir, 'transfer_review_log.json')
    _ensure_dir(log_file)
    logs: List[Dict[str, Any]] = []
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except Exception:
            logs = []

    entry['recorded_time'] = datetime.now().isoformat()
    logs.append(entry)

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def generate_consolidation_report(results_dir: str, entries: List[Dict[str, Any]]) -> str:
    """生成一个简单的 HTML 报表，返回文件路径"""
    report_file = os.path.join(results_dir, 'consolidation_report.html')
    _ensure_dir(report_file)

    rows = []
    for e in entries:
        rows.append(f"<tr>"
                    f"<td>{e.get('wallet_file') or ''}</td>"
                    f"<td>{e.get('target_address') or ''}</td>"
                    f"<td>{e.get('balance','UNKNOWN')}</td>"
                    f"<td>{e.get('fee_estimate','UNKNOWN')}</td>"
                    f"<td>{e.get('expected_amount','UNKNOWN')}</td>"
                    f"<td>{e.get('status','pending')}</td>"
                    f"<td>{e.get('recorded_time','')}</td>"
                    f"</tr>")

    html = f"""<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>归集审查报告</title></head>
<body>
<h2>归集审查报告</h2>
<table border="1" cellpadding="6" cellspacing="0">
<thead><tr><th>来源钱包</th><th>目标地址</th><th>余额</th><th>预计手续费</th><th>预计到账</th><th>状态</th><th>记录时间</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</body>
</html>"""

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(html)

    return report_file


def initiate_consolidation(results_dir: str, wallet_file: str, target_address: str,
                          balance: Any = 'UNKNOWN', fee_estimate: Any = 'UNKNOWN',
                          expected_amount: Any = 'UNKNOWN', note: str = '') -> Dict[str, Any]:
    """记录一次归集申请，返回记录对象（不执行任何转账）。"""
    entry = {
        'wallet_file': wallet_file,
        'target_address': target_address,
        'balance': balance,
        'fee_estimate': fee_estimate,
        'expected_amount': expected_amount,
        'status': 'awaiting_manual_confirmation',
        'note': note,
    }
    record_transfer_request(results_dir, entry)
    # 生成/更新报表（读取现有日志以生成表格）
    log_file = os.path.join(results_dir, 'transfer_review_log.json')
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            entries = json.load(f)
    except Exception:
        entries = [entry]

    report_path = generate_consolidation_report(results_dir, entries)
    entry['report_file'] = report_path
    return entry
