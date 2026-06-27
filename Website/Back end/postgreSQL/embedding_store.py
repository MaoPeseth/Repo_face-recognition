"""
Persistent face embedding storage.

PostgreSQL is the master copy. Redis stores the same embeddings only as a
fast HNSW cache and can be rebuilt from this table after a restart.
"""

import base64
from typing import Union

import numpy as np

from extensions import db, get_redis
from postgreSQL.models import FaceEmbedding, Student


def _bytes_from_embedding(embedding: Union[np.ndarray, bytes]) -> bytes:
    if isinstance(embedding, bytes):
        return embedding
    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)
    return embedding.tobytes()


def persist_face_embedding(
    key_suffix: str,
    student_id: str,
    name: str,
    embedding: Union[np.ndarray, bytes],
    variant: str = "normal",
) -> FaceEmbedding:
    """Upsert a face embedding in PostgreSQL and mark the student registered."""
    row = db.session.get(FaceEmbedding, key_suffix)
    emb_bytes = _bytes_from_embedding(embedding)

    if row is None:
        row = FaceEmbedding(
            key_suffix=key_suffix,
            student_id=student_id,
            name=name,
            variant=variant,
            embedding=emb_bytes,
        )
        db.session.add(row)
    else:
        row.student_id = student_id
        row.name = name
        row.variant = variant
        row.embedding = emb_bytes

    student = db.session.get(Student, student_id)
    if student:
        student.face_registered = True

    return row


def delete_persisted_embeddings(student_id: str) -> int:
    """Delete all persistent embeddings for a student."""
    rows = FaceEmbedding.query.filter_by(student_id=student_id).all()
    count = len(rows)
    for row in rows:
        db.session.delete(row)
    student = db.session.get(Student, student_id)
    if student:
        student.face_registered = False
    return count


def write_embedding_to_redis(row: FaceEmbedding) -> None:
    """Write one persisted embedding row into the Redis HNSW hash space."""
    r = get_redis()
    r.hset(
        f"person:{row.key_suffix}",
        mapping={
            "student_id": row.student_id,
            "name": row.name,
            "embedding": row.embedding,
        },
    )


def rebuild_redis_from_postgres(remove_stale: bool = False) -> int:
    """
    Rebuild Redis embedding hashes from PostgreSQL.

    remove_stale=False avoids deleting temporary/dev Redis keys on startup.
    """
    rows = FaceEmbedding.query.all()
    r = get_redis()

    for row in rows:
        write_embedding_to_redis(row)

    if remove_stale:
        expected = {f"person:{row.key_suffix}" for row in rows}
        existing = {
            key.decode() if isinstance(key, bytes) else key
            for key in r.keys("person:*")
        }
        for key in existing - expected:
            r.delete(key)

    return len(rows)


def backfill_postgres_from_redis() -> int:
    """
    One-time compatibility bridge for embeddings saved before this table existed.
    Only imports keys whose student already exists in PostgreSQL.
    """
    r = get_redis()
    imported = 0
    cursor = 0

    while True:
        cursor, keys = r.scan(cursor, match="person:*", count=100)
        for raw_key in keys:
            key = raw_key.decode() if isinstance(raw_key, bytes) else raw_key
            key_suffix = key[len("person:"):]

            if db.session.get(FaceEmbedding, key_suffix):
                continue

            data = r.hgetall(raw_key)
            if not data or b"embedding" not in data:
                continue

            student_id = (data.get(b"student_id") or key_suffix.encode()).decode()
            name = (data.get(b"name") or student_id.encode()).decode()
            if not db.session.get(Student, student_id):
                continue

            variant = key_suffix.split(":", 1)[1] if ":" in key_suffix else "normal"
            persist_face_embedding(
                key_suffix,
                student_id,
                name,
                data[b"embedding"],
                variant,
            )
            imported += 1

        if cursor == 0:
            break

    if imported:
        db.session.commit()
    return imported


def embedding_entries_for_sync():
    """Return JSON-ready embeddings for edge sync."""
    entries = []
    for row in FaceEmbedding.query.order_by(FaceEmbedding.key_suffix).all():
        entries.append({
            "key": row.key_suffix,
            "student_id": row.student_id,
            "name": row.name,
            "embedding": base64.b64encode(row.embedding).decode(),
        })
    return entries
