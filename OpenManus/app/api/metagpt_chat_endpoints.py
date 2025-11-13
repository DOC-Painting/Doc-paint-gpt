#!/usr/bin/env python3
"""
MetaGPT Chat Endpoints
Updated FastAPI endpoints that integrate MetaGPT wrapper with OpenManus

This file provides:
1. /api/metagpt/design - Design phase only
2. /api/metagpt/full - Complete workflow
3. /api/metagpt/stream - Unified streaming endpoint
4. /api/metagpt/sessions - Session management
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import json
import uuid
from datetime import datetime
from sse_starlette.sse import EventSourceResponse

from app.logger import logger
from app.config import config

# Import MetaGPT wrapper
import sys
import os
from pathlib import Path

# Add parent directory to path to import wrapper
parent_dir = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(parent_dir))

from metagpt_openmanus_wrapper import get_wrapper, MetaGPTOpenManusWrapper

router = APIRouter()


class MetaGPTDesignRequest(BaseModel):
    idea: str
    session_id: Optional[str] = None


class MetaGPTFullRequest(BaseModel):
    idea: str
    session_id: Optional[str] = None
    stop_after_design: Optional[bool] = False


class MetaGPTSessionResponse(BaseModel):
    session_id: str
    idea: str
    created_at: str
    status: str


class MetaGPTSessionListResponse(BaseModel):
    sessions: List[MetaGPTSessionResponse]


@router.get("/api/metagpt/info")
async def get_metagpt_info():
    """
    Get information about MetaGPT integration with OpenManus
    """
    return {
        "name": "MetaGPT + OpenManus Integration",
        "description": "MetaGPT Team workflow with OpenManus tool execution",
        "version": "1.0.0",
        "endpoints": {
            "design_only": {
                "endpoint": "/api/metagpt/design-stream",
                "method": "GET",
                "description": "MetaGPT design phase only (PRD + Architecture + ARD)"
            },
            "full_workflow": {
                "endpoint": "/api/metagpt/full-stream", 
                "method": "GET",
                "description": "Complete MetaGPT workflow with build phase"
            },
            "design_post": {
                "endpoint": "/api/metagpt/design",
                "method": "POST", 
                "description": "Design phase via POST with structured response"
            },
            "full_post": {
                "endpoint": "/api/metagpt/full",
                "method": "POST",
                "description": "Full workflow via POST with structured response"
            },
            "sessions": {
                "endpoint": "/api/metagpt/sessions",
                "method": "GET",
                "description": "List active MetaGPT sessions"
            }
        },
        "integration": {
            "metagpt_roles": ["TeamLeader", "ProductManager", "Architect", "Engineer2", "DataAnalyst"],
            "openmanus_tools": ["browser", "terminal", "code", "search", "sequential_thinking"],
            "llm_sync": "Uses same LLM configuration as OpenManus",
            "streaming": "Full SSE support for real-time updates",
            "approvals": "Human-in-the-loop approval gates"
        },
        "workflow": {
            "design_phase": "ProductManager creates PRD → Architect creates Architecture → Engineer2 creates ARD",
            "build_phase": "Engineer2 implements using OpenManus tools",
            "approvals": "User approval required between design stages"
        }
    }


@router.get("/api/metagpt/design-stream")
async def metagpt_design_stream(idea: str, session_id: Optional[str] = None):
    """
    MetaGPT Design Phase Stream
    Streams design process: PRD → Architecture → ARD
    """
    if not idea:
        raise HTTPException(status_code=400, detail="idea parameter is required")
    
    wrapper = get_wrapper()
    
    async def stream_generator():
        async for event in wrapper.full_workflow(idea, session_id, stop_after_design=True):
            yield event
    
    return EventSourceResponse(stream_generator())


@router.get("/api/metagpt/full-stream")
async def metagpt_full_stream(idea: str, session_id: Optional[str] = None):
    """
    MetaGPT Full Workflow Stream  
    Complete design + build process with OpenManus tool integration
    """
    if not idea:
        raise HTTPException(status_code=400, detail="idea parameter is required")
    
    wrapper = get_wrapper()
    
    async def stream_generator():
        async for event in wrapper.full_workflow(idea, session_id, stop_after_design=False):
            yield event
    
    return EventSourceResponse(stream_generator())


@router.post("/api/metagpt/design")
async def metagpt_design_post(request: MetaGPTDesignRequest):
    """
    MetaGPT Design Phase via POST
    Returns structured response instead of stream
    """
    try:
        wrapper = get_wrapper()
        session_id = await wrapper.create_team_session(request.idea, request.session_id)
        
        # Collect all events from design phase
        design_doc = None
        approvals = []
        
        async for event in wrapper.execute_design_phase(session_id, request.idea):
            # Parse events to collect data
            try:
                data = json.loads(event)
                if data.get("type") == "file_update":
                    # Store file updates
                    pass
                elif data.get("type") == "approval_required":
                    approvals.append({
                        "stage": data.get("stage"),
                        "document": data.get("document"),
                        "approval_id": data.get("approval_id")
                    })
                elif data.get("type") == "design_complete":
                    design_doc = data.get("design")
            except:
                pass
        
        return {
            "success": True,
            "session_id": session_id,
            "design_doc": design_doc,
            "approvals_required": approvals,
            "message": "Design phase completed. Review and approve to continue to build phase."
        }
        
    except Exception as e:
        logger.error(f"MetaGPT design POST error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/metagpt/full")
async def metagpt_full_post(request: MetaGPTFullRequest):
    """
    MetaGPT Full Workflow via POST
    Complete design + build process with structured response
    """
    try:
        wrapper = get_wrapper()
        
        # Collect all events
        events = []
        design_doc = None
        
        async for event in wrapper.full_workflow(
            request.idea, 
            request.session_id, 
            request.stop_after_design
        ):
            events.append(event)
            
            # Capture design document when complete
            try:
                data = json.loads(event)
                if data.get("type") == "design_complete":
                    design_doc = data.get("design")
            except:
                pass
        
        return {
            "success": True,
            "session_id": request.session_id,
            "events": events,
            "design_doc": design_doc,
            "message": "Workflow completed successfully."
        }
        
    except Exception as e:
        logger.error(f"MetaGPT full POST error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/metagpt/sessions")
async def list_metagpt_sessions():
    """
    List all active MetaGPT sessions
    """
    try:
        wrapper = get_wrapper()
        sessions = []
        
        for session_id, session_data in wrapper.active_sessions.items():
            sessions.append({
                "session_id": session_id,
                "idea": session_data["idea"],
                "created_at": session_data["created_at"].isoformat(),
                "status": session_data["status"]
            })
        
        return {
            "sessions": sessions,
            "total": len(sessions)
        }
        
    except Exception as e:
        logger.error(f"List sessions error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/metagpt/sessions/{session_id}")
async def get_session(session_id: str):
    """
    Get details of a specific MetaGPT session
    """
    try:
        wrapper = get_wrapper()
        status = await wrapper.get_session_status(session_id)
        
        if "error" in status:
            raise HTTPException(status_code=404, detail=status["error"])
        
        return status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/api/metagpt/sessions/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a MetaGPT session
    """
    try:
        wrapper = get_wrapper()
        await wrapper.cleanup_session(session_id)
        
        return {
            "success": True,
            "message": f"Session {session_id} deleted successfully"
        }
        
    except Exception as e:
        logger.error(f"Delete session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/metagpt/approve")
