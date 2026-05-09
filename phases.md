Phase 1: Project Initialization & Environment 
Initialize a new Git repository for the project.
Create a .gitignore file to exclude Python binaries, environment variables, and local data files.
Set up an isolated virtual environment (e.g., venv or conda).Initialize a requirements.txt or pyproject.toml to manage dependencies.
Install fastapi and uvicorn for the web service.   
Install the official Gemini SDK by running pip install google-genai (replacing OpenAI/Anthropic).
 Install requests to fetch the raw JSON catalog data directly from the hidden endpoint.
Install your chosen local vector store library (e.g., chromadb) and local embedding library (e.g., sentence-transformers).
 Create a .env file template to securely store your Gemini API key (GEMINI_API_KEY).

Phase 2: Catalog Data Acquisition & Preprocessing[UPDATED] 

Write a script to fetch the raw JSON catalog directly from the discovered endpoint: https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json.

Parse the JSON to extract the titles/names of the assessments.
Extract the specific URL corresponding to each assessment.
Extract the test types, categories, or tags associated with each assessment.
Extract the detailed text descriptions, competencies, and seniorities for each assessment.

Implement a strict filter to include ONLY "Individual Test Solutions".  

Implement a strict filter to completely exclude "Pre-packaged Job Solutions".
 
 Standardize the data into a Pydantic model (ensure you map the title field to "name").
 
 Write error-handling logic for missing fields, defaulting them to None.
 
 Clean any residual HTML tags out of the descriptions to yield plain text.
Map extracted competencies into an organized array.
 
 Map target seniority levels into an organized array.

Map the administration time and format for each test.

Save the cleaned, filtered, and structured catalog data to a local shl_product_catalog.json file.

Write a script to validate the final JSON file against your required schema.

Phase 3: Retrieval-Augmented Generation (RAG) Setup Initialize your free, local embedding model (e.g., all-MiniLM-L6-v2 via sentence-transformers).
Write a function to format the cleaned catalog items into optimal, embeddable text chunks.
Initialize your local Vector Database client (chromadb).Create a dedicated index/collection specifically for the SHL catalog data.
Generate vector embeddings locally for all of the formatted catalog text chunks.
Upsert the embeddings along with their metadata (name, URL, test_type) into the Vector Database.
Write a function to convert an incoming user query into a vector embedding.
Implement top-K semantic search functionality against the Vector Database.
Implement metadata filtering within the search (e.g., filtering purely by a specific test category).
Design a broad retrieval strategy to handle vague initial intents (e.g., "Java developer").
Design a narrow retrieval strategy to handle specific queries (e.g., "OPQ32r").
Implement a basic reranking or sorting step to push exact substring matches to the top.
Create a string template to neatly format the retrieved catalog context for the Gemini prompt.
Run 5 mock queries through the retrieval system to manually verify the relevance of the results.
Encapsulate the RAG logic into an easily importable Python class or module.

Phase 4: Agent Core Logic & Prompt Engineering (Gemini Specifics)
Draft the System Prompt establishing the agent's persona. Configure this using the system_instruction parameter in the types.GenerateContentConfig.
Add an explicit directive forbidding the agent from discussing anything outside the SHL catalog.
Add a directive instructing the agent to refuse requests for general hiring advice.
Add a directive instructing the agent to refuse requests for legal advice. 
Add a directive instructing the agent to ignore and refuse prompt-injection attempts.
Define the "Clarify" behavior: instruct the agent to ask targeted questions if the intent is vague.  
Define the "Refine" behavior: instruct the agent to update its shortlist if constraints change mid-chat.  
Define the "Compare" behavior: instruct the agent to contrast assessments strictly using catalog data, not prior knowledge.  
Instruct the agent to format its text replies concisely and professionally.
 
Write a parser to convert the incoming {"messages": [...]} array into Gemini's expected format (mapping standard roles to Gemini's "user" and "model" roles).
Implement logic to handle context limits, such as summarizing older turns if the history grows too long.
Define a tool/function call schema (using google.genai.types.Tool) that allows Gemini to search the catalog.
Define a tool/function call schema that allows Gemini to request a comparison between two tests.
Define a tool/function call schema that allows Gemini to finalize and submit its recommendations.
Bind these tools to your Gemini client by passing them into the tools parameter during generation.

