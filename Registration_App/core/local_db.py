"""
Registration_App/core/local_db.py
===================================
Local SQLite storage for offline-first registration.
Students are saved locally first, then synced to cloud.
"""

import os
import shutil
import sqlite3
from typing import Optional

import numpy as np

from config import DB_PATH, PHOTOS_DIR


def _conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    """Create or migrate the local database."""
    os.makedirs(PHOTOS_DIR, exist_ok=True)
    conn = _conn()
    _ensure_schema(conn)
    conn.commit()
    conn.close()
    print(f"[DB] Local database ready: {DB_PATH}")


def _ensure_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pending_students (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id        TEXT    NOT NULL UNIQUE,
            name_en           TEXT    NOT NULL,
            name_kh           TEXT    DEFAULT '',
            year              INTEGER DEFAULT NULL,
            section           TEXT    DEFAULT '',
            contact           TEXT    DEFAULT '',
            photo_path        TEXT    DEFAULT NULL,
            embedding         BLOB    DEFAULT NULL,
            student_synced    INTEGER DEFAULT 0,
            face_synced       INTEGER DEFAULT 0,
            synced            INTEGER DEFAULT 0,
            sync_error        TEXT    DEFAULT NULL,
            created_at        TEXT    DEFAULT CURRENT_TIMESTAMP,
            synced_at         TEXT    DEFAULT NULL,
            profile_synced_at TEXT    DEFAULT NULL,
            face_synced_at    TEXT    DEFAULT NULL
        )
    """)

    columns = _columns(conn)
    embedding_col = columns.get("embedding")
    needs_rebuild = bool(embedding_col and embedding_col["notnull"])

    if needs_rebuild:
        _rebuild_nullable_embedding_table(conn)
        columns = _columns(conn)

    required_columns = {
        "student_synced": "INTEGER DEFAULT 0",
        "face_synced": "INTEGER DEFAULT 0",
        "profile_synced_at": "TEXT DEFAULT NULL",
        "face_synced_at": "TEXT DEFAULT NULL",
    }
    for name, definition in required_columns.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE pending_students ADD COLUMN {name} {definition}")

    conn.execute("""
        UPDATE pending_students
        SET student_synced = CASE
                WHEN COALESCE(student_synced, 0) = 1 OR COALESCE(synced, 0) = 1
                THEN 1 ELSE 0 END,
            face_synced = CASE
                WHEN embedding IS NOT NULL
                     AND (COALESCE(face_synced, 0) = 1 OR COALESCE(synced, 0) = 1)
                THEN 1 ELSE 0 END,
            profile_synced_at = CASE
                WHEN profile_synced_at IS NULL AND COALESCE(synced, 0) = 1
                THEN synced_at ELSE profile_synced_at END,
            face_synced_at = CASE
                WHEN face_synced_at IS NULL AND COALESCE(synced, 0) = 1
                THEN synced_at ELSE face_synced_at END
    """)
    _refresh_full_sync_flags(conn)


def _columns(conn):
    rows = conn.execute("PRAGMA table_info(pending_students)").fetchall()
    return {
        row[1]: {
            "type": row[2],
            "notnull": bool(row[3]),
            "default": row[4],
            "pk": bool(row[5]),
        }
        for row in rows
    }


def _rebuild_nullable_embedding_table(conn):
    conn.execute("ALTER TABLE pending_students RENAME TO pending_students_old")
    conn.execute("""
        CREATE TABLE pending_students (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id        TEXT    NOT NULL UNIQUE,
            name_en           TEXT    NOT NULL,
            name_kh           TEXT    DEFAULT '',
            year              INTEGER DEFAULT NULL,
            section           TEXT    DEFAULT '',
            contact           TEXT    DEFAULT '',
            photo_path        TEXT    DEFAULT NULL,
            embedding         BLOB    DEFAULT NULL,
            student_synced    INTEGER DEFAULT 0,
            face_synced       INTEGER DEFAULT 0,
            synced            INTEGER DEFAULT 0,
            sync_error        TEXT    DEFAULT NULL,
            created_at        TEXT    DEFAULT CURRENT_TIMESTAMP,
            synced_at         TEXT    DEFAULT NULL,
            profile_synced_at TEXT    DEFAULT NULL,
            face_synced_at    TEXT    DEFAULT NULL
        )
    """)
    old_columns = _columns_for_table(conn, "pending_students_old")
    select_exprs = []
    target_columns = [
        "id", "student_id", "name_en", "name_kh", "year", "section",
        "contact", "photo_path", "embedding", "student_synced", "face_synced",
        "synced", "sync_error", "created_at", "synced_at",
        "profile_synced_at", "face_synced_at",
    ]
    for col in target_columns:
        if col in old_columns:
            select_exprs.append(col)
        elif col == "student_synced":
            select_exprs.append("COALESCE(synced, 0)")
        elif col == "face_synced":
            select_exprs.append("CASE WHEN embedding IS NOT NULL THEN COALESCE(synced, 0) ELSE 0 END")
        elif col in ("profile_synced_at", "face_synced_at"):
            select_exprs.append("synced_at")
        else:
            select_exprs.append("NULL")

    conn.execute(f"""
        INSERT INTO pending_students ({", ".join(target_columns)})
        SELECT {", ".join(select_exprs)}
        FROM pending_students_old
    """)
    conn.execute("DROP TABLE pending_students_old")


def _columns_for_table(conn, table):
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {row[1] for row in rows}


def _refresh_full_sync_flags(conn):
    conn.execute("""
        UPDATE pending_students
        SET synced = CASE
                WHEN COALESCE(student_synced, 0) = 1
                     AND (embedding IS NULL OR COALESCE(face_synced, 0) = 1)
                THEN 1 ELSE 0 END,
            synced_at = CASE
                WHEN COALESCE(student_synced, 0) = 1
                     AND (embedding IS NULL OR COALESCE(face_synced, 0) = 1)
                THEN COALESCE(face_synced_at, profile_synced_at, synced_at)
                ELSE synced_at END
    """)


def _copy_photo(student_id: str, photo_path: Optional[str]) -> Optional[str]:
    if not photo_path:
        return None
    photo_path = os.path.abspath(photo_path)
    if not os.path.exists(photo_path):
        raise FileNotFoundError(photo_path)

    os.makedirs(PHOTOS_DIR, exist_ok=True)
    ext = os.path.splitext(photo_path)[1] or ".jpg"
    dest = os.path.join(PHOTOS_DIR, f"{student_id}{ext}")
    if os.path.abspath(dest).lower() != photo_path.lower():
        shutil.copy2(photo_path, dest)
    return dest


def save_imported_student(
    student_id: str,
    name_en: str,
    name_kh: str = "",
    year: Optional[int] = None,
    section: str = "",
    contact: str = "",
    photo_path: Optional[str] = None,
) -> bool:
    """Save a profile-only student row imported from Excel."""
    try:
        stored_photo = _copy_photo(student_id, photo_path) if photo_path else None
        conn = _conn()
        conn.execute("""
            INSERT INTO pending_students
              (student_id, name_en, name_kh, year, section, contact,
               photo_path, embedding, student_synced, face_synced, synced,
               sync_error)
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 0, 0, 0, NULL)
            ON CONFLICT(student_id) DO UPDATE SET
              name_en        = excluded.name_en,
              name_kh        = excluded.name_kh,
              year           = excluded.year,
              section        = excluded.section,
              contact        = excluded.contact,
              photo_path     = COALESCE(excluded.photo_path, pending_students.photo_path),
              student_synced = 0,
              synced         = 0,
              sync_error     = NULL
        """, (
            student_id, name_en, name_kh or "", year, section or "",
            contact or "", stored_photo,
        ))
        conn.commit()
        conn.close()
        print(f"[DB] Imported profile: {student_id} ({name_en})")
        return True
    except Exception as e:
        print(f"[DB] Import save error: {e}")
        return False


def save_student(
    student_id: str,
    name_en: str,
    name_kh: str,
    year: Optional[int],
    section: str,
    contact: str,
    embedding: np.ndarray,
    photo_path: Optional[str] = None,
    keep_profile_sync: bool = False,
) -> bool:
    """Save or update a student after face registration."""
    emb_bytes = embedding.astype(np.float32).tobytes()
    try:
        stored_photo = _copy_photo(student_id, photo_path) if photo_path else None
        conn = _conn()
        if keep_profile_sync:
            profile_sync_sql = """
              student_synced    = pending_students.student_synced,
              profile_synced_at = pending_students.profile_synced_at,
            """
        else:
            profile_sync_sql = """
              student_synced    = 0,
              profile_synced_at = NULL,
            """

        conn.execute(f"""
            INSERT INTO pending_students
              (student_id, name_en, name_kh, year, section, contact,
               photo_path, embedding, student_synced, face_synced, synced,
               sync_error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, NULL)
            ON CONFLICT(student_id) DO UPDATE SET
              name_en           = excluded.name_en,
              name_kh           = excluded.name_kh,
              year              = excluded.year,
              section           = excluded.section,
              contact           = excluded.contact,
              photo_path        = COALESCE(excluded.photo_path, pending_students.photo_path),
              embedding         = excluded.embedding,
              {profile_sync_sql}
              face_synced       = 0,
              face_synced_at    = NULL,
              synced            = 0,
              sync_error        = NULL,
              created_at        = CURRENT_TIMESTAMP
        """, (
            student_id, name_en, name_kh or "", year, section or "",
            contact or "", stored_photo, emb_bytes,
        ))
        _refresh_full_sync_flags(conn)
        conn.commit()
        conn.close()
        print(f"[DB] Saved face locally: {student_id} ({name_en})")
        return True
    except Exception as e:
        print(f"[DB] Save error: {e}")
        return False


def get_unsynced() -> list:
    """Return rows needing profile or face sync."""
    conn = _conn()
    rows = conn.execute("""
        SELECT id, student_id, name_en, name_kh, year, section,
               contact, photo_path, embedding, student_synced, face_synced
        FROM pending_students
        WHERE COALESCE(student_synced, 0) = 0
           OR (embedding IS NOT NULL AND COALESCE(face_synced, 0) = 0)
        ORDER BY created_at ASC
    """).fetchall()
    conn.close()
    return rows


def get_all() -> list:
    """Return all students with sync and face-registration status."""
    conn = _conn()
    rows = conn.execute("""
        SELECT student_id, name_en, year, section,
               student_synced, face_synced, embedding IS NOT NULL,
               synced, sync_error, created_at, profile_synced_at, face_synced_at
        FROM pending_students
        ORDER BY created_at DESC
    """).fetchall()
    conn.close()
    return rows


def get_student(student_id: str) -> Optional[dict]:
    conn = _conn()
    row = conn.execute("""
        SELECT student_id, name_en, name_kh, year, section, contact,
               photo_path, embedding IS NOT NULL, student_synced, face_synced
        FROM pending_students
        WHERE student_id=?
    """, (student_id,)).fetchone()
    conn.close()
    if not row:
        return None
    keys = [
        "student_id", "name_en", "name_kh", "year", "section", "contact",
        "photo_path", "has_face", "student_synced", "face_synced",
    ]
    return dict(zip(keys, row))


def get_students_needing_face() -> list:
    conn = _conn()
    rows = conn.execute("""
        SELECT student_id, name_en, name_kh, year, section, contact, photo_path
        FROM pending_students
        WHERE embedding IS NULL
        ORDER BY created_at DESC
    """).fetchall()
    conn.close()
    return rows


def count_pending() -> int:
    conn = _conn()
    n = conn.execute("""
        SELECT COUNT(*)
        FROM pending_students
        WHERE COALESCE(student_synced, 0) = 0
           OR (embedding IS NOT NULL AND COALESCE(face_synced, 0) = 0)
    """).fetchone()[0]
    conn.close()
    return n


def count_total() -> int:
    conn = _conn()
    n = conn.execute("SELECT COUNT(*) FROM pending_students").fetchone()[0]
    conn.close()
    return n


def count_needing_face() -> int:
    conn = _conn()
    n = conn.execute(
        "SELECT COUNT(*) FROM pending_students WHERE embedding IS NULL"
    ).fetchone()[0]
    conn.close()
    return n


def mark_profile_synced(row_id: int):
    conn = _conn()
    conn.execute("""
        UPDATE pending_students
        SET student_synced=1,
            profile_synced_at=CURRENT_TIMESTAMP,
            sync_error=NULL
        WHERE id=?
    """, (row_id,))
    _refresh_full_sync_flags(conn)
    conn.commit()
    conn.close()


def mark_face_synced(row_id: int):
    conn = _conn()
    conn.execute("""
        UPDATE pending_students
        SET face_synced=1,
            face_synced_at=CURRENT_TIMESTAMP,
            sync_error=NULL
        WHERE id=?
    """, (row_id,))
    _refresh_full_sync_flags(conn)
    conn.commit()
    conn.close()


def mark_synced(row_id: int):
    """Compatibility helper for older callers."""
    conn = _conn()
    conn.execute("""
        UPDATE pending_students
        SET student_synced=1,
            face_synced=CASE WHEN embedding IS NOT NULL THEN 1 ELSE face_synced END,
            profile_synced_at=COALESCE(profile_synced_at, CURRENT_TIMESTAMP),
            face_synced_at=CASE
                WHEN embedding IS NOT NULL THEN COALESCE(face_synced_at, CURRENT_TIMESTAMP)
                ELSE face_synced_at END,
            sync_error=NULL
        WHERE id=?
    """, (row_id,))
    _refresh_full_sync_flags(conn)
    conn.commit()
    conn.close()


def mark_error(row_id: int, error: str):
    conn = _conn()
    conn.execute("""
        UPDATE pending_students
        SET sync_error=?
        WHERE id=?
    """, (error[:200], row_id))
    conn.commit()
    conn.close()


def delete_student(student_id: str):
    conn = _conn()
    conn.execute("DELETE FROM pending_students WHERE student_id=?", (student_id,))
    conn.commit()
    conn.close()
