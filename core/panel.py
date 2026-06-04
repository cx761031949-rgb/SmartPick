"""
快捷操作面板 — 无边框 tkinter 窗口
在鼠标位置弹出，包含各功能按钮
"""
import tkinter as tk
import threading
from typing import Callable, Optional

from config import config


# 主题配色
THEMES = {
    "light": {
        "bg": "#FFFFFF",
        "fg": "#1A1A2E",
        "accent": "#4A6CF7",
        "hover": "#F0F4FF",
        "border": "#E2E8F0",
        "shadow": "#00000015",
        "text_secondary": "#64748B",
    },
    "dark": {
        "bg": "#1E1E2E",
        "fg": "#E2E8F0",
        "accent": "#6C8CFF",
        "hover": "#2A2A3E",
        "border": "#3A3A4E",
        "shadow": "#00000040",
        "text_secondary": "#94A3B8",
    },
}

ACTIONS = [
    {"id": "explain", "label": "解释代码", "icon": "🔍", "desc": "AI 解释选中内容"},
    {"id": "translate", "label": "翻译", "icon": "🌐", "desc": "自动检测并翻译"},
    {"id": "polish", "label": "润色", "icon": "✨", "desc": "AI 优化表达"},
    {"id": "search", "label": "搜索", "icon": "🔗", "desc": "浏览器搜索"},
    {"id": "vocabulary", "label": "生词本", "icon": "⭐", "desc": "添加到摘抄本"},
    {"id": "ocr", "label": "截图识别", "icon": "📷", "desc": "OCR 文字提取"},
]


