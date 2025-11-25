#!/usr/bin/env python3
"""
Sequential Thinking Helper - Standardize SSE event format

Ensures consistent format for sequential thinking events across:
- Research phase (conversational_chat.py)
- Execution phase (spec_execution_api.py)
- Any other future uses

Format matches frontend expectations in useAgentConnection.js
"""

import json
from typing import Dict, Any, Optional
from datetime import datetime


def emit_sequential_thinking_event(
    thought: str,
    thought_number: int,
    total_thoughts: int,
    next_thought_needed: bool = True,
    session_id: Optional[str] = None,
    is_revision: bool = False,
    revises_thought: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Emit standardized sequential thinking SSE event
    
    Frontend expects this format (from useAgentConnection.js line 180-194):
    {
      "type": "sequential_thinking",
      "step": {
        "thought": "...",           // Main content (mapped to 'content' for backward compat)
        "thought_number": 1,
        "total_thoughts": 5,
        "next_thought_needed": true,
        "session_id": "...",
        "timestamp": "..."
      },
      "content": "...",  // Backward compat - duplicated from step.thought
      "thought_number": 1,  // Backward compat - duplicated from step
      "total_thoughts": 5   // Backward compat - duplicated from step
    }
    
    Args:
        thought: The reasoning step content
        thought_number: Current step number (1-indexed)
        total_thoughts: Total estimated steps
        next_thought_needed: Whether more thoughts are coming
        session_id: Unique session identifier
        is_revision: Whether this revises a previous thought
        revises_thought: Which thought number is being revised
        metadata: Additional context data
        
    Returns:
        JSON string (EventSourceResponse will wrap it in SSE format)
    """
    
    step_payload = {
        "thought": thought,
        "thought_number": thought_number,
        "total_thoughts": total_thoughts,
        "next_thought_needed": next_thought_needed,
        "session_id": session_id,
        "timestamp": datetime.now().isoformat()
    }
    
    if is_revision:
        step_payload["is_revision"] = True
        if revises_thought is not None:
            step_payload["revises_thought"] = revises_thought
    
    if metadata:
        step_payload["metadata"] = metadata
    
    event = {
        "type": "sequential_thinking",
        "step": step_payload,
        # Backward compatibility - frontend checks both locations
        "content": thought,
        "thought_number": thought_number,
        "total_thoughts": total_thoughts,
        "session_id": session_id,
        "next_thought_needed": next_thought_needed
    }
    
    # Return just JSON string - EventSourceResponse adds "data: " prefix automatically
    return json.dumps(event)


def emit_task_progress_event(
    task_id: str,
    description: str,
    status: str,  # "in_progress" | "completed" | "failed"
    phase: Optional[str] = None,
    story: Optional[str] = None,
    result: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None
) -> str:
    """
    Emit task progress event for execution tracking
    
    Args:
        task_id: Task identifier (e.g., "T001", "T102")
        description: Human-readable task description
        status: Current status of the task
        phase: Which phase this task belongs to
        story: Which user story (e.g., "US1", "US2")
        result: Task execution result (if completed)
        error: Error message (if failed)
        
    Returns:
        JSON string (EventSourceResponse will wrap it in SSE format)
    """
    
    event = {
        "type": "task_progress",
        "task_id": task_id,
        "description": description,
        "status": status,
        "timestamp": datetime.now().isoformat()
    }
    
    if phase:
        event["phase"] = phase
    if story:
        event["story"] = story
    if result:
        event["result"] = result
    if error:
        event["error"] = error
    
    # Return just JSON string - EventSourceResponse adds "data: " prefix automatically
    return json.dumps(event)


def emit_execution_complete_event(
    session_id: str,
    feature_name: str,
    completed_tasks: int,
    total_tasks: int,
    success: bool = True,
    summary: Optional[str] = None
) -> str:
    """
    Emit execution completion event
    
    Args:
        session_id: Execution session ID
        feature_name: Name of the feature implemented
        completed_tasks: Number of tasks completed
        total_tasks: Total number of tasks
        success: Whether execution was successful
        summary: Optional summary message
        
    Returns:
        JSON string (EventSourceResponse will wrap it in SSE format)
    """
    
    event = {
        "type": "execution_complete",
        "session_id": session_id,
        "feature_name": feature_name,
        "completed_tasks": completed_tasks,
        "total_tasks": total_tasks,
        "success": success,
        "timestamp": datetime.now().isoformat()
    }
    
    if summary:
        event["summary"] = summary
    
    # Return just JSON string - EventSourceResponse adds "data: " prefix automatically
    return json.dumps(event)


def emit_error_event(
    error: str,
    context: Optional[str] = None,
    recovery_options: Optional[list] = None
) -> str:
    """
    Emit error event
    
    Args:
        error: Error message
        context: Optional context about what was being done
        recovery_options: Optional list of recovery actions
        
    Returns:
        JSON string (EventSourceResponse will wrap it in SSE format)
    """
    
    event = {
        "type": "error",
        "error": error,
        "timestamp": datetime.now().isoformat()
    }
    
    if context:
        event["context"] = context
    if recovery_options:
        event["recovery_options"] = recovery_options
    
    # Return just JSON string - EventSourceResponse adds "data: " prefix automatically
    return json.dumps(event)


# Example usage for documentation
if __name__ == "__main__":
    print("=== Sequential Thinking Event ===")
    print(emit_sequential_thinking_event(
        thought="I need to plan the implementation step by step",
        thought_number=1,
        total_thoughts=5,
        next_thought_needed=True,
        session_id="research_123"
    ))
    
    print("=== Task Progress Event ===")
    print(emit_task_progress_event(
        task_id="T001",
        description="Create project structure",
        status="completed",
        phase="Phase 1: Setup",
        result={"files_created": ["src/", "tests/", "README.md"]}
    ))
    
    print("=== Execution Complete Event ===")
    print(emit_execution_complete_event(
        session_id="exec_456",
        feature_name="MCP Server",
        completed_tasks=10,
        total_tasks=10,
        success=True,
        summary="All tasks completed successfully!"
    ))
