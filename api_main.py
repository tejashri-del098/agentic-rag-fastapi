from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from api_models import ChatRequest, ChatResponse, map_agent_output
from state_manager import StateManager

app = FastAPI(title="SHL Assessment Recommender API", version="0.1.0")

# -------------------------------------------------------------------
# Health check endpoint
# -------------------------------------------------------------------

@app.get("/health", response_model=dict)
def health_check():
    """Simple health probe – returns a JSON payload indicating the service is up."""
    return JSONResponse(content={"status": "ok"}, status_code=status.HTTP_200_OK)

# -------------------------------------------------------------------
# Chat endpoint – stateless request/response
# -------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    """Accept the full conversation history, run the Gemini agent, and return a
    validated response.

    The endpoint is stateless – each call builds a fresh ``StateManager``
    instance, injects the supplied message history, and asks the underlying
    ``AgentCore`` for the next reply.
    """
    # Initialise a fresh state manager for this request
    manager = StateManager()

    # Populate the manager's internal history with the incoming messages.
    # ``request.messages`` is a list of Pydantic ``Message`` objects – we convert
    # them to the plain‑dict format expected by ``StateManager``.
    manager.history = [msg.dict() for msg in request.messages]

    # Directly invoke the agent with the full history. ``StateManager`` already
    # provides a helper to run the agent and process its raw output, but the
    # ``add_user_message`` method expects a new user input. Since the request
    # already contains the entire dialogue, we can bypass that convenience method
    # and ask the underlying ``AgentCore`` for a reply.
    raw_output = manager.agent.send(messages=manager.history)

    # Convert the raw Gemini dict into the structured ``ChatResponse`` model.
    processed = manager._process_gemini_output(raw_output)
    return map_agent_output(processed)

# -------------------------------------------------------------------
# If this file is executed directly, run a tiny demo using Uvicorn.
# -------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
