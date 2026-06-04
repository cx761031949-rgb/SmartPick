"""
历史记录浏览窗口
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Optional
import json

from config import config
from storage.db import Database


class HistoryWindow:
    """历史记录和生词本浏览器"""

    THEMES = {
        "light": {"bg": "#F8FAFC", "fg": "#1A1A2E", "accent": "#4A6CF7",
                   "input_bg": "#FFFFFF", "border": "#E2E8F0"},
        "dark": {"bg": "#1E1E2E", "fg": "#E2E8F0", "accent": "#6C8CFF",
                  "input_bg": "#2A2A3E", "border": "#3A3A4E"},
    }

    def __init__(self):
        self._window: Optional[tk.Toplevel] = None
        self._tree: Optional[ttk.Treeview] = None
        self._mode: str = "history"  # history / vocabulary
        self._db = Database()

    def show(self, mode: str = "history"):
        """显示历史记录窗口"""
        self._mode = mode

        if self._window and self._window.winfo_exists():
            self._window.lift()
            self._window.focus_force()
            self._refresh()
            return

        theme_name = self._get_theme()
        theme = self.THEMES.get(theme_name, self.THEMES["light"])

        title = "SmartPick - 生词本" if mode == "vocabulary" else "SmartPick - 历史记录"

        self._window = tk.Toplevel()
        self._window.title(title)
        self._window.geometry("800x500")
        self._window.minsize(600, 400)
        self._window.configure(bg=theme["bg"])

        # 居中
        self._window.update_idletasks()
        sw, sh = self._window.winfo_screenwidth(), self._window.winfo_screenheight()
        self._window.geometry(f"+{(sw-800)//2}+{(sh-500)//2}")

        # 搜索栏
        search_frame = tk.Frame(self._window, bg=theme["bg"])
        search_frame.pack(fill=tk.X, padx=12, pady=(12, 0))

        self._search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self._search_var,
                                font=("Microsoft YaHei", 10), bg=theme["input_bg"],
                                fg=theme["fg"], relief=tk.SOLID, bd=1)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        search_entry.bind("<Return>", lambda e: self._refresh())

        search_btn = tk.Label(search_frame, text="🔍 搜索", font=("Microsoft YaHei", 10),
                              bg=theme["accent"], fg="white", padx=12, pady=4, cursor="hand2")
        search_btn.pack(side=tk.LEFT)
        search_btn.bind("<Button-1>", lambda e: self._refresh())

        export_btn = tk.Label(search_frame, text="📤 导出", font=("Microsoft YaHei", 10),
                              bg=theme["input_bg"], fg=theme["fg"], padx=12, pady=4, cursor="hand2")
        export_btn.pack(side=tk.LEFT, padx=(8, 0))
        export_btn.bind("<Button-1>", lambda e: self._export())

        clear_btn = tk.Label(search_frame, text="🗑 清空", font=("Microsoft YaHei", 10),
                             bg=theme["input_bg"], fg="#EF4444", padx=12, pady=4, cursor="hand2")
        clear_btn.pack(side=tk.LEFT, padx=(8, 0))
        clear_btn.bind("<Button-1>", lambda e: self._clear())

        # TreeView 表格
        tree_frame = tk.Frame(self._window, bg=theme["bg"])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        columns = ("id", "action", "original", "result", "created_at")
        self._tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                  selectmode="browse")

        self._tree.heading("id", text="ID", anchor="w")
        self._tree.heading("action", text="操作", anchor="w")
        self._tree.heading("original", text="原文", anchor="w")
        self._tree.heading("result", text="结果", anchor="w")
        self._tree.heading("created_at", text="时间", anchor="w")

        self._tree.column("id", width=40, minwidth=30)
        self._tree.column("action", width=60, minwidth=50)
        self._tree.column("original", width=200, minwidth=100)
        self._tree.column("result", width=300, minwidth=150)
        self._tree.column("created_at", width=140, minwidth=100)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 双击查看详情
        self._tree.bind("<Double-1>", lambda e: self._view_detail())

        # 底部操作栏
        action_frame = tk.Frame(self._window, bg=theme["bg"])
        action_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        detail_btn = tk.Label(action_frame, text="📋 查看详情", font=("Microsoft YaHei", 10),
                              bg=theme["accent"], fg="white", padx=12, pady=4, cursor="hand2")
        detail_btn.pack(side=tk.LEFT, padx=(0, 8))
        detail_btn.bind("<Button-1>", lambda e: self._view_detail())

        del_btn = tk.Label(action_frame, text="🗑 删除选中", font=("Microsoft YaHei", 10),
                           bg=theme["input_bg"], fg="#EF4444", padx=12, pady=4, cursor="hand2")
        del_btn.pack(side=tk.LEFT)
        del_btn.bind("<Button-1>", lambda e: self._delete_selected())

        # 加载数据
        self._refresh()

    def _refresh(self):
        """刷新列表"""
        if not self._tree:
            return

        # 清空现有项
        for item in self._tree.get_children():
            self._tree.delete(item)

        keyword = self._search_var.get().strip() if hasattr(self, '_search_var') else ""

        # 查询
        if self._mode == "vocabulary":
            records = self._db.get_vocabulary()
        else:
            records = self._db.get_history(limit=500, keyword=keyword if keyword else None)

        # 操作名称映射
        action_map = {
            "explain": "解释", "translate": "翻译", "polish": "润色",
            "search": "搜索", "ocr": "OCR", "vocabulary": "生词本",
        }

        for r in records:
            action_label = action_map.get(r.action, r.action)
            original_preview = r.original_text[:60] + ("..." if len(r.original_text) > 60 else "")
            result_preview = r.result_text[:60] + ("..." if len(r.result_text) > 60 else "")
            created = r.created_at[:16].replace("T", " ")

            self._tree.insert("", tk.END, values=(
                r.id, action_label, original_preview, result_preview, created
            ))

    def _view_detail(self):
        """查看选中记录的详情"""
        selection = self._tree.selection()
        if not selection:
            return

        item = self._tree.item(selection[0])
        record_id = item["values"][0]

        record = self._db.get_record(record_id)
        if not record:
            return

        # 弹窗显示
        detail_win = tk.Toplevel(self._window)
        detail_win.title(f"记录详情 #{record_id}")
        detail_win.geometry("600x400")
        detail_win.configure(bg="#FFFFFF")

        # 原文
        tk.Label(detail_win, text="📝 原文:", font=("Microsoft YaHei", 10, "bold"),
                 anchor="w").pack(fill=tk.X, padx=12, pady=(12, 0))

        orig_text = tk.Text(detail_win, wrap=tk.WORD, font=("Microsoft YaHei", 10),
                            height=4, relief=tk.FLAT, bd=1)
        orig_text.insert("1.0", record.original_text)
        orig_text.configure(state=tk.DISABLED)
        orig_text.pack(fill=tk.X, padx=12, pady=4)

        # 结果
        tk.Label(detail_win, text="📋 结果:", font=("Microsoft YaHei", 10, "bold"),
                 anchor="w").pack(fill=tk.X, padx=12, pady=(8, 0))

        result_text = tk.Text(detail_win, wrap=tk.WORD, font=("Microsoft YaHei", 10),
                              relief=tk.FLAT, bd=1)
        result_text.insert("1.0", record.result_text)
        result_text.configure(state=tk.DISABLED)
        result_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        # 元数据
        info_text = f"操作: {record.action} | 时间: {record.created_at[:19].replace('T', ' ')}"
        if record.source_app:
            info_text += f" | 来源: {record.source_app}"
        tk.Label(detail_win, text=info_text, font=("Microsoft YaHei", 8),
                 fg="#888").pack(pady=(0, 12))

    def _delete_selected(self):
        selection = self._tree.selection()
        if not selection:
            return

        if messagebox.askyesno("确认删除", "确定要删除选中的记录吗？"):
            for sel in selection:
                record_id = self._tree.item(sel)["values"][0]
                self._db.delete_record(record_id)
            self._refresh()

    def _clear(self):
        """清空历史"""
        if self._mode == "vocabulary":
            return

        if messagebox.askyesno("确认清空", "确定要清空所有历史记录吗？\n（生词本内容将保留）"):
            self._db.clear_history()
            self._refresh()

    def _export(self):
        """导出为 JSON"""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON 文件", "*.json")],
            initialfile=f"smartpick_{self._mode}.json",
        )
        if filepath:
            self._db.export_to_json(filepath)
            messagebox.showinfo("导出成功", f"已导出到:\n{filepath}")

    def _get_theme(self) -> str:
        theme = config.get("ui.theme", "system")
        if theme == "system":
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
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
