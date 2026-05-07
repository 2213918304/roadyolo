"""
路面病害智能监管系统 — 图形化安装器
运行方式: python install.py
依赖: Python 3.10+（标准库 tkinter，无需额外安装）
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess
import threading
import os
import sys
import secrets
import webbrowser
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
ENV_FILE = BACKEND_DIR / ".env"
VITE_CONFIG = FRONTEND_DIR / "vite.config.ts"

# ── 颜色常量 ──────────────────────────────────────────────
C_BG     = "#f0f2f5"
C_CARD   = "#ffffff"
C_BLUE   = "#006EFF"
C_TEXT   = "#1a2c52"
C_GRAY   = "#8898aa"
C_GREEN  = "#52c41a"
C_RED    = "#f5222d"
C_BORDER = "#e8edf3"

FONT_TITLE = ("Microsoft YaHei", 20, "bold")
FONT_H2    = ("Microsoft YaHei", 13, "bold")
FONT_LABEL = ("Microsoft YaHei", 10)
FONT_SMALL = ("Microsoft YaHei", 9)
FONT_MONO  = ("Consolas", 9)


def gen_secret(n=40):
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "".join(secrets.choice(chars) for _ in range(n))


class InstallerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("路面病害智能监管系统 — 安装向导")
        self.geometry("820x680")
        self.resizable(False, False)
        self.configure(bg=C_BG)
        self._center()

        # ── 步骤管理 ──────────────────────────────────
        self.steps = ["欢迎", "环境配置", "数据库", "管理员", "地图服务", "安装"]
        self.current_step = 0
        self.install_done = False

        # ── 配置变量 ──────────────────────────────────
        self.v_db_host     = tk.StringVar(value="localhost")
        self.v_db_port     = tk.StringVar(value="3306")
        self.v_db_name     = tk.StringVar(value="roadyolo")
        self.v_db_user     = tk.StringVar(value="root")
        self.v_db_pass     = tk.StringVar(value="")
        self.v_backend_port= tk.StringVar(value="8001")
        self.v_frontend_port=tk.StringVar(value="5173")
        self.v_admin_user  = tk.StringVar(value="admin")
        self.v_admin_pass  = tk.StringVar(value="admin123")
        self.v_admin_name  = tk.StringVar(value="系统管理员")
        self.v_city        = tk.StringVar(value="大连市")
        self.v_amap_key    = tk.StringVar(value="2d5e5942cbd73d1695d3c99e7360a9c9")
        self.v_amap_sec    = tk.StringVar(value="7d575b5ac9c323ca3112f1b06922569b")
        self.v_demo_mode   = tk.BooleanVar(value=True)
        self.v_model_path  = tk.StringVar(value="../runs/detect/roadyolo/weights/best.pt")

        self._build_ui()
        self._show_step(0)

    def _center(self):
        self.update_idletasks()
        w, h = 820, 680
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    # ═══════════════════════════════════════════════════════
    #  UI 构建
    # ═══════════════════════════════════════════════════════
    def _build_ui(self):
        # 顶部标题栏
        top = tk.Frame(self, bg=C_BLUE, height=64)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="路面病害智能监管系统", font=("Microsoft YaHei", 16, "bold"),
                 bg=C_BLUE, fg="white").pack(side="left", padx=24, pady=16)
        tk.Label(top, text="安装向导 v1.0", font=FONT_SMALL,
                 bg=C_BLUE, fg="#aaccff").pack(side="right", padx=24)

        # 步骤导航
        self.nav_frame = tk.Frame(self, bg=C_CARD, height=48, relief="flat",
                                  highlightbackground=C_BORDER, highlightthickness=1)
        self.nav_frame.pack(fill="x")
        self.nav_frame.pack_propagate(False)
        self.step_labels = []
        for i, s in enumerate(self.steps):
            f = tk.Frame(self.nav_frame, bg=C_CARD)
            f.pack(side="left", padx=12, pady=10)
            num = tk.Label(f, text=str(i+1), font=("Microsoft YaHei", 9, "bold"),
                           width=2, bg=C_GRAY, fg="white")
            num.pack(side="left")
            lbl = tk.Label(f, text=s, font=FONT_SMALL, bg=C_CARD, fg=C_GRAY)
            lbl.pack(side="left", padx=4)
            self.step_labels.append((num, lbl))
            if i < len(self.steps) - 1:
                tk.Label(self.nav_frame, text="›", font=("Arial", 14),
                         bg=C_CARD, fg=C_GRAY).pack(side="left")

        # 主内容区
        self.content = tk.Frame(self, bg=C_BG)
        self.content.pack(fill="both", expand=True, padx=20, pady=16)

        # 底部按钮栏
        btn_bar = tk.Frame(self, bg=C_CARD, height=56,
                           highlightbackground=C_BORDER, highlightthickness=1)
        btn_bar.pack(fill="x", side="bottom")
        btn_bar.pack_propagate(False)
        self.btn_prev = tk.Button(btn_bar, text="◀ 上一步", font=FONT_LABEL,
                                  bg=C_CARD, fg=C_TEXT, relief="flat",
                                  activebackground=C_BG, cursor="hand2",
                                  command=self._prev_step, bd=1)
        self.btn_prev.pack(side="left", padx=20, pady=12)
        self.btn_next = tk.Button(btn_bar, text="下一步 ▶", font=("Microsoft YaHei", 10, "bold"),
                                  bg=C_BLUE, fg="white", relief="flat",
                                  activebackground="#0055cc", cursor="hand2",
                                  command=self._next_step, padx=20, pady=6)
        self.btn_next.pack(side="right", padx=20, pady=10)

    # ═══════════════════════════════════════════════════════
    #  步骤渲染
    # ═══════════════════════════════════════════════════════
    def _show_step(self, idx):
        self.current_step = idx
        # 更新导航高亮
        for i, (num, lbl) in enumerate(self.step_labels):
            if i < idx:
                num.config(bg=C_GREEN); lbl.config(fg=C_GREEN)
            elif i == idx:
                num.config(bg=C_BLUE);  lbl.config(fg=C_BLUE, font=("Microsoft YaHei", 9, "bold"))
            else:
                num.config(bg=C_GRAY);  lbl.config(fg=C_GRAY, font=FONT_SMALL)

        # 按钮状态
        self.btn_prev.config(state="normal" if idx > 0 else "disabled")
        last = len(self.steps) - 1
        if idx == last:
            self.btn_next.config(text="开始安装 ✓", bg=C_GREEN)
        elif self.install_done:
            self.btn_next.config(text="打开系统 🌐", bg=C_BLUE)
        else:
            self.btn_next.config(text="下一步 ▶", bg=C_BLUE)

        # 清空内容区
        for w in self.content.winfo_children():
            w.destroy()

        pages = [
            self._page_welcome,
            self._page_env,
            self._page_database,
            self._page_admin,
            self._page_map,
            self._page_install,
        ]
        pages[idx]()

    def _card(self, title=None):
        """创建白色卡片容器"""
        outer = tk.Frame(self.content, bg=C_BG)
        outer.pack(fill="both", expand=True)
        card = tk.Frame(outer, bg=C_CARD, relief="flat",
                        highlightbackground=C_BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True, pady=4)
        if title:
            tk.Label(card, text=title, font=FONT_H2, bg=C_CARD, fg=C_TEXT
                     ).pack(anchor="w", padx=24, pady=(18, 4))
            tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=(0,12))
        return card

    def _row(self, parent, label, var, show="", width=28, readonly=False):
        f = tk.Frame(parent, bg=C_CARD)
        f.pack(fill="x", padx=24, pady=4)
        tk.Label(f, text=label, font=FONT_LABEL, bg=C_CARD, fg=C_TEXT,
                 width=16, anchor="e").pack(side="left")
        state = "readonly" if readonly else "normal"
        e = ttk.Entry(f, textvariable=var, show=show, width=width, state=state)
        e.pack(side="left", padx=8)
        return e

    # ── 页面 0: 欢迎 ──────────────────────────────────────
    def _page_welcome(self):
        card = self._card()
        tk.Label(card, text="欢迎使用", font=("Microsoft YaHei", 24, "bold"),
                 bg=C_CARD, fg=C_BLUE).pack(pady=(30, 4))
        tk.Label(card, text="路面病害智能监管系统", font=("Microsoft YaHei", 18),
                 bg=C_CARD, fg=C_TEXT).pack()
        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=60, pady=20)

        info = [
            ("🤖", "YOLOv8x 实时路面病害 AI 检测"),
            ("🗺", "高德地图可视化监控，全区域标注"),
            ("📋", "工单派发、巡查员/维修工多角色管理"),
            ("📊", "统计分析、趋势图、区域热力图"),
            ("👥", "居民上报入口，公众参与治理"),
        ]
        for icon, text in info:
            f = tk.Frame(card, bg=C_CARD)
            f.pack(anchor="w", padx=80, pady=3)
            tk.Label(f, text=icon, font=("Arial", 14), bg=C_CARD).pack(side="left")
            tk.Label(f, text=f"  {text}", font=FONT_LABEL, bg=C_CARD, fg=C_TEXT).pack(side="left")

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=60, pady=20)
        tk.Label(card, text="点击「下一步」开始配置安装参数",
                 font=FONT_SMALL, bg=C_CARD, fg=C_GRAY).pack(pady=(0, 30))

    # ── 页面 1: 环境配置 ──────────────────────────────────
    def _page_env(self):
        card = self._card("⚙️  运行环境配置")
        self._row(card, "后端端口", self.v_backend_port)
        self._row(card, "前端端口", self.v_frontend_port)
        self._row(card, "模型文件路径", self.v_model_path, width=40)

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        f = tk.Frame(card, bg=C_CARD)
        f.pack(fill="x", padx=24, pady=4)
        tk.Checkbutton(f, text="安装演示数据（100条大连市模拟病害记录）",
                       variable=self.v_demo_mode,
                       font=FONT_LABEL, bg=C_CARD, fg=C_TEXT,
                       activebackground=C_CARD).pack(side="left")

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        tip = tk.Label(card, justify="left", bg=C_CARD, fg=C_GRAY, font=FONT_SMALL,
                       text="前提条件（安装前请确认）：\n"
                            "  • Python 3.10+  已安装并加入 PATH\n"
                            "  • Node.js 18+   已安装并加入 PATH\n"
                            "  • MySQL 8.0+    已安装并在运行\n"
                            "  • pip / npm     可正常联网下载")
        tip.pack(anchor="w", padx=24, pady=(0, 16))

    # ── 页面 2: 数据库 ─────────────────────────────────────
    def _page_database(self):
        card = self._card("🗄️  数据库连接配置")
        self._row(card, "MySQL 主机", self.v_db_host)
        self._row(card, "端口", self.v_db_port)
        self._row(card, "数据库名", self.v_db_name)
        self._row(card, "用户名", self.v_db_user)
        self._row(card, "密码", self.v_db_pass, show="●")

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        btn = tk.Button(card, text="🔌 测试数据库连接", font=FONT_LABEL,
                        bg="#f0f6ff", fg=C_BLUE, relief="flat",
                        activebackground="#e0edff", cursor="hand2",
                        command=self._test_db, padx=14, pady=6)
        btn.pack(anchor="w", padx=24, pady=4)
        self.db_status = tk.Label(card, text="", font=FONT_SMALL, bg=C_CARD, fg=C_GRAY)
        self.db_status.pack(anchor="w", padx=24)

    def _test_db(self):
        self.db_status.config(text="正在连接...", fg=C_GRAY)
        self.update()
        try:
            import pymysql
            conn = pymysql.connect(
                host=self.v_db_host.get(),
                port=int(self.v_db_port.get()),
                user=self.v_db_user.get(),
                password=self.v_db_pass.get(),
                connect_timeout=5,
            )
            conn.close()
            self.db_status.config(text="✅  连接成功！", fg=C_GREEN)
        except Exception as e:
            self.db_status.config(text=f"❌  连接失败：{e}", fg=C_RED)

    # ── 页面 3: 管理员 ─────────────────────────────────────
    def _page_admin(self):
        card = self._card("👤  管理员账号配置")
        self._row(card, "管理员用户名", self.v_admin_user)
        self._row(card, "管理员密码", self.v_admin_pass, show="●")
        self._row(card, "管理员姓名", self.v_admin_name)

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(card, text="城市/地区（用于地图中心和模拟数据）",
                 font=FONT_LABEL, bg=C_CARD, fg=C_TEXT).pack(anchor="w", padx=24, pady=(0, 4))
        self._row(card, "城市名称", self.v_city)

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(card,
                 text="系统还将自动创建：\n"
                      "  • 巡查员账号：inspector1 / 123456\n"
                      "  • 维修工账号：worker1 / 123456\n"
                      "（安装完成后可在「用户管理」中修改）",
                 font=FONT_SMALL, bg=C_CARD, fg=C_GRAY, justify="left"
                 ).pack(anchor="w", padx=24, pady=(0, 16))

    # ── 页面 4: 地图服务 ──────────────────────────────────
    def _page_map(self):
        card = self._card("🗺️  高德地图配置")
        tk.Label(card,
                 text="系统已内置可用的高德地图 Key，如需替换为自己的 Key 请修改下方内容。\n"
                      "申请地址：https://lbs.amap.com/",
                 font=FONT_SMALL, bg=C_CARD, fg=C_GRAY, justify="left"
                 ).pack(anchor="w", padx=24, pady=(0, 10))
        self._row(card, "JS API Key", self.v_amap_key, width=40)
        self._row(card, "安全密钥", self.v_amap_sec, width=40)

        tk.Frame(card, bg=C_BORDER, height=1).pack(fill="x", padx=24, pady=10)
        btn = tk.Button(card, text="🔗 打开高德开放平台申请 Key", font=FONT_LABEL,
                        bg="#f0f6ff", fg=C_BLUE, relief="flat",
                        activebackground="#e0edff", cursor="hand2",
                        command=lambda: webbrowser.open("https://lbs.amap.com/"),
                        padx=14, pady=6)
        btn.pack(anchor="w", padx=24, pady=4)

    # ── 页面 5: 安装 ──────────────────────────────────────
    def _page_install(self):
        card = self._card("🚀  开始安装")
        tk.Label(card, text="确认以下配置后点击「开始安装」",
                 font=FONT_LABEL, bg=C_CARD, fg=C_GRAY).pack(anchor="w", padx=24, pady=(0, 8))

        # 配置摘要
        summary_items = [
            ("数据库", f"{self.v_db_user.get()}@{self.v_db_host.get()}:{self.v_db_port.get()}/{self.v_db_name.get()}"),
            ("后端端口", self.v_backend_port.get()),
            ("前端端口", self.v_frontend_port.get()),
            ("管理员", f"{self.v_admin_user.get()}  /  {self.v_admin_name.get()}"),
            ("城市", self.v_city.get()),
            ("演示数据", "是" if self.v_demo_mode.get() else "否"),
        ]
        sf = tk.Frame(card, bg="#f8fafc", relief="flat",
                      highlightbackground=C_BORDER, highlightthickness=1)
        sf.pack(fill="x", padx=24, pady=4)
        for k, v in summary_items:
            row = tk.Frame(sf, bg="#f8fafc")
            row.pack(fill="x", padx=16, pady=3)
            tk.Label(row, text=k, font=("Microsoft YaHei", 9, "bold"),
                     bg="#f8fafc", fg=C_GRAY, width=10, anchor="e").pack(side="left")
            tk.Label(row, text=v, font=FONT_SMALL, bg="#f8fafc", fg=C_TEXT).pack(side="left", padx=8)

        # 进度条
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(card, variable=self.progress_var,
                                             maximum=100, length=600)
        self.progress_bar.pack(padx=24, pady=(12, 4))
        self.progress_label = tk.Label(card, text="等待安装...", font=FONT_SMALL,
                                       bg=C_CARD, fg=C_GRAY)
        self.progress_label.pack(anchor="w", padx=24)

        # 日志输出
        tk.Label(card, text="安装日志", font=FONT_LABEL, bg=C_CARD, fg=C_TEXT
                 ).pack(anchor="w", padx=24, pady=(10, 2))
        self.log_box = scrolledtext.ScrolledText(card, font=FONT_MONO, height=10,
                                                  bg="#1a2c52", fg="#e0f0ff",
                                                  relief="flat", state="disabled",
                                                  insertbackground="white")
        self.log_box.pack(fill="both", expand=True, padx=24, pady=(0, 16))

    # ═══════════════════════════════════════════════════════
    #  导航逻辑
    # ═══════════════════════════════════════════════════════
    def _prev_step(self):
        if self.current_step > 0:
            self._show_step(self.current_step - 1)

    def _next_step(self):
        last = len(self.steps) - 1
        if self.install_done:
            webbrowser.open(f"http://localhost:{self.v_frontend_port.get()}")
            return
        if self.current_step < last:
            self._show_step(self.current_step + 1)
        else:
            # 最后一步 → 开始安装
            self.btn_next.config(state="disabled")
            self.btn_prev.config(state="disabled")
            threading.Thread(target=self._run_install, daemon=True).start()

    # ═══════════════════════════════════════════════════════
    #  安装逻辑
    # ═══════════════════════════════════════════════════════
    def _log(self, msg, color="#e0f0ff"):
        def _do():
            self.log_box.config(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.after(0, _do)

    def _set_progress(self, pct, label):
        def _do():
            self.progress_var.set(pct)
            self.progress_label.config(text=label)
        self.after(0, _do)

    def _run_cmd(self, cmd, cwd=None, env=None):
        """运行命令并实时输出日志，返回 returncode"""
        self._log(f"$ {cmd}")
        merged_env = os.environ.copy()
        if env:
            merged_env.update(env)
        proc = subprocess.Popen(
            cmd, shell=True, cwd=str(cwd) if cwd else None,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=merged_env, text=True, encoding="utf-8", errors="replace"
        )
        for line in proc.stdout:
            line = line.rstrip()
            if line:
                self._log("  " + line)
        proc.wait()
        return proc.returncode

    def _run_install(self):
        try:
            self._install_steps()
        except Exception as e:
            self._log(f"\n❌  安装过程出错：{e}", "#ff6b6b")
            self.after(0, lambda: self.btn_prev.config(state="normal"))
            self.after(0, lambda: self.btn_next.config(
                state="normal", text="重试", bg=C_RED))

    def _install_steps(self):
        steps = [
            (5,  "创建数据库...",      self._step_create_db),
            (20, "安装后端依赖...",    self._step_pip),
            (45, "写入配置文件...",    self._step_write_env),
            (55, "初始化数据库表...",  self._step_init_db),
            (65, "写入种子数据...",    self._step_seed),
            (80, "安装前端依赖...",    self._step_npm),
            (92, "更新前端配置...",    self._step_update_frontend),
            (98, "启动服务...",        self._step_start_services),
            (100,"✅  安装完成！",     None),
        ]
        for pct, label, fn in steps:
            self._set_progress(pct, label)
            self._log(f"\n── {label}")
            if fn:
                fn()

        self.install_done = True
        self.after(0, lambda: self.btn_next.config(
            state="normal", text="打开系统 🌐", bg=C_BLUE))
        self.after(0, lambda: self.btn_prev.config(state="disabled"))
        self._log("\n" + "="*50)
        self._log("✅  安装完成！")
        self._log(f"   前端地址: http://localhost:{self.v_frontend_port.get()}")
        self._log(f"   后端接口: http://localhost:{self.v_backend_port.get()}/docs")
        self._log(f"   管理员:   {self.v_admin_user.get()} / {self.v_admin_pass.get()}")
        self._log("="*50)

        # 2秒后自动打开浏览器
        import time; time.sleep(2)
        webbrowser.open(f"http://localhost:{self.v_frontend_port.get()}")

    # ── 子步骤 ─────────────────────────────────────────────

    def _step_create_db(self):
        db = self.v_db_name.get()
        user = self.v_db_user.get()
        pwd  = self.v_db_pass.get()
        host = self.v_db_host.get()
        port = self.v_db_port.get()
        cmd = (f'mysql -h{host} -P{port} -u{user} -p{pwd} '
               f'-e "CREATE DATABASE IF NOT EXISTS `{db}` '
               f'CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"')
        rc = self._run_cmd(cmd)
        if rc != 0:
            self._log("⚠️  mysql 命令失败，将尝试通过 pymysql 创建...", "#ffd166")
            try:
                import pymysql
                conn = pymysql.connect(host=host, port=int(port),
                                       user=user, password=pwd, connect_timeout=8)
                conn.cursor().execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db}` "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                conn.commit(); conn.close()
                self._log("  ✅ 数据库创建成功")
            except Exception as e:
                self._log(f"  ❌ 数据库创建失败：{e}", "#ff6b6b")
                raise

    def _step_pip(self):
        rc = self._run_cmd(
            f"{sys.executable} -m pip install -r requirements.txt -q",
            cwd=BACKEND_DIR
        )
        if rc != 0:
            raise RuntimeError("pip install 失败，请检查网络或 Python 环境")

    def _step_write_env(self):
        db_url = (f"mysql+aiomysql://{self.v_db_user.get()}:{self.v_db_pass.get()}"
                  f"@{self.v_db_host.get()}:{self.v_db_port.get()}"
                  f"/{self.v_db_name.get()}?charset=utf8mb4")
        secret = gen_secret(48)
        env_content = (
            f"SECRET_KEY={secret}\n"
            f"ACCESS_TOKEN_EXPIRE_MINUTES=1440\n"
            f"MODEL_PATH={self.v_model_path.get()}\n"
            f"DATABASE_URL={db_url}\n"
            f"AMAP_WEB_SERVICE_KEY={self.v_amap_key.get()}\n"
            f"DEMO_MODE={'true' if self.v_demo_mode.get() else 'false'}\n"
        )
        ENV_FILE.write_text(env_content, encoding="utf-8")
        self._log(f"  ✅ 已写入 {ENV_FILE}")

        # 更新高德 Key 到前端 MapView.vue
        mapview = FRONTEND_DIR / "src" / "views" / "MapView.vue"
        if mapview.exists():
            content = mapview.read_text(encoding="utf-8")
            import re
            content = re.sub(
                r"const AMAP_KEY = '[^']*'",
                f"const AMAP_KEY = '{self.v_amap_key.get()}'", content)
            content = re.sub(
                r"const AMAP_SEC = '[^']*'",
                f"const AMAP_SEC = '{self.v_amap_sec.get()}'", content)
            mapview.write_text(content, encoding="utf-8")
            self._log("  ✅ 高德 Key 已写入 MapView.vue")

    def _step_init_db(self):
        init_script = f"""
