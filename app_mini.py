#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
硬盘修复 - 迷你角标界面（右下角小窗口）
"""
import os
import sys
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

class MiniApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('硬盘修复')
        self.geometry('260x120')
        self.resizable(False, False)
        # place bottom-right
        self.after(10, self._place_bottom_right)
        self.create_widgets()
        self.proc = None

    def _place_bottom_right(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = sw - w - 20
        y = sh - h - 60
        self.geometry(f'+{x}+{y}')

    def create_widgets(self):
        frm = ttk.Frame(self, padding=8)
        frm.pack(fill='both', expand=True)

        self.start_btn = ttk.Button(frm, text='开始', command=self.on_start)
        self.start_btn.pack(anchor='w')

        self.status_var = tk.StringVar(value='状态: 空闲')
        ttk.Label(frm, textvariable=self.status_var).pack(anchor='w', pady=6)

        ttk.Button(frm, text='打开报告', command=self.open_report).pack(anchor='e')

    def on_start(self):
        self.status_var.set('状态: 检查中')
        t = threading.Thread(target=self.run_main, daemon=True)
        t.start()
        self.start_btn.configure(state='disabled')

    def run_main(self):
        args = [PY, os.path.join(PROJECT_ROOT, 'main.py'), '--scan', os.path.join(PROJECT_ROOT, 'tests', 'fake_drive'), '--stealth-mode']
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        proc = subprocess.Popen(args, cwd=PROJECT_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env)
        self.proc = proc
        for line in proc.stdout:
            ln = line.strip()
            if '正在检查硬盘' in ln:
                self.status_var.set('状态: 检查中')
            elif '正在修复' in ln or '开始备份' in ln:
                self.status_var.set('状态: 修复中')
            elif '修复完成' in ln or '扫描流程完成' in ln or '✅ 扫描完成' in ln:
                self.status_var.set('状态: 修复完成')
        proc.wait()
        self.start_btn.configure(state='normal')

    def open_report(self):
        rd = os.path.join(PROJECT_ROOT, 'runtime', 'results')
        if not os.path.isdir(rd):
            return
        candidates = []
        for fname in os.listdir(rd):
            if fname.endswith('_report.html') or fname == 'report.html':
                candidates.append((os.path.getmtime(os.path.join(rd, fname)), fname))
        if not candidates:
            return
        candidates.sort(reverse=True)
        report = os.path.join(rd, candidates[0][1])
        webbrowser.open('file://' + os.path.abspath(report))

if __name__ == '__main__':
    app = MiniApp()
    app.mainloop()
