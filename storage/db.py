"""
SmartPick 本地 SQLite 数据库操作
"""
import sqlite3
import os
from threading import Lock
from typing import List, Optional
from .models import HistoryRecord
from config import DB_PATH


class Database:
    """SQLite 数据库单例"""
    _instance: Optional["Database"] = None
    _lock = Lock()

    def __new__(cls) -> "Database":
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
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self):
        """初始化数据库和表结构"""
        self._conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.row_factory = sqlite3.Row

        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_text TEXT NOT NULL,
                action TEXT NOT NULL,
                result_text TEXT NOT NULL DEFAULT '',
                source_app TEXT DEFAULT '',
                language_from TEXT DEFAULT '',
                language_to TEXT DEFAULT '',
                is_favorite INTEGER DEFAULT 0,
                is_vocabulary INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                notes TEXT DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_history_action ON history(action);
            CREATE INDEX IF NOT EXISTS idx_history_created ON history(created_at);
            CREATE INDEX IF NOT EXISTS idx_history_favorite ON history(is_favorite);
            CREATE INDEX IF NOT EXISTS idx_history_vocabulary ON history(is_vocabulary);
        """)
        self._conn.commit()

    # ---- 写入 ----

    def add_record(self, record: HistoryRecord) -> int:
        """添加一条历史记录，返回新 ID"""
        cursor = self._conn.execute(
            """INSERT INTO history
               (original_text, action, result_text, source_app,
                language_from, language_to, is_favorite, is_vocabulary,
                created_at, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                record.original_text,
                record.action,
                record.result_text,
                record.source_app,
                record.language_from,
                record.language_to,
                int(record.is_favorite),
                int(record.is_vocabulary),
                record.created_at,
                record.notes,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def update_result(self, record_id: int, result_text: str) -> bool:
        """更新处理结果"""
        self._conn.execute(
            "UPDATE history SET result_text = ? WHERE id = ?",
            (result_text, record_id),
        )
        self._conn.commit()
        return True

    # ---- 收藏 / 生词本 ----

    def toggle_favorite(self, record_id: int) -> bool:
        """切换收藏状态"""
        row = self._conn.execute(
            "SELECT is_favorite FROM history WHERE id = ?", (record_id,)
        ).fetchone()
        if row:
            new_val = 0 if row[0] else 1
            self._conn.execute(
                "UPDATE history SET is_favorite = ? WHERE id = ?",
                (new_val, record_id),
            )
            self._conn.commit()
            return True
        return False

    def toggle_vocabulary(self, record_id: int) -> bool:
        """切换生词本状态"""
        row = self._conn.execute(
            "SELECT is_vocabulary FROM history WHERE id = ?", (record_id,)
        ).fetchone()
        if row:
            new_val = 0 if row[0] else 1
            self._conn.execute(
                "UPDATE history SET is_vocabulary = ? WHERE id = ?",
                (new_val, record_id),
            )
            self._conn.commit()
            return True
        return False

    # ---- 查询 ----

    def get_record(self, record_id: int) -> Optional[HistoryRecord]:
        """获取单条记录"""
        row = self._conn.execute(
            "SELECT * FROM history WHERE id = ?", (record_id,)
        ).fetchone()
        return HistoryRecord.from_row(tuple(row)) if row else None

    def get_history(
        self,
        limit: int = 50,
        offset: int = 0,
        action: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> List[HistoryRecord]:
        """分页查询历史记录，支持按操作类型和关键字过滤"""
        query = "SELECT * FROM history WHERE 1=1"
        params: list = []

        if action:
            query += " AND action = ?"
            params.append(action)

        if keyword:
            query += " AND (original_text LIKE ? OR result_text LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like])

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self._conn.execute(query, params).fetchall()
        return [HistoryRecord.from_row(tuple(r)) for r in rows]

    def get_favorites(self) -> List[HistoryRecord]:
        """获取所有收藏"""
        rows = self._conn.execute(
            "SELECT * FROM history WHERE is_favorite = 1 ORDER BY created_at DESC"
        ).fetchall()
        return [HistoryRecord.from_row(tuple(r)) for r in rows]

    def get_vocabulary(self) -> List[HistoryRecord]:
        """获取生词本"""
        rows = self._conn.execute(
            "SELECT * FROM history WHERE is_vocabulary = 1 ORDER BY created_at DESC"
        ).fetchall()
        return [HistoryRecord.from_row(tuple(r)) for r in rows]

    def get_count(self) -> int:
        """获取总记录数"""
        row = self._conn.execute("SELECT COUNT(*) FROM history").fetchone()
        return row[0] if row else 0

    # ---- 删除 ----

    def delete_record(self, record_id: int) -> bool:
        """删除单条记录"""
        self._conn.execute("DELETE FROM history WHERE id = ?", (record_id,))
        self._conn.commit()
        return True

    def clear_history(self) -> bool:
        """清空所有历史（保留生词本）"""
        self._conn.execute("DELETE FROM history WHERE is_vocabulary = 0")
        self._conn.commit()
        return True

    def cleanup_old(self, keep: int = 1000) -> int:
        """清理旧记录，只保留最近的 N 条（不包括收藏和生词本）"""
        self._conn.execute("""
            DELETE FROM history WHERE id NOT IN (
                SELECT id FROM history
                WHERE is_favorite = 1 OR is_vocabulary = 1
                ORDER BY created_at DESC LIMIT ?
            )
        """, (keep,))
        self._conn.commit()
        return self._conn.total_changes

    def export_to_json(self, filepath: str):
        """导出历史记录为 JSON"""
        import json
        rows = self._conn.execute("SELECT * FROM history ORDER BY created_at DESC").fetchall()
        records = [HistoryRecord.from_row(tuple(r)).to_dict() for r in rows]
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)

    def close(self):
        if self._conn:
            self._conn.close()
