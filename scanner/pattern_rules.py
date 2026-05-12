"""
BTC Wallet Hunter - Pattern Recognition Rules
扫描模式规则定义
"""

import os
import re
from typing import Dict, List, Tuple, Optional
from enum import Enum
from dataclasses import dataclass


class RiskLevel(Enum):
    """风险等级定义"""
    CRITICAL = 'critical'
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'
    UNKNOWN = 'unknown'


@dataclass
class WalletPattern:
    """钱包模式定义"""
    name: str
    filename_patterns: List[str]
    risk_level: RiskLevel
    description: str
    keywords: List[str]
    file_extensions: List[str]


class PatternRules:
    """钱包文件识别规则"""
    
    # 已知的钱包文件签名
    WALLET_PATTERNS = {
        'bitcoin_core': WalletPattern(
            name='Bitcoin Core',
            filename_patterns=['wallet.dat'],
            risk_level=RiskLevel.CRITICAL,
            description='Bitcoin Core 官方钱包文件',
            keywords=['bitcoin', 'wallet', 'core'],
            file_extensions=['.dat']
        ),
        'electrum': WalletPattern(
            name='Electrum',
            filename_patterns=['electrum', '*.wallet', 'wallets'],
            risk_level=RiskLevel.CRITICAL,
            description='Electrum 钱包文件',
            keywords=['electrum', 'wallet'],
            file_extensions=['.wallet', '.json', '.dat']
        ),
        'multibit': WalletPattern(
            name='MultiBit',
            filename_patterns=['multibit', '*.key', '*multibit*'],
            risk_level=RiskLevel.CRITICAL,
            description='MultiBit 钱包文件',
            keywords=['multibit', 'bitcoin', 'key'],
            file_extensions=['.key', '.wallet']
        ),
        'private_key': WalletPattern(
            name='Private Key Files',
            filename_patterns=['privatekey*', '*private*.txt', '*privkey*'],
            risk_level=RiskLevel.CRITICAL,
            description='私钥文件',
            keywords=['private', 'key', 'privkey', 'secret'],
            file_extensions=['.txt', '.key', '.pem', '.aes']
        ),
        'seed_backup': WalletPattern(
            name='Seed/Mnemonic Backups',
            filename_patterns=['seed*', 'mnemonic*', '*backup*.txt'],
            risk_level=RiskLevel.HIGH,
            description='种子短语或助记词备份',
            keywords=['seed', 'mnemonic', 'backup', 'phrase'],
            file_extensions=['.txt', '.doc', '.aes', '.enc']
        ),
        'bitcoin_conf': WalletPattern(
            name='Bitcoin Configuration',
            filename_patterns=['bitcoin.conf'],
            risk_level=RiskLevel.HIGH,
            description='Bitcoin Core 配置文件',
            keywords=['bitcoin', 'conf', 'config'],
            file_extensions=['.conf']
        ),
        'encrypted_backup': WalletPattern(
            name='Encrypted Backups',
            filename_patterns=['*.aes', '*.enc', '*encrypted*'],
            risk_level=RiskLevel.HIGH,
            description='加密备份文件',
            keywords=['backup', 'encrypted', 'aes', 'enc'],
            file_extensions=['.aes', '.enc', '.encrypted', '.pgp']
        ),
        'litecoin_core': WalletPattern(
            name='Litecoin Core',
            filename_patterns=['wallet.dat'],
            risk_level=RiskLevel.CRITICAL,
            description='Litecoin Core / LTC wallet.dat 文件（与 Bitcoin Core 格式相同）',
            keywords=['litecoin', 'ltc', 'wallet', 'core'],
            file_extensions=['.dat']
        ),
        'dogecoin_core': WalletPattern(
            name='Dogecoin Core',
            filename_patterns=['wallet.dat'],
            risk_level=RiskLevel.CRITICAL,
            description='Dogecoin Core / DOGE wallet.dat 文件（与 Bitcoin Core 格式相同）',
            keywords=['dogecoin', 'doge', 'wallet', 'core'],
            file_extensions=['.dat']
        ),
        'namecoin_core': WalletPattern(
            name='Namecoin Core',
            filename_patterns=['wallet.dat'],
            risk_level=RiskLevel.CRITICAL,
            description='Namecoin wallet.dat（与 Bitcoin Core 格式相同）',
            keywords=['namecoin', 'nmc', 'wallet', 'core'],
            file_extensions=['.dat']
        ),
        'ethereum_keystore': WalletPattern(
            name='Ethereum Keystore',
            filename_patterns=['UTC--*', 'keystore*', '*keystore*'],
            risk_level=RiskLevel.HIGH,
            description='Ethereum keystore 文件（geth/Parity keystore JSON）',
            keywords=['ethereum', 'geth', 'keystore', 'utc'],
            file_extensions=['.json']
        ),
    }
    
    # 文件名通配符模式
    GLOB_PATTERNS = [
        'wallet.dat',
        '*.wallet',
        '*.key',
        'bitcoin.conf',
        'electrum',
        'multibit',
        '*privatekey*',
        '*private*',
        '*seed*',
        '*mnemonic*',
        '*backup*.aes',
        '*backup*.enc',
        '*.aes',
        '*.enc',
        'UTC--*',
        'keystore/*',
    ]
    
    @classmethod
    def get_risk_level(cls, filename: str) -> RiskLevel:
        """
        根据文件名或路径判断风险等级
        
        Args:
            filename: 文件名或完整路径
            
        Returns:
            RiskLevel: 风险等级
        """
        filename_lower = os.path.basename(filename).lower()
        
        # 检查每个模式
        for pattern in cls.WALLET_PATTERNS.values():
            for fn_pattern in pattern.filename_patterns:
                if cls._match_pattern(filename_lower, fn_pattern.lower()):
                    return pattern.risk_level
        
        return RiskLevel.UNKNOWN
    
    @classmethod
    def get_wallet_type(cls, filepath: str) -> Optional[str]:
        """
        根据文件路径推测钱包类型
        
        Args:
            filepath: 完整文件路径
            
        Returns:
            str: 钱包类型或None
        """
        filepath_lower = filepath.lower()
        filename = os.path.basename(filepath_lower)
        
        # 优先根据路径组件或文件名中的关键字判断（以区分同名 wallet.dat）
        path_components = re.split(r'[\\/]', filepath_lower)
        for wallet_type, pattern in cls.WALLET_PATTERNS.items():
            for kw in pattern.keywords:
                k = kw.lower()
                # 若路径某段等于关键字则优先匹配（例如 ...\Litecoin\wallet.dat）
                if k in path_components:
                    return pattern.name
        # 回退到全文关键字边界匹配（避免 'key' 在 'keystore' 中误匹配）
        for wallet_type, pattern in cls.WALLET_PATTERNS.items():
            for kw in pattern.keywords:
                kw_re = re.compile(r'(^|[^a-z0-9])' + re.escape(kw.lower()) + r'([^a-z0-9]|$)')
                if kw_re.search(filepath_lower):
                    return pattern.name

        # 回退到文件名匹配
        for wallet_type, pattern in cls.WALLET_PATTERNS.items():
            for fn_pattern in pattern.filename_patterns:
                if cls._match_pattern(filename, fn_pattern.lower()):
                    return pattern.name
        
        return None
    
    @classmethod
    def is_likely_wallet_file(cls, filepath: str) -> bool:
        """
        判断文件是否可能是钱包文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            bool: 是否可能是钱包文件
        """
        risk_level = cls.get_risk_level(filepath)
        return risk_level != RiskLevel.UNKNOWN
    
    @classmethod
    def get_priority_paths(cls) -> List[str]:
        """
        获取优先扫描的路径列表
        
        Returns:
            List[str]: 优先扫描路径列表
        """
        return [
            'AppData\\Roaming\\Bitcoin',
            'AppData\\Roaming\\Electrum',
            'AppData\\Roaming\\MultiBit',
            'AppData\\Local\\Bitcoin',
            'Application Data\\Bitcoin',
            'Local Settings\\Application Data\\Bitcoin',
            '.bitcoin',
            '.electrum',
            '.multibit',
        ]
    
    @classmethod
    def _match_pattern(cls, filename: str, pattern: str) -> bool:
        """
        匹配通配符模式
        
        Args:
            filename: 文件名
            pattern: 模式（支持 * 通配符）
            
        Returns:
            bool: 是否匹配
        """
        # 转换通配符模式为正则表达式
        if '*' in pattern:
            # 将通配符转换为正则表达式
            regex_pattern = pattern.replace('.', r'\.')
            regex_pattern = regex_pattern.replace('*', '.*')
            regex_pattern = f'^{regex_pattern}$'
            return bool(re.match(regex_pattern, filename, re.IGNORECASE))
        
        return filename.lower() == pattern.lower()
    
    @classmethod
    def get_suggestions(cls, risk_level: RiskLevel) -> List[str]:
        """
        根据风险等级获取建议
        
        Args:
            risk_level: 风险等级
            
        Returns:
            List[str]: 建议列表
        """
        suggestions = {
            RiskLevel.CRITICAL: [
                '⚠️ 关键文件 - 可能包含私钥或钱包密钥',
                '👉 建议：安全备份到隔离设备',
                '👉 建议：使用冷钱包离线处理',
                '👉 建议：不要在网络连接的设备上打开',
            ],
            RiskLevel.HIGH: [
                '⚠️ 重要文件 - 可能用于恢复钱包',
                '👉 建议：妥善保管，避免泄露',
                '👉 建议：定期备份到安全位置',
            ],
            RiskLevel.MEDIUM: [
                '⚠️ 相关文件 - 可能与钱包有关',
                '👉 建议：验证文件用途后再处理',
            ],
            RiskLevel.LOW: [
                'ℹ️ 低风险 - 可能是钱包相关应用',
                '👉 建议：检查是否包含重要数据',
            ],
            RiskLevel.UNKNOWN: [
                'ℹ️ 未知风险 - 无法识别的文件',
            ]
        }
        
        return suggestions.get(risk_level, ['暂无建议'])
