"""
Sequential Thinking API - Dynamic reasoning over complex tasks
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

router = APIRouter()


class SequentialThinkingPayload(BaseModel):
    thought: str
    thought_number: int
    total_thoughts: int
    next_thought_needed: bool
    is_revision: Optional[bool] = False
    revises_thought: Optional[int] = None
    needs_more_thoughts: Optional[bool] = False
    session_id: Optional[str] = None
    goal: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SequentialSession(BaseModel):
    session_id: str
    goal: Optional[str] = None
    created_at: datetime
    last_activity: datetime
    thoughts: List[Dict[str, Any]]


# In-memory storage for sessions
# NOTE: This data is lost when the server restarts. 
# For production, use Redis, Postgres, or Neo4j.
_sequential_sessions: Dict[str, SequentialSession] = {}

@router.get("/api/sequential_thinking")
async def sequential_thinking_instructions():
    """
    Returns how to use sequential thinking for dynamic reasoning
    """
    return {
        "name": "Sequential Thinking",
        "description": "Dynamic reasoning system for complex multi-step tasks",
        "endpoint": "/api/sequential-thinking/execute",
        "curl_command": "curl -X POST http://localhost:8002/api/sequential-thinking/execute -H 'Content-Type: application/json' -d '{\"thought\": \"I need to plan this task step by step\", \"thought_number\": 1, \"total_thoughts\": 3, \"next_thought_needed\": true}'",
        "method": "POST",
        "when_to_use": [
            "Complex planning with multiple steps",
            "When tasks get complicated and you might forget context",
            "Error prevention and risk assessment",
            "Breaking down ambiguous problems",
            "Multi-step reasoning where context matters",
            "When you need to track progress through a workflow"
        ],
        "usage": {
            "payload": {
                "thought": "string (required) - Your current reasoning step",
                "thought_number": "integer (required) - Current step number",
                "total_thoughts": "integer (required) - Estimated total steps",
                "next_thought_needed": "boolean (required) - Continue thinking?",
                "is_revision": "boolean (optional) - Is this revising previous thought?",
                "revises_thought": "integer (optional) - Which thought being revised",
                "needs_more_thoughts": "boolean (optional) - Need more thoughts than estimated?"
            },
            "response": {
                "success": "boolean",
                "thought_recorded": "boolean",
                "continue": "boolean",
                "thought_id": "string",
                "session_id": "string"
            }
        },
        "examples": [
            {
                "scenario": "Complex web scraping task",
                "thoughts": [
                    {
                        "thought": "First, I need to navigate to the target website and analyze its structure",
                        "thought_number": 1,
                        "total_thoughts": 4,
                        "next_thought_needed": True  # Fixed: Python boolean
                    },
                    {
                        "thought": "Based on the page structure, I'll need to extract data from multiple sections using different selectors",
                        "thought_number": 2,
                        "total_thoughts": 4,
                        "next_thought_needed": True  # Fixed: Python boolean
                    },
                    {
                        "thought": "I'll implement error handling for missing elements and rate limiting",
                        "thought_number": 3,
                        "total_thoughts": 4,
                        "next_thought_needed": True  # Fixed: Python boolean
                    },
                    {
                        "thought": "Finally, I'll format the extracted data and save it to a structured file",
                        "thought_number": 4,
                        "total_thoughts": 4,
                        "next_thought_needed": False  # Fixed: Python boolean
                    }
                ]
            }
        ],
        "benefits": {
            "context_preservation": "Never lose track of complex workflows",
            "error_prevention": "Catch potential mistakes before they happen",
            "progress_tracking": "Know exactly where you are in multi-step tasks",
            "revision_capability": "Go back and revise previous thinking",
            "complexity_management": "Break down overwhelming tasks into manageable steps"
        },
        "integration": {
            "memory": "Store sequential thinking sessions in Neo4j for future reference",
            "tools": "Can call any other tool during thinking process",
            "vision": "Can analyze screenshots while reasoning",
            "terminal": "Can execute commands to validate thinking"
        },
        "best_practices": [
            "Start with clear goal definition",
            "Break complex problems into logical steps",
            "Use when you feel overwhelmed or might forget context",
            "Don't be afraid to revise previous thoughts",
            "Store insights in memory after completion"
        ]
    }


@router.post("/api/sequential-thinking/execute")
async def execute_sequential_thinking(payload: SequentialThinkingPayload):
    """Record a sequential thinking step and return session context."""
    # Use provided session_id or generate a new one
    session_id = payload.session_id or str(uuid.uuid4())
    session = _sequential_sessions.get(session_id)
    now = datetime.now()

    # Initialize new session if it doesn't exist
    if not session:
        session = SequentialSession(
            session_id=session_id,
            goal=payload.goal,
            created_at=now,
            last_activity=now,
            thoughts=[]
        )
        _sequential_sessions[session_id] = session

    # Update session metadata
    if payload.goal:
        session.goal = payload.goal
    session.last_activity = now

    thought_entry = {
        "thought": payload.thought,
        "thought_number": payload.thought_number,
        "total_thoughts": payload.total_thoughts,
        "next_thought_needed": payload.next_thought_needed,
        "is_revision": payload.is_revision,
        "revises_thought": payload.revises_thought,
        "needs_more_thoughts": payload.needs_more_thoughts,
        "metadata": payload.metadata or {},
        "timestamp": now.isoformat()
    }

    session.thoughts.append(thought_entry)

    return {
        "success": True,
        "session_id": session.session_id,
        "thought_recorded": thought_entry,
        "history_count": len(session.thoughts),
        "continue": payload.next_thought_needed or payload.needs_more_thoughts,
        "context": {
            "goal": session.goal,
            "created_at": session.created_at.isoformat(),
            "last_activity": session.last_activity.isoformat(),
            "recent_thoughts": session.thoughts[-5:] # Return last 5 thoughts for context window efficiency
        }
    }