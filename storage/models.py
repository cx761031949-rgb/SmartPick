"""
SmartPick 数据模型
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class HistoryRecord:
    """操作历史记录"""
    id: Optional[int] = None
    original_text: str = ""
    action: str = ""            # explain / translate / polish / search / ocr
    result_text: str = ""
    source_app: str = ""        # 来源应用（窗口标题）
    language_from: str = ""
    language_to: str = ""
    is_favorite: bool = False
    is_vocabulary: bool = False  # 是否添加到生词本
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "original_text": self.original_text,
            "action": self.action,
            "result_text": self.result_text,
            "source_app": self.source_app,
            "language_from": self.language_from,
            "language_to": self.language_to,
            "is_favorite": self.is_favorite,
            "is_vocabulary": self.is_vocabulary,
            "created_at": self.created_at,
            "notes": self.notes,
        }

    @classmethod
    def from_row(cls, row: tuple) -> "HistoryRecord":
        return cls(
            id=row[0],
            original_text=row[1],
            action=row[2],
            result_text=row[3],
            source_app=row[4],
            language_from=row[5] or "",
            language_to=row[6] or "",
            is_favorite=bool(row[7]),
            is_vocabulary=bool(row[8]),
            created_at=row[9],
            notes=row[10] or "",
        )