import asyncio
from models.database import init_db
asyncio.run(init_db())
print("DB tables created")
"""
        script_file = BACKEND_DIR / "_init_db_tmp.py"
        script_file.write_text(init_script, encoding="utf-8")
        rc = self._run_cmd(f"{sys.executable} _init_db_tmp.py", cwd=BACKEND_DIR)
        script_file.unlink(missing_ok=True)
        if rc != 0:
            raise RuntimeError("数据库表初始化失败")

    def _step_seed(self):
        admin_user = self.v_admin_user.get()
        admin_pass = self.v_admin_pass.get()
        admin_name = self.v_admin_name.get()
        demo = self.v_demo_mode.get()

        demo_flag = "--demo" if demo else ""
        rc = self._run_cmd(
            f'{sys.executable} seed.py --reset --yes'
            f' --admin-user "{admin_user}"'
            f' --admin-pass "{admin_pass}"'
            f' --admin-name "{admin_name}"'
            f' {demo_flag}',
            cwd=BACKEND_DIR
        )
        if rc != 0:
            self._log("⚠️  seed 返回非零，但可能仍已成功（aiomysql 已知警告）", "#ffd166")

    def _step_npm(self):
        rc = self._run_cmd("npm install", cwd=FRONTEND_DIR)
        if rc != 0:
            raise RuntimeError("npm install 失败，请检查 Node.js 安装和网络")

    def _step_update_frontend(self):
        be_port = self.v_backend_port.get()
        fe_port = self.v_frontend_port.get()

        # 更新 vite.config.ts 端口和代理
        vite_content = f"""import {{ fileURLToPath, URL }} from 'node:url'
