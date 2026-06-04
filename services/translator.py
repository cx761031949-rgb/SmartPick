"""
翻译服务 — 自动语言检测 + 翻译
"""
import re
from config import config


class Translator:
    """翻译服务，使用 LLM 完成"""

    # 简单启发式语言检测（作为快速判断，LLM 做精确判断）
    CJK_RANGES = [
        (0x4E00, 0x9FFF),    # CJK 统一表意文字
        (0x3400, 0x4DBF),    # CJK 扩展 A
        (0x3040, 0x309F),    # 平假名
        (0x30A0, 0x30FF),    # 片假名
        (0xAC00, 0xD7AF),    # 韩文音节
    ]
    CYRILLIC_RANGE = (0x0400, 0x04FF)
    ARABIC_RANGE = (0x0600, 0x06FF)

    @staticmethod
    def detect_language(text: str) -> str:
        """
        快速启发式语言检测
        返回: 'zh', 'ja', 'ko', 'ru', 'ar', 'en', 'auto'
        """
        if not text or not text.strip():
            return "en"

        cjk_count = 0
        jp_count = 0
        kr_count = 0
        ru_count = 0
        ar_count = 0
        en_count = 0
        total = 0

        for ch in text:
            code = ord(ch)
            total += 1

            # 检查 CJK
            is_cjk = False
            for start, end in Translator.CJK_RANGES:
                if start <= code <= end:
                    cjk_count += 1
                    is_cjk = True
                    break
            if is_cjk:
                continue

            # 韩文
            if 0xAC00 <= code <= 0xD7AF:
                kr_count += 1
            # 日文假名
            elif 0x3040 <= code <= 0x309F or 0x30A0 <= code <= 0x30FF:
                jp_count += 1
            # 俄文
            elif 0x0400 <= code <= 0x04FF:
                ru_count += 1
            # 阿拉伯
            elif 0x0600 <= code <= 0x06FF:
                ar_count += 1
            # 英文字母
            elif ch.isascii() and ch.isalpha():
                en_count += 1

        if total == 0:
            return "en"

        cjk_ratio = cjk_count / total
        jp_ratio = jp_count / total
        kr_ratio = kr_count / total

        if cjk_ratio > 0.3:
            if jp_ratio > 0.05:
                return "ja"
            return "zh"
        if jp_ratio > 0.3:
            return "ja"
        if kr_ratio > 0.3:
            return "ko"
        if ru_count / total > 0.3:
            return "ru"
        if ar_count / total > 0.3:
            return "ar"

        return "en"

    @staticmethod
    def get_target_language(source_lang: str) -> str:
        """
        根据源语言自动确定目标语言：
        中文 → 英文，其他 → 中文
        """
        target = config.get("translation.target_lang", "auto")
        if target != "auto":
            return target

        if source_lang == "zh":
            return "English (英文)"
        return "Chinese (中文)"

    @staticmethod
    def build_translate_prompt(text: str, source_lang: str, target_lang: str) -> str:
        """构建翻译提示词"""
        return (
            f"将以下文本翻译为{target_lang}。只输出译文，不要添加任何解释：\n\n{text}"
        )
