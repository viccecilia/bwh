"""
硬盘修复 - 快速扫描器
快速扫描器实现
"""

import os
import sys
import fnmatch
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Generator
from dataclasses import dataclass
from datetime import datetime

from .pattern_rules import PatternRules, RiskLevel


@dataclass
class ScanResult:
    """扫描结果"""
    filepath: str
    filename: str
    size: int
    risk_level: RiskLevel
    wallet_type: Optional[str]
    found_time: str
    path_components: List[str]
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'filepath': self.filepath,
            'filename': self.filename,
            'size': self.size,
            'risk_level': self.risk_level.value,
            'wallet_type': self.wallet_type,
            'found_time': self.found_time,
        }


class FastScanner:
    """快速扫描器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        初始化扫描器
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger or logging.getLogger(__name__)
        self.results: List[ScanResult] = []
        self.scanned_files_count = 0
        self.skipped_files_count = 0
        self.errors_count = 0
    
    def scan_directory(self, path: str, include_subdirs: bool = True) -> List[ScanResult]:
        """
        扫描目录查找钱包文件
        
        Args:
            path: 扫描路径
            include_subdirs: 是否扫描子目录
            
        Returns:
            List[ScanResult]: 扫描结果列表
        """
        self.results = []
        self.scanned_files_count = 0
        self.skipped_files_count = 0
        self.errors_count = 0
        
        if not os.path.exists(path):
            self.logger.error(f'扫描路径不存在: {path}')
            return []
        
        self.logger.info(f'开始扫描: {path}')
        
        # 收集所有匹配的文件
        for result in self._scan_recursive(path, include_subdirs):
            self.results.append(result)
        
        self.logger.info(f'扫描完成 - 文件数: {self.scanned_files_count}, '
                        f'跳过: {self.skipped_files_count}, 错误: {self.errors_count}')
        
        return self.results
    
    def _scan_recursive(self, path: str, include_subdirs: bool = True) -> Generator[ScanResult, None, None]:
        """
        递归扫描目录
        
        Args:
            path: 扫描路径
            include_subdirs: 是否扫描子目录
            
        Yields:
            ScanResult: 扫描结果
        """
        try:
            if not os.path.isdir(path):
                return
            
            # 列出目录内容
            items = os.listdir(path)
        except (PermissionError, OSError) as e:
            self.logger.warning(f'无法访问目录 {path}: {e}')
            self.skipped_files_count += 1
            return
        
        for item in items:
            item_path = os.path.join(path, item)
            
            try:
                if os.path.isdir(item_path):
                    # 递归扫描子目录
                    if include_subdirs:
                        yield from self._scan_recursive(item_path, include_subdirs)
                else:
                    # 检查文件
                    result = self._check_file(item_path)
                    if result:
                        yield result
                    self.scanned_files_count += 1
            except (PermissionError, OSError) as e:
                self.logger.debug(f'无法处理 {item_path}: {e}')
                self.errors_count += 1
                self.skipped_files_count += 1
    
    def _check_file(self, filepath: str) -> Optional[ScanResult]:
        """
        检查单个文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            ScanResult 或 None
        """
        try:
            filename = os.path.basename(filepath)
            
            # 使用模式规则检查
            if not PatternRules.is_likely_wallet_file(filepath):
                return None
            
            # 获取文件信息
            try:
                size = os.path.getsize(filepath)
            except OSError:
                size = 0
            
            risk_level = PatternRules.get_risk_level(filename)
            wallet_type = PatternRules.get_wallet_type(filepath)
            
            path_components = filepath.split(os.sep)
            
            result = ScanResult(
                filepath=filepath,
                filename=filename,
                size=size,
                risk_level=risk_level,
                wallet_type=wallet_type,
                found_time=datetime.now().isoformat(),
                path_components=path_components,
            )
            
            self.logger.info(f'发现: {filename} ({risk_level.value}) at {filepath}')
            return result
        
        except Exception as e:
            self.logger.error(f'处理文件 {filepath} 时出错: {e}')
            self.errors_count += 1
            return None
    
    def scan_priority_paths(self) -> List[ScanResult]:
        """
        扫描优先路径
        
        Returns:
            List[ScanResult]: 扫描结果
        """
        self.results = []
        self.logger.info('开始扫描优先路径...')
        
        priority_paths = PatternRules.get_priority_paths()
        
        # Windows 用户主目录
        if sys.platform == 'win32':
            user_profiles_dir = os.path.expandvars('%USERPROFILE%')
            base_paths = [
                os.path.join(user_profiles_dir, 'AppData', 'Roaming'),
                os.path.join(user_profiles_dir, 'AppData', 'Local'),
            ]
        else:
            user_home = os.path.expanduser('~')
            base_paths = [user_home]
        
        # 构建完整的优先路径
        full_paths = []
        for base_path in base_paths:
            if os.path.exists(base_path):
                for priority_path in priority_paths:
                    # 简化路径匹配
                    search_path = os.path.join(base_path, priority_path.strip(os.sep))
                    if os.path.exists(search_path):
                        full_paths.append(search_path)
                        self.logger.info(f'将扫描优先路径: {search_path}')
        
        # 扫描所有优先路径
        for path in full_paths:
            results = self.scan_directory(path, include_subdirs=True)
            self.results.extend(results)
        
        return self.results
    
    def get_results_by_risk(self, risk_level: RiskLevel) -> List[ScanResult]:
        """
        按风险等级筛选结果
        
        Args:
            risk_level: 风险等级
            
        Returns:
            List[ScanResult]: 筛选结果
        """
        return [r for r in self.results if r.risk_level == risk_level]
    
    def get_statistics(self) -> Dict:
        """
        获取扫描统计信息
        
        Returns:
            Dict: 统计信息
        """
        critical_count = len(self.get_results_by_risk(RiskLevel.CRITICAL))
        high_count = len(self.get_results_by_risk(RiskLevel.HIGH))
        medium_count = len(self.get_results_by_risk(RiskLevel.MEDIUM))
        low_count = len(self.get_results_by_risk(RiskLevel.LOW))
        
        total_size = sum(r.size for r in self.results)
        
        return {
            'total_found': len(self.results),
            'critical': critical_count,
            'high': high_count,
            'medium': medium_count,
            'low': low_count,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'scanned_files': self.scanned_files_count,
            'skipped_files': self.skipped_files_count,
            'errors': self.errors_count,
        }
    
    def print_summary(self):
        """打印扫描总结"""
        stats = self.get_statistics()
        
        print('\n' + '='*60)
        print('📊 硬盘修复 - 扫描总结')
        print('='*60)
        print(f"✅ 发现总数: {stats['total_found']}")
        print(f"🔴 关键(CRITICAL): {stats['critical']}")
        print(f"🟠 高风险(HIGH): {stats['high']}")
        print(f"🟡 中等(MEDIUM): {stats['medium']}")
        print(f"🟢 低风险(LOW): {stats['low']}")
        print(f"📦 总大小: {stats['total_size_mb']} MB")
        print(f"🔍 扫描文件数: {stats['scanned_files']}")
        print(f"⏭️  跳过文件数: {stats['skipped_files']}")
        print(f"❌ 错误数: {stats['errors']}")
        print('='*60 + '\n')
