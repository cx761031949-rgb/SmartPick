"""
SmartPick — Windows 11 智能桌面助手
入口文件：系统托盘、全局监听、业务流程
"""
import sys
import os
import json
import threading
import tkinter as tk
from pathlib import Path
from io import BytesIO
from typing import Optional

# 确保项目根目录在 sys.path 中
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent / "SmartPickData"
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    # 首次运行：从 PyInstaller 资源复制默认文件
    _MEIPASS = Path(sys._MEIPASS)
    _cfg = BASE_DIR / "config.json"
    if not _cfg.exists() and (_MEIPASS / "config.json").exists():
        import shutil
        shutil.copy(_MEIPASS / "config.json", _cfg)
    _plug = BASE_DIR / "plugins"
    if not _plug.exists() and (_MEIPASS / "plugins").exists():
        import shutil
        shutil.copytree(_MEIPASS / "plugins", _plug)
else:
    BASE_DIR = Path(__file__).parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import config
from storage.db import Database
from storage.models import HistoryRecord
from services.llm_client import LLMClient
from services.translator import Translator
from services.searcher import Searcher
from services.ocr import OCRService
from core.listener import InputListener
from core.panel import QuickPanel
from core.result_window import ResultWindow
from core.tts import TTSEngine
from plugins import PluginManager
from ui.settings_window import SettingsWindow
from ui.history_window import HistoryWindow


