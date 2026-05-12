"""
BTC Wallet Hunter - Test Data Generator
测试数据生成器 - 创建假的钱包文件用于测试
"""

import os
import sys


def create_fake_wallet_files():
    """创建假的钱包文件进行测试"""
    
    fake_drive_dir = os.path.join(
        os.path.dirname(__file__),
        'fake_drive'
    )
    
    os.makedirs(fake_drive_dir, exist_ok=True)
    
    print('📁 创建测试数据...')
    
    # 1. 创建 Bitcoin Core 的 wallet.dat
    wallet_dat = os.path.join(fake_drive_dir, 'wallet.dat')
    with open(wallet_dat, 'wb') as f:
        f.write(b'\x00Bitcoin wallet v0.1\x00')
    print(f'  ✅ 创建: wallet.dat')
    
    # 2. 创建 Electrum 钱包
    electrum_wallet = os.path.join(fake_drive_dir, 'default_wallet.wallet')
    with open(electrum_wallet, 'w') as f:
        f.write('{\n')
        f.write('  "version": 211023,\n')
        f.write('  "wallet_type": "standard",\n')
        f.write('  "seed_version": 18,\n')
        f.write('}\n')
    print(f'  ✅ 创建: default_wallet.wallet')
    
    # 3. 创建私钥文件
    privatekey_file = os.path.join(fake_drive_dir, 'privatekey.txt')
    with open(privatekey_file, 'w') as f:
        f.write('# Bitcoin Private Key Backup\n')
        f.write('# DO NOT SHARE!\n')
        f.write('# Private Key (WIF): L1uyy...xyz\n')
        f.write('# Public Address: 1A1z7agoat2Pt7pncVCVYaw6DqwMiP337D\n')
        f.write('# Created: 2024-01-01\n')
    print(f'  ✅ 创建: privatekey.txt')
    
    # 4. 创建种子文件
    seed_file = os.path.join(fake_drive_dir, 'seed_backup.txt')
    with open(seed_file, 'w') as f:
        f.write('# Bitcoin Wallet Seed Backup\n')
        f.write('# WARNING: KEEP THIS SECRET!\n')
        f.write('\n')
        f.write('Seed Phrase (12 words):\n')
        f.write('abandon ability able about above absent absorb abstract abstract abstract abstract abstract\n')
        f.write('\n')
        f.write('BIP39 Seed Hex:\n')
        f.write('00000000000000000000000000000000\n')
    print(f'  ✅ 创建: seed_backup.txt')
    
    # 5. 创建 bitcoin.conf
    bitcoin_conf = os.path.join(fake_drive_dir, 'bitcoin.conf')
    with open(bitcoin_conf, 'w') as f:
        f.write('# Bitcoin Core Configuration\n')
        f.write('rpcuser=bitcoinrpc\n')
        f.write('rpcpassword=changeme\n')
        f.write('rpcport=8332\n')
        f.write('testnet=0\n')
        f.write('server=1\n')
    print(f'  ✅ 创建: bitcoin.conf')
    
    # 6. 创建 MultiBit 钱包
    multibit_dir = os.path.join(fake_drive_dir, 'MultiBit')
    os.makedirs(multibit_dir, exist_ok=True)
    multibit_key = os.path.join(multibit_dir, 'wallet.key')
    with open(multibit_key, 'w') as f:
        f.write('# MultiBit Wallet Key File\n')
        f.write('# Created: 2024-01-01\n')
        f.write('# Encrypted: yes\n')
    print(f'  ✅ 创建: MultiBit/wallet.key')
    
    # 7. 创建加密备份
    encrypted_backup = os.path.join(fake_drive_dir, 'backup.aes')
    with open(encrypted_backup, 'wb') as f:
        f.write(b'Salted__' + b'\x00' * 100)  # 模拟加密文件
    print(f'  ✅ 创建: backup.aes')
    
    # 8. 创建嵌套目录结构模拟真实场景
    nested_dir = os.path.join(fake_drive_dir, 'Users', 'test_user', 'AppData', 'Roaming', 'Bitcoin')
    os.makedirs(nested_dir, exist_ok=True)
    nested_wallet = os.path.join(nested_dir, 'wallet.dat')
    with open(nested_wallet, 'wb') as f:
        f.write(b'\x00Bitcoin wallet nested\x00')
    print(f'  ✅ 创建: Users/test_user/AppData/Roaming/Bitcoin/wallet.dat')
    
    # 9. 创建 Electrum 目录
    electrum_dir = os.path.join(fake_drive_dir, 'Users', 'test_user', 'AppData', 'Roaming', 'Electrum')
    os.makedirs(electrum_dir, exist_ok=True)
    electrum_file = os.path.join(electrum_dir, 'wallets')
    with open(electrum_file, 'w') as f:
        f.write('[\n')
        f.write('  "default_wallet",\n')
        f.write(']\n')
    print(f'  ✅ 创建: Users/test_user/AppData/Roaming/Electrum/wallets')
    
    print('\n📊 测试数据生成完成！')
    print(f'📁 位置: {fake_drive_dir}')
    print(f'\n你可以测试这些命令:')
    print(f'  python main.py --scan {fake_drive_dir}')
    print(f'  python main.py --scan {os.path.join(fake_drive_dir, "Users")}')
    
    return fake_drive_dir


if __name__ == '__main__':
    create_fake_wallet_files()
