import json
from pathlib import Path

from api_models import Message, ChatRequest, Recommendation, ChatResponse, map_agent_output


def test_serialization_roundtrip():
    """Create a mock request, serialize to JSON, deserialize, and validate."""
    # Mock messages
    msgs = [
        Message(role="user", content="I need a senior Python assessment."),
        Message(role="assistant", content="Sure, let me search the catalog..."),
    ]
    request = ChatRequest(messages=msgs)

    # Serialize to JSON string
    json_str = request.json()
    # Simulate receiving JSON payload
    parsed = json.loads(json_str)
    restored = ChatRequest(**parsed)
    assert restored == request

    # Mock agent output
    agent_output = {
        "recommendations": [
            {"name": "Python Senior Assessment", "url": "https://example.com/python-senior", "test_type": "Technical"}
        ],
        "reply": "Here are the top matches for a senior Python role.",
        "end_of_conversation": False,
    }
    response = map_agent_output(agent_output)
    # Ensure response conforms to schema limits
    assert isinstance(response, ChatResponse)
    assert len(response.recommendations) == 1
    assert response.reply.startswith("Here are")
    assert response.end_of_conversation is False

    # Serialize response back to JSON and deserialize again
    resp_json = response.json()
    resp_obj = json.loads(resp_json)
    restored_resp = ChatResponse(**resp_obj)
    assert restored_resp == response

if __name__ == "__main__":
    # Run a quick sanity check without pytest
    test_serialization_roundtrip()
    print("All mock API model tests passed.")
