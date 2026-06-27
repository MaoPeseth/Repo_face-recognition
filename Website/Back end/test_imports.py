"""
Quick import verification script
Tests that all refactored modules can be imported without errors
Run: python test_imports.py
"""

import sys
import os

# Add Back end directory to path
sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    print("Testing imports...")
    
    try:
        print("✓ Importing config...")
        from config import config
        assert hasattr(config, 'SQLALCHEMY_DATABASE_URI')
        print(f"  - Using database: {config.DB_NAME}")
        
        print("✓ Importing extensions...")
        from extensions import db, migrate, get_redis
        print("  - db, migrate, redis_client initialized")
        
        print("✓ Importing decorators...")
        from decorators import login_required
        print("  - login_required decorator available")
        
        print("✓ Importing postgreSQL models...")
        from postgreSQL.models import User, Student
        print("  - User and Student models loaded")
        
        print("✓ Importing auth blueprint...")
        from routes.auth import auth_bp
        print(f"  - auth routes: {auth_bp.url_prefix}")
        
        print("✓ Importing students blueprint...")
        from routes.students import students_bp
        print(f"  - students routes: {students_bp.url_prefix}")
        
        print("✓ Importing camera blueprint...")
        from routes.camera import camera_bp
        print("  - camera routes loaded")
        
        print("✓ Importing app factory...")
        from app import create_app
        print("  - create_app factory available")
        
        print("\n✓ All imports successful!")
        return True
        
    except Exception as e:
        print(f"\n✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
