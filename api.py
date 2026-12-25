import os
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

load_dotenv()

from graph import graph
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

allowed_origins = ["http://localhost:5173"]
allowed_origins.extend(
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
)
print("CORS ALLOWED ORIGINS:", allowed_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)
class QuestionRequest(BaseModel):
    question:str

@app.get("/")
def home():
    return {"message" : "Agentic RAG API is running"}



@app.post("/ask")
def ask_question(request:QuestionRequest):
    initial_state = {
        "question": request.question,
        "search_query": request.question,
        "retry_count": 0,
        "flow_id": uuid4().hex,
    }

    result = graph.invoke(initial_state)

    return {"answer" : result["answer"]}
