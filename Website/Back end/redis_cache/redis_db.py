"""
Redis Database Module - Face Recognition Vector Search
Stores face embeddings linked to Student_ID and English names

Fixes applied:
  - search_similar_faces now respects the `limit` parameter (KNN was hardcoded to 1)
"""

import redis
import numpy as np

from extensions import get_redis

INDEX_NAME = "idx:faces"
VECTOR_DIM = 512

# ============================================================================
# Redis Storage Structure
# ============================================================================
#
# Key: person:{student_id}
# Fields:
#   - name:       English name (for display during recognition)
#   - embedding:  face vector in binary float32 (for similarity search)
#   - student_id: the student ID string (for reference)
#
# INDEX: idx:faces (HNSW vector search)
#   - name      → TEXT field
#   - embedding → VECTOR field (COSINE distance, DIM=512)
#


def create_hnsw_index():
    """
    Create HNSW vector search index in Redis.
    Safe to call on every startup — skips if already exists.
    """
    r = get_redis()
    try:
        r.execute_command(
            "FT.CREATE", INDEX_NAME,
            "ON", "HASH",
            "PREFIX", "1", "person:",
            "SCHEMA",
            "name", "TEXT",
            "embedding", "VECTOR", "HNSW", "6",
            "TYPE", "FLOAT32",
            "DIM", VECTOR_DIM,
            "DISTANCE_METRIC", "COSINE"
        )
        print("[OK] HNSW index created for face recognition")
    except redis.ResponseError as e:
        if "Index already exists" in str(e):
            print("[INFO] HNSW index already exists")
        else:
            raise e


def save_embedding(student_id, name_en, embedding):
    """
    Save face embedding to Redis.
    Refuses to overwrite — use update_embedding() to replace.

    Args:
        student_id (str|int): Student ID from PostgreSQL
        name_en    (str):     English name for display
        embedding  (ndarray): float32 face embedding (shape: 512,)

    Returns:
        bool: True if saved, False if student_id already exists
    """
    r = get_redis()
    key = f"person:{student_id}"

    if r.exists(key):
        print(f"[WARN] Student {student_id} already has an embedding. Use update_embedding() instead.")
        return False

    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)

    r.hset(
        key,
        mapping={
            "student_id": str(student_id),
            "name":       name_en,
            "embedding":  embedding.tobytes()
        }
    )
    print(f"[OK] Embedding saved for student {student_id}: {name_en}")
    return True


def save_embedding_variant(key_suffix: str, student_id: str, name_en: str, embedding: np.ndarray) -> bool:
    """
    Save one appearance variant for a student.
    key_suffix  = "{student_id}:{variant}"  e.g. "STU001:normal"
    student_id  = base student ID stored in the hash (returned by search)
    The HNSW index covers all person:* keys, so all 3 variants are
    searched automatically and the closest one wins at recognition time.
    """
    r = get_redis()
    key = f"person:{key_suffix}"
    if r.exists(key):
        return False
    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)
    r.hset(key, mapping={
        "student_id": str(student_id),
        "name":       name_en,
        "embedding":  embedding.tobytes(),
    })
    print(f"[OK] Variant saved  key={key}  student={student_id}  name={name_en}")
    return True


def upsert_embedding_variant(key_suffix: str, student_id: str, name_en: str, embedding: np.ndarray) -> bool:
    """Save or replace one appearance variant in Redis."""
    r = get_redis()
    key = f"person:{key_suffix}"
    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)
    r.hset(key, mapping={
        "student_id": str(student_id),
        "name":       name_en,
        "embedding":  embedding.tobytes(),
    })
    print(f"[OK] Variant upserted  key={key}  student={student_id}  name={name_en}")
    return True


def delete_student_all_variants(student_id):
    """Delete all variant embeddings for a student (normal, glasses, mask + legacy key)."""
    r = get_redis()
    keys = [
        f"person:{student_id}",
        f"person:{student_id}:normal",
        f"person:{student_id}:glasses",
        f"person:{student_id}:mask",
    ]
    deleted = sum(1 for k in keys if r.delete(k))
    print(f"[OK] Deleted {deleted} embedding key(s) for student {student_id}")
    return deleted > 0


