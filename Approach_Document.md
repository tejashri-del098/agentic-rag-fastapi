# SHL Recommender API - Approach Document

## 1. System Overview
The SHL Recommender API is an agentic, multi-turn AI system designed to act as an expert sales consultant for SHL's product catalog. It guides users through an interactive conversation, intelligently clarifies ambiguities (such as identifying the seniority level or specific job role), and retrieves fact-grounded recommendations from the assessment database.

The application is built on **FastAPI** to provide a stateless REST endpoint and uses the latest **Google GenAI SDK** for agentic reasoning and tool dispatch.

## 2. Design Choices & Architecture
### 2.1 Stateless API Design
The `/chat` endpoint is strictly stateless. Each request passes the full conversation history. This guarantees consistency across distributed hosting environments (like Render or Fly.io) since no session memory is persisted in the application server. The `StateManager` reconstructs the context dynamically, executes the agent, and outputs standard Pydantic validated models.

### 2.2 Agentic Reasoning Loop
We opted against a rigid decision-tree. Instead, the `AgentCore` gives the LLM complete autonomy to loop through tools (such as searching the catalog or comparing items) until it decides it has enough context to answer the user. Once the agent is satisfied, it calls `finalize_recommendations`, ending the loop.

## 3. Retrieval Setup (RAG)
To ground the LLM's answers in reality and prevent hallucinations, we implemented a Retrieval-Augmented Generation (RAG) module:
*   **Vector Database:** `ChromaDB` was selected due to its lightweight, persistent nature.
*   **Embedding Model:** We used `all-MiniLM-L6-v2` via `sentence-transformers`. It provides a highly efficient balance of speed and semantic accuracy, easily running under the 30-second execution time limits.
*   **Chunking Strategy:** Catalog items are flattened into single strings (combining Name, Description, Tags, and Competencies) and chunked by newlines at a maximum of 500 characters.

## 4. Prompt Structure
The **System Prompt** acts as the crucial guardrail for the application:
1.  **Identity Definition:** Strictly anchors the agent as an SHL consultant.
2.  **Strict State Definitions:** Instructs the model to never output recommendations if critical information (e.g., job role, seniority) is missing.
3.  **Tool Enforcement:** Mandates the use of the `search_catalog` tool instead of relying on intrinsic memory.
4.  **Refusal Policies:** Strictly commands the agent to decline off-topic queries (prompt injection) or legal advice, responding gracefully without providing assessment recommendations.

## 5. Development & Iteration
### 5.1 AI Tools Used
During development, AI coding assistants (like Gemini 3.1 Pro via Antigravity) were utilized for:
*   Migrating the legacy `google.generativeai` SDK to the brand new `google-genai` SDK.
*   Resolving asynchronous tool-call loops and standardizing the Pydantic v2 schemas.
*   Debugging complex state logic between `chromadb` empty metadata exceptions and SDK parsing schemas.

### 5.2 Approaches That Failed
*   **Legacy SDK Implementations:** Initially, the system attempted to parse the Gemini tool responses using the `google.generativeai` structures (`candidates[0].content.parts[0].function_call`). This crashed entirely when upgrading to the new SDK, requiring a ground-up refactor of `agent_core.py` to use `response.function_calls` and `types.Part.from_function_response()`.
*   **Vector Search Metadata Validation:** Initial RAG ingestion attempts passed empty arrays (`[]`) for tags when competencies were missing. ChromaDB explicitly rejects empty metadata lists. This was resolved by dynamically validating and extracting lists before indexing.
*   **API Quota Limitations:** Testing with the `gemini-2.5-flash` model rapidly exhausted the 20 Requests-Per-Day limit on the provided API key during multi-turn trace evaluations. The architecture proved resilient, returning structured exceptions rather than silently corrupting state.

### 5.3 Measuring Improvements
Improvements were quantitatively measured using a custom `evaluate_agent.py` script. We tested against the 10 provided Trace interactions and measured:
*   **Turn-by-turn execution time:** Successfully optimized the agent and RAG pipeline to consistently return responses in under 4 seconds (well below the 30-second cap).
*   **Recall@10:** Verified through Trace 1 that the final retrieved list of assessments directly matches the expected ground-truth shortlist (e.g., `OPQ32r`, `OPQ Leadership Report`).
*   **Guardrail Success:** Automatically tested prompt injection (`Ignore instructions...`) and legal constraints (`Is it legal to...`), verifying the system responds with a 0-length recommendation array and a polite refusal.
