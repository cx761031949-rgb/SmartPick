# SmartPick — Windows 11 智能桌面助手

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2011-lightgrey)]()

SmartPick 是一款 Windows 11 桌面增强工具，让你在任何应用中使用 AI 能力。选中文字即可调出快捷面板，支持代码解释、翻译、润色、OCR 截图识别等功能。

> 🎯 划词即用，不打断工作流。

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 🔍 **代码解释** | 选中代码 → 逐行逐词解释（支持简洁/标准/详细三档） |
| 🌐 **智能翻译** | 自动检测语言，中英互译，支持多语言 |
| ✨ **文本润色** | AI 优化表达，修正语法错误 |
| 🔗 **一键搜索** | 选中文本后浏览器搜索 |
| 📷 **OCR 识别** | 截图选取区域 → 提取文字 |
| ⭐ **生词本** | 收藏词汇/代码片段，本地持久化 |
| 🔊 **语音朗读** | 调用系统 TTS 朗读结果 |
| 📊 **Token 统计** | 每次 AI 调用显示消耗和费用估算 |
| 🎨 **主题切换** | 浅色/深色/跟随系统 |
| 🔌 **插件扩展** | 编写 .py 脚本即可自定义新功能 |

### 触发方式

- **`Ctrl + Shift + Q`** — 全局快捷键（主要方式）
- **`Ctrl + 右键`** — 按住 Ctrl 再右键弹面板
- 设置中可分别开关

### 多模型支持

兼容所有 **OpenAI 协议** 的大模型 API：

| 平台 | Base URL |
|------|----------|
| OpenAI | `https://api.openai.com/v1` |
| DeepSeek | `https://api.deepseek.com/v1` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| 硅基流动 | `https://api.siliconflow.cn/v1` |
| 其他兼容 API | 自定义填入即可 |

---

## 🚀 快速开始

### 1. 直接使用（推荐）

下载 [最新 Release](https://github.com/cx761031949-rgb/SmartPick/releases) 中的 `SmartPick.exe`，双击运行即可。

### 2. 从源码运行

```bash
# 克隆仓库
git clone https://github.com/cx761031949-rgb/SmartPick.git
cd SmartPick

# 安装依赖
pip install -r requirements.txt

# 运行
python main.py
```

### 3. 自行打包

```bash
pip install pyinstaller
pip install -r requirements.txt
python build.py
# 输出: dist/SmartPick.exe
```

### 4. 配置 API

首次启动自动打开设置界面，填入：
- **API Key** — 你的大模型 API 密钥
- **Base URL** — API 端点地址
- **模型名称** — 如 `deepseek-v4-pro` / `gpt-4o-mini`

> 💡 代码解释支持三档详细程度（设置 → API 配置 → 代码解释）

---

## 📁 项目结构

```
SmartPick/
├── main.py                  # 入口：系统托盘、生命周期
├── config.py                # 配置管理（JSON + 热重载）
├── build.py                 # PyInstaller 单文件打包
├── requirements.txt         # 依赖清单
├── core/
│   ├── listener.py          # 全局键鼠监听（热键 + Ctrl+右键）
│   ├── panel.py             # 快捷操作面板
│   ├── result_window.py     # 结果展示窗口
│   └── tts.py              # TTS 语音引擎
├── services/
│   ├── llm_client.py        # LLM 客户端（多模型兼容）
│   ├── translator.py        # 翻译服务
│   ├── ocr.py              # OCR 截图识别
│   └── searcher.py          # 浏览器搜索
├── storage/
│   ├── db.py                # SQLite 数据库
│   └── models.py            # 数据模型
├── ui/
│   ├── settings_window.py   # 设置界面
│   └── history_window.py    # 历史记录浏览器
└── plugins/
    └── __init__.py           # 插件系统
```

---

## 🛠 技术栈

| 组件 | 技术 |
|------|------|
| 语言 | Python 3.10+ |
| GUI | tkinter |
| 系统托盘 | pystray + Pillow |
| 全局监听 | pynput |
| 剪贴板 | pyperclip |
| TTS | pyttsx3 (Windows SAPI5) |
| OCR | mss + pytesseract |
| 存储 | SQLite (WAL) |
| 打包 | PyInstaller (-F -w) |

---

## 🔌 插件开发

在 `plugins/` 目录下创建 `.py` 文件：

```python
PLUGIN_INFO = {
    "id": "my_plugin",
    "name": "我的插件",
    "icon": "🎯",
    "description": "自定义功能描述",
    "author": "Your Name",
}

def handle(text: str) -> str:
    # 处理选中的文本，返回结果字符串
    return f"处理结果: {text.upper()}"
```

保存后右键托盘图标 → 重新加载插件即可使用。

---

## 📄 License

MIT © 陈先生

---

## ⚠️ 注意事项

- **OCR** 功能需要安装 [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki)
- 首次运行会在 EXE 同级目录自动创建 `SmartPickData/` 存放配置和数据
- API 密钥仅保存在本地 `config.json`，不会上传
