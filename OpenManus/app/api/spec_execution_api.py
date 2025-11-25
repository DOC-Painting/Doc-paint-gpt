#!/usr/bin/env python3
"""
Spec Execution API - Execute approved specs with sequential thinking

This endpoint receives approved spec-kit files (constitution.md, spec.md, plan.md, tasks.md)
and executes them using PlanningFlow wrapped with sequential thinking for transparency.
"""

import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

from app.logger import logger
from app.sandbox.core.terminal import SandboxTerminal
# from app.flow.sequential_task_executor import execute_specs_with_sequential_thinking # Removed as we use wrapper script now

router = APIRouter()


class SaveSpecsRequest(BaseModel):
    """Request to save specs to disk before execution"""
    session_id: str
    constitution_md: str
    spec_md: str
    plan_md: str
    tasks_md: str
    research_md: Optional[str] = ""
    requirements_txt: Optional[str] = ""

class ExecuteSpecsRequest(BaseModel):
    """Request to execute approved specs (files must be saved first)"""
    session_id: str


class ExecutionStatusRequest(BaseModel):
    """Request to check execution status"""
    session_id: str


@router.post("/api/specs/save")
async def save_specs(request: SaveSpecsRequest):
    """Save spec files to the session workspace"""
    try:
        workspace_dir = f"/workspace/session_{request.session_id}"
        
        # Use terminal to ensure directory exists
        from app.sandbox.core.terminal import SandboxTerminal
        terminal = SandboxTerminal()
        
        await terminal.execute(f"mkdir -p {workspace_dir}", working_dir="/workspace")
        
        # Helper to write file
        async def write_file(name, content):
            if not content: return
            # Write each file using cat with heredoc
            # We use a quoted heredoc (<< 'EOF') so the content is treated literally
            # and we don't need to escape special characters like $ or backticks.
            cmd = f"cat > {workspace_dir}/{name} << 'EOF'\n{content}\nEOF"
            await terminal.execute(cmd, working_dir="/workspace")
            
        await write_file("constitution.md", request.constitution_md)
        await write_file("spec.md", request.spec_md)
        await write_file("plan.md", request.plan_md)
        await write_file("tasks.md", request.tasks_md)
        await write_file("research.md", request.research_md)
        await write_file("requirements.txt", request.requirements_txt)
        
        return {"status": "saved", "session_id": request.session_id, "workspace": workspace_dir}
        
    except Exception as e:
        logger.error(f"❌ Failed to save specs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/execute-specs")
async def execute_approved_specs(request: ExecuteSpecsRequest):
    """
    Execute approved spec-kit files using the robust wrapper script.
    
    Flow:
    1. Check concurrency (build_status.json)
    2. Write status "running"
    3. Execute run_metagpt_session.sh
    4. Stream output
    5. Write status "complete"
    """
    try:
        session_id = request.session_id
        workspace_path = f"/workspace/session_{session_id}"
        status_file = f"{workspace_path}/build_status.json"
        
        from app.sandbox.core.terminal import SandboxTerminal
        terminal = SandboxTerminal()
        
        # 1. Concurrency Check
        # Read status file
        status_res = await terminal.execute(f"cat {status_file}", working_dir="/workspace")
        if status_res.get("exit_code") == 0:
            try:
                status_data = json.loads(status_res.get("output", "{}"))
                if status_data.get("status") == "running":
                    raise HTTPException(status_code=409, detail="Build already in progress for this session")
            except json.JSONDecodeError:
                pass # Ignore corrupt status file
        
        logger.info(f"🚀 Starting execution for session {session_id}")
        
        async def event_generator():
            try:
                # 2. Write Status: Running
                await terminal.execute(f"echo '{{\"status\": \"running\"}}' > {status_file}", working_dir="/workspace")
                
                yield f"data: {json.dumps({'type': 'build_started', 'session_id': session_id})}\n\n"
                
                # 3. Execute via Wrapper Script
                # We use the script we created: /home/thedoc/metagpt/run_metagpt_session.sh
                # Note: The script expects session_id and workspace_path
                script_path = "/home/thedoc/metagpt/run_metagpt_session.sh"
                cmd = f"{script_path} {session_id} {workspace_path}"
                
                msg_content = f"🚀 Executing: {cmd}\n"
                yield f"data: {json.dumps({'type': 'terminal_output', 'content': msg_content})}\n\n"
                
                # Execute command (Streaming handled by SandboxTerminal via WebSocket)
                # We await completion here. The UI will see updates via WebSocket.
                result = await terminal.execute(cmd, working_dir="/workspace")
                
                # 4. Write Status: Complete
                await terminal.execute(f"echo '{{\"status\": \"complete\"}}' > {status_file}", working_dir="/workspace")
                
                if result.get("success"):
                     yield f"data: {json.dumps({'type': 'execution_complete', 'session_id': session_id})}\n\n"
                else:
                     yield f"data: {json.dumps({'type': 'error', 'error': 'Execution failed', 'details': result.get('output')})}\n\n"

            except Exception as e:
                logger.error(f"❌ Execution error: {e}")
                
                # Mark build as failed in status file
                try:
                    await terminal.execute(
                        f"echo '{{\"status\": \"failed\", \"error\": \"{str(e)}\"}}' > {status_file}", 
                        working_dir="/workspace"
                    )
                except Exception as write_err:
                    logger.error(f"Failed to write failure status: {write_err}")

                error_event = {
                    "type": "error",
                    "error": str(e),
                    "session_id": request.session_id
                }
                yield f"data: {json.dumps(error_event)}\n\n"
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
        
    except Exception as e:
        logger.error(f"❌ Failed to start spec execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/execution-status")
async def get_execution_status(request: ExecutionStatusRequest):
    """
    Get current execution status
    
    Returns:
        {
            "session_id": "...",
            "status": "running" | "completed" | "failed",
            "progress": {
                "completed_tasks": 5,
                "total_tasks": 10,
                "current_phase": "Phase 3: User Story 1",
                "current_task": "T101 [US1] Implement auth service"
            }
        }
    """
    # TODO: Implement status tracking
    # Would query execution state from database or in-memory store
    
    return {
        "session_id": request.session_id,
        "status": "not_implemented",
        "message": "Status tracking to be implemented"
    }


@router.post("/api/pause-execution")
async def pause_execution(request: ExecutionStatusRequest):
    """
    Pause current execution
    
    Useful when:
    - Task fails and needs human intervention
    - User wants to review progress before continuing
    - Error recovery requires manual decision
    """
    # TODO: Implement pause mechanism
    
    return {
        "session_id": request.session_id,
        "status": "paused",
        "message": "Execution paused. Use /api/resume-execution to continue"
    }


@router.post("/api/resume-execution")
async def resume_execution(request: ExecutionStatusRequest):
    """Resume paused execution"""
    # TODO: Implement resume mechanism
    
    return {
        "session_id": request.session_id,
        "status": "resumed",
        "message": "Execution resumed"
    }


@router.post("/api/cancel-execution")
async def cancel_execution(request: ExecutionStatusRequest):
    """Cancel current execution"""
    # TODO: Implement cancellation
    
    return {
        "session_id": request.session_id,
        "status": "cancelled",
        "message": "Execution cancelled"
    }
