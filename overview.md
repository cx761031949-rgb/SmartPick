# SmartPick — 项目概览

## 完成状态

**✅ 全部 10 个模块已完成**

## 项目文件树

```
SmartPick/
├── main.py                  # 入口：托盘、生命周期、业务编排
├── config.py                # 配置管理：JSON 加载/热重载/单例
├── config.json              # 默认配置模板
├── requirements.txt         # 依赖清单（8 个包）
├── build.py                 # PyInstaller 单文件打包脚本
├── core/
│   ├── listener.py          # 全局监听：右键+快捷键划词触发
│   ├── panel.py             # 快捷面板：无边框弹出、主题适配
│   ├── result_window.py     # 结果展示：滚动/复制/朗读/收藏
│   └── tts.py              # TTS 引擎：pyttsx3 语音朗读
├── services/
│   ├── llm_client.py        # LLM 客户端：OpenAI 兼容、流式+同步
│   ├── translator.py        # 翻译服务：语言检测+自动方向
│   ├── ocr.py              # OCR 服务：mss 截图+pytesseract
│   └── searcher.py          # 搜索服务：多引擎支持
├── storage/
│   ├── db.py                # SQLite：CRUD/收藏/生词本/导出
│   └── models.py            # 数据模型：HistoryRecord
├── ui/
│   ├── settings_window.py   # 设置界面：API/快捷键/主题/语言
│   └── history_window.py    # 历史浏览：表格/搜索/导出/详情
├── plugins/
│   └── __init__.py          # 插件系统：.py 脚本热加载
└── assets/                  # 图标资源（构建时生成）
```

## 功能清单

| 功能 | 实现方式 | 状态 |
|------|----------|------|
| 🔍 解释代码 | LLM (OpenAI 兼容) + 预设提示词 | ✅ |
| 🌐 翻译 | 启发式语言检测 + LLM 翻译 | ✅ |
| ✨ 润色 | LLM 文本优化 | ✅ |
| 🔗 搜索 | webbrowser 打开浏览器 | ✅ |
| ⭐ 生词本 | SQLite toggle_vocabulary | ✅ |
| 系统托盘 | pystray + PIL 图标生成 | ✅ |
| 全局快捷键 | pynput (Ctrl+Shift+Q) | ✅ |
| 右键划词 | pynput mouse hook + Ctrl+C | ✅ |
| 语音朗读 | pyttsx3 (Windows SAPI5) | ✅ |
| OCR 识别 | mss + pytesseract | ✅ |
| 暗黑模式 | 手动/跟随系统 (注册表读取) | ✅ |
| 插件机制 | importlib 动态加载 .py | ✅ |
| 历史记录 | SQLite 全量 CRUD + 导出 JSON | ✅ |
| 单 EXE 打包 | PyInstaller -F -w | ✅ |

## 技术要点

- **无全局钩子冲突**：pynput 的 mouse.Listener 拦截右键释放事件，通过 Ctrl+C 剪贴板法获取选中文本
- **托盘不阻塞**：pystray 在独立 daemon 线程运行，tkinter root 作为主循环
- **主题跟随系统**：通过 winreg 读取 `AppsUseLightTheme` 注册表值
- **插件热加载**：`dynamic_plugins/` 目录下放置 `handle(text)` 函数的 .py 文件即可

## 启动方式

```bash
# 开发模式
pip install -r requirements.txt
python main.py

# 打包
python build.py
# 输出: dist/SmartPick.exe

# 首次运行自动生成 config.json，需配置 API Key
```

## 配置要点

首次使用需在设置中填入：
- **API Key**: OpenAI 兼容的 API 密钥
- **Base URL**: API 端点地址（默认 OpenAI 官方）
- **Model**: 模型名称（默认 gpt-3.5-turbo）

OCR 功能需额外安装 Tesseract-OCR：
https://github.com/UB-Mannheim/tesseract/wiki
