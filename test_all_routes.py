#!/usr/bin/env python3
"""
Test all Flask API routes systematically
Tests every blueprint and endpoint
Shows detailed results for verification
"""

import requests
import json
import sys
import time
from typing import Optional, Tuple, Dict, Any

class APITester:
    def __init__(self, base_url: str = "http://localhost:8080"):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()
        self.results = []
        self.test_data = {
            "student_id": "TEST001",
            "name_en": "Test Student",
            "name_kh": "សាកល្បង",
            "year": 1,
            "section": "A",
        }
    
    def log(self, status: str, message: str, details: Optional[str] = None):
        """Log test results"""
        symbol = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⏳"
        print(f"{symbol} {message}")
        if details:
            print(f"   └─ {details}")
        self.results.append({"status": status, "message": message, "details": details})
    
    def test_health(self) -> bool:
        """Test API health check"""
        print("\n" + "="*60)
        print("TEST 1: HEALTH CHECK")
        print("="*60)
        
        try:
            resp = self.session.get(f"{self.base_url}/api/health", timeout=5)
            if resp.status_code == 200:
                self.log("PASS", "Health check", f"Status: {resp.status_code}")
                return True
            else:
                self.log("FAIL", "Health check", f"Status: {resp.status_code}")
                return False
        except Exception as e:
            self.log("FAIL", "Health check", f"Error: {str(e)}")
            return False
    
    def test_login(self) -> bool:
        """Test authentication"""
        print("\n" + "="*60)
        print("TEST 2: AUTHENTICATION")
        print("="*60)
        
        try:
            resp = self.session.post(
                f"{self.base_url}/api/auth/login",
                json={"username": "admin", "password": "admin"},
                timeout=5
            )
            
            if resp.status_code == 200:
                data = resp.json()
                if "token" in data:
                    self.token = data["token"]
                    self.session.headers.update({"Authorization": f"Bearer {self.token}"})
                    self.log("PASS", "Login successful", f"Token received")
                    return True
                else:
                    self.log("FAIL", "Login response missing token", f"Response: {data}")
                    return False
            else:
                self.log("FAIL", f"Login failed with status {resp.status_code}", f"Response: {resp.text}")
                return False
        except Exception as e:
            self.log("FAIL", "Login error", f"Error: {str(e)}")
            return False
    
    def test_current_user(self) -> bool:
        """Test get current user"""
        print("\n" + "="*60)
        print("TEST 3: GET CURRENT USER")
        print("="*60)
        
        try:
            resp = self.session.get(f"{self.base_url}/api/auth/me", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                self.log("PASS", "Get current user", f"User: {data.get('username', 'N/A')}")
                return True
            else:
                self.log("FAIL", f"Status {resp.status_code}", f"Response: {resp.text}")
                return False
        except Exception as e:
            self.log("FAIL", "Get current user error", f"Error: {str(e)}")
            return False
    
    def test_student_crud(self) -> bool:
        """Test student create, read, update, delete"""
        print("\n" + "="*60)
        print("TEST 4: STUDENT CRUD OPERATIONS")
        print("="*60)
        
        all_pass = True
        
        # CREATE
        try:
            resp = self.session.post(
                f"{self.base_url}/api/students",
                json=self.test_data,
                timeout=5
            )
            if resp.status_code == 201:
                self.log("PASS", "Create student", f"Student ID: {self.test_data['student_id']}")
            else:
                self.log("FAIL", f"Create student - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "Create student error", f"Error: {str(e)}")
            all_pass = False
        
        # READ
        try:
            resp = self.session.get(
                f"{self.base_url}/api/students/{self.test_data['student_id']}",
                timeout=5
            )
            if resp.status_code == 200:
                data = resp.json()
                self.log("PASS", "Get student", f"Name: {data.get('name_en', 'N/A')}")
            else:
                self.log("FAIL", f"Get student - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "Get student error", f"Error: {str(e)}")
            all_pass = False
        
        # UPDATE
        try:
            update_data = {"name_en": "Updated Test Student", "year": 2}
            resp = self.session.put(
                f"{self.base_url}/api/students/{self.test_data['student_id']}",
                json=update_data,
                timeout=5
            )
            if resp.status_code == 200:
                self.log("PASS", "Update student", f"Updated year to 2")
            else:
                self.log("FAIL", f"Update student - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "Update student error", f"Error: {str(e)}")
            all_pass = False
        
        # LIST
        try:
            resp = self.session.get(f"{self.base_url}/api/students", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                self.log("PASS", "List students", f"Total: {len(data)}")
            else:
                self.log("FAIL", f"List students - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "List students error", f"Error: {str(e)}")
            all_pass = False
        
        return all_pass
    
    def test_embedding(self) -> bool:
        """Test embedding registration"""
        print("\n" + "="*60)
        print("TEST 5: FACE EMBEDDING REGISTRATION")
        print("="*60)
        
        # Generate test embedding (512 random floats, normalized)
        import numpy as np
        test_emb = np.random.randn(512).astype(np.float32)
        test_emb = test_emb / np.linalg.norm(test_emb)  # normalize
        
        try:
            resp = self.session.post(
                f"{self.base_url}/api/embeddings/register",
                json={
                    "student_id": self.test_data["student_id"],
                    "name_en": self.test_data["name_en"],
                    "embedding": test_emb.tolist()
                },
                timeout=5
            )
            if resp.status_code == 200:
                self.log("PASS", "Register embedding", f"Embedding saved for student")
                return True
            else:
                self.log("FAIL", f"Register embedding - Status {resp.status_code}", f"Response: {resp.text}")
                return False
        except Exception as e:
            self.log("FAIL", "Register embedding error", f"Error: {str(e)}")
            return False
    
    def test_schedules(self) -> bool:
        """Test schedule CRUD"""
        print("\n" + "="*60)
        print("TEST 6: SCHEDULE CRUD OPERATIONS")
        print("="*60)
        
        all_pass = True
        schedule_id = None
        
        # CREATE
        try:
            resp = self.session.post(
                f"{self.base_url}/api/schedules",
                json={
                    "year": 1,
                    "section": "A",
                    "class_name": "Test Class",
                    "start_time": "08:00",
                    "end_time": "09:30"
                },
                timeout=5
            )
            if resp.status_code == 201:
                data = resp.json()
                schedule_id = data.get("schedule_id")
                self.log("PASS", "Create schedule", f"Schedule ID: {schedule_id}")
            else:
                self.log("FAIL", f"Create schedule - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "Create schedule error", f"Error: {str(e)}")
            all_pass = False
        
        # LIST
        try:
            resp = self.session.get(f"{self.base_url}/api/schedules", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                self.log("PASS", "List schedules", f"Total: {len(data)}")
            else:
                self.log("FAIL", f"List schedules - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "List schedules error", f"Error: {str(e)}")
            all_pass = False
        
        return all_pass
    
    def test_attendance(self) -> bool:
        """Test attendance marking"""
        print("\n" + "="*60)
        print("TEST 7: ATTENDANCE MARKING")
        print("="*60)
        
        # Generate test embedding
        import numpy as np
        test_emb = np.random.randn(512).astype(np.float32)
        test_emb = test_emb / np.linalg.norm(test_emb)
        
        # Get a schedule ID
        try:
            resp = self.session.get(f"{self.base_url}/api/schedules", timeout=5)
            schedules = resp.json()
            if not schedules:
                self.log("FAIL", "Attendance test", "No schedules available")
                return False
            schedule_id = schedules[0]["id"]
        except Exception as e:
            self.log("FAIL", "Get schedules for attendance", f"Error: {str(e)}")
            return False
        
        # Mark attendance
        try:
            resp = self.session.post(
                f"{self.base_url}/api/attendance/recognize",
                json={
                    "embedding": test_emb.tolist(),
                    "schedule_id": schedule_id
                },
                timeout=5
            )
            if resp.status_code in [200, 201]:
                data = resp.json()
                if data.get("success"):
                    self.log("PASS", "Mark attendance", f"Student: {data.get('student_id', 'N/A')}")
                    return True
                else:
                    self.log("WARN", "Mark attendance", f"No match found (expected if test embedding doesn't match)")
                    return True
            else:
                self.log("FAIL", f"Mark attendance - Status {resp.status_code}", f"Response: {resp.text}")
                return False
        except Exception as e:
            self.log("FAIL", "Mark attendance error", f"Error: {str(e)}")
            return False
    
    def test_cameras(self) -> bool:
        """Test camera endpoints"""
        print("\n" + "="*60)
        print("TEST 8: CAMERA MANAGEMENT")
        print("="*60)
        
        all_pass = True
        
        # ADD
        try:
            resp = self.session.post(
                f"{self.base_url}/api/cameras",
                json={
                    "name": "Test Camera",
                    "rtsp_url": "rtsp://192.168.1.100:554/stream",
                    "location": "Test Room"
                },
                timeout=5
            )
            if resp.status_code == 201:
                self.log("PASS", "Add camera", "Camera created")
            else:
                self.log("FAIL", f"Add camera - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "Add camera error", f"Error: {str(e)}")
            all_pass = False
        
        # LIST
        try:
            resp = self.session.get(f"{self.base_url}/api/cameras", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                self.log("PASS", "List cameras", f"Total: {len(data)}")
            else:
                self.log("FAIL", f"List cameras - Status {resp.status_code}", f"Response: {resp.text}")
                all_pass = False
        except Exception as e:
            self.log("FAIL", "List cameras error", f"Error: {str(e)}")
            all_pass = False
        
        return all_pass
    
    def run_all_tests(self):
        """Run all tests"""
        print("\n" + "╔" + "="*58 + "╗")
        print("║" + " FACE RECOGNITION API - COMPLETE ROUTE TEST ".center(58) + "║")
        print("╚" + "="*58 + "╝")
        
        tests = [
            self.test_health,
            self.test_login,
            self.test_current_user,
            self.test_student_crud,
            self.test_embedding,
            self.test_schedules,
            self.test_attendance,
            self.test_cameras,
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                self.log("FAIL", f"{test.__name__} exception", str(e))
            time.sleep(0.5)  # Small delay between tests
        
        # Summary
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = sum(1 for r in self.results if r["status"] == "FAIL")
        
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📊 Total: {len(self.results)}")
        
        if failed == 0:
            print("\n🎉 ALL TESTS PASSED! System is working correctly.")
            return 0
        else:
            print(f"\n⚠️  {failed} test(s) failed. Check details above.")
            return 1

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Face Recognition API")
    parser.add_argument("--url", default="http://localhost:8080", help="API base URL")
    args = parser.parse_args()
    
    tester = APITester(args.url)
    exit_code = tester.run_all_tests()
    sys.exit(exit_code)
