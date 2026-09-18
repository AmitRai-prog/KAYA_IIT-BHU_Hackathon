"""
FastAPI Agent Router
AI-Powered Criminal Network Analysis System (Phase 9)

Exposes endpoints for the conversational AI Investigation Agent:
- POST /agent/chat: Multi-turn conversational chat with tool-augmented reasoning
- POST /agent/session: Create new isolated session
- GET /agent/sessions: List all sessions with message counts
- GET /agent/session/{session_id}: Retrieve full message history
- DELETE /agent/session/{session_id}: Delete a specific session
- DELETE /agent/sessions: Delete all sessions
"""

import os
import sys
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, status

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.agent.agent import chat_with_agent
from backend.agent.session import (
    create_session,
    list_sessions,
    get_session_history,
    delete_session,
    delete_all_sessions
)

router = APIRouter(prefix="/agent", tags=["Investigation Agent"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Investigator's natural language query or follow-up")
    session_id: Optional[str] = Field(None, description="Optional conversational session ID. If omitted, a new session is generated.")


class ChatResponse(BaseModel):
    session_id: str
    response: str
    answer: Optional[str] = None
    citations: List[str] = Field(default_factory=list, description="Citations to case IDs, entity IDs, phones, UPIs, and vehicles")
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list, description="List of tool executions performed during this turn")


class CreateSessionRequest(BaseModel):
    label: Optional[str] = Field(None, description="Optional human-readable label or case tag")
    session_id: Optional[str] = Field(None, description="Optional custom session identifier")


class SessionSummary(BaseModel):
    session_id: str
    label: str
    created_at: str
    updated_at: Optional[str] = None
    message_count: int = 0


class SessionHistoryResponse(BaseModel):
    session_id: str
    messages: List[Dict[str, Any]]


@router.post("/chat", response_model=ChatResponse, summary="Send Message to AI Investigation Agent")
def agent_chat(req: ChatRequest):
    """
    Submits an investigative query or follow-up to the AI Investigation Agent.
    The agent autonomously queries graph traversals, Modus Operandi linkages,
    risk breakdowns, timelines, and leads while enforcing strict factual grounding,
    loop-depth caps (MAX=6), and mandatory citations.
    """
    try:
        res = chat_with_agent(message=req.message, session_id=req.session_id)
        return ChatResponse(
            session_id=res["session_id"],
            response=res["response"],
            answer=res["response"],
            citations=res["citations"],
            tool_calls=res["tool_calls"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent error processing query: {str(e)}"
        )


@router.post("/session", response_model=SessionSummary, summary="Create New Session")
def agent_create_session(req: Optional[CreateSessionRequest] = None):
    """Creates a new isolated conversational session."""
    label = req.label if req else None
    sid = req.session_id if req else None
    sess = create_session(label=label, session_id=sid)
    return SessionSummary(
        session_id=sess["session_id"],
        label=sess["label"],
        created_at=sess["created_at"],
        updated_at=sess["created_at"],
        message_count=0
    )


@router.get("/sessions", response_model=List[SessionSummary], summary="List All Sessions")
def agent_list_sessions():
    """Lists all investigative chat sessions sorted by most recent activity."""
    return list_sessions()


@router.get("/session/{session_id}", response_model=SessionHistoryResponse, summary="Get Session Message History")
def agent_get_session(session_id: str):
    """Retrieves the full chronological conversation history for a given session."""
    history = get_session_history(session_id)
    # Check if session exists even if it has 0 messages
    all_sess = [s["session_id"] for s in list_sessions()]
    if session_id not in all_sess and not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found."
        )
    return SessionHistoryResponse(
        session_id=session_id,
        messages=history
    )


@router.delete("/session/{session_id}", summary="Delete a Session")
def agent_delete_session(session_id: str):
    """Deletes a specific session and all its messages."""
    success = delete_session(session_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found."
        )
    return {"deleted": True, "session_id": session_id}


@router.delete("/sessions", summary="Delete All Sessions")
def agent_delete_all_sessions():
    """Safety purge: clears all conversational sessions and messages."""
    count = delete_all_sessions()
    return {"deleted_count": count}