def update_embedding(student_id, name_en, embedding):
    """
    Update face embedding for an existing student.

    Args:
        student_id (str|int): Student ID from PostgreSQL
        name_en    (str):     Updated English name
        embedding  (ndarray): Updated float32 face embedding

    Returns:
        bool: True if updated, False if student not found
    """
    r = get_redis()
    key = f"person:{student_id}"

    if not r.exists(key):
        print(f"[WARN] Student {student_id} not found in Redis")
        return False

    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)

    r.hset(
        key,
        mapping={
            "student_id": str(student_id),
            "name":       name_en,
            "embedding":  embedding.tobytes()
        }
    )
    print(f"[OK] Embedding updated for student {student_id}: {name_en}")
    return True


def get_student_embedding(student_id):
    """
    Retrieve stored embedding and name for a student.

    Args:
        student_id (str|int): Student ID to retrieve

    Returns:
        dict | None: { student_id, name, embedding } or None if not found
    """
    r = get_redis()
    key = f"person:{student_id}"

    if not r.exists(key):
        return None

    data = r.hgetall(key)
    if data:
        return {
            "student_id": int(data[b"student_id"]),
            "name":       data[b"name"].decode(),
            "embedding":  np.frombuffer(data[b"embedding"], dtype=np.float32)
        }
    return None


def delete_student_embedding(student_id):
    """
    Delete face embedding for a student from Redis.

    Args:
        student_id (str|int): Student ID to delete

    Returns:
        bool: True if deleted, False if not found
    """
    r = get_redis()
    key = f"person:{student_id}"

    if not r.exists(key):
        print(f"[WARN] Student {student_id} not found in Redis")
        return False

    r.delete(key)
    print(f"[OK] Embedding deleted for student {student_id}")
    return True


def search_similar_faces(embedding, threshold=0.4, limit=1):
    """
    Search for similar face embeddings using HNSW vector similarity.

    Args:
        embedding  (ndarray): Query face embedding (float32, shape: 512,)
        threshold  (float):   Max cosine distance to accept (0=identical, 1=opposite)
        limit      (int):     Number of top results to return

    Returns:
        list[dict]: Each dict has { student_id, name, distance }
                    Empty list if no match found within threshold.
    """
    r = get_redis()
    if embedding.dtype != np.float32:
        embedding = embedding.astype(np.float32)

    try:
        # FIX: use limit parameter instead of hardcoded KNN 1
        response = r.execute_command(
            "FT.SEARCH", INDEX_NAME,
            f"*=>[KNN {limit} @embedding $vec AS dist]",
            "PARAMS", "2", "vec", embedding.tobytes(),
            "SORTBY", "dist",
            "RETURN", "3", "student_id", "name", "dist",
            "DIALECT", "2"
        )

        results = []
        if response[0] > 0:
            for i in range(1, len(response), 2):
                fields = response[i + 1]
                # parse as dict — Redis does not guarantee field order
                fd = {}
                for j in range(0, len(fields) - 1, 2):
                    k = fields[j].decode() if isinstance(fields[j], bytes) else str(fields[j])
                    fd[k] = fields[j + 1]
                if "dist" not in fd or "student_id" not in fd or "name" not in fd:
                    continue
                distance   = float(fd["dist"])
                student_id = fd["student_id"].decode() if isinstance(fd["student_id"], bytes) else str(fd["student_id"])
                name       = fd["name"].decode()       if isinstance(fd["name"],       bytes) else str(fd["name"])

                if distance < threshold:
                    results.append({
                        "student_id": student_id,
                        "name":       name,
                        "distance":   distance
                    })

        return results

    except Exception as e:
        print(f"[ERROR] Vector search failed: {str(e)}")
        return []
