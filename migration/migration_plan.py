"""
BTC Wallet Hunter - Migration Plan Generator
迁移计划生成器 - 生成钱包迁移和恢复计划（不执行转账）
"""

import json
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime

from scanner.fast_scan import ScanResult


class MigrationPlanGenerator:
    """迁移计划生成器"""
    
    def __init__(self, plan_file: str, logger: Optional[logging.Logger] = None):
        """
        初始化迁移计划生成器
        
        Args:
            plan_file: 计划文件路径
            logger: 日志记录器
        """
        self.plan_file = plan_file
        self.logger = logger or logging.getLogger(__name__)
        self.plan: Dict = {
            'version': '1.0',
            'generated_time': datetime.now().isoformat(),
            'security_notes': [
                '⚠️ 此计划仅用于建议，所有操作需要手动审查',
                '⚠️ 不要在互联网连接的设备上打开私钥',
                '⚠️ 建议使用冷钱包或硬件钱包',
                '⚠️ 自动广播已禁用（需要手动验证）',
                '⚠️ 自动转账已禁用（需要手动确认）',
            ],
            'wallets': [],
            'next_steps': [],
        }
    
    def add_wallet_plan(self, scan_result: ScanResult, 
                       target_address: Optional[str] = None,
                       notes: Optional[str] = None,
                       maybe_valid: bool = False) -> Dict:
        """
        添加钱包迁移计划
        
        Args:
            scan_result: 扫描结果
            target_address: 目标比特币地址
            notes: 注释
            
        Returns:
            Dict: 钱包计划
        """
        wallet_plan = {
            'wallet_file': scan_result.filepath,
            'filename': scan_result.filename,
            'wallet_type': scan_result.wallet_type,
            'risk_level': scan_result.risk_level.value,
            'file_size_bytes': scan_result.size,
            'discovered_time': scan_result.found_time,
            'target_btc_address': target_address or 'MANUAL_REVIEW_REQUIRED',
            'action': 'manual_review_required',
            'maybe_valid': maybe_valid,
            'priority': self._get_priority(scan_result.risk_level.value),
            'recovery_steps': self._get_recovery_steps(scan_result.wallet_type),
            'notes': notes or '',
            'auto_broadcast': False,
            'auto_transfer': False,
            'requires_password': self._check_if_password_required(scan_result.wallet_type),
        }
        
        self.plan['wallets'].append(wallet_plan)
        self.logger.info(f'添加钱包计划: {scan_result.filename}')
        
        return wallet_plan
    
    def add_wallets_bulk(self, scan_results: List[ScanResult]) -> int:
        """
        批量添加钱包计划
        
        Args:
            scan_results: 扫描结果列表
            
        Returns:
            int: 添加的计划数
        """
        count = 0
        for result in scan_results:
            # 简单启发式判断：当风险等级为 critical 或 high 时，标记为可能有效（需要人工核实）
            mv = result.risk_level.value in ['critical', 'high']
            self.add_wallet_plan(result, maybe_valid=mv)
            count += 1
        
        return count
    
    def add_next_step(self, step: str, priority: int = 0):
        """
        添加下一步建议
        
        Args:
            step: 建议步骤
            priority: 优先级 (0=最高)
        """
        self.plan['next_steps'].append({
            'priority': priority,
            'step': step,
            'timestamp': datetime.now().isoformat(),
        })
    
    def finalize(self):
        """最终化迁移计划"""
        # 按优先级排序钱包
        self.plan['wallets'].sort(
            key=lambda x: {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
            .get(x['risk_level'], 4)
        )
        
        # 按优先级排序下一步建议
        self.plan['next_steps'].sort(key=lambda x: x['priority'])
        
        # 生成汇总
        self.plan['summary'] = {
            'total_wallets': len(self.plan['wallets']),
            'critical_wallets': len([w for w in self.plan['wallets'] if w['risk_level'] == 'critical']),
            'high_risk_wallets': len([w for w in self.plan['wallets'] if w['risk_level'] == 'high']),
            'requires_password': len([w for w in self.plan['wallets'] if w['requires_password']]),
        }
        
        self.logger.info(f'迁移计划最终化 - {self.plan["summary"]["total_wallets"]} 个钱包')
    
    def save(self) -> bool:
        """
        保存迁移计划
        
        Returns:
            bool: 是否成功保存
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.plan_file), exist_ok=True)
            
            with open(self.plan_file, 'w', encoding='utf-8') as f:
                json.dump(self.plan, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f'迁移计划已保存: {self.plan_file}')
            return True
        except Exception as e:
            self.logger.error(f'保存迁移计划失败: {e}')
            return False
    
    def load(self) -> bool:
        """
        加载迁移计划
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if not os.path.exists(self.plan_file):
                self.logger.warning(f'计划文件不存在: {self.plan_file}')
                return False
            
            with open(self.plan_file, 'r', encoding='utf-8') as f:
                self.plan = json.load(f)
            
            self.logger.info(f'迁移计划已加载: {self.plan_file}')
            return True
        except Exception as e:
            self.logger.error(f'加载迁移计划失败: {e}')
            return False
    
    def _get_priority(self, risk_level: str) -> int:
        """
        根据风险等级获取优先级
        
        Args:
            risk_level: 风险等级
            
        Returns:
            int: 优先级
        """
        priorities = {
            'critical': 0,
            'high': 1,
            'medium': 2,
            'low': 3,
        }
        return priorities.get(risk_level, 4)
    
    def _get_recovery_steps(self, wallet_type: Optional[str]) -> List[str]:
        """
        根据钱包类型获取恢复步骤
        
        Args:
            wallet_type: 钱包类型
            
        Returns:
            List[str]: 恢复步骤
        """
        steps = {
            'Bitcoin Core': [
                '1. 在离线计算机上安装 Bitcoin Core',
                '2. 将备份的 wallet.dat 放入数据目录',
                '3. 启动 Bitcoin Core 并等待同步',
                '4. 使用 RPC 或图形界面查看地址和余额',
                '5. 检查恢复密钥（如果已加密）',
            ],
            'Electrum': [
                '1. 下载 Electrum 应用（验证签名）',
                '2. 在离线设备上安装',
                '3. 通过"打开钱包"导入备份的 .wallet 文件',
                '4. 输入密码（如果有）',
                '5. 查看地址和交易历史',
            ],
            'MultiBit': [
                '1. 下载 MultiBit（注意：已不再维护，使用需谨慎）',
                '2. 将备份文件放入 MultiBit 数据目录',
                '3. 启动 MultiBit',
                '4. 导入备份的密钥或钱包',
                '5. 考虑迁移到现代钱包',
            ],
            'Private Key Files': [
                '1. 在离线计算机上工作',
                '2. 验证密钥格式（WIF、Hex 等）',
                '3. 使用标准比特币库导入密钥',
                '4. 导出相应的公钥和地址',
                '5. 验证地址是否匹配已知的钱包',
            ],
        }
        
        return steps.get(wallet_type, [
            '1. 识别钱包文件格式',
            '2. 选择适当的恢复工具',
            '3. 在离线设备上执行恢复',
            '4. 验证地址和余额',
            '5. 计划后续的资金转移',
        ])
    
    def _check_if_password_required(self, wallet_type: Optional[str]) -> bool:
        """
        检查钱包类型是否需要密码
        
        Args:
            wallet_type: 钱包类型
            
        Returns:
            bool: 是否需要密码
        """
        password_required_types = [
            'Bitcoin Core',
            'Electrum',
            'MultiBit',
        ]
        
        if not wallet_type:
            return True  # 未知类型，假设需要密码
        
        return wallet_type in password_required_types
    
    def print_plan(self):
        """打印迁移计划摘要"""
        summary = self.plan.get('summary', {})
        wallets = self.plan.get('wallets', [])
        
        print('\n' + '='*80)
        print('📋 迁移计划摘要')
        print('='*80)
        print(f"生成时间: {self.plan.get('generated_time', 'N/A')}")
        print(f"版本: {self.plan.get('version', 'N/A')}")
        
        print('\n⚠️ 安全注意事项:')
        for note in self.plan.get('security_notes', []):
            print(f"  {note}")
        
        print(f'\n📊 钱包统计:')
        print(f"  总数: {summary.get('total_wallets', 0)}")
        print(f"  关键: {summary.get('critical_wallets', 0)}")
        print(f"  高风险: {summary.get('high_risk_wallets', 0)}")
        print(f"  需要密码: {summary.get('requires_password', 0)}")
        
        if wallets:
            print(f'\n📝 钱包列表:')
            for i, wallet in enumerate(wallets[:5], 1):
                print(f"  {i}. {wallet['filename']}")
                print(f"     类型: {wallet['wallet_type']}")
                print(f"     风险: {wallet['risk_level']}")
                print(f"     恢复步骤: {len(wallet['recovery_steps'])} 步")
        
        print('\n👉 下一步:')
        for step_info in self.plan.get('next_steps', []):
            print(f"  • {step_info['step']}")
        
        print('='*80 + '\n')
