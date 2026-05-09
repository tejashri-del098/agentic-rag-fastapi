import os
os.environ["GEMINI_API_KEY"] = "dummy"

from fastapi.testclient import TestClient
from api_main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    print(f"Health: {response.status_code} {response.json()}")
    assert response.status_code == 200

if __name__ == "__main__":
    test_health()
