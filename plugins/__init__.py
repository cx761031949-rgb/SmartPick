"""
SmartPick 插件系统
支持自定义 Python 脚本扩展功能按钮
"""
import importlib.util
import json
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

from config import PLUGINS_DIR


class PluginInfo:
    """插件元信息"""
    def __init__(self, plugin_id: str, name: str, icon: str = "🔌",
                 description: str = "", author: str = "", version: str = "1.0",
                 module_path: str = ""):
        self.id = plugin_id
        self.name = name
        self.icon = icon
        self.description = description
        self.author = author
        self.version = version
        self.module_path = module_path
        self._handler: Optional[Callable] = None

    def execute(self, text: str) -> str:
        """执行插件处理"""
        if self._handler:
            try:
                return self._handler(text)
            except Exception as e:
                return f"❌ 插件 [{self.name}] 执行失败: {str(e)}"
        return f"⚠️ 插件 [{self.name}] 未正确加载"


class PluginManager:
    """插件管理器"""
    _instance: Optional["PluginManager"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._plugins: Dict[str, PluginInfo] = {}
        self._ensure_plugin_dir()
        self._load_plugins()

    def _ensure_plugin_dir(self):
        """确保插件目录存在"""
        PLUGINS_DIR.mkdir(parents=True, exist_ok=True)

        # 创建示例插件
        example_plugin = PLUGINS_DIR / "example.py"
        if not example_plugin.exists():
            example_plugin.write_text("""'''
SmartPick 示例插件
将此文件复制修改来创建自定义功能按钮

必需内容:
1. PLUGIN_INFO 字典 — 插件元信息
2. handle(text) 函数    — 处理选中的文本，返回结果字符串
'''

PLUGIN_INFO = {
    "id": "example",
    "name": "示例插件",
    "icon": "🎯",
    "description": "这是一个示例插件，返回选中文本的字数统计",
    "author": "Your Name",
    "version": "1.0",
}

def handle(text: str) -> str:
    '''
    处理选中的文本
    参数: text — 用户选中的文本
    返回: 处理结果字符串
    '''
    if not text.strip():
        return "未检测到文本"

    char_count = len(text)
    word_count = len(text.split())
    line_count = text.count('\\n') + 1

    return f'''📊 文本统计:
• 字符数: {char_count}
• 单词数: {word_count}
• 行数: {line_count}

原文预览:
{text[:200]}...
'''
""", encoding="utf-8")

    def _load_plugins(self):
        """加载所有插件"""
        self._plugins.clear()

        if not PLUGINS_DIR.exists():
            return

        for py_file in PLUGINS_DIR.glob("*.py"):
            if py_file.name.startswith("_"):
                continue
            try:
                plugin = self._load_plugin_file(py_file)
                if plugin:
                    self._plugins[plugin.id] = plugin
            except Exception as e:
                print(f"[Plugin] 加载 {py_file.name} 失败: {e}")

    def _load_plugin_file(self, filepath: Path) -> Optional[PluginInfo]:
        """从 .py 文件加载插件"""
        module_name = f"smartpick_plugin_{filepath.stem}"

        spec = importlib.util.spec_from_file_location(module_name, filepath)
        if spec is None or spec.loader is None:
            return None

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        # 获取插件信息
        info = getattr(module, "PLUGIN_INFO", {})
        if not info.get("id"):
            return None

        plugin = PluginInfo(
            plugin_id=info.get("id", filepath.stem),
            name=info.get("name", filepath.stem),
            icon=info.get("icon", "🔌"),
            description=info.get("description", ""),
            author=info.get("author", ""),
            version=info.get("version", "1.0"),
            module_path=str(filepath),
        )

        # 获取处理函数
        handler = getattr(module, "handle", None)
        if handler and callable(handler):
            plugin._handler = handler

        return plugin

    def get_panel_plugins(self) -> List[dict]:
        """获取用于面板显示的插件列表"""
        return [
            {
                "id": p.id,
                "label": p.name,
                "icon": p.icon,
                "description": p.description,
            }
            for p in self._plugins.values()
        ]

    def execute_plugin(self, plugin_id: str, text: str) -> str:
        """执行指定插件"""
        plugin = self._plugins.get(plugin_id)
        if plugin:
            return plugin.execute(text)
        return f"❌ 未找到插件: {plugin_id}"

    def reload(self):
        """重新加载所有插件"""
        self._load_plugins()

    @property
    def plugin_count(self) -> int:
        return len(self._plugins)
