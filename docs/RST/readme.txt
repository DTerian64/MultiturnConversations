Key components and files:

main.py: FastAPI app, auth, and chat API.
David64OpenAI.py: AI routing logic.
CosmicWorksLangChain.py: LangChain-based RAG logic.
index.html + app.js: UI and MSAL auth.

Workflows:

User signs in via MSAL.
Sends a question to /api/chat.
AI routes to general GPT or RAG pipeline.
Results are logged in Cosmos DB and shown in UI.


Workflow Summary:

User logs in via Azure MSAL (JS client)
Token is passed to FastAPI /api/chat endpoint
Token is verified via Azure JWKS
Question is routed to David64OpenAI.get_agent_response()
RAG or GPT model invoked
Answer is stored in Cosmos DB
Answer returned to frontend