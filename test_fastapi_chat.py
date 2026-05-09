import os
import json
from unittest.mock import patch

# Mock out the google genai client before importing the app
with patch('google.genai.Client') as MockClient:
    mock_instance = MockClient.return_value
    mock_chat = mock_instance.chats.create.return_value
    
    # Create a mock response with text
    class MockResponse:
        def __init__(self):
            self.function_calls = []
            self.text = "Here are the top matches for a Python role."
    
    mock_chat.send_message.return_value = MockResponse()

    from fastapi.testclient import TestClient
    from api_main import app

    client = TestClient(app)

    def test_chat():
        response = client.post("/chat", json={"messages": [{"role": "user", "content": "I need a Python test"}]})
        print(f"Chat status: {response.status_code}")
        print(f"Chat json: {json.dumps(response.json(), indent=2)}")
        assert response.status_code == 200

    if __name__ == "__main__":
        test_chat()
