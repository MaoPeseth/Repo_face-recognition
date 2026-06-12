"""
core/redis_schedule_indices.py
Manages separate HNSW indices in Redis, one per schedule.

Architecture:
  - Each schedule gets its own HNSW index
  - Index name: idx:faces:schedule:{schedule_id}
  - Embeddings key prefix: schedule:{schedule_id}:person:{student_id}
  
Benefits:
  - Search only 45 students in Class A vs 1000+ globally
  - No cross-class false matches
  - Handles overlapping schedules correctly
"""

import redis
import numpy as np

import config as cfg

VECTOR_DIM = 512


class ScheduleIndicesManager:
    """Manage multiple per-schedule HNSW indices in Redis."""
    
    def __init__(self) -> None:
        self.r = redis.Redis(
            host=cfg.REDIS_HOST,
            port=cfg.REDIS_PORT,
            decode_responses=False
        )
        self.indices_created: set = set()  # Track created indices
    
    def create_schedule_index(self, schedule_id: int, num_students: int) -> bool:
        """
        Create HNSW index for one schedule.
        
        Args:
            schedule_id: Schedule ID (e.g., 42)
            num_students: Number of students in this schedule
        
        Returns:
            True if created/exists, False on error
        
        Redis Index Details:
          Name: idx:faces:schedule:{schedule_id}
          Prefix: schedule:{schedule_id}:person:*
          Fields:
            - name (TEXT)
            - student_id (TEXT)
            - schedule_id (NUMERIC)
            - embedding (VECTOR HNSW)
        """
        index_name = f"idx:faces:schedule:{schedule_id}"
        
        try:
            self.r.execute_command(
                "FT.CREATE", index_name,
                "ON", "HASH",
                "PREFIX", "1", f"schedule:{schedule_id}:person:",
                "SCHEMA",
                "name",         "TEXT",
                "student_id",   "TEXT",
                "schedule_id",  "NUMERIC",
                "embedding",    "VECTOR", "HNSW", "6",
                               "TYPE", "FLOAT32",
                               "DIM", VECTOR_DIM,
                               "DISTANCE_METRIC", "COSINE"
            )
            self.indices_created.add(schedule_id)
            print(f"[Redis] Index created: {index_name} ({num_students} students)")
            return True
        
        except redis.ResponseError as e:
            if "Index already exists" in str(e):
                self.indices_created.add(schedule_id)
                print(f"[Redis] Index already exists: {index_name}")
                return True
            else:
                print(f"[Redis] Error creating index {index_name}: {e}")
                return False
    
    def store_embedding_in_schedule(
        self,
        schedule_id: int,
        student_id: str,
        name: str,
        embedding: np.ndarray
    ) -> bool:
        """
        Store embedding with schedule prefix in Redis.
        
        Args:
            schedule_id: Schedule ID
            student_id: Student ID (e.g., "STU001")
            name: Student name
            embedding: Face embedding (512-dim float32)
        
        Returns:
            True if successful
        
        Redis Key:
          schedule:{schedule_id}:person:{student_id}
        """
        key = f"schedule:{schedule_id}:person:{student_id}"
        
        if embedding.dtype != np.float32:
            embedding = embedding.astype(np.float32)
        
        try:
            self.r.hset(
                key,
                mapping={
                    "student_id": str(student_id),
                    "name": name,
                    "schedule_id": str(schedule_id),
                    "embedding": embedding.tobytes()
                }
            )
            return True
        except Exception as e:
            print(f"[Redis] Error storing embedding for {student_id}: {e}")
            return False
    
    def delete_schedule_index(self, schedule_id: int) -> bool:
        """
        Delete HNSW index for a schedule (e.g., when schedule ends).
        
        Args:
            schedule_id: Schedule ID to delete
        
        Returns:
            True if deleted
        """
        index_name = f"idx:faces:schedule:{schedule_id}"
        
        try:
            self.r.execute_command("FT.DROP", index_name)
            self.indices_created.discard(schedule_id)
            print(f"[Redis] Index deleted: {index_name}")
            return True
        except redis.ResponseError as e:
            if "No such index" in str(e):
                return True  # Already deleted
            print(f"[Redis] Error deleting index: {e}")
            return False
    
    def delete_schedule_embeddings(self, schedule_id: int) -> int:
        """
        Delete all embeddings for a schedule.
        
        Args:
            schedule_id: Schedule ID
        
        Returns:
            Number of keys deleted
        """
        prefix = f"schedule:{schedule_id}:person:"
        keys = self.r.keys(prefix + "*")
        
        if keys:
            deleted = self.r.delete(*keys)
            print(f"[Redis] Deleted {deleted} embeddings for schedule {schedule_id}")
            return deleted
        return 0
    
    def get_index_stats(self, schedule_id: int) -> dict:
        """
        Get statistics about a schedule's index.
        
        Args:
            schedule_id: Schedule ID
        
        Returns:
            dict with {schedule_id, embedding_count, index_status}
        """
        prefix = f"schedule:{schedule_id}:person:"
        keys = self.r.keys(prefix + "*")
        
        index_name = f"idx:faces:schedule:{schedule_id}"
        index_exists = index_name in self.indices_created
        
        return {
            "schedule_id": schedule_id,
            "embedding_count": len(keys),
            "index_exists": index_exists,
            "index_name": index_name
        }
    
    def search_in_schedule(
        self,
        embedding: np.ndarray,
        schedule_id: int,
        threshold: float = 0.40,
        limit: int = 1
    ) -> list:
        """
        Search face ONLY in a specific schedule's index.
        
        Args:
            embedding: Query face vector (512-dim)
            schedule_id: Which schedule/class to search
            threshold: Max cosine distance
            limit: Top K matches
        
        Returns:
            List of matches: [{student_id, name, distance}, ...]
            Empty list if no match or index not found
        
        Uses Index:
          idx:faces:schedule:{schedule_id}
        """
        index_name = f"idx:faces:schedule:{schedule_id}"
        
        if embedding.dtype != np.float32:
            embedding = embedding.astype(np.float32)
        
        try:
            response = self.r.execute_command(
                "FT.SEARCH", index_name,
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
                    fd = {}
                    for j in range(0, len(fields) - 1, 2):
                        k = fields[j].decode() if isinstance(fields[j], bytes) else str(fields[j])
                        fd[k] = fields[j + 1]
                    
                    if "dist" not in fd or "student_id" not in fd or "name" not in fd:
                        continue
                    
                    distance = float(fd["dist"])
                    if distance < threshold:
                        results.append({
                            "student_id": fd["student_id"].decode() if isinstance(fd["student_id"], bytes) else str(fd["student_id"]),
                            "name": fd["name"].decode() if isinstance(fd["name"], bytes) else str(fd["name"]),
                            "distance": distance
                        })
            
            return results
        
        except redis.ResponseError as e:
            if "No such index" in str(e):
                print(f"[Redis] Index not found: {index_name}")
            else:
                print(f"[Redis] Search error in {index_name}: {e}")
            return []
        except Exception as e:
            print(f"[Redis] Unexpected error searching schedule {schedule_id}: {e}")
            return []
