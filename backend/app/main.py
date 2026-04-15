from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging

from app.services.agent_service import AgentService

# ============================================================
# REQUEST/RESPONSE MODELS
# ============================================================

class RecommendRequest(BaseModel):
    objective: str
    user_id: Optional[str] = "default"


class PreferenceUpdateRequest(BaseModel):
    user_id: str
    preferences: Dict[str, Any]


class RateBookRequest(BaseModel):
    user_id: str
    title: str
    rating: int


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="Enterprise Strategy Architect",
    description="Autonomous AI agent for business expansion analysis",
    version="1.0.0"
)

from fastapi.middleware.cors import CORSMiddleware

# Initialize the agent service
agent_service = AgentService()

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/")
async def root():
    return {
        "service": "Enterprise Strategy Architect",
        "status": "running",
        "endpoints": [
            "POST /recommend - Analyze business objective",
            "GET /preferences/{user_id} - Get user preferences",
            "PUT /preferences - Update user preferences",
            "GET /history/{user_id} - Get user session history"
        ]
    }


@app.post("/recommend")
async def recommend(request: RecommendRequest):
    """
    Analyze a business objective and return strategic recommendations.
    
    Example objective:
    "Analyze the feasibility of expanding our AI data center operations 
     into Nigeria vs Togo, considering our low-carbon preference."
    """
    if not request.objective:
        raise HTTPException(status_code=400, detail="Objective is required")
    
    result = agent_service.recommend(request.objective, request.user_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Processing failed"))
    
    return result


@app.get("/preferences/{user_id}")
async def get_preferences(user_id: str):
    """Get user preferences from episodic memory"""
    preferences = agent_service.get_user_preferences(user_id)
    return {"user_id": user_id, "preferences": preferences}


@app.put("/preferences")
async def update_preferences(request: PreferenceUpdateRequest):
    """Update user preferences"""
    success = agent_service.update_user_preferences(request.user_id, request.preferences)
    return {"success": success, "user_id": request.user_id}


@app.get("/history/{user_id}")
async def get_history(user_id: str):
    """Get user session history"""
    history = agent_service.get_user_history(user_id)
    return history


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
async def health():
    return {"status": "healthy"}