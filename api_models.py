from typing import List, Optional

from pydantic import BaseModel, Field, validator, conlist

# -------------------------------------------------------------------
# Request models
# -------------------------------------------------------------------

class Message(BaseModel):
    """A single chat message.

    `role` should be one of "user", "assistant", or "system".
    `content` is the plain‑text body of the message.
    """

    role: str = Field(..., description="Message role: user, assistant, or system")
    content: str = Field(..., description="Message text content")


class ChatRequest(BaseModel):
    """Incoming request payload for the `/chat` endpoint.

    Contains the full conversation history as an ordered list of messages.
    The list must contain at least one message.
    """

    messages: conlist(Message, min_length=1) = Field(
        ..., description="Ordered list of messages forming the conversation"
    )

# -------------------------------------------------------------------
# Response models
# -------------------------------------------------------------------

class Recommendation(BaseModel):
    """A single assessment recommendation returned to the client."""

    name: str = Field(..., description="Assessment name")
    url: str = Field(..., description="Link to the assessment page")
    test_type: Optional[str] = Field(
        None, description="Optional test type (e.g., 'Technical', 'Personality')"
    )


class ChatResponse(BaseModel):
    """Response payload for the `/chat` endpoint.

    - `recommendations` – up to 10 items.
    - `reply` – natural‑language explanation.
    - `end_of_conversation` – indicates whether the dialog is finished.
    """

    recommendations: conlist(Recommendation, max_length=10) = Field(
        ..., description="List of recommended assessments (max 10)"
    )
    reply: str = Field(..., description="Assistant's textual reply")
    end_of_conversation: bool = Field(..., description="Flag signalling conversation termination")

    @validator("reply")
    def reply_must_be_nonempty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("reply must be a non‑empty string")
        return v

# -------------------------------------------------------------------
# Mapping helper – converts raw agent output to the validated response model
# -------------------------------------------------------------------

def map_agent_output(agent_output: dict) -> ChatResponse:
    """Take the dictionary returned by `StateManager.add_user_message` and
    produce a ``ChatResponse`` instance.

    The `agent_output` dictionary is expected to contain the keys:
    ``recommendations`` (list of dicts), ``reply`` (str), and ``end_of_conversation`` (bool).
    """

    recs_raw: List[dict] = agent_output.get("recommendations", [])
    recs = [Recommendation(**rec) for rec in recs_raw]
    return ChatResponse(
        recommendations=recs,
        reply=agent_output.get("reply", ""),
        end_of_conversation=bool(agent_output.get("end_of_conversation", False)),
    )