class QuickPanel:
    """右键弹出快捷面板"""

    def __init__(self):
        self._window: Optional[tk.Toplevel] = None
        self._selected_text: str = ""
        self._on_action: Optional[Callable[[str, str], None]] = None
        self._plugin_callbacks: list = []

    def show(
        self,
        text: str,
        x: Optional[int] = None,
        y: Optional[int] = None,
        on_action: Optional[Callable[[str, str], None]] = None,
    ):
        """
        显示面板
        :param text: 选中的文本
        :param x, y: 显示位置坐标（屏幕坐标）
        :param on_action: 点击操作的回调 (action_id, text)
        """
        # 如果已有窗口，先关闭
        self.hide()

        self._selected_text = text
        self._on_action = on_action

        # 获取主题
        theme_name = self._get_theme()
        theme = THEMES.get(theme_name, THEMES["light"])

        # 创建无边框窗口
        self._window = tk.Toplevel()
        self._window.overrideredirect(True)
        self._window.attributes("-topmost", True)

        # 圆角 + 阴影效果
        self._window.configure(bg=theme["border"])

        # 主容器
        container = tk.Frame(
            self._window,
            bg=theme["bg"],
            padx=2,
            pady=2,
        )
        container.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        # 标题栏
        title_frame = tk.Frame(container, bg=theme["bg"])
        title_frame.pack(fill=tk.X, padx=12, pady=(10, 4))

        # 截断显示选中文本
        preview = text[:50] + ("..." if len(text) > 50 else "")
        title_label = tk.Label(
            title_frame,
            text=f"已选中: \"{preview}\"",
            font=("Microsoft YaHei", 9),
            fg=theme["text_secondary"],
            bg=theme["bg"],
            anchor="w",
        )
        title_label.pack(side=tk.LEFT)

        # 分隔线
        sep = tk.Frame(container, bg=theme["border"], height=1)
        sep.pack(fill=tk.X, padx=12, pady=(4, 2))

        # 功能按钮列表
        for action in ACTIONS:
            self._create_action_button(container, action, theme)

        # 加载插件按钮
        for plugin in self._plugin_callbacks:
            self._create_plugin_button(container, plugin, theme)

        # 计算位置
        panel_w = config.get("ui.panel_width", 280)
        panel_h = len(ACTIONS) * 44 + 90
        pos_x, pos_y = self._calc_position(x, y, panel_w, panel_h)

        # 设置窗口大小和位置
        self._window.geometry(f"{panel_w}x{panel_h}+{pos_x}+{pos_y}")

        # 绑定焦点丢失事件
        self._window.bind("<FocusOut>", self._on_focus_out)
        self._window.bind("<Escape>", lambda e: self.hide())

        # 显示
        self._window.focus_force()
        self._window.update()

    def _create_action_button(self, parent, action: dict, theme: dict):
        """创建功能按钮"""
        btn_frame = tk.Frame(parent, bg=theme["bg"], cursor="hand2")

        def on_enter(e):
            btn_frame.configure(bg=theme["hover"])
            for child in btn_frame.winfo_children():
                try:
                    child.configure(bg=theme["hover"])
                except Exception:
                    pass

        def on_leave(e):
            btn_frame.configure(bg=theme["bg"])
            for child in btn_frame.winfo_children():
                try:
                    child.configure(bg=theme["bg"])
                except Exception:
                    pass

        def on_click(e):
            self.hide()
            if self._on_action:
                self._on_action(action["id"], self._selected_text)

        btn_frame.bind("<Enter>", on_enter)
        btn_frame.bind("<Leave>", on_leave)
        btn_frame.bind("<Button-1>", on_click)

        icon = tk.Label(
            btn_frame, text=action["icon"],
            font=("Segoe UI Emoji", 14), bg=theme["bg"],
        )
        icon.pack(side=tk.LEFT, padx=(12, 8))
        icon.bind("<Enter>", on_enter)
        icon.bind("<Leave>", on_leave)
        icon.bind("<Button-1>", on_click)

        label = tk.Label(
            btn_frame, text=action["label"],
            font=("Microsoft YaHei", 11), fg=theme["fg"], bg=theme["bg"],
            anchor="w",
        )
        label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        label.bind("<Enter>", on_enter)
        label.bind("<Leave>", on_leave)
        label.bind("<Button-1>", on_click)

        desc = tk.Label(
            btn_frame, text=action["desc"],
            font=("Microsoft YaHei", 8), fg=theme["text_secondary"], bg=theme["bg"],
        )
        desc.pack(side=tk.RIGHT, padx=(0, 12))
        desc.bind("<Enter>", on_enter)
        desc.bind("<Leave>", on_leave)
        desc.bind("<Button-1>", on_click)

        btn_frame.pack(fill=tk.X, ipady=8)

    def _create_plugin_button(self, parent, plugin_info: dict, theme: dict):
        """创建插件按钮"""
        btn_frame = tk.Frame(parent, bg=theme["bg"], cursor="hand2")

        def on_enter(e):
            btn_frame.configure(bg=theme["hover"])
            for child in btn_frame.winfo_children():
                try:
                    child.configure(bg=theme["hover"])
                except Exception:
                    pass

        def on_leave(e):
            btn_frame.configure(bg=theme["bg"])
            for child in btn_frame.winfo_children():
                try:
                    child.configure(bg=theme["bg"])
                except Exception:
                    pass

        def on_click(e):
            self.hide()
            if self._on_action:
                self._on_action(f"plugin:{plugin_info['id']}", self._selected_text)

        btn_frame.bind("<Enter>", on_enter)
        btn_frame.bind("<Leave>", on_leave)
        btn_frame.bind("<Button-1>", on_click)

        icon = tk.Label(
            btn_frame, text=plugin_info.get("icon", "🔌"),
            font=("Segoe UI Emoji", 14), bg=theme["bg"],
        )
        icon.pack(side=tk.LEFT, padx=(12, 8))
        icon.bind("<Button-1>", on_click)

        label = tk.Label(
            btn_frame, text=plugin_info.get("label", "插件"),
            font=("Microsoft YaHei", 11), fg=theme["accent"], bg=theme["bg"],
            anchor="w",
        )
        label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        label.bind("<Button-1>", on_click)

        badge = tk.Label(
            btn_frame, text="插件", font=("Microsoft YaHei", 7),
            fg=theme["accent"], bg=theme["hover"],
        )
        badge.pack(side=tk.RIGHT, padx=(0, 12))
        badge.bind("<Button-1>", on_click)

        btn_frame.pack(fill=tk.X, ipady=8)

    def register_plugin(self, plugin_id: str, label: str, icon: str = "🔌",
                        callback: Optional[Callable] = None):
        """注册插件按钮"""
        self._plugin_callbacks.append({
            "id": plugin_id,
            "label": label,
            "icon": icon,
            "callback": callback,
        })

    def unregister_plugin(self, plugin_id: str):
        """注销插件"""
        self._plugin_callbacks = [
            p for p in self._plugin_callbacks if p["id"] != plugin_id
        ]

    def _get_theme(self) -> str:
        """获取当前主题"""
        theme = config.get("ui.theme", "system")
        if theme == "system":
            # 检测 Windows 系统主题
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

    def _calc_position(self, x, y, w, h) -> tuple:
        """计算面板显示位置，确保不超出屏幕"""
        if x is None or y is None:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            x = root.winfo_pointerx()
            y = root.winfo_pointery()
            root.destroy()

        screen_w = self._window.winfo_screenwidth()
        screen_h = self._window.winfo_screenheight()

        if x + w > screen_w:
            x = screen_w - w - 10
        if y + h > screen_h:
            y = screen_h - h - 10
        if x < 0:
            x = 10
        if y < 0:
            y = 10

        return x, y

    def _on_focus_out(self, event):
        """失去焦点时关闭"""
        # 延迟检查，允许子窗口获取焦点
        self._window.after(100, self._check_focus)

    def _check_focus(self):
        """检查是否真正失去焦点"""
        if self._window and not self._window.focus_displayof():
            self.hide()

    def hide(self):
        """关闭面板"""
        if self._window:
            try:
                self._window.destroy()
            except Exception:
                pass
            self._window = None

    def is_visible(self) -> bool:
        return self._window is not None
