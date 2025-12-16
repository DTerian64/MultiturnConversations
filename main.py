# main.py
#pip install fastapi uvicorn jinja2
#pip install azure-ai-inference
#pip install python-jose
#pip install azure-cosmos
from dotenv import load_dotenv
load_dotenv()

import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Depends, HTTPException, status, Request
from jose import jwt
import requests
from datetime import datetime
import time
from uuid import uuid4 
from azure.cosmos import CosmosClient, PartitionKey

from Helpers.MyCosmosDBHelper import CosmicWorksDb

from Agent.David64OpenAI import David64OpenAI

TENANT_ID = os.getenv("TENANT_ID") 
CLIENT_ID = os.getenv("CLIENT_ID") 
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
JWKS_URL = f"{AUTHORITY}/discovery/v2.0/keys"

_jwks_cache = None
_jwks_last_fetch = 0

def get_jwks():
    global _jwks_cache, _jwks_last_fetch
    # Refresh every 24h
    if not _jwks_cache or time.time() - _jwks_last_fetch > 86400:
        r = requests.get(JWKS_URL)
        r.raise_for_status()
        _jwks_cache = r.json()
        _jwks_last_fetch = time.time()
    return _jwks_cache


def verify_token(request: Request):
    auth = request.headers.get("authorization")
    if not auth:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    scheme, _, token = auth.partition(" ")
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    try:
        # Validate signature
        header = jwt.get_unverified_header(token)
        jwks = get_jwks()  # <-- lazy loaded + cached!
        key = next(k for k in jwks["keys"] if k["kid"] == header["kid"])
        payload = jwt.decode(
            token,
            key,
            algorithms=header["alg"],
            audience=CLIENT_ID,
            issuer=f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
        )
        return payload
    except Exception as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

app = FastAPI()

@app.on_event("startup")
async def startup_event():   
    app.state.cosmos_db = CosmicWorksDb(
        endpoint=os.getenv("COSMOS_ENDPOINT"),
        key=os.getenv("COSMOS_PRIMARY_KEY"),
        database_name=os.getenv("COSMICWORKS_DATABASE_NAME")
    )
    app.state.aiagent = David64OpenAI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "version": "1.05"})

@app.post("/api/chat")
async def chat(request: Request, 
               token_data=Depends(verify_token)              
    ):

    data = await request.json()
    question = data.get("question", "")
    knowledge_source = data.get("knowledgeSource", "general").lower()
    conversation_id = data.get("conversationId")  # Get conversation ID from request
    
    # Extract user id from token claims
    userid = token_data.get("oid")
    username = token_data.get("upn") or token_data.get("name")
    
    # If no conversation_id provided, create a new conversation
    if not conversation_id:
        conversation_id = str(uuid4())
    
    # Get conversation history from Cosmos DB
    cosmos_db = request.app.state.cosmos_db
    conversation_history = cosmos_db.get_conversation_history(conversation_id, userid)
    
    aiagent = request.app.state.aiagent
    answer = aiagent.get_agent_response(question, knowledge_source, conversation_history)

    # Create the conversation turn document
    conversation_turn = {
        "id": str(uuid4()),
        "conversationId": conversation_id,
        "userid": userid,
        "username": username,
        "question": question,
        "answer": answer,
        "knowledge_source": knowledge_source,
        "timestamp": datetime.utcnow().isoformat(),
        "type": "turn"  # Mark this as a conversation turn
    }

    # Save to Cosmos DB
    cosmos_db.create_conversation_item(body=conversation_turn)

    return JSONResponse({
        "answer": answer,
        "conversationId": conversation_id
    })

@app.get("/api/conversations")
async def get_conversations(request: Request, token_data=Depends(verify_token)):
    """Get all conversations for the current user"""
    userid = token_data.get("oid")
    cosmos_db = request.app.state.cosmos_db
    conversations = cosmos_db.get_user_conversations(userid)
    return JSONResponse({"conversations": conversations})

@app.get("/api/conversation/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    request: Request, 
    token_data=Depends(verify_token)
):
    """Get full conversation history for a specific conversation"""
    userid = token_data.get("oid")
    cosmos_db = request.app.state.cosmos_db
    history = cosmos_db.get_conversation_history(conversation_id, userid)
    return JSONResponse({"history": history})

@app.post("/api/conversation/new")
async def new_conversation(request: Request, token_data=Depends(verify_token)):
    """Create a new conversation"""
    conversation_id = str(uuid4())
    return JSONResponse({"conversationId": conversation_id})

# Health check endpoint for Azure
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Catch-all route for SPA - this should be LAST
@app.get("/{path:path}")
async def catch_all(request: Request, path: str):
    # Don't intercept API routes
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    
    # Return index.html for all other routes (SPA routing)
    return templates.TemplateResponse("index.html", {"request": request})

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="localhost", port=port, reload=False)