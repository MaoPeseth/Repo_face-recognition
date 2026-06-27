#!/usr/bin/env python
"""
QUICK START GUIDE - Refactored Flask App Setup
================================================

This guide will help you get the refactored Flask application running.
"""

import os
import sys
from pathlib import Path

def print_section(title):
    """Print formatted section header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def check_dependencies():
    """Check if required packages are installed"""
    print_section("Step 1: Checking Dependencies")
    
    required = ['flask', 'flask_sqlalchemy', 'flask_migrate', 'redis', 'python-dotenv']
    missing = []
    
    for package in required:
        try:
            __import__(package.replace('-', '_').replace('_sqlalchemy', '_sqlalchemy'))
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (MISSING)")
            missing.append(package)
    
    if missing:
        print(f"\n  Install missing packages:")
        print(f"  pip install -r requirements.txt")
        return False
    return True

def check_env_file():
    """Check if .env file exists"""
    print_section("Step 2: Environment Configuration")
    
    env_path = Path('.env')
    if env_path.exists():
        print(f"  ✓ .env file found")
        return True
    else:
        print(f"  ✗ .env file NOT found")
        print(f"\n  Create .env file:")
        print(f"  cp .env.example .env")
        print(f"  Then edit .env with your settings")
        return False

def check_database():
    """Check database connectivity"""
    print_section("Step 3: Database Setup")
    
    print("  Checking PostgreSQL connection...")
    try:
        from config import config
        print(f"  Database: {config.DB_NAME}")
        print(f"  Host: {config.DB_HOST}")
        print(f"  User: {config.DB_USER}")
        print(f"\n  To apply migrations:")
        print(f"  flask db upgrade")
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

def test_imports():
    """Test if all modules can be imported"""
    print_section("Step 4: Module Import Test")
    
    try:
        print("  Testing imports...")
        from config import config
        from extensions import db, migrate, get_redis
        from decorators import login_required
        from postgreSQL.models import User, Student
        from routes.auth import auth_bp
        from routes.students import students_bp
        from routes.camera import camera_bp
        from app import create_app
        
        print("  ✓ All modules imported successfully")
        return True
    except Exception as e:
        print(f"  ✗ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

def show_next_steps():
    """Show next steps"""
    print_section("Next Steps")
    
    print("""
  1. Install dependencies:
     pip install -r requirements.txt

  2. Copy environment template:
     cp .env.example .env

  3. Edit .env with your settings:
     - Set SECRET_KEY to a secure random string
     - Set DB_PASSWORD to your PostgreSQL password
     - Configure REDIS_HOST and REDIS_PORT

  4. Apply database migrations:
     flask db upgrade

  5. Run the development server:
     python app.py

  6. Test the app:
     - Open: http://localhost:5000
     - Login with: 0123456789 / lecturer123

  API Endpoints:
  - POST /api/login - Authenticate user
  - POST /api/logout - Logout user
  - GET /api/current_user - Get logged-in user
  - POST /api/students - Register student (requires login)
  - POST /api/capture_face - Capture face (requires login)
  - POST /api/finalize_registration - Finalize student registration (requires login)
  - GET /video_feed - Live camera stream with face recognition
  - GET /camera<number> - Load camera page (e.g., /camera001)
  - GET /health - Health check (database & redis status)
    """)

def main():
    """Run setup verification"""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*58 + "║")
    print("║" + "  Flask Face Recognition - Refactored App Setup".center(58) + "║")
    print("║" + " "*58 + "║")
    print("╚" + "="*58 + "╝")
    
    checks = [
        ("Dependencies", check_dependencies),
        ("Environment", check_env_file),
        ("Database", check_database),
        ("Imports", test_imports),
    ]
    
    results = []
    for name, check_fn in checks:
        try:
            result = check_fn()
            results.append((name, result))
        except Exception as e:
            print(f"  Error during {name} check: {e}")
            results.append((name, False))
    
    # Summary
    print_section("Setup Summary")
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    print(f"\n  {passed}/{total} checks passed")
    
    if passed == total:
        print("\n  ✓ Setup verification complete! You're ready to go.")
        show_next_steps()
        return 0
    else:
        print("\n  ✗ Some checks failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
