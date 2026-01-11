"""FastAPI server for the onboarding agent."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from agents.coordinator import coordinator
import uvicorn
from contextlib import asynccontextmanager


# Request models
class QuestionRequest(BaseModel):
    question: str
    user_id: Optional[str] = None


class ExpertRequest(BaseModel):
    domain: str


class ProactiveHelpRequest(BaseModel):
    user_id: str
    context: Dict[str, Any]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    await coordinator.start()
    yield
    # Shutdown
    await coordinator.stop()


app = FastAPI(
    title="AI Onboarding Agent API",
    description="Multi-agent system for continuous learning and onboarding assistance",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "AI Onboarding Agent API",
        "status": "running",
        "agents": list(coordinator.agents.keys())
    }


@app.post("/api/answer")
async def answer_question(request: QuestionRequest):
    """Answer a question using adaptive retrieval."""
    try:
        result = await coordinator.execute_workflow(
            "answer_question",
            {"question": request.question, "user_id": request.user_id}
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/find-expert")
async def find_expert(request: ExpertRequest):
    """Find expert in a domain."""
    try:
        result = await coordinator.execute_workflow(
            "find_expert",
            {"domain": request.domain}
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/proactive-help")
async def proactive_help(request: ProactiveHelpRequest):
    """Provide proactive help based on context."""
    try:
        result = await coordinator.execute_workflow(
            "proactive_help",
            {"user_id": request.user_id, "context": request.context}
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "agents_running": len([a for a in coordinator.agents.values() if a.status != "idle"])
    }


@app.get("/api/patterns")
async def get_patterns(pattern_type: Optional[str] = None):
    """Get learned patterns."""
    from core.mongodb import mongodb_manager
    patterns = await mongodb_manager.get_recent_patterns(pattern_type, limit=20)
    return {"patterns": patterns}


if __name__ == "__main__":
    uvicorn.run("api.server:app", host="0.0.0.0", port=8000, reload=True)


