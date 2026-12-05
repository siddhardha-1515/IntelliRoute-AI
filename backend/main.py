from datetime import datetime

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.llm.provider import generate_response

app = FastAPI(
    title="IntelliRoute AI",
    description="Smart AI Gateway with LLMOps and Automatic Routing",
    version="1.0.0"
)


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)


@app.get("/")
def home():
    return {
        "project": "IntelliRoute AI",
        "message": "Welcome to IntelliRoute AI!",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "IntelliRoute AI Backend",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        result = await generate_response(request.prompt)
        return result

    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error))

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Groq API error: {error.response.text}"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Could not connect to Groq. Check your internet connection."
        )
