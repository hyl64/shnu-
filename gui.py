"""SHNU 课表抓取 GUI"""

import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import sys
import os
import socket
import http.server
import warnings
warnings.filterwarnings("ignore", message="Unverified HTTPS request")

# 确保能 import 同目录模块（PyInstaller 打包后也适用）
if getattr(sys, 'frozen', False):
    sys.path.insert(0, sys._MEIPASS)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eams_client import EamsClient
from course_parser import parse_activities, CourseEntry
from ics_gen import generate_ics
from wakeup_gen import generate_wakeup_json, generate_wakeup_csv, generate_csv


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SHNU 课表导出工具")
        self.root.geometry("580x600")
        self.root.resizable(False, False)

        self.client = None
        self.entries: list[CourseEntry] = []
        self._ics_server = None
        self._ics_path = None

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        # --- 输入区 ---
        frame_input = ttk.LabelFrame(self.root, text="设置", padding=10)
        frame_input.pack(fill="x", **pad)

        now = datetime.now()
        default_date = f"{now.year}-03-02" if now.month < 8 else f"{now.year}-09-01"

        ttk.Label(frame_input, text="学期第一周周一:").grid(row=0, column=0, sticky="w")
        self.var_date = tk.StringVar(value=default_date)
        ttk.Entry(frame_input, textvariable=self.var_date, width=20).grid(row=0, column=1, sticky="w")
        ttk.Label(frame_input, text="(格式: YYYY-MM-DD)").grid(row=0, column=2, sticky="w")

        ttk.Label(frame_input, text="总周数:").grid(row=1, column=0, sticky="w")
        self.var_weeks = tk.StringVar(value="18")
        ttk.Entry(frame_input, textvariable=self.var_weeks, width=10).grid(row=1, column=1, sticky="w")

        # --- 按钮区 ---
        frame_btn = ttk.Frame(self.root)
        frame_btn.pack(fill="x", **pad)

        self.btn_login = ttk.Button(frame_btn, text="1. 登录教务系统", command=self._on_login)
        self.btn_login.pack(side="left", padx=5)

        self.btn_fetch = ttk.Button(frame_btn, text="2. 抓取课表", command=self._on_fetch, state="disabled")
        self.btn_fetch.pack(side="left", padx=5)

        self.btn_export = ttk.Button(frame_btn, text="3. 导出文件", command=self._on_export, state="disabled")
        self.btn_export.pack(side="left", padx=5)

        # --- 导出格式 ---
        frame_fmt = ttk.LabelFrame(self.root, text="导出格式", padding=10)
        frame_fmt.pack(fill="x", **pad)

        self.var_ics = tk.BooleanVar(value=True)
        self.var_csv = tk.BooleanVar(value=True)
        self.var_wakeup_json = tk.BooleanVar(value=True)
        self.var_wakeup_csv = tk.BooleanVar(value=True)

        ttk.Checkbutton(frame_fmt, text="schedule.ics (Apple/Google 日历)", variable=self.var_ics).pack(anchor="w")
        ttk.Checkbutton(frame_fmt, text="schedule.csv (Excel 查看)", variable=self.var_csv).pack(anchor="w")
        ttk.Checkbutton(frame_fmt, text="wakeup.json (WakeUp JSON 导入)", variable=self.var_wakeup_json).pack(anchor="w")
        ttk.Checkbutton(frame_fmt, text="wakeup.csv (WakeUp CSV 导入)", variable=self.var_wakeup_csv).pack(anchor="w")

        # --- 日志区 ---
        frame_log = ttk.LabelFrame(self.root, text="日志", padding=5)
        frame_log.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(frame_log, height=12, state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

        # --- 进度条 ---
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=10, pady=(0, 5))

        # --- iOS 同步区 ---
        frame_ios = ttk.LabelFrame(self.root, text="iOS 日历同步", padding=5)
        frame_ios.pack(fill="x", padx=10, pady=(0, 10))

        btn_row = ttk.Frame(frame_ios)
        btn_row.pack(fill="x")
        self.btn_serve = ttk.Button(btn_row, text="启动同步服务", command=self._on_serve, state="disabled")
        self.btn_serve.pack(side="left", padx=5)
        self.btn_stop_serve = ttk.Button(btn_row, text="停止", command=self._on_stop_serve, state="disabled")
        self.btn_stop_serve.pack(side="left", padx=5)

        self.var_ios_url = tk.StringVar(value="导出 .ics 后可用")
        url_entry = ttk.Entry(frame_ios, textvariable=self.var_ios_url, state="readonly", font=("Consolas", 9))
        url_entry.pack(fill="x", padx=5, pady=(5, 0))

    def _log(self, msg: str):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _on_login(self):
        self.btn_login.config(state="disabled")
        self._log("正在打开浏览器，请完成登录...")
        threading.Thread(target=self._do_login, daemon=True).start()

    def _do_login(self):
        try:
            self.client = EamsClient()
            self.client.login()
            self.root.after(0, lambda: self._log("登录成功！"))
            self.root.after(0, lambda: self.btn_fetch.config(state="normal"))
        except Exception as e:
            self.root.after(0, lambda: self._log(f"登录失败: {e}"))
            self.root.after(0, lambda: self.btn_login.config(state="normal"))

    def _on_fetch(self):
        self.btn_fetch.config(state="disabled")
        threading.Thread(target=self._do_fetch, daemon=True).start()

    def _do_fetch(self):
        try:
            ids = self.client.get_ids()
            semester_id = self.client._semester_id
            self.root.after(0, lambda: self._log(f"学生 ids: {ids}, 学期: {semester_id}"))

            total_weeks = int(self.var_weeks.get())
            self.root.after(0, lambda: self.progress.config(maximum=total_weeks, value=0))

            all_entries: list[CourseEntry] = []
            seen: set[tuple] = set()

            for w in range(1, total_weeks + 1):
                html = self.client.fetch_week(ids, semester_id, w)
                week_entries = parse_activities(html)
                new_count = 0
                for e in week_entries:
                    key = (e.name, e.teacher, e.room, e.day, e.start_slot, e.end_slot)
                    if key not in seen:
                        seen.add(key)
                        all_entries.append(e)
                        new_count += 1
                wk = w
                nc = new_count
                self.root.after(0, lambda wk=wk, nc=nc: (
                    self.progress.config(value=wk),
                    self._log(f"  第 {wk} 周: 新增 {nc} 门") if nc > 0 else None,
                ))

            self.entries = all_entries
            n = len(all_entries)
            self.root.after(0, lambda: self._log(f"共解析到 {n} 门课程"))
            self.root.after(0, lambda: self.btn_export.config(state="normal"))
        except Exception as e:
            self.root.after(0, lambda: self._log(f"抓取失败: {e}"))
            self.root.after(0, lambda: self.btn_fetch.config(state="normal"))

    def _on_export(self):
        if not self.entries:
            messagebox.showwarning("提示", "没有课程数据")
            return

        try:
            semester_start = datetime.strptime(self.var_date.get(), "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD")
            return

        out_dir = filedialog.askdirectory(title="选择导出目录")
        if not out_dir:
            return

        count = 0
        if self.var_ics.get():
            path = os.path.join(out_dir, "schedule.ics")
            generate_ics(self.entries, semester_start, path)
            count += 1
        if self.var_csv.get():
            path = os.path.join(out_dir, "schedule.csv")
            generate_csv(self.entries, path)
            count += 1
        if self.var_wakeup_json.get():
            path = os.path.join(out_dir, "wakeup.json")
            generate_wakeup_json(self.entries, path)
            count += 1
        if self.var_wakeup_csv.get():
            path = os.path.join(out_dir, "wakeup.csv")
            generate_wakeup_csv(self.entries, path)
            count += 1

        self._log(f"已导出 {count} 个文件到 {out_dir}")
        if self.var_ics.get():
            self._ics_path = os.path.join(out_dir, "schedule.ics")
            self.btn_serve.config(state="normal")
        messagebox.showinfo("完成", f"已导出 {count} 个文件到:\n{out_dir}")

    @staticmethod
    def _get_local_ip():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"
        finally:
            s.close()

    def _on_serve(self):
        if not self._ics_path or not os.path.exists(self._ics_path):
            messagebox.showwarning("提示", "请先导出 .ics 文件")
            return

        ics_path = self._ics_path

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(inner_self):
                if inner_self.path in ("/", "/schedule.ics"):
                    with open(ics_path, "rb") as f:
                        data = f.read()
                    inner_self.send_response(200)
                    inner_self.send_header("Content-Type", "text/calendar; charset=utf-8")
                    inner_self.send_header("Content-Length", str(len(data)))
                    inner_self.end_headers()
                    inner_self.wfile.write(data)
                else:
                    inner_self.send_response(404)
                    inner_self.end_headers()

            def log_message(inner_self, fmt, *args):
                self.root.after(0, lambda: self._log(f"  iOS 请求: {args[0]}"))

        try:
            self._ics_server = http.server.HTTPServer(("0.0.0.0", 8888), Handler)
        except OSError:
            messagebox.showerror("错误", "端口 8888 被占用")
            return

        ip = self._get_local_ip()
        url = f"http://{ip}:8888/schedule.ics"
        self.var_ios_url.set(url)
        self._log(f"iOS 同步服务已启动: {url}")
        self._log("  手机 Safari 打开上方链接，确保同一 WiFi")
        self.btn_serve.config(state="disabled")
        self.btn_stop_serve.config(state="normal")

        threading.Thread(target=self._ics_server.serve_forever, daemon=True).start()

    def _on_stop_serve(self):
        if self._ics_server:
            self._ics_server.shutdown()
            self._ics_server = None
        self.var_ios_url.set("已停止")
        self._log("iOS 同步服务已停止")
        self.btn_serve.config(state="normal")
        self.btn_stop_serve.config(state="disabled")

    def run(self):
        self.root.mainloop()
        if self._ics_server:
            self._ics_server.shutdown()
        if self.client:
            self.client.close()


if __name__ == "__main__":
    App().run()
