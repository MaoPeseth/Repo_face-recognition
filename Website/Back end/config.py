"""
Application Configuration
Loads all environment variables from .env file
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Base configuration with default values"""
    
    # Flask Configuration
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-in-production")
    PERMANENT_SESSION_LIFETIME = 7 * 24 * 60 * 60  # 7 days
    SESSION_COOKIE_SECURE = False  # Set True for HTTPS only
    SESSION_COOKIE_HTTPONLY = True  # Prevent JavaScript access
    SESSION_COOKIE_SAMESITE = "Lax"  # CSRF protection
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    
    # Database Configuration (PostgreSQL)
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "Seth123")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "flaskdb")
    
    # Build PostgreSQL connection URI
    SQLALCHEMY_DATABASE_URI = (
        f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Redis Configuration
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    
    # Camera Configuration
    CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
    FACE_RECOGNITION_THRESHOLD = float(os.getenv("FACE_RECOGNITION_THRESHOLD", "0.4"))
    FPS_SMOOTHING = float(os.getenv("FPS_SMOOTHING", "0.9"))


class DevelopmentConfig(Config):
    """Development environment configuration"""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration"""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing environment configuration"""
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


# Determine which config to use based on FLASK_ENV
env = os.getenv("FLASK_ENV", "development").lower()
if env == "production":
    config = ProductionConfig()
elif env == "testing":
    config = TestingConfig()
else:
    config = DevelopmentConfig()
