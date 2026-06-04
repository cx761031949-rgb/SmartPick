"""
结果展示窗口 — 非模态浮动窗口
支持滚动、复制、朗读、收藏、删除
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
import threading

from config import config
from core.tts import TTSEngine
from storage.db import Database


class ResultWindow:
    """AI 处理结果展示窗口"""

    THEMES = {
        "light": {
            "bg": "#FFFFFF",
            "fg": "#1A1A2E",
            "accent": "#4A6CF7",
            "border": "#E2E8F0",
            "text_secondary": "#64748B",
            "input_bg": "#F8FAFC",
            "success": "#10B981",
            "warning": "#F59E0B",
        },
        "dark": {
            "bg": "#1E1E2E",
            "fg": "#E2E8F0",
            "accent": "#6C8CFF",
            "border": "#3A3A4E",
            "text_secondary": "#94A3B8",
            "input_bg": "#2A2A3E",
            "success": "#34D399",
            "warning": "#FBBF24",
        },
    }

    def __init__(self):
        self._window: Optional[tk.Toplevel] = None
        self._text_widget: Optional[tk.Text] = None
        self._record_id: Optional[int] = None
        self._is_favorite: bool = False
        self._is_vocabulary: bool = False
        self._current_text: str = ""
        self._tts = TTSEngine()

    def show(
        self,
        original: str,
        result: str,
        action: str,
        record_id: Optional[int] = None,
    ):
        """
        显示结果窗口
        :param original: 原始文本
        :param result: 处理结果
        :param action: 操作类型
        :param record_id: 数据库记录 ID
        """
        if self._window and self._window.winfo_exists():
            self._window.destroy()

        self._record_id = record_id
        self._current_text = result

        theme_name = self._get_theme()
        theme = self.THEMES.get(theme_name, self.THEMES["light"])

        # 操作标题映射
        action_titles = {
            "explain": "代码解释",
            "translate": "翻译结果",
            "polish": "润色结果",
            "ocr": "OCR 识别",
            "search": "搜索结果",
            "vocabulary": "已添加到生词本",
        }
        title = action_titles.get(action, f"处理结果 - {action}")

        # 创建窗口
        self._window = tk.Toplevel()
        self._window.title(f"SmartPick - {title}")
        self._window.configure(bg=theme["bg"])

        # 窗口大小
        w = config.get("ui.result_width", 600)
        h = config.get("ui.result_height", 400)
        self._window.geometry(f"{w}x{h}")

        # 居中显示
        self._window.update_idletasks()
        sw = self._window.winfo_screenwidth()
        sh = self._window.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self._window.geometry(f"+{x}+{y}")

        self._window.minsize(400, 300)

        # ---- 构建 UI ----
        # 顶部标题栏
        title_frame = tk.Frame(self._window, bg=theme["accent"], height=40)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame, text=f"  {title}",
            font=("Microsoft YaHei", 11, "bold"),
            fg="white", bg=theme["accent"],
            anchor="w",
        )
        title_label.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12)

        # Token 统计标签（初始隐藏）
        self._token_label = tk.Label(
            title_frame, text="",
            font=("Consolas", 9),
            fg="white", bg=theme["accent"],
        )
        self._token_label.pack(side=tk.LEFT, padx=(0, 12))

        # 关闭按钮
        close_btn = tk.Label(
            title_frame, text="✕",
            font=("Microsoft YaHei", 14),
            fg="white", bg=theme["accent"], cursor="hand2",
        )
        close_btn.pack(side=tk.RIGHT, padx=12)
        close_btn.bind("<Button-1>", lambda e: self._window.destroy())

        # 结果文本区域
        text_frame = tk.Frame(self._window, bg=theme["bg"])
        text_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self._text_widget = tk.Text(
            text_frame,
            wrap=tk.WORD,
            font=("Microsoft YaHei", 11),
            fg=theme["fg"],
            bg=theme["bg"],
            relief=tk.FLAT,
            padx=16,
            pady=12,
            spacing2=4,
            spacing3=4,
        )
        self._text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 滚动条
        scrollbar = ttk.Scrollbar(text_frame, command=self._text_widget.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._text_widget.configure(yscrollcommand=scrollbar.set)

        # 插入结果文本
        self._text_widget.insert("1.0", result)
        self._text_widget.configure(state=tk.DISABLED)

        # ---- 底部操作栏 ----
        toolbar = tk.Frame(self._window, bg=theme["input_bg"], height=44)
        toolbar.pack(fill=tk.X, side=tk.BOTTOM)
        toolbar.pack_propagate(False)

        # 按钮样式
        btn_style = {
            "font": ("Microsoft YaHei", 10),
            "bg": theme["input_bg"],
            "fg": theme["fg"],
            "bd": 0,
            "cursor": "hand2",
            "padx": 12,
            "pady": 6,
            "activebackground": theme["hover"] if "hover" in theme else theme["input_bg"],
        }

        # 复制按钮
        copy_btn = tk.Label(toolbar, text="📋 复制", **btn_style)
        copy_btn.pack(side=tk.LEFT, padx=(12, 4))
        copy_btn.bind("<Button-1>", lambda e: self._copy_result())

        # 朗读按钮
        speak_btn = tk.Label(toolbar, text="🔊 朗读", **btn_style)
        speak_btn.pack(side=tk.LEFT, padx=4)
        speak_btn.bind("<Button-1>", lambda e: self._speak_result())

        # 收藏按钮
        self._fav_btn = tk.Label(toolbar, text="⭐ 收藏", **btn_style)
        self._fav_btn.pack(side=tk.LEFT, padx=4)
        self._fav_btn.bind("<Button-1>", lambda e: self._toggle_favorite())

        # 生词本按钮
        self._vocab_btn = tk.Label(toolbar, text="📖 生词本", **btn_style)
        self._vocab_btn.pack(side=tk.LEFT, padx=4)
        self._vocab_btn.bind("<Button-1>", lambda e: self._toggle_vocabulary())

        # 删除按钮
        del_btn = tk.Label(toolbar, text="🗑 删除", **btn_style)
        del_btn.pack(side=tk.RIGHT, padx=(4, 12))
        del_btn.bind("<Button-1>", lambda e: self._delete_record())

        # 快捷键绑定
        self._window.bind("<Control-c>", lambda e: self._copy_result())
        self._window.bind("<Escape>", lambda e: self._window.destroy())

        self._window.focus_force()

    def _copy_result(self):
        """复制结果到剪贴板"""
        import pyperclip
        pyperclip.copy(self._current_text)
        self._flash_message("已复制 ✓")

    def _speak_result(self):
        """朗读结果"""
        if self._tts.is_speaking:
            self._tts.stop()
            self._flash_message("已停止朗读")
        else:
            self._tts.speak(self._current_text)
            self._flash_message("正在朗读...")

    def _toggle_favorite(self):
        """切换收藏状态"""
        if self._record_id is None:
            return
        db = Database()
        db.toggle_favorite(self._record_id)
        self._is_favorite = not self._is_favorite
        self._fav_btn.configure(
            text="⭐ 已收藏" if self._is_favorite else "☆ 收藏"
        )
        self._flash_message("已收藏" if self._is_favorite else "已取消收藏")

    def _toggle_vocabulary(self):
        """切换生词本状态"""
        if self._record_id is None:
            return
        db = Database()
        db.toggle_vocabulary(self._record_id)
        self._is_vocabulary = not self._is_vocabulary
        self._vocab_btn.configure(
            text="📖 已加入" if self._is_vocabulary else "📖 生词本"
        )
        self._flash_message("已加入生词本" if self._is_vocabulary else "已移出生词本")

    def _delete_record(self):
        """删除记录"""
        if self._record_id is None:
            return
        theme = self._get_theme()

        if messagebox.askyesno("确认删除", "确定要删除这条记录吗？"):
            db = Database()
            db.delete_record(self._record_id)
            self._flash_message("已删除")
            self._window.after(800, self._window.destroy)

    def _flash_message(self, msg: str):
        """在状态栏显示短暂消息"""
        if not self._window:
            return
        # 简单实现：在窗口标题显示
        old_title = self._window.title()
        self._window.title(f"{old_title} — {msg}")
        self._window.after(2000, lambda: self._window.title(old_title))

    def update_content(self, new_text: str):
        """追加/更新内容（用于流式输出）"""
        if self._text_widget and self._window and self._window.winfo_exists():
            self._text_widget.configure(state=tk.NORMAL)
            self._text_widget.delete("1.0", tk.END)
            self._text_widget.insert("1.0", new_text)
            self._text_widget.configure(state=tk.DISABLED)
            self._current_text = new_text

    def show_token_usage(self, prompt_tokens: int, completion_tokens: int, total_tokens: int):
        """更新标题栏中间的 Token 消耗统计"""
        if not self._token_label or not self._window or not self._window.winfo_exists():
            return
        cost_est = (prompt_tokens * 0.14 + completion_tokens * 0.28) / 1_000_000
        self._token_label.configure(
            text=f"输入 {prompt_tokens} + 输出 {completion_tokens} = {total_tokens} tokens ≈ ¥{cost_est:.4f}"
        )

    def _get_theme(self) -> str:
        theme = config.get("ui.theme", "system")
        if theme == "system":
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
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
