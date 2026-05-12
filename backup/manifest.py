"""
BTC Wallet Hunter - Backup Manifest Manager
备份清单管理器 - 记录和管理所有备份信息
"""

import json
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime

from backup.copy_wallets import BackupRecord


class ManifestManager:
    """清单管理器"""
    
    def __init__(self, manifest_file: str, logger: Optional[logging.Logger] = None):
        """
        初始化清单管理器
        
        Args:
            manifest_file: 清单文件路径
            logger: 日志记录器
        """
        self.manifest_file = manifest_file
        self.logger = logger or logging.getLogger(__name__)
        self.manifest: Dict = {
            'version': '1.0',
            'scan_date': datetime.now().isoformat(),
            'backup_records': [],
            'summary': {},
        }
    
    def add_record(self, record: BackupRecord):
        """
        添加备份记录到清单
        
        Args:
            record: 备份记录
        """
        self.manifest['backup_records'].append(record.to_dict())
        self.logger.debug(f'添加备份记录: {record.filename}')
    
    def add_records(self, records: List[BackupRecord]):
        """
        添加多个备份记录
        
        Args:
            records: 备份记录列表
        """
        for record in records:
            self.add_record(record)
    
    def add_summary(self, summary: Dict):
        """
        添加扫描/备份总结
        
        Args:
            summary: 总结信息字典
        """
        self.manifest['summary'] = summary
        self.logger.debug('添加总结信息')
    
    def add_metadata(self, key: str, value):
        """
        添加元数据
        
        Args:
            key: 键
            value: 值
        """
        if 'metadata' not in self.manifest:
            self.manifest['metadata'] = {}
        
        self.manifest['metadata'][key] = value
        self.logger.debug(f'添加元数据: {key} = {value}')
    
    def save(self) -> bool:
        """
        保存清单到文件
        
        Returns:
            bool: 是否成功保存
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.manifest_file), exist_ok=True)
            
            # 保存为 JSON
            with open(self.manifest_file, 'w', encoding='utf-8') as f:
                json.dump(self.manifest, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f'清单已保存: {self.manifest_file}')
            return True
        except Exception as e:
            self.logger.error(f'保存清单失败: {e}')
            return False
    
    def load(self) -> bool:
        """
        从文件加载清单
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if not os.path.exists(self.manifest_file):
                self.logger.warning(f'清单文件不存在: {self.manifest_file}')
                return False
            
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                self.manifest = json.load(f)
            
            self.logger.info(f'清单已加载: {self.manifest_file}')
            return True
        except Exception as e:
            self.logger.error(f'加载清单失败: {e}')
            return False
    
    def get_all_records(self) -> List[Dict]:
        """
        获取所有备份记录
        
        Returns:
            List[Dict]: 备份记录列表
        """
        return self.manifest.get('backup_records', [])
    
    def get_records_by_risk_level(self, risk_level: str) -> List[Dict]:
        """
        按风险等级获取备份记录
        
        Args:
            risk_level: 风险等级
            
        Returns:
            List[Dict]: 备份记录列表
        """
        return [r for r in self.get_all_records() if r.get('risk_level') == risk_level]
    
    def get_records_by_wallet_type(self, wallet_type: str) -> List[Dict]:
        """
        按钱包类型获取备份记录
        
        Args:
            wallet_type: 钱包类型
            
        Returns:
            List[Dict]: 备份记录列表
        """
        return [r for r in self.get_all_records() if r.get('wallet_type') == wallet_type]
    
    def export_csv(self, output_file: str) -> bool:
        """
        导出清单为 CSV 格式
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            bool: 是否成功导出
        """
        try:
            import csv
            
            records = self.get_all_records()
            if not records:
                self.logger.warning('没有备份记录可导出')
                return False
            
            # 获取所有字段
            fieldnames = list(records[0].keys())
            
            # 写入 CSV
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(records)
            
            self.logger.info(f'清单已导出为 CSV: {output_file}')
            return True
        except Exception as e:
            self.logger.error(f'导出 CSV 失败: {e}')
            return False
    
    def print_manifest(self):
        """打印清单摘要"""
        records = self.get_all_records()
        summary = self.manifest.get('summary', {})
        
        print('\n' + '='*80)
        print('📋 备份清单摘要')
        print('='*80)
        print(f"扫描日期: {self.manifest.get('scan_date', 'N/A')}")
        print(f"版本: {self.manifest.get('version', 'N/A')}")
        print()
        print('📊 统计信息:')
        for key, value in summary.items():
            if key != 'backup_records':
                print(f"  {key}: {value}")
        
        print()
        print(f'📝 备份记录数: {len(records)}')
        if records:
            print('\n  最新备份:')
            for i, record in enumerate(records[:5], 1):
                print(f"  {i}. {record.get('filename')} ({record.get('risk_level')})")
                print(f"     源: {record.get('source_path')}")
                print(f"     目标: {record.get('target_path')}")
                print(f"     SHA256: {record.get('sha256')[:16]}...")
        
        print('='*80 + '\n')
