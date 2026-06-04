"""
全局输入监听器 — Ctrl+右键触发 + 全局快捷键
"""
import time
import threading
from typing import Callable, Optional
from pynput import mouse, keyboard
import pyperclip

from config import config


class InputListener:
    """全局鼠标和键盘监听器"""

    def __init__(self):
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None
        self._on_trigger: Optional[Callable[[str], None]] = None
        self._hotkey_keys: set = set()
        self._hotkey_pressed: bool = False
        self._running: bool = False
        self._last_trigger: float = 0       # 冷却计时
        self._ctrl_held: bool = False        # Ctrl 键是否按住

        # 从配置加载快捷键
        self._load_hotkey()

    def _load_hotkey(self):
        """从配置加载快捷键"""
        modifiers = config.get("hotkey.modifiers", ["ctrl", "shift"])
        key = config.get("hotkey.key", "q")
        self._hotkey_combo = set(modifiers + [key])

    def start(self, on_trigger: Callable[[str], None]):
        """
        启动监听
        :param on_trigger: 触发回调，参数为选中的文本
        """
        self._on_trigger = on_trigger
        self._running = True

        # 鼠标监听线程
        self._mouse_listener = mouse.Listener(
            on_click=self._on_mouse_click
        )
        self._mouse_listener.daemon = True
        self._mouse_listener.start()

        # 键盘监听线程
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release,
        )
        self._keyboard_listener.daemon = True
        self._keyboard_listener.start()

    def stop(self):
        """停止监听"""
        self._running = False
        if self._mouse_listener:
            self._mouse_listener.stop()
        if self._keyboard_listener:
            self._keyboard_listener.stop()

    # ---- Ctrl 键状态追踪 ----

    def _on_mouse_click(self, x, y, button, pressed):
        """鼠标点击回调"""
        if not self._running:
            return True

        # 只处理「按住 Ctrl 时右键释放」
        if button == mouse.Button.right and not pressed:
            if not self._ctrl_held:
                return True  # 普通右键：完全放行，不干扰

            # 开启了右键触发才响应
            if not config.get("hotkey.right_click_enabled", True):
                return True

            # 冷却：500ms 内不重复触发
            now = time.time()
            if now - self._last_trigger < 0.5:
                return True
            self._last_trigger = now

            # 放开 Ctrl（避免 Ctrl+C 时 Ctrl 还按着）
            self._ctrl_held = False

            # 获取选中文本
            selected = self._get_selected_text()
            if selected and self._on_trigger:
                threading.Thread(
                    target=self._delayed_trigger,
                    args=(selected, x, y),
                    daemon=True,
                ).start()

            return True

        return True

    def _on_key_press(self, key):
        """键盘按下回调"""
        if not self._running:
            return True

        try:
            key_name = self._normalize_key(key)

            # 追踪 Ctrl 状态
            if key_name == "ctrl":
                self._ctrl_held = True

            # 快捷键检测
            if config.get("hotkey.enabled", True):
                self._hotkey_keys.add(key_name)
                if self._hotkey_combo.issubset(self._hotkey_keys):
                    if not self._hotkey_pressed:
                        self._hotkey_pressed = True
                        self._trigger_from_hotkey()
        except Exception:
            pass

        return True

    def _on_key_release(self, key):
        """键盘释放回调"""
        try:
            key_name = self._normalize_key(key)
            if key_name == "ctrl":
                self._ctrl_held = False
            self._hotkey_keys.discard(key_name)
        except Exception:
            pass
        return True

    def _normalize_key(self, key) -> str:
        """统一按键名称"""
        from pynput.keyboard import Key

        special_map = {
            Key.ctrl: "ctrl",
            Key.ctrl_l: "ctrl",
            Key.ctrl_r: "ctrl",
            Key.shift: "shift",
            Key.shift_l: "shift",
            Key.shift_r: "shift",
            Key.alt: "alt",
            Key.alt_l: "alt",
            Key.alt_r: "alt",
            Key.cmd: "cmd",
            Key.cmd_l: "cmd",
            Key.cmd_r: "cmd",
        }

        if key in special_map:
            return special_map[key]
        if hasattr(key, "char") and key.char:
            return key.char.lower()
        if hasattr(key, "name"):
            return key.name.lower()
        return str(key).lower()

    def _trigger_from_hotkey(self):
        """快捷键触发"""
        selected = self._get_selected_text()
        if selected and self._on_trigger:
            self._on_trigger(selected)

    def _delayed_trigger(self, text: str, x: int, y: int):
        """延迟触发，避免干扰"""
        time.sleep(0.15)
        if self._on_trigger:
            self._on_trigger(text)

    _CLIPBOARD_MARKER = "\x00__SMARTPICK_SENTINEL__\x00"

    def _get_selected_text(self) -> str:
        """
        通过剪贴板获取当前选中的文本（标记法）。
        """
        try:
            original = pyperclip.paste()
            pyperclip.copy(self._CLIPBOARD_MARKER)

            from pynput.keyboard import Key, Controller as KbController
            kb = KbController()

            kb.press(Key.ctrl)
            kb.press("c")
            kb.release("c")
            kb.release(Key.ctrl)

            time.sleep(0.15)
            selected = pyperclip.paste()

            if original:
                pyperclip.copy(original)

            if selected == self._CLIPBOARD_MARKER:
                return ""
            if selected and len(selected.strip()) >= 1:
                return selected.strip()
            return ""
        except Exception:
            return ""

    def update_hotkey(self):
        """更新快捷键配置"""
        self._load_hotkey()
        self._hotkey_keys.clear()
        self._hotkey_pressed = False
