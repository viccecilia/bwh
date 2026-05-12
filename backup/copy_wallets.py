"""
BTC Wallet Hunter - Wallet Backup Manager
钱包备份管理器 - 安全复制并验证发现的钱包文件
"""

import os
import shutil
import hashlib
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict

from scanner.fast_scan import ScanResult


@dataclass
class BackupRecord:
    """备份记录"""
    source_path: str
    target_path: str
    file_size: int
    sha256: str
    backup_time: str
    filename: str
    risk_level: str
    wallet_type: Optional[str]
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)


class WalletBackupManager:
    """钱包备份管理器"""
    
    def __init__(self, recovery_dir: str, logger: Optional[logging.Logger] = None):
        """
        初始化备份管理器
        
        Args:
            recovery_dir: 恢复目录路径
            logger: 日志记录器
        """
        self.recovery_dir = recovery_dir
        self.logger = logger or logging.getLogger(__name__)
        self.backup_records: List[BackupRecord] = []
        
        # 确保恢复目录存在
        os.makedirs(recovery_dir, exist_ok=True)
    
    def backup_file(self, scan_result: ScanResult) -> Optional[BackupRecord]:
        """
        备份单个文件
        
        Args:
            scan_result: 扫描结果
            
        Returns:
            BackupRecord 或 None
        """
        try:
            source_path = scan_result.filepath
            
            # 检查源文件是否存在
            if not os.path.exists(source_path):
                self.logger.error(f'源文件不存在: {source_path}')
                return None
            
            # 创建目标路径
            target_path = self._create_target_path(source_path, scan_result.filename)
            
            # 创建目标目录
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            
            # 复制文件（只读）
            try:
                shutil.copy2(source_path, target_path)
                # 明确记录为复制（非剪切）操作
                self.logger.info(f'已复制（非剪切）: {source_path} -> {target_path}')
            except PermissionError:
                self.logger.error(f'无权限读取文件: {source_path}')
                return None
            except Exception as e:
                self.logger.error(f'复制文件失败: {e}')
                return None
            
            # 设置目标文件为只读
            self._set_readonly(target_path)
            
            # 计算 SHA256
            sha256 = self._calculate_sha256(source_path)
            
            # 验证
            if not self._verify_backup(source_path, target_path):
                self.logger.warning(f'备份验证失败: {target_path}')
            
            # 创建备份记录
            record = BackupRecord(
                source_path=source_path,
                target_path=target_path,
                file_size=scan_result.size,
                sha256=sha256,
                backup_time=datetime.now().isoformat(),
                filename=scan_result.filename,
                risk_level=scan_result.risk_level.value,
                wallet_type=scan_result.wallet_type,
            )
            
            self.backup_records.append(record)
            self.logger.info(f'备份记录已创建: {scan_result.filename}')
            
            return record
        
        except Exception as e:
            self.logger.error(f'备份文件失败 {source_path}: {e}')
            return None
    
    def backup_files(self, scan_results: List[ScanResult]) -> Tuple[List[BackupRecord], int]:
        """
        备份多个文件
        
        Args:
            scan_results: 扫描结果列表
            
        Returns:
            Tuple[List[BackupRecord], int]: (成功备份记录列表, 失败数)
        """
        success_count = 0
        fail_count = 0
        
        for result in scan_results:
            record = self.backup_file(result)
            if record:
                success_count += 1
            else:
                fail_count += 1
        
        self.logger.info(f'备份完成: 成功 {success_count}, 失败 {fail_count}')
        return self.backup_records, fail_count
    
    def _create_target_path(self, source_path: str, filename: str) -> str:
        """
        创建目标路径
        
        Args:
            source_path: 源文件路径
            filename: 文件名
            
        Returns:
            str: 目标路径
        """
        # 创建一个基于风险等级和时间戳的目录结构
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 从源路径提取驱动器/卷名
        path_parts = source_path.split(os.sep)
        drive_or_volume = path_parts[0] if path_parts else 'unknown'
        
        # 去除冒号和反斜杠
        drive_or_volume = drive_or_volume.replace(':', '').replace('\\', '')
        
        # 创建子目录
        subdir = os.path.join(
            self.recovery_dir,
            f'{drive_or_volume}_{timestamp}',
            os.path.dirname(source_path).replace(os.sep, '_')
        )
        
        os.makedirs(subdir, exist_ok=True)
        
        target_path = os.path.join(subdir, filename)
        
        # 处理文件名冲突
        if os.path.exists(target_path):
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(target_path):
                new_filename = f'{base}_{counter}{ext}'
                target_path = os.path.join(subdir, new_filename)
                counter += 1
        
        return target_path
    
    def _calculate_sha256(self, filepath: str, chunk_size: int = 8192) -> str:
        """
        计算文件 SHA256
        
        Args:
            filepath: 文件路径
            chunk_size: 读取块大小
            
        Returns:
            str: SHA256 哈希值
        """
        try:
            sha256 = hashlib.sha256()
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(chunk_size), b''):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception as e:
            self.logger.error(f'计算 SHA256 失败 {filepath}: {e}')
            return ''
    
    def _verify_backup(self, source_path: str, target_path: str) -> bool:
        """
        验证备份文件
        
        Args:
            source_path: 源文件路径
            target_path: 目标文件路径
            
        Returns:
            bool: 验证是否通过
        """
        try:
            source_size = os.path.getsize(source_path)
            target_size = os.path.getsize(target_path)
            
            if source_size != target_size:
                self.logger.warning(f'文件大小不匹配: {source_size} vs {target_size}')
                return False
            
            # 计算校验和
            source_sha256 = self._calculate_sha256(source_path)
            target_sha256 = self._calculate_sha256(target_path)
            
            if source_sha256 != target_sha256:
                self.logger.warning(f'SHA256 不匹配')
                return False
            
            return True
        except Exception as e:
            self.logger.error(f'验证备份失败: {e}')
            return False
    
    def _set_readonly(self, filepath: str):
        """
        设置文件为只读
        
        Args:
            filepath: 文件路径
        """
        try:
            import stat
            os.chmod(filepath, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            self.logger.debug(f'设置文件为只读: {filepath}')
        except Exception as e:
            self.logger.warning(f'设置只读属性失败: {e}')
    
    def get_backup_summary(self) -> Dict:
        """
        获取备份总结
        
        Returns:
            Dict: 总结信息
        """
        total_size = sum(r.file_size for r in self.backup_records)
        
        return {
            'total_backed_up': len(self.backup_records),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'critical_files': len([r for r in self.backup_records if r.risk_level == 'critical']),
            'high_files': len([r for r in self.backup_records if r.risk_level == 'high']),
            'backup_records': [r.to_dict() for r in self.backup_records],
        }
    
    def print_summary(self):
        """打印备份总结"""
        summary = self.get_backup_summary()
        
        print('\n' + '='*60)
        print('💾 备份总结')
        print('='*60)
        print(f"✅ 已备份文件数: {summary['total_backed_up']}")
        print(f"🔴 关键文件: {summary['critical_files']}")
        print(f"🟠 高风险文件: {summary['high_files']}")
        print(f"📦 总大小: {summary['total_size_mb']} MB")
        print(f"📁 恢复目录: {self.recovery_dir}")
        print('='*60 + '\n')
