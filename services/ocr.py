"""
OCR 截图识别服务
使用 mss 截图 + pytesseract 文字识别
"""
import tempfile
import os
from typing import Optional

from config import config


class OCRService:
    """OCR 服务"""

    @staticmethod
    def capture_and_recognize(region: Optional[tuple] = None) -> str:
        """
        截取屏幕并识别文字
        :param region: 截图区域 (left, top, width, height)，None 表示全屏
        :return: 识别出的文字
        """
        try:
            import mss
            import pytesseract
            from PIL import Image
        except ImportError as e:
            return f"❌ OCR 依赖未安装: {e}\n请运行: pip install mss pytesseract Pillow\n并安装 Tesseract-OCR: https://github.com/UB-Mannheim/tesseract/wiki"

        try:
            with mss.mss() as sct:
                if region:
                    monitor = {
                        "left": region[0],
                        "top": region[1],
                        "width": region[2],
                        "height": region[3],
                    }
                else:
                    monitor = sct.monitors[1]  # 主显示器

                screenshot = sct.grab(monitor)
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

                lang = config.get("ocr.language", "chi_sim+eng")
                text = pytesseract.image_to_string(img, lang=lang).strip()

                if not text:
                    return "⚠️ 截图区域未识别到文字"

                return text

        except Exception as e:
            return f"❌ OCR 识别失败: {str(e)}"

    @staticmethod
    def capture_region_selection() -> Optional[tuple]:
        """
        让用户拖拽选择截图区域
        返回 (left, top, width, height) 或 None
        """
        import tkinter as tk

        region = {"bbox": None}
        start_x = start_y = 0

        root = tk.Tk()
        root.attributes("-fullscreen", True)
        root.attributes("-alpha", 0.3)
        root.attributes("-topmost", True)
        root.configure(bg="black")
        root.wait_visibility(root)

        canvas = tk.Canvas(root, highlightthickness=0, bg="black")
        canvas.pack(fill=tk.BOTH, expand=True)

        rect = None

        def on_mouse_down(event):
            nonlocal start_x, start_y
            start_x, start_y = event.x, event.y
            canvas.delete("selection")

        def on_mouse_move(event):
            nonlocal rect
            canvas.delete("selection")
            rect = canvas.create_rectangle(
                start_x, start_y, event.x, event.y,
                outline="#00D4FF", width=2, fill="#00D4FF20",
                tags="selection",
            )

        def on_mouse_up(event):
            x1, y1 = min(start_x, event.x), min(start_y, event.y)
            x2, y2 = max(start_x, event.x), max(start_y, event.y)
            if x2 - x1 > 10 and y2 - y1 > 10:
                region["bbox"] = (x1, y1, x2 - x1, y2 - y1)
            root.destroy()

        def on_escape(event):
            root.destroy()

        canvas.bind("<ButtonPress-1>", on_mouse_down)
        canvas.bind("<B1-Motion>", on_mouse_move)
        canvas.bind("<ButtonRelease-1>", on_mouse_up)
        root.bind("<Escape>", on_escape)

        # 提示文字
        canvas.create_text(
            root.winfo_screenwidth() // 2,
            50,
            text="拖拽选择截图区域，按 ESC 取消",
            fill="white",
            font=("Microsoft YaHei", 16),
        )

        root.mainloop()
        return region["bbox"]
