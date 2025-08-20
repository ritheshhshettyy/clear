import requests
import sys
import json
import io
from datetime import datetime
from PIL import Image
import uuid

class ClearSkinAPITester:
    def __init__(self, base_url="https://skinbot.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.session_id = str(uuid.uuid4())

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def create_test_image(self):
        """Create a simple test image"""
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        return img_bytes

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Message: {data.get('message', 'No message')}"
            return self.log_test("Root Endpoint", success, details)
        except Exception as e:
            return self.log_test("Root Endpoint", False, f"Error: {str(e)}")

    def test_predict_endpoint(self):
        """Test the image prediction endpoint"""
        try:
            # Create test image
            test_image = self.create_test_image()
            files = {'file': ('test_skin.jpg', test_image, 'image/jpeg')}
            
            response = requests.post(f"{self.api_url}/predict", files=files, timeout=30)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['id', 'condition', 'confidence', 'timestamp']
                has_all_fields = all(field in data for field in required_fields)
                valid_condition = data.get('condition') in ['Acne', 'Eczema', 'Psoriasis', 'Rosacea']
                valid_confidence = 0 <= data.get('confidence', -1) <= 1
                
                if has_all_fields and valid_condition and valid_confidence:
                    details = f"Status: {response.status_code}, Condition: {data['condition']}, Confidence: {data['confidence']}"
                    self.prediction_data = data  # Store for later use
                else:
                    success = False
                    details = f"Invalid response format or values: {data}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
                
            return self.log_test("Image Prediction", success, details)
        except Exception as e:
            return self.log_test("Image Prediction", False, f"Error: {str(e)}")

    def test_predict_invalid_file(self):
        """Test prediction with invalid file"""
        try:
            # Send text file instead of image
            files = {'file': ('test.txt', io.StringIO('not an image'), 'text/plain')}
            response = requests.post(f"{self.api_url}/predict", files=files, timeout=10)
            
            # Should return 400 for invalid file type
            success = response.status_code == 400
            details = f"Status: {response.status_code}"
            return self.log_test("Invalid File Upload", success, details)
        except Exception as e:
            return self.log_test("Invalid File Upload", False, f"Error: {str(e)}")

    def test_recommendations_endpoint(self):
        """Test recommendations for all conditions"""
        conditions = ['Acne', 'Eczema', 'Psoriasis', 'Rosacea']
        all_passed = True
        
        for condition in conditions:
            try:
                response = requests.get(f"{self.api_url}/recommendations/{condition}", timeout=10)
                success = response.status_code == 200
                
                if success:
                    data = response.json()
                    required_fields = ['condition', 'prevention_tips', 'medicines', 'skincare_products']
                    has_all_fields = all(field in data for field in required_fields)
                    
                    if has_all_fields:
                        # Check if arrays have content
                        has_content = (len(data['prevention_tips']) > 0 and 
                                     len(data['medicines']) > 0 and 
                                     len(data['skincare_products']) > 0)
                        if has_content:
                            details = f"Status: {response.status_code}, Tips: {len(data['prevention_tips'])}, Medicines: {len(data['medicines'])}, Products: {len(data['skincare_products'])}"
                        else:
                            success = False
                            details = "Empty recommendation arrays"
                    else:
                        success = False
                        details = f"Missing required fields: {data.keys()}"
                else:
                    details = f"Status: {response.status_code}"
                
                test_passed = self.log_test(f"Recommendations - {condition}", success, details)
                if not test_passed:
                    all_passed = False
                    
            except Exception as e:
                self.log_test(f"Recommendations - {condition}", False, f"Error: {str(e)}")
                all_passed = False
        
        return all_passed

    def test_recommendations_invalid_condition(self):
        """Test recommendations with invalid condition"""
        try:
            response = requests.get(f"{self.api_url}/recommendations/InvalidCondition", timeout=10)
            success = response.status_code == 404
            details = f"Status: {response.status_code}"
            return self.log_test("Invalid Condition", success, details)
        except Exception as e:
            return self.log_test("Invalid Condition", False, f"Error: {str(e)}")

    def test_chat_endpoint(self):
        """Test the chat endpoint"""
        try:
            chat_data = {
                "message": "What causes acne?",
                "session_id": self.session_id
            }
            
            response = requests.post(f"{self.api_url}/chat", 
                                   json=chat_data, 
                                   headers={'Content-Type': 'application/json'},
                                   timeout=30)
            
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['response', 'session_id', 'timestamp']
                has_all_fields = all(field in data for field in required_fields)
                has_response = len(data.get('response', '')) > 0
                
                if has_all_fields and has_response:
                    details = f"Status: {response.status_code}, Response length: {len(data['response'])}"
                else:
                    success = False
                    details = f"Invalid response format: {data}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
                
            return self.log_test("Chat Endpoint", success, details)
        except Exception as e:
            return self.log_test("Chat Endpoint", False, f"Error: {str(e)}")

    def test_chat_without_session(self):
        """Test chat without session ID"""
        try:
            chat_data = {
                "message": "Tell me about eczema treatment"
            }
            
            response = requests.post(f"{self.api_url}/chat", 
                                   json=chat_data, 
                                   headers={'Content-Type': 'application/json'},
                                   timeout=30)
            
            success = response.status_code == 200
            
            if success:
                data = response.json()
                # Should generate a session ID automatically
                has_session = 'session_id' in data and len(data['session_id']) > 0
                details = f"Status: {response.status_code}, Auto-generated session: {has_session}"
            else:
                details = f"Status: {response.status_code}"
                
            return self.log_test("Chat Without Session", success, details)
        except Exception as e:
            return self.log_test("Chat Without Session", False, f"Error: {str(e)}")

    def test_chat_history_endpoint(self):
        """Test chat history retrieval"""
        try:
            response = requests.get(f"{self.api_url}/chat/history/{self.session_id}", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                has_messages = 'messages' in data
                details = f"Status: {response.status_code}, Messages found: {len(data.get('messages', []))}"
            else:
                details = f"Status: {response.status_code}"
                
            return self.log_test("Chat History", success, details)
        except Exception as e:
            return self.log_test("Chat History", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend API tests"""
        print("🧪 Starting ClearSkin Compass Backend API Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test all endpoints
        self.test_root_endpoint()
        self.test_predict_endpoint()
        self.test_predict_invalid_file()
        self.test_recommendations_endpoint()
        self.test_recommendations_invalid_condition()
        self.test_chat_endpoint()
        self.test_chat_without_session()
        self.test_chat_history_endpoint()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All backend tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    tester = ClearSkinAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())