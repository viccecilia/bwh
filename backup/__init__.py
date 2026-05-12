"""
BTC Wallet Hunter - Backup Package
备份包初始化
"""

from .copy_wallets import WalletBackupManager, BackupRecord
from .manifest import ManifestManager

__all__ = [
    'WalletBackupManager',
    'BackupRecord',
    'ManifestManager',
]
