"""
BTC Wallet Hunter - Disk Scanner
磁盘扫描器 - 磁盘驱动器检测与扫描
"""

import os
import sys
import logging
from typing import List, Dict, Optional
from pathlib import Path

from .fast_scan import FastScanner, ScanResult


class DiskScanner:
    """磁盘扫描器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        初始化磁盘扫描器
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger or logging.getLogger(__name__)
        self.fast_scanner = FastScanner(logger)
        self.all_results: Dict[str, List[ScanResult]] = {}
    
    def get_available_drives(self) -> List[str]:
        """
        获取所有可用驱动器
        
        Returns:
            List[str]: 驱动器列表 (Windows) 或挂载点列表 (Unix)
        """
        drives = []
        
        if sys.platform == 'win32':
            # Windows 系统
            import string
            from ctypes import windll
            
            # 检查 A-Z 驱动器
            for letter in string.ascii_uppercase:
                drive = f'{letter}:\\'
                try:
                    if windll.kernel32.GetDriveTypeW(drive) != 0:
                        drives.append(drive.rstrip('\\'))
                except Exception as e:
                    self.logger.debug(f'检查驱动器 {drive} 失败: {e}')
        else:
            # Unix/Linux 系统
            mount_points = ['/mnt', '/media', '/']
            for mount_point in mount_points:
                if os.path.exists(mount_point):
                    try:
                        for item in os.listdir(mount_point):
                            item_path = os.path.join(mount_point, item)
                            if os.path.isdir(item_path):
                                drives.append(item_path)
                    except PermissionError:
                        pass
        
        self.logger.info(f'发现驱动器: {drives}')
        return drives
    
    def scan_all_drives(self) -> Dict[str, List[ScanResult]]:
        """
        扫描所有驱动器
        
        Returns:
            Dict[str, List[ScanResult]]: 按驱动器分组的扫描结果
        """
        drives = self.get_available_drives()
        self.all_results = {}
        
        for drive in drives:
            self.logger.info(f'开始扫描驱动器: {drive}')
            try:
                results = self.fast_scanner.scan_directory(drive, include_subdirs=True)
                self.all_results[drive] = results
                self.logger.info(f'驱动器 {drive} 完成，发现 {len(results)} 个文件')
            except Exception as e:
                self.logger.error(f'扫描驱动器 {drive} 失败: {e}')
                self.all_results[drive] = []
        
        return self.all_results
    
    def scan_specific_drive(self, drive: str) -> List[ScanResult]:
        """
        扫描特定驱动器
        
        Args:
            drive: 驱动器（如 'C:' 或 '/mnt/sda1'）
            
        Returns:
            List[ScanResult]: 扫描结果
        """
        self.logger.info(f'开始扫描驱动器: {drive}')
        
        if not os.path.exists(drive):
            self.logger.error(f'驱动器不存在: {drive}')
            return []
        
        if not os.path.isdir(drive):
            self.logger.error(f'路径不是目录: {drive}')
            return []
        
        try:
            results = self.fast_scanner.scan_directory(drive, include_subdirs=True)
            self.all_results[drive] = results
            return results
        except Exception as e:
            self.logger.error(f'扫描驱动器失败: {e}')
            return []
    
    def scan_path(self, path: str) -> List[ScanResult]:
        """
        扫描指定路径
        
        Args:
            path: 文件路径
            
        Returns:
            List[ScanResult]: 扫描结果
        """
        self.logger.info(f'开始扫描路径: {path}')
        
        if not os.path.exists(path):
            self.logger.error(f'路径不存在: {path}')
            return []
        
        if os.path.isdir(path):
            results = self.fast_scanner.scan_directory(path, include_subdirs=True)
        else:
            # 单个文件
            result = self.fast_scanner._check_file(path)
            results = [result] if result else []
        
        return results
    
    def get_all_results(self) -> List[ScanResult]:
        """
        获取所有扫描结果
        
        Returns:
            List[ScanResult]: 所有扫描结果
        """
        all_results = []
        for results in self.all_results.values():
            all_results.extend(results)
        return all_results
    
    def get_summary(self) -> Dict:
        """
        获取扫描总结
        
        Returns:
            Dict: 总结信息
        """
        total_found = 0
        critical_count = 0
        high_count = 0
        total_size = 0
        
        for results in self.all_results.values():
            total_found += len(results)
            total_size += sum(r.size for r in results)
            
            for result in results:
                if result.risk_level.value == 'critical':
                    critical_count += 1
                elif result.risk_level.value == 'high':
                    high_count += 1
        
        return {
            'total_found': total_found,
            'critical': critical_count,
            'high': high_count,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'drives_scanned': len(self.all_results),
            'drives': list(self.all_results.keys()),
        }
    
    def print_summary(self):
        """打印扫描总结"""
        summary = self.get_summary()
        
        print('\n' + '='*60)
        print('📊 多驱动器扫描总结')
        print('='*60)
        print(f"🔍 已扫描驱动器: {summary['drives_scanned']}")
        print(f"  {', '.join(summary['drives'])}")
        print(f"\n✅ 发现总数: {summary['total_found']}")
        print(f"🔴 关键文件: {summary['critical']}")
        print(f"🟠 高风险文件: {summary['high']}")
        print(f"📦 总大小: {summary['total_size_mb']} MB")
        print('='*60 + '\n')
