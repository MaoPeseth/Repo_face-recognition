#!/usr/bin/env python
"""
Test script to verify Flask session handling with login flow
This tests login -> protected route -> logout flow
"""

import requests
import json
from urllib.parse import urljoin

BASE_URL = "http://localhost:5000"

def test_login_session():
    """Test login and session persistence"""
    
    print("\n" + "="*60)
    print("TESTING FLASK SESSION LOGIN FLOW")
    print("="*60)
    
    # Create a session to persist cookies
    session = requests.Session()
    
    # Test 1: Login
    print("\n[1] Testing LOGIN...")
    login_data = {
        "phoneNumber": "0123456789",
        "password": "lecturer123"
    }
    
    response = session.post(
        urljoin(BASE_URL, "/api/login"),
        json=login_data
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print(f"Cookies set: {dict(session.cookies)}")
    
    if response.status_code != 200:
        print("❌ LOGIN FAILED!")
        return False
    
    print("✅ Login successful")
    
    # Test 2: Check current user
    print("\n[2] Testing CURRENT_USER endpoint...")
    response = session.get(urljoin(BASE_URL, "/api/current_user"))
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.json() is None:
        print("❌ Session not persisted!")
        return False
    
    print("✅ Session persisted correctly")
    
    # Test 3: Test protected route (register student)
    print("\n[3] Testing PROTECTED ROUTE (/api/students)...")
    student_data = {
        "studentId": "S001",
        "nameEnglish": "Test Student",
        "nameKhmer": "សិស្ស",
        "year": "1",
        "contact": "123456789"
    }
    
    response = session.post(
        urljoin(BASE_URL, "/api/students"),
        json=student_data
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 401:
        print("❌ PROTECTED ROUTE RETURNED 401 - Session lost!")
        return False
    elif response.status_code == 200:
        print("✅ Protected route accessible with valid session")
    
    # Test 4: Logout
    print("\n[4] Testing LOGOUT...")
    response = session.post(urljoin(BASE_URL, "/api/logout"))
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    # Test 5: Try protected route after logout (should fail)
    print("\n[5] Testing PROTECTED ROUTE after logout (should fail)...")
    response = session.post(
        urljoin(BASE_URL, "/api/students"),
        json=student_data
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 401:
        print("✅ Correctly denied access after logout")
    else:
        print("❌ Should have denied access after logout!")
        return False
    
    print("\n" + "="*60)
    print("✅ ALL TESTS PASSED!")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = test_login_session()
        exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
