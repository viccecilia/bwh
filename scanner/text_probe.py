"""
BTC Wallet Hunter - Text Probe
文本探测器 - 在文本文件中查找钱包相关关键词
"""

import os
import logging
import chardet
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class TextProbeResult:
    """文本探测结果"""
    filepath: str
    filename: str
    keywords_found: List[str]
    confidence: float  # 0-1
    preview: str  # 前几行内容预览
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'filepath': self.filepath,
            'filename': self.filename,
            'keywords_found': self.keywords_found,
            'confidence': self.confidence,
            'preview': self.preview[:200],  # 截断预览
        }


class TextProbe:
    """文本探测器"""
    
    # 钱包相关关键词
    WALLET_KEYWORDS = [
        # 比特币钱包
        'bitcoin', 'btc', 'wallet', 'private', 'key', 'seed', 'mnemonic',
        'passphrase', 'backup', 'electrum', 'multibit', 'blockchain',
        
        # 私钥相关
        'privatekey', 'privkey', 'secret', 'wif', 'encrypted', 'encrypted_key',
        
        # 恢复相关
        'recovery', 'restore', 'phrase', 'words', 'bip39', 'bip32', 'derivation',
        
        # 地址相关
        'address', 'public', 'pubkey', 'compressed', 'uncompressed',
        
        # 交易相关
        'transaction', 'tx', 'txid', 'inputs', 'outputs', 'signature',
        
        # 钱包应用相关
        'bitcoind', 'bitcoin-qt', 'core', 'genesis', 'coinbase', 'fork',
        
        # 其他相关词汇
        'satoshi', 'nakamoto', 'blockchain', 'cryptography', 'ecc', 'rsa',
    ]
    
    # 需要探测的文件扩展名
    PROBE_EXTENSIONS = ['.txt', '.doc', '.rtf', '.log', '.conf', '.cfg', '.json', '.xml', '.csv']
    
    # 可读编码列表
    READABLE_ENCODINGS = ['utf-8', 'utf-16', 'gb2312', 'gbk', 'big5', 'ascii', 'latin-1']
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        初始化文本探测器
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def probe_file(self, filepath: str) -> Optional[TextProbeResult]:
        """
        探测单个文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            TextProbeResult 或 None
        """
        try:
            if not self._should_probe(filepath):
                return None
            
            # 读取文件内容
            content = self._read_file_safe(filepath)
            if not content:
                return None
            
            # 检查关键词
            keywords_found = self._find_keywords(content)
            if not keywords_found:
                return None
            
            # 计算置信度
            confidence = self._calculate_confidence(content, keywords_found)
            
            # 获取预览
            preview = self._get_preview(content)
            
            result = TextProbeResult(
                filepath=filepath,
                filename=os.path.basename(filepath),
                keywords_found=keywords_found,
                confidence=confidence,
                preview=preview,
            )
            
            self.logger.info(f'文本探测 {filepath}: '
                           f'发现 {len(keywords_found)} 个关键词, '
                           f'置信度 {confidence:.2%}')
            
            return result
        
        except Exception as e:
            self.logger.debug(f'探测文件 {filepath} 失败: {e}')
            return None
    
    def probe_directory(self, directory: str) -> List[TextProbeResult]:
        """
        探测目录中的所有文本文件
        
        Args:
            directory: 目录路径
            
        Returns:
            List[TextProbeResult]: 探测结果列表
        """
        results = []
        
        try:
            for root, dirs, files in os.walk(directory):
                for filename in files:
                    filepath = os.path.join(root, filename)
                    result = self.probe_file(filepath)
                    if result:
                        results.append(result)
        except Exception as e:
            self.logger.error(f'探测目录 {directory} 失败: {e}')
        
        return results
    
    def _should_probe(self, filepath: str) -> bool:
        """
        判断是否应该探测此文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            bool: 是否应该探测
        """
        # 检查文件大小（避免探测过大文件）
        try:
            size = os.path.getsize(filepath)
            if size > 10 * 1024 * 1024:  # 大于 10MB
                return False
        except OSError:
            return False
        
        # 检查文件扩展名
        _, ext = os.path.splitext(filepath)
        return ext.lower() in self.PROBE_EXTENSIONS
    
    def _read_file_safe(self, filepath: str) -> Optional[str]:
        """
        安全地读取文件内容
        
        Args:
            filepath: 文件路径
            
        Returns:
            str 或 None
        """
        try:
            # 首先尝试使用 utf-8
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            pass
        except Exception as e:
            self.logger.debug(f'读取 {filepath} 失败: {e}')
            return None
        
        # 尝试检测编码
        try:
            with open(filepath, 'rb') as f:
                raw = f.read(10000)  # 读取前 10KB
            
            detected = chardet.detect(raw)
            encoding = detected.get('encoding')
            
            if encoding:
                with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                    return f.read()
        except Exception as e:
            self.logger.debug(f'编码检测失败 {filepath}: {e}')
        
        # 尝试其他编码
        for encoding in self.READABLE_ENCODINGS:
            try:
                with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                    content = f.read()
                    if content:
                        return content
            except Exception:
                continue
        
        return None
    
    def _find_keywords(self, content: str) -> List[str]:
        """
        在内容中查找关键词
        
        Args:
            content: 文件内容
            
        Returns:
            List[str]: 找到的关键词列表
        """
        content_lower = content.lower()
        found_keywords = []
        
        for keyword in self.WALLET_KEYWORDS:
            if keyword in content_lower:
                if keyword not in found_keywords:
                    found_keywords.append(keyword)
        
        return found_keywords
    
    def _calculate_confidence(self, content: str, keywords: List[str]) -> float:
        """
        计算置信度
        
        Args:
            content: 文件内容
            keywords: 找到的关键词列表
            
        Returns:
            float: 置信度 (0-1)
        """
        if not keywords:
            return 0.0
        
        # 关键词占比
        keyword_ratio = len(keywords) / len(self.WALLET_KEYWORDS)
        
        # 关键词频率
        content_lower = content.lower()
        total_mentions = sum(content_lower.count(kw) for kw in keywords)
        word_count = len(content.split())
        frequency_ratio = min(total_mentions / max(word_count, 1), 1.0)
        
        # 高权重关键词检查
        high_weight_keywords = ['privatekey', 'private key', 'seed', 'mnemonic', 'wallet.dat']
        high_weight_found = any(kw in keywords for kw in high_weight_keywords)
        high_weight_boost = 0.3 if high_weight_found else 0.0
        
        # 综合置信度
        confidence = min(keyword_ratio * 0.4 + frequency_ratio * 0.4 + high_weight_boost, 1.0)
        
        return confidence
    
    def _get_preview(self, content: str, lines: int = 5) -> str:
        """
        获取文件内容预览
        
        Args:
            content: 文件内容
            lines: 预览行数
            
        Returns:
            str: 预览内容
        """
        preview_lines = content.split('\n')[:lines]
        preview = '\n'.join(preview_lines)
        
        # 限制预览长度
        if len(preview) > 500:
            preview = preview[:500] + '...'
        
        return preview
    
    @classmethod
    def get_high_confidence_keywords(cls) -> List[str]:
        """
        获取高置信度关键词
        
        Returns:
            List[str]: 高置信度关键词列表
        """
        return [
            'privatekey', 'private key', 'seed', 'mnemonic', 'wallet.dat',
            'wif', 'encrypted_key', 'passphrase', 'recovery phrase',
        ]