async def approve_document(request: dict):
    """
    Approve a document in the MetaGPT workflow
    This bridges with the existing approval system
    """
    try:
        approval_id = request.get("approval_id")
        approved = request.get("approved", False)
        
        if not approval_id:
            raise HTTPException(status_code=400, detail="approval_id is required")
        
        # Update approval status using existing approval system
        # This integrates with the existing approval_events in api_server.py
        from app.api_server import approval_responses, approval_events
        
        approval_responses[approval_id] = approved
        if approval_id in approval_events:
            approval_events[approval_id].set()
        
        logger.info(f"MetaGPT document approval: {approval_id} = {approved}")
        
        return {
            "success": True,
            "approval_id": approval_id,
            "approved": approved
        }
        
    except Exception as e:
        logger.error(f"Approve document error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Backward compatibility endpoints
@router.get("/api/agent-stream-metagpt")
async def legacy_agent_stream(idea: str):
    """
    Legacy agent stream endpoint updated to use MetaGPT wrapper
    Maintains compatibility with existing frontend
    """
    return EventSourceResponse(
        get_wrapper().full_workflow(idea, stop_after_design=False)
    )


@router.get("/api/metagpt-design-only")
async def legacy_design_only(idea: str):
    """
    Legacy design-only endpoint updated to use MetaGPT wrapper
    """
    return EventSourceResponse(
        get_wrapper().full_workflow(idea, stop_after_design=True)
    )