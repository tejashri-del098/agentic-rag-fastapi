# SHL Assessment Recommender API

A fully autonomous, agentic AI backend designed to act as an expert sales consultant for SHL's product catalog. This system leverages Google's Gemini LLM and a Retrieval-Augmented Generation (RAG) architecture to engage in multi-turn conversations, accurately query assessment catalogs, and deliver formatted recommendations.

## 🏗️ System Architecture

The architecture is entirely stateless to ensure seamless scalability and cloud deployment. The conversation state is reconstructed dynamically upon every request.

```mermaid
graph TD
    User([User / Frontend]) -->|POST /chat| API[FastAPI /chat Endpoint]
    API --> SM[State Manager]
    SM -->|Reconstructs History| Agent[AgentCore / Gemini LLM]
    
    subgraph "Agentic RAG Pipeline"
    Agent <-->|Decides to Tool Call| Tools{Tool Dispatcher}
    Tools -->|search_catalog| RAG[ChromaDB Vector Store]
    Tools -->|compare_assessments| Catalog[SHL JSON Catalog]
    end
    
    RAG -->|all-MiniLM-L6-v2 Embeddings| Tools
    Agent -->|finalize_recommendations| SM
    SM -->|Pydantic Validated JSON| API
    API -->|HTTP 200 OK| User
```

## ✨ Key Features
- **Stateless RESTful API:** Built on FastAPI, making it extremely lightweight and easy to containerize.
- **Agentic Reasoning Loop:** Instead of rigid decision trees, the Gemini model has complete autonomy to use tools, clarify ambiguities, and finalize data on its own.
- **RAG-Powered Retrieval:** Queries the SHL catalog dynamically via `ChromaDB` using highly accurate semantic search (`all-MiniLM-L6-v2`), completely eliminating AI hallucinations.
- **Strict Guardrails:** Configured to instantly reject prompt injection attempts and gracefully refuse out-of-scope inquiries (e.g., providing legal advice).
- **Automated Scraping:** Uses BeautifulSoup to dynamically pull and clean the latest product catalog data from the SHL directory.

## 🛠️ Technology Stack
- **Framework:** Python 3.11+, FastAPI, Uvicorn
- **AI / LLM:** Google GenAI SDK (`gemini-flash-latest`)
- **Vector Database:** ChromaDB
- **Embeddings:** `sentence-transformers`
- **Validation:** Pydantic V2
- **Deployment:** Docker, Render

---

## 🚀 Setup & Installation

### 1. Clone & Environment Setup
Clone the repository and initialize a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy the template and add your Google Gemini API key:
```bash
cp .env.template .env
```
Open `.env` and set:
`GEMINI_API_KEY="your_actual_google_gemini_key"`

*(Note: Free-tier Gemini keys limit usage to 20 requests per project per day. Ensure you have an active quota).*

### 3. Build the Vector Store
Before running the API, you must fetch the catalog and compile the ChromaDB semantic search index:
```bash
python fetch_catalog.py
python rag_module.py
```

---

## 💻 Running the Application

Start the local server using Uvicorn:
```bash
uvicorn api_main:app --host 127.0.0.1 --port 8000 --env-file .env --reload
```

You can interact with the API via the automated **Swagger UI Dashboard**:
👉 **http://127.0.0.1:8000/docs**

### Example cURL Request:
```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/chat' \
  -H 'Content-Type: application/json' \
  -d '{
  "messages": [
    {
      "role": "user",
      "content": "I am looking for an assessment for a mid-level Java developer."
    }
  ]
}'
```

---

## 🧪 Automated Testing & Evaluation
This project includes automated evaluation pipelines designed to test agent reliability:

**1. Run the Multi-Turn Trace Evaluation (Phase 8):**
Tests the agent's ability to retrieve the exact correct assessment based on a pre-defined evaluation trace.
```bash
python evaluate_agent.py
```

**2. Run the Edge Case & Security Test (Phase 9):**
Verifies that the agent refuses prompt-injections and out-of-scope legal requests.
```bash
python test_edge_cases.py
```

---

## ☁️ Deployment
This application is fully containerized and includes a `render.yaml` for instant deployment on [Render.com](https://render.com).
1. Push the code to a GitHub repository.
2. Connect the repository to your Render account.
3. Supply your `GEMINI_API_KEY` via the Render Environment Variables dashboard.