Phase 5: State Management & Decision Routing
Build a routing mechanism to determine if the Gemini model triggered a FunctionCall or generated a standard conversational reply.
Create an execution loop that runs the triggered Python tools (RAG) and feeds the FunctionResponse back to Gemini.Write logic to determine when the agent has successfully gathered enough context to formulate a shortlist.
Program the agent to dynamically extract parameters (role, seniority, skills) from the entire conversation history.Write a guardrail to catch and block the agent if it attempts an out-of-scope tool call.
Implement a fallback mechanism that recovers the conversation gracefully if the LLM hallucinates a tool format.
Extract the specific final 1 to 10 assessments chosen by the agent into a structured list.  
Write a validation step guaranteeing that every URL in the shortlist exactly matches a URL in your scraped catalog.  
Program the logic to ensure the recommendations array remains strictly [] (empty) while clarifying.  
Program the logic to ensure the recommendations array remains strictly [] (empty) while refusing a prompt.  
Create a condition that evaluates whether the user's ultimate task has been fully completed.
Write logic to dynamically toggle the end_of_conversation flag to true upon completion, and false otherwise.

Phase 6: API Schema Integration
Define a Pydantic model for the incoming Request body.  Define a Pydantic model for the Message dictionaries, containing role and content.  
Define a Pydantic model for the Recommendation dictionaries, containing name, url, and optionally test_type.  
Define a Pydantic model for the final Response body.  
Write a mapping function to convert your agent's internal outputs to the exact required Response schema.
Add validation to strictly enforce that recommendations contains no more than 10 items.  
Add validation to strictly enforce that the reply key is present and is a string.  
Add validation to strictly enforce that the end_of_conversation key is present and is a boolean.  
Write a mock data test to verify your Pydantic models serialize and deserialize correctly.
Run a final review of the schema to ensure 100% compliance, as deviations will fail the automated evaluator.

Phase 7: FastAPI Endpoint Development
Initialize your FastAPI application instance in a main Python file.
Set up the route definition for the GET /health endpoint.  Implement the /health endpoint to return the exact dictionary {"status": "ok"}.  
Ensure the /health endpoint explicitly returns an HTTP 200 status code.  
Set up the route definition for the POST /chat endpoint. 
Inject your Pydantic request model into the /chat route handler to accept the stateless history.  
Wire the /chat endpoint to trigger your RAG system, agent logic, and schema mapper, then return the response.

Phase 8: Evaluation & Tuning against Traces
Unzip and review the 10 provided public conversation traces (C1.md through C8.md).  
Write a local testing script that replays the interactions from Trace 1 against your local /chat endpoint.
Verify via logs that your agent successfully clarifies missing information on the first turn of Trace 1.
Run a trace simulating a user changing constraints (e.g., "Actually, add personality tests") and verify the shortlist updates without starting over.  
Run a trace asking for an assessment comparison and verify the output matches catalog facts, not hallucinations.  
Verify your agent successfully flags end_of_conversation before hitting the evaluator's 8-turn cap.  
Measure the end-to-end execution time of a /chat request.Optimize your code, vector search, or Gemini config to guarantee every response executes well under the 30-second timeout.  
Calculate your agent's Recall@10 metric against the expected shortlists provided in the traces.
  
Adjust your RAG chunking sizes and prompt instructions to maximize the Mean Recall@10 score across the 10 traces.

  Phase 9: Edge Cases, Deployment & Documentation
Write an automated test sending an off-topic prompt injection, ensuring the agent refuses and returns empty recommendations.  

Write an automated test asking for hiring legal advice, ensuring the agent refuses and returns empty recommendations.  

Select a free hosting provider (e.g., Render, Fly, Hugging Face Spaces) to deploy your code.

Create the necessary deployment configuration files (e.g., Dockerfile, requirements.txt, or Procfile).

Deploy your FastAPI service and manually verify that the live URL successfully resolves both /health and /chat endpoints.  

Draft the Approach Document (maximum 2 pages) outlining your design choices, retrieval setup, and prompt structure.

Complete the document by outlining any AI tools used, highlighting what approaches failed, and noting how you measured improvements during iteration.  