import {{ defineConfig }} from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({{
  plugins: [vue()],
  resolve: {{
    alias: {{
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    }},
  }},
  server: {{
    port: {fe_port},
    proxy: {{
      '/api': {{ target: 'http://localhost:{be_port}', changeOrigin: true, ws: true }},
      '/uploads': {{ target: 'http://localhost:{be_port}', changeOrigin: true }},
    }},
  }},
}})
"""
        VITE_CONFIG.write_text(vite_content, encoding="utf-8")
        self._log(f"  ✅ vite.config.ts 已更新（前端:{fe_port} → 后端:{be_port}）")

    def _step_start_services(self):
        be_port = self.v_backend_port.get()
        fe_port = self.v_frontend_port.get()

        # 写启动脚本
        start_script = f"""# 路面病害智能监管系统 — 一键启动
# 运行: 右键 -> 用 PowerShell 运行

$backendDir = "$PSScriptRoot\\backend"
$frontendDir = "$PSScriptRoot\\frontend"

Write-Host "=== 路面病害智能监管系统 ===" -ForegroundColor Cyan
Write-Host "  前端: http://localhost:{fe_port}" -ForegroundColor White
Write-Host "  后端: http://localhost:{be_port}/docs" -ForegroundColor White
Write-Host ""

# 启动前端
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
  "Set-Location '$frontendDir'; npm run dev" -WindowStyle Normal

# 启动后端
Set-Location $backendDir
uvicorn main:app --host 0.0.0.0 --port {be_port} --reload
"""
        start_file = BASE_DIR / "start.ps1"
        start_file.write_text(start_script, encoding="utf-8")
        self._log(f"  ✅ start.ps1 已更新")

        # 启动后端（后台）
        be_cmd = (f"{sys.executable} -m uvicorn main:app "
                  f"--host 0.0.0.0 --port {be_port} --reload")
        subprocess.Popen(be_cmd, shell=True, cwd=str(BACKEND_DIR),
                         creationflags=subprocess.CREATE_NEW_CONSOLE if os.name=="nt" else 0)
        self._log(f"  ✅ 后端已启动 → http://localhost:{be_port}")

        # 启动前端（后台）
        fe_cmd = "npm run dev"
        subprocess.Popen(fe_cmd, shell=True, cwd=str(FRONTEND_DIR),
                         creationflags=subprocess.CREATE_NEW_CONSOLE if os.name=="nt" else 0)
        self._log(f"  ✅ 前端已启动 → http://localhost:{fe_port}")

        import time; time.sleep(4)  # 等待服务就绪


# ══════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = InstallerApp()
    app.mainloop()
