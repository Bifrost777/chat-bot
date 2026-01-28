import requests
import json
import sys
from datetime import datetime
import time

class ChatbotAPITester:
    def __init__(self, base_url="https://smartchat-167.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_chat_ids = []

    def run_test(self, name, method, endpoint, expected_status, data=None, stream=False):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, stream=stream)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                if not stream:
                    try:
                        response_data = response.json()
                        print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                        return True, response_data
                    except:
                        return True, {}
                else:
                    return True, response
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_create_chat(self):
        """Test creating a new chat"""
        success, response = self.run_test(
            "Create New Chat",
            "POST",
            "chat/new",
            200,
            data={"title": "Test Chat"}
        )
        if success and 'id' in response:
            self.created_chat_ids.append(response['id'])
            print(f"   Created chat ID: {response['id']}")
            return response['id']
        return None

    def test_get_chats(self):
        """Test getting all chats"""
        success, response = self.run_test(
            "Get All Chats",
            "GET",
            "chats",
            200
        )
        if success:
            print(f"   Found {len(response)} chats")
        return success

    def test_get_chat_by_id(self, chat_id):
        """Test getting a specific chat by ID"""
        success, response = self.run_test(
            f"Get Chat by ID ({chat_id})",
            "GET",
            f"chat/{chat_id}",
            200
        )
        return success

    def test_send_message_streaming(self, chat_id):
        """Test sending a message with streaming response"""
        print(f"\n🔍 Testing Send Message with Streaming (Chat ID: {chat_id})...")
        url = f"{self.api_url}/chat/{chat_id}/message"
        headers = {'Content-Type': 'application/json'}
        
        self.tests_run += 1
        
        try:
            response = requests.post(
                url, 
                json={"content": "Hello, this is a test message. Please respond briefly."}, 
                headers=headers, 
                stream=True
            )
            
            if response.status_code != 200:
                print(f"❌ Failed - Expected 200, got {response.status_code}")
                return False
            
            print(f"✅ Streaming started - Status: {response.status_code}")
            
            # Read streaming response
            chunks_received = 0
            tokens_received = ""
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            chunks_received += 1
                            
                            if data.get('type') == 'token':
                                tokens_received += data.get('content', '')
                            elif data.get('type') == 'done':
                                print(f"   ✅ Streaming completed")
                                print(f"   Chunks received: {chunks_received}")
                                print(f"   AI Response: {tokens_received[:100]}...")
                                self.tests_passed += 1
                                return True
                            elif data.get('error'):
                                print(f"   ❌ Error in stream: {data['error']}")
                                return False
                                
                        except json.JSONDecodeError:
                            continue
                            
                # Timeout after reasonable time
                if chunks_received > 100:  # Reasonable limit
                    break
            
            if chunks_received > 0:
                print(f"   ✅ Received {chunks_received} chunks")
                self.tests_passed += 1
                return True
            else:
                print(f"   ❌ No streaming data received")
                return False
                
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False

    def test_search_chats(self, query="test"):
        """Test searching chats"""
        success, response = self.run_test(
            f"Search Chats (query: '{query}')",
            "GET",
            f"chats/search/{query}",
            200
        )
        if success:
            print(f"   Found {len(response)} matching chats")
        return success

    def test_delete_chat(self, chat_id):
        """Test deleting a chat"""
        success, response = self.run_test(
            f"Delete Chat ({chat_id})",
            "DELETE",
            f"chat/{chat_id}",
            200
        )
        return success

    def cleanup_created_chats(self):
        """Clean up any chats created during testing"""
        print(f"\n🧹 Cleaning up {len(self.created_chat_ids)} created chats...")
        for chat_id in self.created_chat_ids:
            self.test_delete_chat(chat_id)

def main():
    print("🚀 Starting ChatGPT-style Chatbot API Tests")
    print("=" * 50)
    
    tester = ChatbotAPITester()
    
    try:
        # Test 1: Create a new chat
        chat_id = tester.test_create_chat()
        if not chat_id:
            print("❌ Cannot proceed without a valid chat ID")
            return 1

        # Test 2: Get all chats
        tester.test_get_chats()

        # Test 3: Get specific chat by ID
        tester.test_get_chat_by_id(chat_id)

        # Test 4: Send message with streaming (most important test)
        tester.test_send_message_streaming(chat_id)

        # Test 5: Search chats
        tester.test_search_chats("test")

        # Test 6: Create another chat for more comprehensive testing
        chat_id_2 = tester.test_create_chat()

        # Test 7: Send another message to test conversation flow
        if chat_id_2:
            tester.test_send_message_streaming(chat_id_2)

        # Test 8: Search with different query
        tester.test_search_chats("hello")

        # Test 9: Test getting chats again to see updated list
        tester.test_get_chats()

    except KeyboardInterrupt:
        print("\n⚠️ Tests interrupted by user")
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
    finally:
        # Cleanup
        tester.cleanup_created_chats()

    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())