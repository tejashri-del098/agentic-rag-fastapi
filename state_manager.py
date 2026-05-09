import json
import os
from pathlib import Path
from typing import List, Dict, Any

from agent_core import AgentCore

# ---------------------------------------------------------------
# Load the cleaned catalog once for validation purposes
# ---------------------------------------------------------------
# ---------------------------------------------------------------
CATALOG_PATH = Path("shl_product_catalog.json")
if CATALOG_PATH.is_file():
    _FULL_CATALOG = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
else:
    _FULL_CATALOG = []

def _url_in_catalog(url: str) -> bool:
    """Check that a URL exists in the cleaned catalog.
    Simple linear scan – the catalog is small enough for this prototype.
    """
    return any(item.get("link") == url for item in _FULL_CATALOG)

# ---------------------------------------------------------------
# Simple keyword extraction from the conversation history
# ---------------------------------------------------------------
def _extract_parameters(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Very naive extraction of role, seniority, and skills.
    In a production system you would use a proper NER model; here we just
    look for common keywords.
    """
    role, seniority, skills = None, None, []
    for msg in messages:
        if msg.get("role") != "user":
            continue
        txt = msg.get("content", "").lower()
        # role detection – look for "developer", "engineer", "analyst", etc.
        for candidate in ["developer", "engineer", "analyst", "designer", "manager"]:
            if candidate in txt:
                role = candidate
                break
        # seniority detection – look for "junior", "mid", "senior", "lead"
        for level in ["junior", "mid", "senior", "lead", "principal"]:
            if level in txt:
                seniority = level
                break
        # skills – split on commas and common separators, keep words longer than 2 chars
        possible_skills = [s.strip() for s in txt.replace("and", ",").split(",")]
        for skill in possible_skills:
            if len(skill) > 2 and skill not in [role, seniority] and skill not in skills:
                skills.append(skill)
    return {"role": role, "seniority": seniority, "skills": skills}

# ---------------------------------------------------------------
# State manager that orchestrates the AgentCore and tracks conversation
# ---------------------------------------------------------------
class StateManager:
    """Handles routing, context, and validation for a single chat session.

    It wraps :class:`AgentCore` and adds:
    * detection of function calls vs normal replies (already done by AgentCore)
    * extraction of user intent parameters
    * guard‑rails for out‑of‑scope calls (fallback to refusal)
    * validation of recommendation URLs against the catalog
    * determination of when the conversation is complete (end_of_conversation flag)
    """

    def __init__(self):
        self.agent = AgentCore()
        self.history: List[Dict[str, Any]] = []  # stores {role, content}
        self.completed: bool = False

    # -----------------------------------------------------------------
    def _validate_recommendations(self, recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Keep only recommendations whose URLs exist in the catalog.
        Also enforce a maximum of 10 items.
        """
        valid = []
        for r in recs:
            url = r.get("url")
            if url and _url_in_catalog(url):
                valid.append(r)
            if len(valid) >= 10:
                break
        return valid

    # -----------------------------------------------------------------
    def _process_gemini_output(self, gemini_resp: Dict[str, Any]) -> Dict[str, Any]:
        """Interpret the raw Gemini response.

        Returns a dictionary ready to be returned from the FastAPI endpoint:
        {
            "recommendations": [...],
            "reply": "...",
            "end_of_conversation": bool
        }
        """
        # AgentCore now extracts and returns the payload from finalize_recommendations
        reply_text = gemini_resp.get("reply", "")
        recommendations = gemini_resp.get("recommendations", [])
        end_flag = gemini_resp.get("end_of_conversation", False)
        # Validation & safety checks
        if recommendations:
            recommendations = self._validate_recommendations(recommendations)
        else:
            # When the assistant is still clarifying, enforce empty list
            recommendations = []
        return {
            "recommendations": recommendations,
            "reply": reply_text,
            "end_of_conversation": bool(end_flag),
        }

    # -----------------------------------------------------------------
    def add_user_message(self, content: str) -> Dict[str, Any]:
        """Public API – add a user message, run the agent, and return a response.
        The caller (FastAPI) will provide the raw ``content`` string.
        """
        # Append to history
        self.history.append({"role": "user", "content": content})
        # Extract parameters for possible internal use (currently not used downstream)
        self.params = _extract_parameters(self.history)
        # Send full history to Gemini via AgentCore
        gemini_output = self.agent.send(messages=self.history)
        # Process Gemini's output into the final schema
        final_payload = self._process_gemini_output(gemini_output)
        # Append assistant reply to history for continuity
        self.history.append({"role": "assistant", "content": final_payload["reply"]})
        # Update completed flag
        self.completed = final_payload["end_of_conversation"]
        return final_payload

    # -----------------------------------------------------------------
    def is_completed(self) -> bool:
        return self.completed

    def reset(self) -> None:
        """Clear conversation history and state for a new session."""
        self.history.clear()
        self.completed = False
        self.params.clear()

    def get_parameters(self) -> Dict[str, Any]:
        """Return the most recent extracted parameters (role, seniority, skills)."""
        return self.params

# ---------------------------------------------------------------
# Example interactive demo (run directly)
# ---------------------------------------------------------------
if __name__ == "__main__":
    sm = StateManager()
    while not sm.is_completed():
        user_input = input("You: ")
        resp = sm.add_user_message(user_input)
        print("Agent:", resp["reply"])
        if resp["recommendations"]:
            print("Recommendations:")
            for r in resp["recommendations"]:
                print(f" - {r['name']} ({r['url']})")
        if resp["end_of_conversation"]:
            print("--- Conversation ended ---")
            break
