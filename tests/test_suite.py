"""
BTC Wallet Hunter - Test Suite
测试套件
"""

import os
import sys
import stat
import tempfile
import shutil
import unittest
from pathlib import Path

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from scanner import FastScanner, PatternRules, RiskLevel, TextProbe
from backup import WalletBackupManager, ManifestManager
from report import ReportBuilder
from migration import MigrationPlanGenerator


class TestPatternRules(unittest.TestCase):
    """测试模式规则"""
    
    def test_wallet_dat_recognition(self):
        """测试 wallet.dat 识别"""
        risk = PatternRules.get_risk_level('wallet.dat')
        self.assertEqual(risk, RiskLevel.CRITICAL)
    
    def test_electrum_recognition(self):
        """测试 Electrum 钱包识别"""
        risk = PatternRules.get_risk_level('electrum')
        self.assertIn(risk, [RiskLevel.CRITICAL, RiskLevel.HIGH])
    
    def test_privatekey_recognition(self):
        """测试私钥文件识别"""
        risk = PatternRules.get_risk_level('privatekey.txt')
        self.assertEqual(risk, RiskLevel.CRITICAL)
    
    def test_bitcoin_conf_recognition(self):
        """测试 bitcoin.conf 识别"""
        risk = PatternRules.get_risk_level('bitcoin.conf')
        self.assertIn(risk, [RiskLevel.CRITICAL, RiskLevel.HIGH])
    
    def test_wallet_type_detection(self):
        """测试钱包类型检测"""
        wallet_type = PatternRules.get_wallet_type('/path/to/wallet.dat')
        self.assertIsNotNone(wallet_type)


