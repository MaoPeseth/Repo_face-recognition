"""
Flask Extensions - Centralized instances for db, redis, and migrate
This module prevents circular import issues by creating all extensions
outside of the app.py file and initializing them with the app later.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import redis

# Initialize SQLAlchemy (will be configured with app later)
db = SQLAlchemy()

# Initialize Flask-Migrate (will be configured with app and db later)
migrate = Migrate()

# Redis client will be initialized after config is loaded
redis_client = None


def init_redis(host="localhost", port=6379):
    """Initialize Redis client with configuration from app.config"""
    global redis_client
    redis_client = redis.Redis(
        host=host, 
        port=port, 
        decode_responses=False
    )
    return redis_client


def get_redis():
    """Get the global Redis client"""
    global redis_client
    if redis_client is None:
        redis_client = init_redis()
    return redis_client
