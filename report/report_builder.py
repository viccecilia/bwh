"""
硬盘修复 - 报告生成器
报告生成器 - 生成 JSON 和 HTML 报告
"""

import json
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime

from scanner.fast_scan import ScanResult
from scanner.pattern_rules import PatternRules
from backup.copy_wallets import BackupRecord


class ReportBuilder:
    """报告生成器"""
    
    def __init__(self, results_dir: str, logger: Optional[logging.Logger] = None):
        """
        初始化报告生成器
        
        Args:
            results_dir: 结果输出目录
            logger: 日志记录器
        """
        self.results_dir = results_dir
        self.logger = logger or logging.getLogger(__name__)
        
        # 确保结果目录存在
        os.makedirs(results_dir, exist_ok=True)
        
        self.report_data: Dict = {
            'scan_info': {
                'start_time': datetime.now().isoformat(),
                'scan_mode': 'fast',
                'drives_scanned': [],
            },
            'statistics': {},
            'findings': [],
            'backup_info': {
                'backed_up_count': 0,
                'backup_records': [],
            },
        }
    
    def add_scan_result(self, result: ScanResult, drive: Optional[str] = None):
        """
        添加扫描结果
        
        Args:
            result: 扫描结果
            drive: 驱动器名称
        """
        # 添加驱动器到列表
        if drive and drive not in self.report_data['scan_info']['drives_scanned']:
            self.report_data['scan_info']['drives_scanned'].append(drive)
        
        # 获取建议
        suggestions = PatternRules.get_suggestions(result.risk_level)
        
        finding = {
            'filename': result.filename,
            'filepath': result.filepath,
            'file_size_bytes': result.size,
            'file_size_mb': round(result.size / (1024 * 1024), 3),
            'risk_level': result.risk_level.value,
            'wallet_type': result.wallet_type,
            'found_time': result.found_time,
            'suggestions': suggestions,
        }
        
        self.report_data['findings'].append(finding)
    
    def add_backup_record(self, record: BackupRecord):
        """
        添加备份记录
        
        Args:
            record: 备份记录
        """
        self.report_data['backup_info']['backup_records'].append(record.to_dict())
        self.report_data['backup_info']['backed_up_count'] = len(
            self.report_data['backup_info']['backup_records']
        )
    
    def finalize(self, scan_summary: Optional[Dict] = None, backup_summary: Optional[Dict] = None):
        """
        最终化报告
        
        Args:
            scan_summary: 扫描总结
            backup_summary: 备份总结
        """
        # 添加扫描统计
        if scan_summary:
            self.report_data['statistics'].update(scan_summary)
        
        # 计算统计信息
        findings = self.report_data['findings']
        
        critical_findings = [f for f in findings if f['risk_level'] == 'critical']
        high_findings = [f for f in findings if f['risk_level'] == 'high']
        medium_findings = [f for f in findings if f['risk_level'] == 'medium']
        low_findings = [f for f in findings if f['risk_level'] == 'low']
        
        total_size = sum(f['file_size_bytes'] for f in findings)
        
        self.report_data['statistics'] = {
            'total_findings': len(findings),
            'critical_count': len(critical_findings),
            'high_count': len(high_findings),
            'medium_count': len(medium_findings),
            'low_count': len(low_findings),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'scan_complete_time': datetime.now().isoformat(),
        }
        
        if backup_summary:
            self.report_data['backup_info'].update(backup_summary)
        
        self.logger.info(f'报告最终化 - 发现 {len(findings)} 个文件')
    
    def generate_json_report(self, output_file: Optional[str] = None) -> bool:
        """
        生成 JSON 报告
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            bool: 是否成功生成
        """
        try:
            if not output_file:
                output_file = os.path.join(self.results_dir, 'report.json')
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(self.report_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f'JSON 报告已生成: {output_file}')
            return True
        except Exception as e:
            self.logger.error(f'生成 JSON 报告失败: {e}')
            return False
    
    def generate_html_report(self, output_file: Optional[str] = None) -> bool:
        """
        生成 HTML 报告
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            bool: 是否成功生成
        """
        try:
            if not output_file:
                output_file = os.path.join(self.results_dir, 'report.html')
            
            html_content = self._generate_html_content()
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            self.logger.info(f'HTML 报告已生成: {output_file}')
            return True
        except Exception as e:
            self.logger.error(f'生成 HTML 报告失败: {e}')
            return False
    
    def _generate_html_content(self) -> str:
        """
        生成 HTML 内容
        
        Returns:
            str: HTML 内容
        """
        stats = self.report_data.get('statistics', {})
        findings = self.report_data.get('findings', [])
        backup_info = self.report_data.get('backup_info', {})
        
        # 生成发现的行
        findings_html = ''
        for finding in findings:
            risk_color = self._get_risk_color(finding['risk_level'])
            findings_html += f'''
            <tr>
                <td>{finding['filename']}</td>
                <td>{finding['filepath']}</td>
                <td>{finding['file_size_mb']} MB</td>
                <td><span class="risk-{finding['risk_level']}">{finding['risk_level'].upper()}</span></td>
                <td>{finding['wallet_type'] or 'Unknown'}</td>
                <td>{finding['found_time']}</td>
            </tr>
            '''
        
        # 生成建议的行
        suggestions_html = ''
        seen_suggestions = set()
        for finding in findings:
            for suggestion in finding['suggestions']:
                if suggestion not in seen_suggestions:
                    suggestions_html += f'<li>{suggestion}</li>\n'
                    seen_suggestions.add(suggestion)
        
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>硬盘修复 - 扫描报告</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f5f5f5;
            color: #333;
            line-height: 1.6;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 20px;
            margin-bottom: 30px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        
        header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }}
        
        .stat-card h3 {{
            color: #667eea;
            margin-bottom: 10px;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .stat-card .value {{
            font-size: 2em;
            font-weight: bold;
            color: #333;
        }}
        
        .stat-card.critical .value {{ color: #e74c3c; }}
        .stat-card.high .value {{ color: #e67e22; }}
        .stat-card.medium .value {{ color: #f39c12; }}
        .stat-card.low .value {{ color: #27ae60; }}
        
        section {{
            background: white;
            padding: 30px;
            margin-bottom: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }}
        
        section h2 {{
            color: #667eea;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        table th {{
            background-color: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            color: #495057;
            border-bottom: 2px solid #dee2e6;
        }}
        
        table td {{
            padding: 12px;
            border-bottom: 1px solid #dee2e6;
        }}
        
        table tr:hover {{
            background-color: #f8f9fa;
        }}
        
        .risk-critical {{ background-color: #fadbd8; color: #c0392b; padding: 4px 8px; border-radius: 4px; }}
        .risk-high {{ background-color: #fdebd0; color: #d68910; padding: 4px 8px; border-radius: 4px; }}
        .risk-medium {{ background-color: #fef5e7; color: #b7950b; padding: 4px 8px; border-radius: 4px; }}
        .risk-low {{ background-color: #d5f4e6; color: #186a3b; padding: 4px 8px; border-radius: 4px; }}
        
        .no-data {{
            text-align: center;
            color: #999;
            padding: 20px;
        }}
        
        ul {{
            margin-left: 20px;
            margin-top: 10px;
        }}
        
        li {{
            margin-bottom: 8px;
        }}
        
        .warning {{
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 4px;
        }}
        
        .success {{
            background-color: #d4edda;
            border-left: 4px solid #28a745;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 4px;
        }}
        
        footer {{
            text-align: center;
            color: #999;
            padding: 20px;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🔍 硬盘修复</h1>
            <p>硬盘修复 - 扫描报告 | 扫描时间: {stats.get('scan_complete_time', 'N/A')}</p>
        </header>
        
        <section>
            <h2>📊 扫描统计</h2>
            <div class="stats">
                <div class="stat-card">
                    <h3>总发现数</h3>
                    <div class="value">{stats.get('total_findings', 0)}</div>
                </div>
                <div class="stat-card critical">
                    <h3>关键文件</h3>
                    <div class="value">{stats.get('critical_count', 0)}</div>
                </div>
                <div class="stat-card high">
                    <h3>高风险文件</h3>
                    <div class="value">{stats.get('high_count', 0)}</div>
                </div>
                <div class="stat-card medium">
                    <h3>中等风险</h3>
                    <div class="value">{stats.get('medium_count', 0)}</div>
                </div>
                <div class="stat-card low">
                    <h3>低风险</h3>
                    <div class="value">{stats.get('low_count', 0)}</div>
                </div>
                <div class="stat-card">
                    <h3>总大小</h3>
                    <div class="value">{stats.get('total_size_mb', 0)} MB</div>
                </div>
            </div>
        </section>
        
        <section>
            <h2>⚠️ 备份状态</h2>
            <div class="success">
                ✅ 已备份 <strong>{backup_info.get('backed_up_count', 0)}</strong> 个文件到恢复目录
            </div>
            <p>所有发现的文件已安全备份。请确保将恢复目录转移到安全的离线存储设备。</p>
            <p>恢复目录: {backup_info.get('recovery_dir', 'N/A')}</p>
        </section>
        
        <section>
            <h2>📝 扫描发现</h2>
            {'<div class="no-data">未发现钱包文件</div>' if not findings else ''}
            {'<table>' + findings_html + '</table>' if findings else ''}
        </section>
        
        <section>
            <h2>💡 安全建议</h2>
            <ul>
                {suggestions_html}
                <li>定期测试恢复过程，但仅在安全的离线环境中进行</li>
                <li>不要在互联网连接的设备上打开私钥文件</li>
                <li>考虑使用冷钱包或硬件钱包来管理恢复的资金</li>
                <li>保持多个备份副本，存放在不同的物理位置</li>
            </ul>
        </section>
        
        <footer>
            <p>硬盘修复 | 只读扫描工具 | 生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>⚠️ 免责声明: 此工具仅用于扫描和备份。用户完全负责恢复的资金的安全。</p>
        </footer>
    </div>
</body>
</html>
        '''
        
        return html
    
    def _get_risk_color(self, risk_level: str) -> str:
        """
        获取风险等级颜色
        
        Args:
            risk_level: 风险等级
            
        Returns:
            str: 颜色代码
        """
        colors = {
            'critical': '#e74c3c',
            'high': '#e67e22',
            'medium': '#f39c12',
            'low': '#27ae60',
        }
        return colors.get(risk_level, '#95a5a6')
