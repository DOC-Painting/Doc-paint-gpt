"""
Session Management API - Endpoints for session and todo coordination
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import json
import os
import uuid
from datetime import datetime

from app.logger import logger
from app.todo_file_manager import todo_manager

router = APIRouter()

# In-memory session store (in production, use Redis or database)
active_sessions = {}

class SessionInfo(BaseModel):
    session_id: str
    created_at: str
    todo_path: Optional[str] = None
    plan_id: Optional[str] = None
    current_step: Optional[int] = None
    total_steps: Optional[int] = None
    status: str = "active"  # active, completed, paused, error

class TodoStatusResponse(BaseModel):
    session_id: str
    todo_path: str
    steps: List[Dict[str, Any]]
    completed_steps: int
    total_steps: int
    progress_percentage: float
    last_updated: str

class SessionCreateRequest(BaseModel):
    session_id: Optional[str] = None
    plan_id: Optional[str] = None

@router.post("/session/create")
async def create_session(request: SessionCreateRequest) -> Dict[str, Any]:
    """
    Create a new session for Manus workflow
    """
    try:
        session_id = request.session_id or f"manus_{uuid.uuid4().hex[:8]}"
        
        # Create session directory
        session_dir = f"/workspace/manus_sessions/{session_id}"
        os.makedirs(session_dir, exist_ok=True)
        
        # Initialize session data
        session_data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "todo_path": None,
            "plan_id": request.plan_id,
            "current_step": 0,
            "total_steps": 0,
            "status": "active",
            "session_dir": session_dir
        }
        
        active_sessions[session_id] = session_data
        
        logger.info(f"Created new session: {session_id}")
        
        return {
            "success": True,
            "session_id": session_id,
            "session_data": session_data
        }
        
    except Exception as e:
        logger.error(f"Session creation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create session: {str(e)}")

@router.get("/session/{session_id}/todo")
async def get_session_todo_status(session_id: str) -> TodoStatusResponse:
    """
    Get the current todo status for a session
    """
    try:
        # Check if session exists
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        session_data = active_sessions[session_id]
        todo_path = session_data.get("todo_path")
        
        if not todo_path or not os.path.exists(todo_path):
            # Return empty todo status if no todo file exists yet
            return TodoStatusResponse(
                session_id=session_id,
                todo_path=todo_path or "Not created",
                steps=[],
                completed_steps=0,
                total_steps=0,
                progress_percentage=0.0,
                last_updated=datetime.now().isoformat()
            )
        
        # Read todo file content
        try:
            with open(todo_path, 'r', encoding='utf-8') as f:
                todo_content = f.read()
        except Exception as e:
            logger.error(f"Failed to read todo file {todo_path}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to read todo file: {str(e)}")
        
        # Parse todo content to extract steps and status
        steps = _parse_todo_content(todo_content)
        
        # Calculate progress
        completed_steps = len([step for step in steps if step.get("status") == "DONE"])
        total_steps = len(steps)
        progress_percentage = (completed_steps / total_steps * 100) if total_steps > 0 else 0.0
        
        # Get file modification time
        last_updated = datetime.fromtimestamp(os.path.getmtime(todo_path)).isoformat()
        
        return TodoStatusResponse(
            session_id=session_id,
            todo_path=todo_path,
            steps=steps,
            completed_steps=completed_steps,
            total_steps=total_steps,
            progress_percentage=progress_percentage,
            last_updated=last_updated
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Todo status error for session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get todo status: {str(e)}")

@router.get("/session/{session_id}/info")
async def get_session_info(session_id: str) -> Dict[str, Any]:
    """
    Get detailed session information
    """
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        session_data = active_sessions[session_id]
        
        # Add todo status if available
        if session_data.get("todo_path") and os.path.exists(session_data["todo_path"]):
            try:
                with open(session_data["todo_path"], 'r', encoding='utf-8') as f:
                    todo_content = f.read()
                steps = _parse_todo_content(todo_content)
                completed_steps = len([step for step in steps if step.get("status") == "DONE"])
                total_steps = len(steps)
                session_data["todo_status"] = {
                    "steps": steps,
                    "completed_steps": completed_steps,
                    "total_steps": total_steps,
                    "progress_percentage": (completed_steps / total_steps * 100) if total_steps > 0 else 0.0
                }
            except Exception as e:
                logger.warning(f"Failed to read todo file for session info: {e}")
                session_data["todo_status"] = None
        
        return {
            "success": True,
            "session_data": session_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Session info error for {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get session info: {str(e)}")

@router.put("/session/{session_id}/todo-path")
async def update_session_todo_path(session_id: str, todo_path: str) -> Dict[str, Any]:
    """
    Update the todo path for a session (called by PlanningFlow when todo is created)
    """
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        if not os.path.exists(todo_path):
            raise HTTPException(status_code=400, detail=f"Todo path does not exist: {todo_path}")
        
        active_sessions[session_id]["todo_path"] = todo_path
        active_sessions[session_id]["last_updated"] = datetime.now().isoformat()
        
        logger.info(f"Updated todo path for session {session_id}: {todo_path}")
        
        return {
            "success": True,
            "session_id": session_id,
            "todo_path": todo_path,
            "message": "Todo path updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Todo path update error for session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update todo path: {str(e)}")

@router.get("/sessions")
async def list_active_sessions() -> Dict[str, Any]:
    """
    List all active sessions
    """
    try:
        sessions_list = []
        
        for session_id, session_data in active_sessions.items():
            # Add basic todo status if available
            if session_data.get("todo_path") and os.path.exists(session_data["todo_path"]):
                try:
                    with open(session_data["todo_path"], 'r', encoding='utf-8') as f:
                        todo_content = f.read()
                    steps = _parse_todo_content(todo_content)
                    completed_steps = len([step for step in steps if step.get("status") == "DONE"])
                    total_steps = len(steps)
                    session_data["progress"] = (completed_steps / total_steps * 100) if total_steps > 0 else 0.0
                except Exception as e:
                    logger.warning(f"Failed to read todo file for session {session_id}: {e}")
                    session_data["progress"] = 0.0
            
            sessions_list.append(session_data)
        
        return {
            "success": True,
            "sessions": sessions_list,
            "total_sessions": len(sessions_list)
        }
        
    except Exception as e:
        logger.error(f"Session list error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list sessions: {str(e)}")

def _parse_todo_content(todo_content: str) -> List[Dict[str, Any]]:
    """
    Parse todo.md content to extract steps and their status
    """
    steps = []
    lines = todo_content.split('\n')
    
    for line in lines:
        line = line.strip()
        
        # Look for todo items with status markers
        if line.startswith('- [ ]') or line.startswith('- [x]') or line.startswith('- [→]') or line.startswith('- [!]'):
            # Extract status and description
            status_marker = line[3:6]  # Extract "[ ]", "[x]", "[→]", or "[!]"
            description = line[6:].strip()
            
            # Map status markers
            status_map = {
                '[ ]': 'TODO',
                '[x]': 'DONE', 
                '[→]': 'IN_PROGRESS',
                '[!]': 'BLOCKED'
            }
            
            status = status_map.get(status_marker, 'TODO')
            
            # Extract step ID if present (format: "step_1: Description")
            step_id = None
            if ': ' in description:
                step_id, description = description.split(': ', 1)
            
            steps.append({
                "step_id": step_id or f"step_{len(steps)}",
                "description": description,
                "status": status,
                "raw_line": line
            })
    
    return steps

# Initialize with any existing sessions from workspace
async def initialize_existing_sessions():
    """
    Initialize session data from existing workspace directories
    """
    try:
        sessions_dir = "/workspace/manus_sessions"
        if os.path.exists(sessions_dir):
            for session_id in os.listdir(sessions_dir):
                session_path = os.path.join(sessions_dir, session_id)
                if os.path.isdir(session_path):
                    # Look for todo.md in session directory
                    todo_path = os.path.join(session_path, "todo.md")
                    if os.path.exists(todo_path):
                        active_sessions[session_id] = {
                            "session_id": session_id,
                            "created_at": datetime.fromtimestamp(os.path.getctime(session_path)).isoformat(),
                            "todo_path": todo_path,
                            "plan_id": None,
                            "current_step": 0,
                            "status": "active",
                            "session_dir": session_path
                        }
                        logger.info(f"Loaded existing session: {session_id}")
    except Exception as e:
        logger.warning(f"Failed to initialize existing sessions: {e}")

# Removed module-level asyncio.create_task to prevent RuntimeError
# Initialization should be handled by the main application startup event