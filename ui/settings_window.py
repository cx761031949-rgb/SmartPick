"""
设置窗口 — API 配置、快捷键、语言偏好、主题
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional

from config import config
from services.llm_client import LLMClient


class SettingsWindow:
    """SmartPick 设置窗口"""

    THEMES = {
        "light": {"bg": "#F8FAFC", "fg": "#1A1A2E", "accent": "#4A6CF7",
                   "input_bg": "#FFFFFF", "border": "#E2E8F0",
                   "text_secondary": "#64748B"},
        "dark": {"bg": "#1E1E2E", "fg": "#E2E8F0", "accent": "#6C8CFF",
                  "input_bg": "#2A2A3E", "border": "#3A3A4E",
                  "text_secondary": "#94A3B8"},
    }

    def __init__(self):
        self._window: Optional[tk.Toplevel] = None
        self._entries: dict = {}

    def show(self):
        """显示设置窗口"""
        if self._window and self._window.winfo_exists():
            self._window.lift()
            self._window.focus_force()
            return

        theme_name = self._get_theme()
        theme = self.THEMES.get(theme_name, self.THEMES["light"])

        self._window = tk.Toplevel()
        self._window.title("SmartPick 设置")
        self._window.configure(bg=theme["bg"])
        self._window.geometry("520x620")
        self._window.minsize(480, 520)

        # 居中
        self._window.update_idletasks()
        sw, sh = self._window.winfo_screenwidth(), self._window.winfo_screenheight()
        w, h = 520, 620
        self._window.geometry(f"+{(sw-w)//2}+{(sh-h)//2}")

        # Notebook 标签页
        notebook = ttk.Notebook(self._window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self._create_api_tab(notebook, theme)
        self._create_shortcut_tab(notebook, theme)
        self._create_appearance_tab(notebook, theme)
        self._create_about_tab(notebook, theme)

        # 底部按钮
        btn_frame = tk.Frame(self._window, bg=theme["bg"])
        btn_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        save_btn = tk.Label(
            btn_frame, text="保存设置",
            font=("Microsoft YaHei", 10, "bold"),
            bg=theme["accent"], fg="white",
            padx=20, pady=8, cursor="hand2",
        )
        save_btn.pack(side=tk.RIGHT)
        save_btn.bind("<Button-1>", lambda e: self._save_settings())

        self._test_btn = tk.Label(
            btn_frame, text="测试连接",
            font=("Microsoft YaHei", 10),
            bg=theme["input_bg"], fg=theme["fg"],
            padx=16, pady=8, cursor="hand2",
        )
        self._test_btn.pack(side=tk.RIGHT, padx=(0, 8))
        self._test_btn.bind("<Button-1>", lambda e: self._test_connection())

    # ---- API 配置 ----

    def _create_api_tab(self, notebook, theme):
        frame = tk.Frame(notebook, bg=theme["bg"], padx=20, pady=16)
        notebook.add(frame, text=" API 配置 ")

        ttk.Label(frame, text="支持 OpenAI / DeepSeek / 通义千问 等兼容 API",
                  background=theme["bg"], foreground=theme.get("text_secondary", "#888"),
                  font=("Microsoft YaHei", 9)).pack(anchor="w", pady=(0, 12))

        fields = [
            ("API Key:", "api_key", None, "• 留空则跳过 AI 功能"),
            ("Base URL:", "base_url", None, "• DeepSeek: https://api.deepseek.com/v1"),
            ("模型名称:", "model", None, "• 如 gpt-4o-mini / deepseek-chat"),
            ("最大 Token:", "max_tokens", "number", ""),
            ("超时(秒):", "timeout", "number", "• 网络慢可调大，如 60"),
        ]

        for label_text, key, vtype, hint in fields:
            row = tk.Frame(frame, bg=theme["bg"])
            row.pack(fill=tk.X, pady=4)

            tk.Label(row, text=label_text, width=14, anchor="e",
                     font=("Microsoft YaHei", 10), fg=theme["fg"],
                     bg=theme["bg"]).pack(side=tk.LEFT, padx=(0, 8))

            show_char = "*" if key == "api_key" else None
            entry = tk.Entry(row, font=("Consolas", 10), bg=theme["input_bg"],
                             fg=theme["fg"], relief=tk.SOLID, bd=1,
                             show=show_char)
            val = config.get(f"api.{key}", "")
            entry.insert(0, str(val))
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self._entries[f"api.{key}"] = entry

            if hint:
                tk.Label(frame, text=hint, font=("Microsoft YaHei", 8),
                         fg=theme.get("text_secondary", "#888"),
                         bg=theme["bg"]).pack(anchor="w", padx=(100, 0), pady=(0, 2))

        # 代码解释详细程度
        tk.Label(frame, text="代码解释:", font=("Microsoft YaHei", 10, "bold"),
                 fg=theme["fg"], bg=theme["bg"]).pack(anchor="w", pady=(16, 4))

        level_var = tk.StringVar(value=config.get("api.explain_level", "detailed"))
        levels = [
            ("简洁  — 概述核心功能，速度快 token 省", "simple"),
            ("标准  — 分段解释关键逻辑", "standard"),
            ("详细  — 逐行逐词拆解，适合新手学习", "detailed"),
        ]
        for text, value in levels:
            tk.Radiobutton(
                frame, text=text, variable=level_var, value=value,
                font=("Microsoft YaHei", 9), bg=theme["bg"],
                fg=theme["fg"], selectcolor=theme["bg"],
            ).pack(anchor="w", padx=(20, 0), pady=1)
        self._entries["api.explain_level"] = level_var

    # ---- 快捷键 ----

    def _create_shortcut_tab(self, notebook, theme):
        frame = tk.Frame(notebook, bg=theme["bg"], padx=20, pady=16)
        notebook.add(frame, text=" 快捷键 ")

        ttk.Label(frame, text="两种触发方式可同时开启",
                  background=theme["bg"], foreground=theme.get("text_secondary", "#888"),
                  font=("Microsoft YaHei", 9)).pack(anchor="w", pady=(0, 12))

        # 方式一：全局快捷键
        tk.Label(frame, text="方式一：全局快捷键",
                 font=("Microsoft YaHei", 10, "bold"), fg=theme["fg"],
                 bg=theme["bg"]).pack(anchor="w", pady=(0, 4))

        enabled_var = tk.BooleanVar(value=config.get("hotkey.enabled", True))
        cb = tk.Checkbutton(
            frame, text="启用快捷键（选中文字后按下触发）",
            variable=enabled_var,
            font=("Microsoft YaHei", 10), bg=theme["bg"],
            fg=theme["fg"], selectcolor=theme["bg"],
        )
        cb.pack(anchor="w")
        self._entries["hotkey.enabled"] = enabled_var

        row = tk.Frame(frame, bg=theme["bg"])
        row.pack(fill=tk.X, pady=4, padx=(20, 0))
        tk.Label(row, text="组合键:", font=("Microsoft YaHei", 10),
                 fg=theme["fg"], bg=theme["bg"]).pack(side=tk.LEFT)

        modifiers = config.get("hotkey.modifiers", ["ctrl", "shift"])
        key = config.get("hotkey.key", "q")
        shortcut_text = "+".join(m.upper() for m in modifiers) + f"+{key.upper()}"
        entry = tk.Entry(row, font=("Consolas", 10), bg=theme["input_bg"],
                         fg=theme["fg"], relief=tk.SOLID, bd=1, width=18)
        entry.insert(0, shortcut_text)
        entry.pack(side=tk.LEFT)
        self._entries["hotkey.shortcut"] = entry

        # 方式二：Ctrl+右键
        tk.Label(frame, text="方式二：鼠标触发",
                 font=("Microsoft YaHei", 10, "bold"), fg=theme["fg"],
                 bg=theme["bg"]).pack(anchor="w", pady=(16, 4))

        rc_var = tk.BooleanVar(value=config.get("hotkey.right_click_enabled", True))
        cb2 = tk.Checkbutton(
            frame, text="启用 Ctrl+右键触发（按住 Ctrl 再右键，不影响普通右键）",
            variable=rc_var,
            font=("Microsoft YaHei", 10), bg=theme["bg"],
            fg=theme["fg"], selectcolor=theme["bg"],
        )
        cb2.pack(anchor="w")
        self._entries["hotkey.right_click_enabled"] = rc_var

        # 翻译设置
        tk.Label(frame, text="翻译偏好",
                 font=("Microsoft YaHei", 10, "bold"), fg=theme["fg"],
                 bg=theme["bg"]).pack(anchor="w", pady=(16, 4))

        lang_var = tk.StringVar(value=config.get("translation.target_lang", "auto"))
        langs = [
            ("自动检测 (中文 ↔ 英文)", "auto"),
            ("总是译成中文", "chinese"),
            ("总是译成英文", "english"),
            ("日文", "japanese"),
            ("韩文", "korean"),
        ]
        for text, value in langs:
            rb = tk.Radiobutton(
                frame, text=text, variable=lang_var, value=value,
                font=("Microsoft YaHei", 9), bg=theme["bg"],
                fg=theme["fg"], selectcolor=theme["bg"],
            )
            rb.pack(anchor="w", padx=(20, 0))
        self._entries["translation.target_lang"] = lang_var

    # ---- 外观 ----

    def _create_appearance_tab(self, notebook, theme):
        frame = tk.Frame(notebook, bg=theme["bg"], padx=20, pady=16)
        notebook.add(frame, text=" 外观 ")

        tk.Label(frame, text="主题模式:", font=("Microsoft YaHei", 10, "bold"),
                 fg=theme["fg"], bg=theme["bg"]).pack(anchor="w", pady=(0, 8))

        theme_var = tk.StringVar(value=config.get("ui.theme", "system"))
        for text, value in [("跟随系统", "system"), ("浅色模式", "light"), ("深色模式", "dark")]:
            tk.Radiobutton(
                frame, text=text, variable=theme_var, value=value,
                font=("Microsoft YaHei", 10), bg=theme["bg"],
                fg=theme["fg"], selectcolor=theme["bg"],
            ).pack(anchor="w", padx=(20, 0), pady=2)
        self._entries["ui.theme"] = theme_var

        tk.Label(frame, text="字体大小:", font=("Microsoft YaHei", 10, "bold"),
                 fg=theme["fg"], bg=theme["bg"]).pack(anchor="w", pady=(16, 4))

        size_var = tk.IntVar(value=config.get("ui.font_size", 12))
        scale = tk.Scale(frame, from_=8, to=20, orient=tk.HORIZONTAL,
                         variable=size_var, bg=theme["bg"], fg=theme["fg"],
                         highlightthickness=0, troughcolor=theme["input_bg"])
        scale.pack(fill=tk.X)
        self._entries["ui.font_size"] = size_var

        tk.Label(frame, text="朗读语速:", font=("Microsoft YaHei", 10, "bold"),
                 fg=theme["fg"], bg=theme["bg"]).pack(anchor="w", pady=(16, 4))

        rate_var = tk.IntVar(value=config.get("tts.rate", 180))
        scale2 = tk.Scale(frame, from_=100, to=300, orient=tk.HORIZONTAL,
                          variable=rate_var, bg=theme["bg"], fg=theme["fg"],
                          highlightthickness=0, troughcolor=theme["input_bg"])
        scale2.pack(fill=tk.X)
        self._entries["tts.rate"] = rate_var

    # ---- 关于 ----

    def _create_about_tab(self, notebook, theme):
        frame = tk.Frame(notebook, bg=theme["bg"], padx=20, pady=16)
        notebook.add(frame, text=" 关于 ")

        tk.Label(frame, text="SmartPick", font=("Microsoft YaHei", 18, "bold"),
                 fg=theme["accent"], bg=theme["bg"]).pack(pady=(20, 8))
        tk.Label(frame, text="Windows 11 智能桌面助手", font=("Microsoft YaHei", 11),
                 fg=theme["fg"], bg=theme["bg"]).pack(pady=(0, 4))
        tk.Label(frame, text="v1.1.0", font=("Consolas", 10),
                 fg=theme.get("text_secondary", "#888"), bg=theme["bg"]).pack(pady=(0, 20))

        info = (
            "功能：\n"
            "• Ctrl+Shift+Q 或 Ctrl+右键 划词触发\n"
            "• AI 解释 / 翻译 / 润色 / 搜索\n"
            "• 截图 OCR 文字识别\n"
            "• 支持 OpenAI / DeepSeek / 通义千问\n"
            "• 历史记录与生词本"
        )
        tk.Label(frame, text=info, font=("Microsoft YaHei", 9),
                 fg=theme["fg"], bg=theme["bg"], justify=tk.LEFT).pack(anchor="w")

        tk.Label(frame, text="\nBuilt with Python + tkinter + pynput",
                 font=("Consolas", 8), fg=theme.get("text_secondary", "#888"),
                 bg=theme["bg"]).pack(side=tk.BOTTOM, pady=10)

    # ---- 保存 ----

    def _save_settings(self):
        for key, entry in self._entries.items():
            if key.startswith("api.") and isinstance(entry, tk.Entry):
                val = entry.get()
                if key in ("api.max_tokens", "api.timeout"):
                    try:
                        val = int(val)
                    except ValueError:
                        continue
                config.set(key, val)

        # 保存 StringVar / BooleanVar 类型的配置
        for str_key in ("api.explain_level",):
            if str_key in self._entries:
                config.set(str_key, self._entries[str_key].get())

        for bool_key in ("hotkey.enabled", "hotkey.right_click_enabled"):
            if bool_key in self._entries:
                config.set(bool_key, self._entries[bool_key].get())

        if "hotkey.shortcut" in self._entries:
            shortcut = self._entries["hotkey.shortcut"].get().lower().replace(" ", "")
            parts = shortcut.split("+")
            if len(parts) >= 2:
                config.set("hotkey.key", parts[-1])
                config.set("hotkey.modifiers", [p for p in parts[:-1] if p in ("ctrl", "shift", "alt")])

        if "translation.target_lang" in self._entries:
            config.set("translation.target_lang", self._entries["translation.target_lang"].get())

        for ui_key in ("ui.theme", "ui.font_size", "tts.rate"):
            if ui_key in self._entries:
                config.set(ui_key, self._entries[ui_key].get())

        messagebox.showinfo("保存成功", "设置已保存，部分更改需重启生效。")

    # ---- API 测试（后台线程，不卡 UI）----

    def _test_connection(self):
        """异步测试 API 连接"""
        # 先保存当前 API 设置
        for key, entry in self._entries.items():
            if key.startswith("api.") and isinstance(entry, tk.Entry):
                val = entry.get()
                if key in ("api.max_tokens", "api.timeout"):
                    try:
                        val = int(val)
                    except ValueError:
                        continue
                config.set(key, val)

        # 显示加载状态
        self._test_btn.configure(text="测试中...", state=tk.DISABLED)

        def on_result(message: str):
            """测试完成回调（在主线程中执行）"""
            self._window.after(0, lambda: self._show_test_result(message))

        client = LLMClient()
        client.test_connection_async(on_result)

    def _show_test_result(self, message: str):
        """在主线程显示测试结果"""
        self._test_btn.configure(text="测试连接", state=tk.NORMAL)
        if "成功" in message:
            messagebox.showinfo("连接测试", message)
        else:
            messagebox.showwarning("连接测试", message)

    # ----

    def _get_theme(self) -> str:
        theme = config.get("ui.theme", "system")
        if theme == "system":
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                )
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return "dark" if value == 0 else "light"
            except Exception:
                return "light"
        return theme

    def close(self):
        if self._window:
            try:
                self._window.destroy()
            except Exception:
                pass
            self._window = None
