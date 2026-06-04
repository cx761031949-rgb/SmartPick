"""
SmartPick 配置管理模块
支持 JSON 配置文件加载、保存、热重载
"""
import json
import os
import sys
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional
# 配置文件路径：所有数据统一放在 SmartPickData/ 子目录
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent / "SmartPickData"
else:
    BASE_DIR = Path(__file__).parent / "SmartPickData"

# 确保目录存在
BASE_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_PATH = BASE_DIR / "config.json"
DB_PATH = BASE_DIR / "smartpick.db"
PLUGINS_DIR = BASE_DIR / "plugins"

DEFAULT_CONFIG = {
    "api": {
        "api_key": "",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-3.5-turbo",
        "max_tokens": 2000,
        "temperature": 0.7,
        "timeout": 30,
        "explain_level": "detailed",
    },
    "hotkey": {
        "modifiers": ["ctrl", "shift"],
        "key": "q",
        "enabled": True,
        "right_click_enabled": True,
    },
    "translation": {
        "target_lang": "auto",
        "auto_detect": True,
    },
    "ui": {
        "theme": "system",
        "font_size": 12,
        "panel_width": 280,
        "result_width": 600,
        "result_height": 400,
    },
    "ocr": {
        "language": "chi_sim+eng",
        "auto_copy": True,
    },
    "tts": {
        "rate": 180,
        "voice": "",
    },
    "storage": {
        "max_history": 1000,
        "auto_save": True,
    },
    "general": {
        "startup_minimized": True,
        "confirm_exit": True,
        "language": "zh_CN",
    },
}


class ConfigManager:
    """配置管理器，单例模式"""
    _instance: Optional["ConfigManager"] = None
    _lock = Lock()

    def __new__(cls) -> "ConfigManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._config: Dict[str, Any] = {}
        self._callbacks: list = []
        self.load()

    def load(self) -> Dict[str, Any]:
        """加载配置文件，不存在则创建默认配置"""
        try:
            if CONFIG_PATH.exists():
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._config = self._deep_merge(DEFAULT_CONFIG.copy(), loaded)
            else:
                self._config = DEFAULT_CONFIG.copy()
                self.save()
        except Exception as e:
            print(f"[Config] 加载配置失败: {e}, 使用默认配置")
            self._config = DEFAULT_CONFIG.copy()
        return self._config

    def save(self) -> bool:
        """保存配置到文件"""
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"[Config] 保存配置失败: {e}")
            return False

    def get(self, key_path: str, default: Any = None) -> Any:
        """获取配置值，支持点号分隔的路径，如 'api.api_key'"""
        keys = key_path.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    def set(self, key_path: str, value: Any) -> bool:
        """设置配置值，支持点号分隔的路径"""
        keys = key_path.split(".")
        target = self._config
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        target[keys[-1]] = value
        self.notify_change(key_path, value)
        return self.save()

    def update_section(self, section: str, data: Dict[str, Any]) -> bool:
        """更新整个配置节点"""
        if section in self._config:
            self._config[section].update(data)
            self.notify_change(section, data)
            return self.save()
        return False

    def on_change(self, callback):
        """注册配置变更回调"""
        self._callbacks.append(callback)

    def notify_change(self, key: str, value: Any):
        """通知所有注册的回调"""
        for cb in self._callbacks:
            try:
                cb(key, value)
            except Exception:
                pass

    def _deep_merge(self, base: dict, override: dict) -> dict:
        """深度合并两个字典"""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def to_dict(self) -> Dict[str, Any]:
        """返回完整的配置字典副本"""
        import copy
        return copy.deepcopy(self._config)


# 全局单例
config = ConfigManager()