class TestFastScanner(unittest.TestCase):
    """测试快速扫描器"""
    
    def setUp(self):
        """设置测试环境"""
        self.test_dir = tempfile.mkdtemp()
        self.scanner = FastScanner()
    
    def tearDown(self):
        """清理测试环境"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_scan_finds_wallet_dat(self):
        """测试扫描找到 wallet.dat"""
        # 创建测试文件
        test_file = os.path.join(self.test_dir, 'wallet.dat')
        with open(test_file, 'w') as f:
            f.write('test')
        
        results = self.scanner.scan_directory(self.test_dir)
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].filename, 'wallet.dat')
        self.assertEqual(results[0].risk_level, RiskLevel.CRITICAL)
    
    def test_scan_finds_multiple_files(self):
        """测试扫描找到多个文件"""
        # 创建多个测试文件
        files = ['wallet.dat', 'privatekey.txt', 'bitcoin.conf']
        for filename in files:
            with open(os.path.join(self.test_dir, filename), 'w') as f:
                f.write('test')
        
        results = self.scanner.scan_directory(self.test_dir)
        
        self.assertGreaterEqual(len(results), 1)
    
    def test_scan_statistics(self):
        """测试扫描统计"""
        # 创建测试文件
        for filename in ['wallet.dat', 'seed.txt', 'electrum']:
            with open(os.path.join(self.test_dir, filename), 'w') as f:
                f.write('test')
        
        results = self.scanner.scan_directory(self.test_dir)
        stats = self.scanner.get_statistics()
        
        self.assertGreater(stats['total_found'], 0)
        self.assertGreater(stats['critical'], 0)


class TestBackupManager(unittest.TestCase):
    """测试备份管理器"""
    
    def setUp(self):
        """设置测试环境"""
        self.source_dir = tempfile.mkdtemp()
        self.recovery_dir = tempfile.mkdtemp()
        self.backup_manager = WalletBackupManager(self.recovery_dir)
    
    def _on_rm_error(self, func, path, exc_info):
        """处理只读文件删除错误"""
        if not os.access(path, os.W_OK):
            os.chmod(path, stat.S_IWRITE)
            func(path)
        else:
            raise

    def tearDown(self):
        """清理测试环境"""
        for d in [self.source_dir, self.recovery_dir]:
            if os.path.exists(d):
                shutil.rmtree(d, onerror=self._on_rm_error)
    
    def test_backup_file_creation(self):
        """测试备份文件创建"""
        # 创建源文件
        source_file = os.path.join(self.source_dir, 'wallet.dat')
        with open(source_file, 'wb') as f:
            f.write(b'wallet data')
        
        # 导入 FastScanner 和 ScanResult
        from scanner import ScanResult
        
        # 创建扫描结果
        result = ScanResult(
            filepath=source_file,
            filename='wallet.dat',
            size=os.path.getsize(source_file),
            risk_level=RiskLevel.CRITICAL,
            wallet_type='Bitcoin Core',
            found_time='2024-01-01T00:00:00',
            path_components=source_file.split(os.sep),
        )
        
        # 执行备份
        backup_record = self.backup_manager.backup_file(result)
        
        self.assertIsNotNone(backup_record)
        self.assertTrue(os.path.exists(backup_record.target_path))
    
    def test_backup_verification(self):
        """测试备份验证"""
        # 创建源文件
        source_file = os.path.join(self.source_dir, 'test.dat')
        with open(source_file, 'wb') as f:
            f.write(b'test data')
        
        from scanner import ScanResult
        
        result = ScanResult(
            filepath=source_file,
            filename='test.dat',
            size=os.path.getsize(source_file),
            risk_level=RiskLevel.HIGH,
            wallet_type='Test',
            found_time='2024-01-01T00:00:00',
            path_components=source_file.split(os.sep),
        )
        
        backup_record = self.backup_manager.backup_file(result)
        
        # 验证 SHA256
        self.assertIsNotNone(backup_record.sha256)
        self.assertTrue(len(backup_record.sha256) == 64)


class TestReportBuilder(unittest.TestCase):
    """测试报告生成器"""
    
    def setUp(self):
        """设置测试环境"""
        self.results_dir = tempfile.mkdtemp()
        self.report_builder = ReportBuilder(self.results_dir)
    
    def tearDown(self):
        """清理测试环境"""
        if os.path.exists(self.results_dir):
            shutil.rmtree(self.results_dir)
    
    def test_generate_json_report(self):
        """测试生成 JSON 报告"""
        from scanner import ScanResult
        
        result = ScanResult(
            filepath='/path/to/wallet.dat',
            filename='wallet.dat',
            size=1024,
            risk_level=RiskLevel.CRITICAL,
            wallet_type='Bitcoin Core',
            found_time='2024-01-01T00:00:00',
            path_components=['path', 'to', 'wallet.dat'],
        )
        
        self.report_builder.add_scan_result(result)
        self.report_builder.finalize()
        
        # 生成报告
        json_file = os.path.join(self.results_dir, 'report.json')
        success = self.report_builder.generate_json_report(json_file)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(json_file))
    
    def test_generate_html_report(self):
        """测试生成 HTML 报告"""
        from scanner import ScanResult
        
        result = ScanResult(
            filepath='/path/to/seed.txt',
            filename='seed.txt',
            size=256,
            risk_level=RiskLevel.HIGH,
            wallet_type='Electrum',
            found_time='2024-01-01T00:00:00',
            path_components=['path', 'to', 'seed.txt'],
        )
        
        self.report_builder.add_scan_result(result)
        self.report_builder.finalize()
        
        # 生成报告
        html_file = os.path.join(self.results_dir, 'report.html')
        success = self.report_builder.generate_html_report(html_file)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(html_file))


class TestMigrationPlan(unittest.TestCase):
    """测试迁移计划生成器"""
    
    def setUp(self):
        """设置测试环境"""
        self.results_dir = tempfile.mkdtemp()
        self.plan_file = os.path.join(self.results_dir, 'migration_plan.json')
        self.plan_gen = MigrationPlanGenerator(self.plan_file)
    
    def tearDown(self):
        """清理测试环境"""
        if os.path.exists(self.results_dir):
            shutil.rmtree(self.results_dir)
    
    def test_generate_migration_plan(self):
        """测试生成迁移计划"""
        from scanner import ScanResult
        
        result = ScanResult(
            filepath='/path/to/wallet.dat',
            filename='wallet.dat',
            size=1024,
            risk_level=RiskLevel.CRITICAL,
            wallet_type='Bitcoin Core',
            found_time='2024-01-01T00:00:00',
            path_components=['path', 'to', 'wallet.dat'],
        )
        
        self.plan_gen.add_wallet_plan(result, target_address='1A1z7agoat2Pt7pncVCVYaw6DqwMiP337D')
        self.plan_gen.finalize()
        self.plan_gen.save()
        
        self.assertTrue(os.path.exists(self.plan_file))
        
        # 加载并验证
        plan_gen2 = MigrationPlanGenerator(self.plan_file)
        success = plan_gen2.load()
        self.assertTrue(success)


def run_tests():
    """运行所有测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestPatternRules))
    suite.addTests(loader.loadTestsFromTestCase(TestFastScanner))
    suite.addTests(loader.loadTestsFromTestCase(TestBackupManager))
    suite.addTests(loader.loadTestsFromTestCase(TestReportBuilder))
    suite.addTests(loader.loadTestsFromTestCase(TestMigrationPlan))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(run_tests())
