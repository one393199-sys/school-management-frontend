#!/usr/bin/env python3
"""
Backend API Tests for School Management System
Tests the FastAPI backend endpoints for adding and listing schools with proximity sorting.
"""

import requests
import json
import math
import time
from typing import List, Dict, Any

# Get backend URL from frontend .env file
BACKEND_URL = "https://schoolsync-6.preview.emergentagent.com/api"

class SchoolAPITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.test_schools = []
        self.test_results = []
        
    def log_test(self, test_name: str, passed: bool, details: str = ""):
        """Log test results"""
        status = "✅ PASS" if passed else "❌ FAIL"
        result = {
            "test": test_name,
            "status": status,
            "passed": passed,
            "details": details
        }
        self.test_results.append(result)
        print(f"{status}: {test_name}")
        if details:
            print(f"   Details: {details}")
        print()

    def calculate_expected_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate expected distance using Haversine formula for verification"""
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        r = 6371  # Radius of earth in kilometers
        return c * r

    def test_health_check(self):
        """Test if the API is running"""
        try:
            response = requests.get(f"{self.base_url}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_test("API Health Check", True, f"API is running: {data.get('message', '')}")
                return True
            else:
                self.log_test("API Health Check", False, f"Status code: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("API Health Check", False, f"Connection error: {str(e)}")
            return False

    def test_add_school_valid_data(self):
        """Test adding schools with valid data"""
        test_schools = [
            {
                "name": "Delhi Public School",
                "address": "Sector 45, Gurgaon, Haryana",
                "latitude": 28.4595,
                "longitude": 77.0266
            },
            {
                "name": "Ryan International School", 
                "address": "Vasant Kunj, New Delhi",
                "latitude": 28.5200,
                "longitude": 77.1500
            },
            {
                "name": "Modern School",
                "address": "Barakhamba Road, New Delhi", 
                "latitude": 28.6139,
                "longitude": 77.2090
            },
            {
                "name": "St. Columba's School",
                "address": "Ashok Place, New Delhi",
                "latitude": 28.6304,
                "longitude": 77.2177
            }
        ]
        
        added_schools = []
        for school_data in test_schools:
            try:
                response = requests.post(
                    f"{self.base_url}/addSchool",
                    json=school_data,
                    headers={"Content-Type": "application/json"},
                    timeout=10
                )
                
                if response.status_code == 200:
                    school = response.json()
                    added_schools.append(school)
                    self.log_test(
                        f"Add School: {school_data['name']}", 
                        True, 
                        f"School added with ID: {school.get('id', 'N/A')}"
                    )
                else:
                    self.log_test(
                        f"Add School: {school_data['name']}", 
                        False, 
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
            except Exception as e:
                self.log_test(f"Add School: {school_data['name']}", False, f"Error: {str(e)}")
        
        self.test_schools = added_schools
        return len(added_schools) > 0

    def test_add_school_validation_errors(self):
        """Test validation errors for invalid school data"""
        invalid_test_cases = [
            {
                "data": {"name": "", "address": "Test Address", "latitude": 28.0, "longitude": 77.0},
                "expected_error": "Name and address are required"
            },
            {
                "data": {"name": "Test School", "address": "", "latitude": 28.0, "longitude": 77.0},
                "expected_error": "Name and address are required"
            },
            {
                "data": {"name": "Test School", "address": "Test Address", "latitude": 95.0, "longitude": 77.0},
                "expected_error": "Latitude must be between -90 and 90"
            },
            {
                "data": {"name": "Test School", "address": "Test Address", "latitude": -95.0, "longitude": 77.0},
                "expected_error": "Latitude must be between -90 and 90"
            },
            {
                "data": {"name": "Test School", "address": "Test Address", "latitude": 28.0, "longitude": 185.0},
                "expected_error": "Longitude must be between -180 and 180"
            },
            {
                "data": {"name": "Test School", "address": "Test Address", "latitude": 28.0, "longitude": -185.0},
                "expected_error": "Longitude must be between -180 and 180"
            }
        ]
        
        for i, test_case in enumerate(invalid_test_cases):
            try:
                response = requests.post(
                    f"{self.base_url}/addSchool",
                    json=test_case["data"],
                    headers={"Content-Type": "application/json"},
                    timeout=10
                )
                
                if response.status_code == 400:
                    error_detail = response.json().get("detail", "")
                    if test_case["expected_error"] in error_detail:
                        self.log_test(
                            f"Validation Error Test {i+1}", 
                            True, 
                            f"Correctly rejected: {error_detail}"
                        )
                    else:
                        self.log_test(
                            f"Validation Error Test {i+1}", 
                            False, 
                            f"Expected '{test_case['expected_error']}', got '{error_detail}'"
                        )
                else:
                    self.log_test(
                        f"Validation Error Test {i+1}", 
                        False, 
                        f"Expected 400 status, got {response.status_code}"
                    )
            except Exception as e:
                self.log_test(f"Validation Error Test {i+1}", False, f"Error: {str(e)}")

    def test_list_schools_proximity_sorting(self):
        """Test listing schools with proximity-based sorting"""
        if not self.test_schools:
            self.log_test("List Schools Test", False, "No schools available for testing")
            return
        
        # Test from a location in Delhi (Connaught Place)
        test_lat = 28.6315
        test_lng = 77.2167
        
        try:
            response = requests.get(
                f"{self.base_url}/listSchools",
                params={"lat": test_lat, "lng": test_lng},
                timeout=10
            )
            
            if response.status_code == 200:
                schools = response.json()
                
                if len(schools) > 0:
                    # Verify all schools have distance field
                    all_have_distance = all("distance" in school for school in schools)
                    
                    # Verify sorting (distances should be in ascending order)
                    distances = [school["distance"] for school in schools]
                    is_sorted = all(distances[i] <= distances[i+1] for i in range(len(distances)-1))
                    
                    # Verify distance calculations for first few schools
                    distance_accuracy = True
                    for school in schools[:3]:  # Check first 3 schools
                        expected_distance = self.calculate_expected_distance(
                            test_lat, test_lng, school["latitude"], school["longitude"]
                        )
                        actual_distance = school["distance"]
                        # Allow small tolerance for rounding differences
                        if abs(expected_distance - actual_distance) > 0.1:
                            distance_accuracy = False
                            break
                    
                    if all_have_distance and is_sorted and distance_accuracy:
                        self.log_test(
                            "List Schools with Proximity Sorting", 
                            True, 
                            f"Found {len(schools)} schools, properly sorted by distance"
                        )
                        
                        # Print first few schools for verification
                        print("   First 3 schools by distance:")
                        for i, school in enumerate(schools[:3]):
                            print(f"   {i+1}. {school['name']} - {school['distance']} km")
                        print()
                    else:
                        issues = []
                        if not all_have_distance:
                            issues.append("Missing distance field")
                        if not is_sorted:
                            issues.append("Not sorted by distance")
                        if not distance_accuracy:
                            issues.append("Distance calculation inaccurate")
                        
                        self.log_test(
                            "List Schools with Proximity Sorting", 
                            False, 
                            f"Issues: {', '.join(issues)}"
                        )
                else:
                    self.log_test("List Schools with Proximity Sorting", False, "No schools returned")
            else:
                self.log_test(
                    "List Schools with Proximity Sorting", 
                    False, 
                    f"Status: {response.status_code}, Response: {response.text}"
                )
        except Exception as e:
            self.log_test("List Schools with Proximity Sorting", False, f"Error: {str(e)}")

    def test_list_schools_validation_errors(self):
        """Test validation errors for listSchools endpoint"""
        invalid_coordinates = [
            {"lat": 95.0, "lng": 77.0, "expected": "Latitude must be between -90 and 90"},
            {"lat": -95.0, "lng": 77.0, "expected": "Latitude must be between -90 and 90"},
            {"lat": 28.0, "lng": 185.0, "expected": "Longitude must be between -180 and 180"},
            {"lat": 28.0, "lng": -185.0, "expected": "Longitude must be between -180 and 180"}
        ]
        
        for i, test_case in enumerate(invalid_coordinates):
            try:
                response = requests.get(
                    f"{self.base_url}/listSchools",
                    params={"lat": test_case["lat"], "lng": test_case["lng"]},
                    timeout=10
                )
                
                if response.status_code == 400:
                    error_detail = response.json().get("detail", "")
                    if test_case["expected"] in error_detail:
                        self.log_test(
                            f"List Schools Validation {i+1}", 
                            True, 
                            f"Correctly rejected: {error_detail}"
                        )
                    else:
                        self.log_test(
                            f"List Schools Validation {i+1}", 
                            False, 
                            f"Expected '{test_case['expected']}', got '{error_detail}'"
                        )
                else:
                    self.log_test(
                        f"List Schools Validation {i+1}", 
                        False, 
                        f"Expected 400 status, got {response.status_code}"
                    )
            except Exception as e:
                self.log_test(f"List Schools Validation {i+1}", False, f"Error: {str(e)}")

    def test_distance_calculation_accuracy(self):
        """Test distance calculation accuracy with known locations"""
        if len(self.test_schools) < 2:
            self.log_test("Distance Calculation Accuracy", False, "Need at least 2 schools for testing")
            return
        
        # Test from multiple locations to verify distance calculations
        test_locations = [
            {"name": "India Gate, Delhi", "lat": 28.6129, "lng": 77.2295},
            {"name": "Red Fort, Delhi", "lat": 28.6562, "lng": 77.2410},
            {"name": "Gurgaon Cyber City", "lat": 28.4949, "lng": 77.0787}
        ]
        
        accuracy_tests_passed = 0
        total_accuracy_tests = 0
        
        for location in test_locations:
            try:
                response = requests.get(
                    f"{self.base_url}/listSchools",
                    params={"lat": location["lat"], "lng": location["lng"]},
                    timeout=10
                )
                
                if response.status_code == 200:
                    schools = response.json()
                    
                    for school in schools:
                        expected_distance = self.calculate_expected_distance(
                            location["lat"], location["lng"], 
                            school["latitude"], school["longitude"]
                        )
                        actual_distance = school["distance"]
                        total_accuracy_tests += 1
                        
                        # Allow 0.1 km tolerance for rounding
                        if abs(expected_distance - actual_distance) <= 0.1:
                            accuracy_tests_passed += 1
                        else:
                            print(f"   Distance mismatch for {school['name']} from {location['name']}")
                            print(f"   Expected: {expected_distance:.2f} km, Got: {actual_distance} km")
                            
            except Exception as e:
                print(f"   Error testing from {location['name']}: {str(e)}")
        
        if total_accuracy_tests > 0:
            accuracy_rate = accuracy_tests_passed / total_accuracy_tests
            if accuracy_rate >= 0.95:  # 95% accuracy threshold
                self.log_test(
                    "Distance Calculation Accuracy", 
                    True, 
                    f"Accuracy: {accuracy_tests_passed}/{total_accuracy_tests} ({accuracy_rate:.1%})"
                )
            else:
                self.log_test(
                    "Distance Calculation Accuracy", 
                    False, 
                    f"Low accuracy: {accuracy_tests_passed}/{total_accuracy_tests} ({accuracy_rate:.1%})"
                )
        else:
            self.log_test("Distance Calculation Accuracy", False, "No distance calculations to verify")

    def test_missing_parameters(self):
        """Test missing required parameters"""
        try:
            # Test listSchools without lat parameter
            response = requests.get(f"{self.base_url}/listSchools?lng=77.0", timeout=10)
            missing_lat_handled = response.status_code == 422  # FastAPI validation error
            
            # Test listSchools without lng parameter  
            response = requests.get(f"{self.base_url}/listSchools?lat=28.0", timeout=10)
            missing_lng_handled = response.status_code == 422  # FastAPI validation error
            
            if missing_lat_handled and missing_lng_handled:
                self.log_test("Missing Parameters Validation", True, "Missing parameters properly rejected")
            else:
                self.log_test("Missing Parameters Validation", False, "Missing parameters not properly handled")
                
        except Exception as e:
            self.log_test("Missing Parameters Validation", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend API tests"""
        print("=" * 60)
        print("SCHOOL MANAGEMENT SYSTEM - BACKEND API TESTS")
        print("=" * 60)
        print()
        
        # Test API availability first
        if not self.test_health_check():
            print("❌ API is not accessible. Stopping tests.")
            return False
        
        # Run all tests
        self.test_add_school_valid_data()
        self.test_add_school_validation_errors()
        self.test_list_schools_proximity_sorting()
        self.test_list_schools_validation_errors()
        self.test_distance_calculation_accuracy()
        self.test_missing_parameters()
        
        # Summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        passed_tests = sum(1 for result in self.test_results if result["passed"])
        total_tests = len(self.test_results)
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {total_tests - passed_tests}")
        print(f"Success Rate: {passed_tests/total_tests:.1%}")
        print()
        
        # Show failed tests
        failed_tests = [result for result in self.test_results if not result["passed"]]
        if failed_tests:
            print("FAILED TESTS:")
            for result in failed_tests:
                print(f"❌ {result['test']}: {result['details']}")
        else:
            print("🎉 ALL TESTS PASSED!")
        
        print("=" * 60)
        
        return passed_tests == total_tests

if __name__ == "__main__":
    tester = SchoolAPITester()
    success = tester.run_all_tests()
    exit(0 if success else 1)