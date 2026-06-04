"""
TTS 语音朗读引擎
"""
import threading
from typing import Optional


class TTSEngine:
    """文本转语音引擎（基于 pyttsx3）"""
    _instance: Optional["TTSEngine"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "TTSEngine":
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
        self._engine = None
        self._speaking = False
        self._init_engine()

    def _init_engine(self):
        """初始化 TTS 引擎"""
        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty('rate', 180)
            self._engine.setProperty('volume', 1.0)

            # 尝试设置中文语音
            voices = self._engine.getProperty('voices')
            for voice in voices:
                if 'chinese' in voice.name.lower() or 'zh' in voice.id.lower():
                    self._engine.setProperty('voice', voice.id)
                    break
        except Exception as e:
            print(f"[TTS] 初始化失败: {e}")
            self._engine = None

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    def speak(self, text: str, rate: Optional[int] = None):
        """
        朗读文本（在后台线程中执行）
        :param text: 要朗读的文本
        :param rate: 语速（每分钟字数），默认 180
        """
        if not text.strip():
            return

        if self._engine is None:
            self._init_engine()
            if self._engine is None:
                return

        def _run():
            try:
                self._speaking = True
                if rate:
                    self._engine.setProperty('rate', rate)
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as e:
                print(f"[TTS] 朗读失败: {e}")
            finally:
                self._speaking = False

        t = threading.Thread(target=_run, daemon=True)
        t.start()

    def stop(self):
        """停止朗读"""
        if self._engine and self._speaking:
            try:
                self._engine.stop()
                self._speaking = False
            except Exception:
                pass
