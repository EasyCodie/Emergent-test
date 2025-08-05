import requests
import sys
import json
from datetime import datetime

class SignatureGeneratorAPITester:
    def __init__(self, base_url="http://localhost:8001"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, response_type='json'):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                
                if response_type == 'json':
                    try:
                        response_data = response.json()
                        print(f"   Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'Non-dict response'}")
                        return True, response_data
                    except:
                        print(f"   Response: {response.text[:200]}...")
                        return True, {}
                else:
                    print(f"   Response size: {len(response.content)} bytes")
                    return True, response.content
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root endpoint"""
        return self.run_test("Root Endpoint", "GET", "", 200)

    def test_health_check(self):
        """Test health check endpoint"""
        return self.run_test("Health Check", "GET", "api/health", 200)

    def test_signature_styles(self):
        """Test signature styles endpoint"""
        success, response = self.run_test("Signature Styles", "GET", "api/signature-styles", 200)
        
        if success and 'styles' in response:
            styles = response['styles']
            print(f"   Found {len(styles)} signature styles:")
            for style in styles:
                print(f"     - {style.get('name', 'Unknown')} ({style.get('id', 'no-id')})")
            
            # Verify all expected styles are present
            expected_styles = ['elegant_cursive', 'modern_minimalist', 'classic_calligraphy', 'handwritten']
            found_styles = [style.get('id') for style in styles]
            missing_styles = [style for style in expected_styles if style not in found_styles]
            
            if missing_styles:
                print(f"   ⚠️  Missing styles: {missing_styles}")
                return False, response
            else:
                print(f"   ✅ All expected styles found")
        
        return success, response

    def test_generate_signature(self, first_name="John", last_name="Doe", custom_text="", style="elegant_cursive", color="#000000", size="medium"):
        """Test signature generation"""
        data = {
            "first_name": first_name,
            "last_name": last_name,
            "custom_text": custom_text,
            "style": style,
            "color": color,
            "size": size
        }
        
        success, response = self.run_test(
            f"Generate Signature ({style})", 
            "POST", 
            "api/generate-signature", 
            200, 
            data
        )
        
        if success:
            # Verify response structure
            required_keys = ['success', 'signature_id', 'signature_data', 'preview_url']
            missing_keys = [key for key in required_keys if key not in response]
            
            if missing_keys:
                print(f"   ⚠️  Missing response keys: {missing_keys}")
                return False, response
            
            if response.get('success'):
                print(f"   ✅ Signature generated successfully")
                print(f"   Signature ID: {response.get('signature_id', 'N/A')}")
                print(f"   Preview URL length: {len(response.get('preview_url', ''))}")
            else:
                print(f"   ❌ Success flag is False")
                return False, response
        
        return success, response

    def test_export_signature(self, format_type, first_name="John", last_name="Doe", style="elegant_cursive"):
        """Test signature export in different formats"""
        data = {
            "first_name": first_name,
            "last_name": last_name,
            "custom_text": "",
            "style": style,
            "color": "#000000",
            "size": "medium"
        }
        
        return self.run_test(
            f"Export Signature ({format_type.upper()})", 
            "POST", 
            f"api/export-signature/{format_type}", 
            200, 
            data,
            response_type='binary'
        )

    def test_validation_errors(self):
        """Test API validation with invalid data"""
        print(f"\n🔍 Testing Validation Errors...")
        
        # Test missing required fields
        invalid_data = {
            "first_name": "",
            "last_name": "",
            "style": "elegant_cursive"
        }
        
        success, response = self.run_test(
            "Missing Required Fields", 
            "POST", 
            "api/generate-signature", 
            422,  # FastAPI validation error
            invalid_data
        )
        
        # Test invalid style
        invalid_style_data = {
            "first_name": "John",
            "last_name": "Doe",
            "style": "invalid_style"
        }
        
        # This might return 200 but we should check if it handles gracefully
        success2, response2 = self.run_test(
            "Invalid Style", 
            "POST", 
            "api/generate-signature", 
            200,  # Might still return 200 but handle gracefully
            invalid_style_data
        )
        
        return success or success2

def main():
    print("🚀 Starting Signature Generator API Tests")
    print("=" * 50)
    
    # Use the public endpoint from frontend/.env
    tester = SignatureGeneratorAPITester("http://localhost:8001")
    
    # Test basic endpoints
    tester.test_root_endpoint()
    tester.test_health_check()
    tester.test_signature_styles()
    
    # Test signature generation with different styles
    styles_to_test = ['elegant_cursive', 'modern_minimalist', 'classic_calligraphy', 'handwritten']
    
    for style in styles_to_test:
        tester.test_generate_signature(
            first_name="Test",
            last_name="User", 
            custom_text="PhD",
            style=style,
            color="#2563eb",
            size="large"
        )
    
    # Test different export formats
    export_formats = ['png', 'jpeg', 'svg']
    for format_type in export_formats:
        tester.test_export_signature(format_type)
    
    # Test validation
    tester.test_validation_errors()
    
    # Test with custom text and different colors/sizes
    tester.test_generate_signature(
        first_name="Jane",
        last_name="Smith",
        custom_text="MD, PhD",
        style="classic_calligraphy",
        color="#dc2626",
        size="small"
    )
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results:")
    print(f"   Tests Run: {tester.tests_run}")
    print(f"   Tests Passed: {tester.tests_passed}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())