class SmartPickApp:
    """SmartPick 主应用"""

    def __init__(self):
        self._tray_icon = None
        self._listener: Optional[InputListener] = None
        self._panel: Optional[QuickPanel] = None
        self._result_window: Optional[ResultWindow] = None
        self._settings_window: Optional[SettingsWindow] = None
        self._history_window: Optional[HistoryWindow] = None
        self._llm: Optional[LLMClient] = None
        self._db: Optional[Database] = None
        self._plugin_mgr: Optional[PluginManager] = None
        self._tts: Optional[TTSEngine] = None

        # 隐藏的 tk 根窗口（托盘需要）
        self._root = tk.Tk()
        self._root.withdraw()

    def run(self):
        """启动应用"""
        print("[SmartPick] 正在启动...")

        # 初始化服务
        self._db = Database()
        self._llm = LLMClient()
        self._plugin_mgr = PluginManager()
        self._tts = TTSEngine()

        # 创建 UI 组件
        self._panel = QuickPanel()
        self._result_window = ResultWindow()

        # 注册插件按钮到面板
        for plugin in self._plugin_mgr.get_panel_plugins():
            self._panel.register_plugin(
                plugin["id"],
                plugin["label"],
                plugin.get("icon", "🔌"),
            )

        # 启动全局监听
        self._listener = InputListener()
        self._listener.start(on_trigger=self._on_text_trigger)

        # 创建系统托盘
        self._create_tray()

        # 检查是否已配置 API Key，未配置则自动打开设置
        if not self._llm.check_api_key():
            self._on_settings()

        print(f"[SmartPick] 启动完成 (插件: {self._plugin_mgr.plugin_count} 个)")

        # 主循环
        self._root.mainloop()

    # ---- 核心流程 ----

    def _on_text_trigger(self, text: str):
        """收到选中文本的回调"""
        if not text.strip():
            return

        # 获取鼠标位置
        x = self._root.winfo_pointerx()
        y = self._root.winfo_pointery()

        # 获取当前窗口标题
        source_app = self._get_active_window_title()

        # 存储选中文本和来源
        self._current_text = text
        self._current_source = source_app

        # 弹出操作面板
        self._panel.show(text, x, y, on_action=self._on_action_selected)

    def _on_action_selected(self, action: str, text: str):
        """用户在面板中选择了一个操作"""
        if not text.strip():
            return

        # 先插入数据库记录
        record = HistoryRecord(
            original_text=text,
            action=action,
            source_app=getattr(self, "_current_source", ""),
        )
        record_id = self._db.add_record(record)

        # 显示结果窗口（加载中状态）
        self._result_window.show(
            original=text,
            result="⏳ 正在处理中...",
            action=action,
            record_id=record_id,
        )

        # 根据操作类型分发
        if action == "explain":
            self._handle_explain(text, record_id)
        elif action == "translate":
            self._handle_translate(text, record_id)
        elif action == "polish":
            self._handle_polish(text, record_id)
        elif action == "search":
            self._handle_search(text, record_id)
        elif action == "vocabulary":
            self._handle_vocabulary(text, record_id)
        elif action == "ocr":
            self._handle_ocr(record_id)
        elif action.startswith("plugin:"):
            plugin_id = action.replace("plugin:", "")
            self._handle_plugin(plugin_id, text, record_id)
        else:
            self._update_result(record_id, f"未知操作: {action}")

    def _handle_explain(self, text: str, record_id: int):
        """AI 解释代码/技术术语"""
        def callback(result):
            self._update_result(record_id, result)
            self._show_token_usage()

        t = self._llm.chat_async(
            user_message=f"请解释以下内容：\n\n{text}",
            action="explain",
            callback=callback,
        )

    def _handle_translate(self, text: str, record_id: int):
        """翻译文本"""
        source_lang = Translator.detect_language(text)
        target_lang = Translator.get_target_language(source_lang)

        lang_names = {
            "zh": "Chinese", "en": "English", "ja": "Japanese",
            "ko": "Korean", "ru": "Russian", "ar": "Arabic",
        }
        source_name = lang_names.get(source_lang, source_lang)

        prompt = Translator.build_translate_prompt(text, source_name, target_lang)

        def callback(result):
            header = f"📝 [检测语言: {source_name} → {target_lang}]\n\n"
            self._update_result(record_id, header + result)
            self._show_token_usage()

        self._llm.chat_async(
            user_message=prompt,
            action="translate",
            callback=callback,
        )

    def _handle_polish(self, text: str, record_id: int):
        """AI 润色文本"""
        def callback(result):
            self._update_result(record_id, result)
            self._show_token_usage()

        self._llm.chat_async(
            user_message=text,
            action="polish",
            callback=callback,
        )

    def _handle_search(self, text: str, record_id: int):
        """浏览器搜索"""
        success = Searcher.search(text, engine="google")
        if success:
            msg = f"已在浏览器中搜索: {text}"
        else:
            msg = "❌ 无法打开浏览器"
        self._update_result(record_id, msg)

    def _handle_vocabulary(self, text: str, record_id: int):
        """添加到生词本"""
        self._db.toggle_vocabulary(record_id)
        self._update_result(record_id, f"⭐ 已添加到生词本/摘抄本\n\n{text}")

    def _handle_ocr(self, record_id: int):
        """截图 OCR 识别"""
        # 弹出截图选择
        self._root.after(300, lambda: self._do_ocr(record_id))

    def _do_ocr(self, record_id: int):
        """执行 OCR"""
        self._update_result(record_id, "📷 请拖拽选择截图区域...")

        region = OCRService.capture_region_selection()
        if not region:
            self._update_result(record_id, "⚠️ 截图已取消")
            return

        self._update_result(record_id, "⏳ 正在识别文字...")

        text = OCRService.capture_and_recognize(region)
        self._update_result(record_id, f"📷 OCR 识别结果:\n\n{text}")

    def _handle_plugin(self, plugin_id: str, text: str, record_id: int):
        """调用插件"""
        result = self._plugin_mgr.execute_plugin(plugin_id, text)
        self._update_result(record_id, result)

    def _update_result(self, record_id: int, result: str):
        """更新数据库和结果窗口"""
        self._db.update_result(record_id, result)
        self._result_window.update_content(result)

    def _show_token_usage(self):
        """显示 Token 消耗统计"""
        usage = self._llm.last_usage
        if usage and usage.get("total_tokens", 0) > 0:
            self._result_window.show_token_usage(
                prompt_tokens=usage["prompt_tokens"],
                completion_tokens=usage["completion_tokens"],
                total_tokens=usage["total_tokens"],
            )

    def _get_active_window_title(self) -> str:
        """获取当前活动窗口标题（Windows）"""
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                return buf.value
        except Exception:
            pass
        return ""

    # ---- 系统托盘 ----

    def _create_tray(self):
        """创建系统托盘图标"""
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            print("[ERROR] pystray 或 Pillow 未安装")
            self._fallback_mode()
            return

        # 生成托盘图标 (32x32)
        icon_image = self._generate_icon_image()

        # 右键菜单
        menu = pystray.Menu(
            pystray.MenuItem("⚙ 设置", self._on_settings),
            pystray.MenuItem("📋 历史记录", lambda: self._on_history("history")),
            pystray.MenuItem("📖 生词本", lambda: self._on_history("vocabulary")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("🔄 重新加载插件", self._on_reload_plugins),
            pystray.MenuItem("📊 统计信息", self._on_stats),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("ℹ 关于", self._on_about),
            pystray.MenuItem("❌ 退出", self._on_exit),
        )

        self._tray_icon = pystray.Icon(
            "SmartPick",
            icon_image,
            "SmartPick - 智能桌面助手",
            menu,
        )

        # 左键点击 → 打开设置
        def on_clicked(icon, item):
            pass  # 左键由 pystray 默认处理

        # 在后台线程运行托盘
        tray_thread = threading.Thread(target=self._tray_icon.run, daemon=True)
        tray_thread.start()

    def _generate_icon_image(self):
        """生成应用图标（蓝色圆形 + S 字母）"""
        from PIL import Image, ImageDraw

        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # 背景圆
        draw.ellipse([4, 4, 60, 60], fill="#4A6CF7")

        # S 字母 (简化)
        draw.text((22, 14), "S", fill="white")

        return img

    # ---- 菜单事件 ----

    def _on_settings(self):
        """打开设置窗口"""
        if not self._settings_window:
            self._settings_window = SettingsWindow()
        self._settings_window.show()

    def _on_history(self, mode: str = "history"):
        """打开历史记录窗口"""
        if not self._history_window:
            self._history_window = HistoryWindow()
        self._history_window.show(mode=mode)

    def _on_reload_plugins(self):
        """重新加载插件"""
        self._plugin_mgr.reload()
        self._panel._plugin_callbacks.clear()
        for plugin in self._plugin_mgr.get_panel_plugins():
            self._panel.register_plugin(
                plugin["id"], plugin["label"], plugin.get("icon", "🔌")
            )
        self._show_toast(f"已加载 {self._plugin_mgr.plugin_count} 个插件")

    def _on_stats(self):
        """显示统计"""
        import tkinter.messagebox as mb
        count = self._db.get_count()
        fav_count = len(self._db.get_favorites())
        vocab_count = len(self._db.get_vocabulary())

        msg = (f"📊 SmartPick 统计\n\n"
               f"总操作次数: {count}\n"
               f"收藏数: {fav_count}\n"
               f"生词本: {vocab_count}\n"
               f"已加载插件: {self._plugin_mgr.plugin_count}\n"
               f"快捷键: {'已启用' if config.get('hotkey.enabled') else '已禁用'}")

        mb.showinfo("统计信息", msg)

    def _on_about(self):
        """关于对话框"""
        import tkinter.messagebox as mb
        mb.showinfo(
            "关于 SmartPick",
            "SmartPick v1.0.0\n\n"
            "Windows 11 智能桌面助手\n\n"
            "功能：划词翻译、AI 解释、文本润色、\n"
            "浏览器搜索、截图 OCR、生词本\n\n"
            "技术栈：Python + tkinter + pynput + OpenAI API"
        )

    def _on_exit(self):
        """退出应用"""
        if config.get("general.confirm_exit", True):
            import tkinter.messagebox as mb
            if not mb.askyesno("确认退出", "确定要退出 SmartPick 吗？"):
                return

        self._shutdown()

    def _show_toast(self, message: str):
        """显示系统通知"""
        try:
            if self._tray_icon:
                self._tray_icon.notify(message, "SmartPick")
        except Exception:
            pass

    def _fallback_mode(self):
        """无托盘时回退到控制台模式"""
        print("[WARNING] 无法创建托盘图标，按 Ctrl+C 退出")
        print("[SmartPick] 全局监听已启动，选中文字后按 Ctrl+Shift+Q 触发")

    def _shutdown(self):
        """关闭应用"""
        print("[SmartPick] 正在关闭...")

        if self._listener:
            self._listener.stop()
        if self._panel:
            self._panel.hide()
        if self._result_window:
            self._result_window.close()
        if self._settings_window:
            self._settings_window.close()
        if self._history_window:
            self._history_window.close()
        if self._db:
            self._db.close()

        if self._tray_icon:
            self._tray_icon.stop()

        self._root.quit()
        self._root.destroy()
        sys.exit(0)


def main():
    """主入口"""
    # 单实例检测
    import ctypes
    from ctypes import wintypes
    mutex_name = "Global\\SmartPick_SingleInstance_Mutex"
    handle = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        import tkinter.messagebox as mb
        mb.showinfo("SmartPick", "SmartPick 已在运行中（查看右下角托盘图标）")
        return

    app = SmartPickApp()
    try:
        app.run()
    except KeyboardInterrupt:
        print("\n[SmartPick] 收到中断信号，正在退出...")
        app._shutdown()
    except Exception as e:
        print(f"[FATAL] 应用崩溃: {e}")
        import traceback
        traceback.print_exc()
        # 保持窗口以便查看错误
        input("按 Enter 退出...")


if __name__ == "__main__":
    main()
