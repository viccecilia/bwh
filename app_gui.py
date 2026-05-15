#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
硬盘修复 - 完整界面 (lightweight)
"""
import os
import sys
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

class AppGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('硬盘修复')
        self.geometry('620x360')
        self.resizable(False, False)
        self.create_widgets()
        self.proc = None

    def create_widgets(self):
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill='both', expand=True)

        ttk.Label(frm, text='扫描路径:').grid(row=0, column=0, sticky='w')
        self.path_var = tk.StringVar(value=os.path.join(PROJECT_ROOT, 'tests', 'fake_drive'))
        path_entry = ttk.Entry(frm, textvariable=self.path_var, width=60)
        path_entry.grid(row=0, column=1, sticky='w')
        ttk.Button(frm, text='选择...', command=self.choose_path).grid(row=0, column=2, padx=6)

        ttk.Label(frm, text='Disk ID:').grid(row=1, column=0, sticky='w', pady=8)
        self.disk_var = tk.StringVar(value='GUI-1')
        ttk.Entry(frm, textvariable=self.disk_var, width=30).grid(row=1, column=1, sticky='w')

        self.dry_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frm, text='Dry-run (仅列出文件)', variable=self.dry_var).grid(row=2, column=1, sticky='w', pady=6)
        # Stealth / quiet UI 默认开启
        self.stealth_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frm, text='低调模式 (Stealth)', variable=self.stealth_var).grid(row=2, column=2, sticky='w', pady=6)

        self.start_btn = ttk.Button(frm, text='开始扫描', command=self.on_start)
        self.start_btn.grid(row=3, column=1, sticky='w', pady=6)

        ttk.Button(frm, text='打开最近报告', command=self.open_report).grid(row=3, column=2)
        ttk.Button(frm, text='归集汇报', command=self.open_consolidation_report).grid(row=3, column=0, padx=6)

        # Log output
        self.log = tk.Text(frm, height=12, width=75, state='disabled')
        self.log.grid(row=4, column=0, columnspan=3, pady=8)

    def choose_path(self):
        p = filedialog.askdirectory(initialdir=PROJECT_ROOT)
        if p:
            self.path_var.set(p)

    def append_log(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def on_start(self):
        scan_path = self.path_var.get().strip()
        disk_id = self.disk_var.get().strip()
        dry = self.dry_var.get()
        if not scan_path:
            messagebox.showerror('错误', '请指定扫描路径')
            return

        # Confirmation dialog (keeps original safety flow)
        info = (
            f'将扫描路径: {scan_path}\n'
            f'Disk ID: {disk_id or "(none)"}\n'
            f'干运行: {dry}\n\n'
            '确认继续？'
        )
        if not messagebox.askyesno('安全确认', info):
            return

        # Run in background thread
        t = threading.Thread(target=self.run_main, args=(scan_path, disk_id, dry), daemon=True)
        t.start()
        self.start_btn.configure(state='disabled')

    def run_main(self, scan_path, disk_id, dry):
        args = [PY, os.path.join(PROJECT_ROOT, 'main.py'), '--scan', scan_path]
        if disk_id:
            args += ['--disk-id', disk_id]
        if dry:
            args += ['--dry-run']
        if self.stealth_var.get():
            args += ['--stealth-mode']

        # Keep original safety flow: send YES to stdin when prompt occurs
        try:
            self.append_log('启动扫描: ' + ' '.join(args))
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.Popen(args, cwd=PROJECT_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env)
            self.proc = proc

            # Read lines and display (GUI still filters sensitive words if stealth)
            for line in proc.stdout:
                text = line.rstrip()
                if self.stealth_var.get():
                    # hide sensitive keywords in the GUI view
                    for kw in ['BTC', 'Bitcoin', 'wallet', 'private key', '私钥', 'seed', 'mnemonic', '转账', '广播']:
                        if kw.lower() in text.lower():
                            text = '[敏感信息已隐藏]'
                            break
                # Detect manual handling marker
                if '===MANUAL_HANDLING_AVAILABLE===' in text:
                    # 弹出选择框：查看详情 / 稍后处理
                    def on_choice():
                        choice = messagebox.askquestion('需要人工处理', '发现需要人工处理的恢复项目，是否查看详情？', icon='warning')
                        if choice == 'yes':
                            # 打开详情窗口
                            self.open_manual_details()
                        else:
                            self.append_log('[用户选择稍后处理]')
                    # schedule on main thread
                    self.after(0, on_choice)
                    # still append a neutral line
                    self.append_log('发现需要人工处理的恢复项目')
                else:
                    self.append_log(text)
                # If prompt appears, send YES
                if '请输入 YES 确认开始扫描' in line or '确认开始扫描' in line:
                    proc.stdin.write('YES\n')
                    proc.stdin.flush()
            proc.wait()
            self.append_log('扫描完成，退出码: ' + str(proc.returncode))
        except Exception as e:
            self.append_log('运行失败: ' + str(e))
        finally:
            self.start_btn.configure(state='normal')

    def open_report(self):
        # open latest report.html in runtime/results
        rd = os.path.join(PROJECT_ROOT, 'runtime', 'results')
        if not os.path.isdir(rd):
            messagebox.showinfo('未找到', 'runtime/results 目录不存在')
            return
        # find latest report.html matching DISK_ or report.html
        candidates = []
        for fname in os.listdir(rd):
            if fname.endswith('_report.html') or fname == 'report.html':
                candidates.append((os.path.getmtime(os.path.join(rd, fname)), fname))
        if not candidates:
            messagebox.showinfo('未找到', '未找到报告文件')
            return
        candidates.sort(reverse=True)
        report = os.path.join(rd, candidates[0][1])
        webbrowser.open('file://' + os.path.abspath(report))

    def open_consolidation_report(self):
        rd = os.path.join(PROJECT_ROOT, 'runtime', 'results')
        html = os.path.join(rd, 'consolidation_report.html')
        if not os.path.exists(html):
            messagebox.showinfo('未找到', '请先生成归集报告（在完成扫描后自动生成或手动刷新）')
            return
        webbrowser.open('file://' + os.path.abspath(html))

    def open_manual_details(self):
        # 打开迁移计划文件并显示详情，允许输入目标地址并生成 transfer_plan.json（仅写文件）
        rd = os.path.join(PROJECT_ROOT, 'runtime', 'results')
        # 尝试识别最新的 migration_plan.json
        candidates = []
        for fname in os.listdir(rd):
            if fname.endswith('_migration_plan.json'):
                candidates.append((os.path.getmtime(os.path.join(rd, fname)), fname))
        if not candidates:
            messagebox.showinfo('未找到', '未找到迁移计划文件')
            return
        candidates.sort(reverse=True)
        plan_file = os.path.join(rd, candidates[0][1])

        try:
            import json
            with open(plan_file, 'r', encoding='utf-8') as f:
                plan = json.load(f)
        except Exception as e:
            messagebox.showerror('错误', '读取迁移计划失败: ' + str(e))
            return

        # 详情窗口
        win = tk.Toplevel(self)
        win.title('需要人工处理的恢复项目 - 详情')
        win.geometry('640x420')

        frm = ttk.Frame(win, padding=10)
        frm.pack(fill='both', expand=True)

        ttk.Label(frm, text='发现以下需要人工核实的钱包：').pack(anchor='w')
        listbox = tk.Listbox(frm, height=8)
        listbox.pack(fill='x', pady=6)
        wallets = plan.get('wallets', [])
        for w in wallets:
            if w.get('maybe_valid'):
                listbox.insert('end', f"{w.get('filename')}  [{w.get('risk_level')}]")

        ttk.Label(frm, text='目标地址 (目标迁移地址)：').pack(anchor='w', pady=(8,0))
        target_var = tk.StringVar(value='')
        ttk.Entry(frm, textvariable=target_var, width=80).pack(fill='x')

        ttk.Label(frm, text='预计可迁移资产：').pack(anchor='w', pady=(8,0))
        est_var = tk.StringVar(value='未知 - 需人工核实')
        ttk.Entry(frm, textvariable=est_var, width=40).pack(fill='x')

        ttk.Label(frm, text='输入 YES_TRANSFER 以确认迁移：').pack(anchor='w', pady=(8,0))
        confirm_var = tk.StringVar()
        ttk.Entry(frm, textvariable=confirm_var, width=40).pack(fill='x')

        ttk.Label(frm, text='再次输入目标地址以确认：').pack(anchor='w', pady=(8,0))
        confirm_addr_var = tk.StringVar()
        ttk.Entry(frm, textvariable=confirm_addr_var, width=80).pack(fill='x')

        def do_confirm():
            if confirm_var.get().strip() != 'YES_TRANSFER':
                messagebox.showerror('未确认', '需要输入 YES_TRANSFER 以确认迁移')
                return
            if confirm_addr_var.get().strip() != target_var.get().strip() or not target_var.get().strip():
                messagebox.showerror('地址不匹配', '两次目标地址不匹配或为空')
                return
            # 生成 transfer_plan.json
            transfer_plan = {
                'status': 'awaiting_manual_transfer',
                'target_address': target_var.get().strip(),
                'manual_confirmation': True,
            }
            try:
                out_file = os.path.join(rd, 'transfer_plan.json')
                with open(out_file, 'w', encoding='utf-8') as of:
                    json.dump(transfer_plan, of, ensure_ascii=False, indent=2)
                messagebox.showinfo('已生成', f'transfer_plan.json 已生成: {out_file}')
                # 记录归集申请并生成汇总报表（不执行任何转账）
                try:
                    from transfer_manager import initiate_consolidation
                except Exception:
                    # 兼容包名不同的情况
                    from .transfer_manager import initiate_consolidation

                # 为选中的待处理钱包创建归集记录
                wallets_to_handle = [w for w in wallets if w.get('maybe_valid')]
                created = []
                for w in wallets_to_handle:
                    rec = initiate_consolidation(rd, w.get('wallet_file'), target_var.get().strip(),
                                                  balance='UNKNOWN (需离线验证)',
                                                  fee_estimate='UNKNOWN',
                                                  expected_amount='UNKNOWN',
                                                  note='由 GUI 发起的人工归集申请')
                    created.append(rec)
                messagebox.showinfo('归集已记录', f'已为 {len(created)} 个钱包生成归集记录并更新报表')
                win.destroy()
            except Exception as e:
                messagebox.showerror('写入失败', str(e))

        btn_frame = ttk.Frame(frm)
        btn_frame.pack(fill='x', pady=12)
        ttk.Button(btn_frame, text='确认迁移', command=do_confirm).pack(side='left')
        ttk.Button(btn_frame, text='取消', command=win.destroy).pack(side='left', padx=8)

if __name__ == '__main__':
    app = AppGUI()
    app.mainloop()
