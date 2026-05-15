#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Consolidation report builder

Generates consolidation_report.html, .json, .csv in results_dir based on:
- transfer_review_log.json
- manifest backup records
- optional Bitcoin Core RPC (if configured)

This module is offline-first: when no RPC provided, fields remain UNKNOWN and balance_status set to 'unchecked_offline'.
"""
import os
import json
import csv
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional


def sha256_of_file(path: str) -> Optional[str]:
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def load_transfer_log(results_dir: str) -> List[Dict[str, Any]]:
    p = os.path.join(results_dir, 'transfer_review_log.json')
    if not os.path.exists(p):
        return []
    try:
        with open(p, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []


def load_manifest(manifest_path: str) -> Dict[str, Any]:
    if not manifest_path or not os.path.exists(manifest_path):
        return {}
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def build_reports(results_dir: str, manifest_path: str = '') -> Dict[str, Any]:
    """Generate consolidation_report.json/html/csv and return report dict."""
    transfers = load_transfer_log(results_dir)
    manifest = load_manifest(manifest_path)
    backup_map = {}
    for rec in manifest.get('backup_records', []) if manifest else []:
        key = os.path.basename(rec.get('source_path',''))
        backup_map[key] = rec

    rows: List[Dict[str, Any]] = []
    for t in transfers:
        wallet_path = t.get('wallet_file') or ''
        fname = os.path.basename(wallet_path)
        bk = backup_map.get(fname)
        backup_path = bk.get('target_path') if bk else ''
        sha = bk.get('sha256') if bk else (sha256_of_file(backup_path) if backup_path else None)

        entry = {
            'wallet_path': wallet_path,
            'wallet_type': t.get('wallet_type', 'Unknown') if t.get('wallet_type') else 'Unknown',
            'file_size': os.path.getsize(backup_path) if backup_path and os.path.exists(backup_path) else (os.path.getsize(wallet_path) if wallet_path and os.path.exists(wallet_path) else None),
            'modified_time': datetime.fromtimestamp(os.path.getmtime(backup_path)).isoformat() if backup_path and os.path.exists(backup_path) else (datetime.fromtimestamp(os.path.getmtime(wallet_path)).isoformat() if wallet_path and os.path.exists(wallet_path) else None),
            'sha256': sha,
            'backup_path': backup_path,
            'destination_address': t.get('target_address') or '',
            'balance_btc': t.get('balance') if t.get('balance') and t.get('balance') != 'UNKNOWN (需离线验证)' else 'UNKNOWN',
            'balance_status': 'unchecked_offline' if (not t.get('balance') or t.get('balance') in ['UNKNOWN','UNKNOWN (需离线验证)']) else 'checked',
            'estimated_fee_btc': t.get('fee_estimate') or 'UNKNOWN',
            'estimated_receive_btc': t.get('expected_amount') or 'UNKNOWN',
            'fee_rate_sat_vb': t.get('fee_rate_sat_vb') or None,
            'status': t.get('status') or 'pending',
            'risk_note': t.get('note') or '',
        }
        rows.append(entry)

    # JSON
    out_json = os.path.join(results_dir, 'consolidation_report.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    # CSV
    out_csv = os.path.join(results_dir, 'consolidation_report.csv')
    fieldnames = ['wallet_path','wallet_type','file_size','modified_time','sha256','backup_path','destination_address','balance_btc','balance_status','estimated_fee_btc','estimated_receive_btc','fee_rate_sat_vb','status','risk_note']
    with open(out_csv, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k) for k in fieldnames})

    # HTML (simple table)
    out_html = os.path.join(results_dir, 'consolidation_report.html')
    # build HTML rows safely
    rows_html = ''
    for r in rows:
        cells = []
        for col in fieldnames:
            val = r.get(col)
            cells.append(f'<td>{val if val is not None else ""}</td>')
        rows_html += '<tr>' + ''.join(cells) + '</tr>'

    header_cells = ''.join([f'<th>{c}</th>' for c in fieldnames])
    html = ("""<!doctype html>
<html lang='zh-CN'><head><meta charset='utf-8'><title>离线归集报告</title></head><body>
<h2>离线归集报告</h2>
<table border='1' cellpadding='6' cellspacing='0'>
<thead><tr>""" + header_cells + "</tr></thead>\n<tbody>" + rows_html + "</tbody>\n</table>\n</body></html>")
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write(html)

    return {'json': out_json, 'csv': out_csv, 'html': out_html, 'rows': rows}


if __name__ == '__main__':
    # quick local test
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--results-dir', default='./runtime/results')
    p.add_argument('--manifest', default='')
    args = p.parse_args()
    print(build_reports(args.results_dir, args.manifest))
