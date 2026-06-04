'''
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
    line_count = text.count('\n') + 1

    return f'''📊 文本统计:
• 字符数: {char_count}
• 单词数: {word_count}
• 行数: {line_count}

原文预览:
{text[:200]}...
'''
