"""
Research Chat API - Conversational interface for research tasks with SSE streaming
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, AsyncGenerator
import json
from datetime import datetime
import uuid

from app.logger import logger
from app.config import config
from app.api.graphiti_api import get_graphiti
from app.agent.sequential_thinking_integration import think_complex_research

router = APIRouter()


class ResearchChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    tool_calls: Optional[List[Dict[str, Any]]] = None


class ResearchChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ResearchChatMessage]] = []
    session_id: Optional[str] = None


# Session storage for research chat
research_sessions = {}


async def research_stream(
    message: str,
    history: List[ResearchChatMessage],
    session_id: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Stream research chat responses using the unified conversational research engine.
    """
    try:
        # Import unified conversational research stream lazily to avoid circular imports
        from app.api.conversational_chat import ChatMessage, conversational_stream

        # Convert ResearchChatMessage objects to ChatMessage for reuse
        chat_history: List[ChatMessage] = [
            ChatMessage(role=msg.role, content=msg.content, tool_calls=msg.tool_calls)
            for msg in history
        ]

        # Delegate to the unified conversational research engine
        async for event in conversational_stream(
            message=message,
            history=chat_history,
            session_id=session_id,
        ):
            yield event
        
    except Exception as e:
        logger.error(f"Error in research stream: {e}")
        yield json.dumps({
            "type": "error",
            "content": str(e)
        })


async def _process_research_with_sequential_thinking(
    message: str,
    session_id: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Process research using sequential thinking pipeline with proper event streaming.
    """
    try:
        # Import research agent for evidence collection
        from app.agent.manus_enhanced_research_agent import ManusEnhancedResearchAgent
        
        # Create research agent
        research_agent = await ManusEnhancedResearchAgent.create()
        
        # Auto-synthesize research plan
        yield json.dumps({
            "type": "research_progress",
            "phase": "planning",
            "progress": 20,
            "description": "Synthesizing research plan"
        })
        
        # Generate research plan
        research_plan = await research_agent.auto_synthesize_research_plan(message)
        
        yield json.dumps({
            "type": "sequential_thinking",
            "step": {
                "thought_number": 1,
                "total_thoughts": 5,
                "thought": f"Research plan synthesized: {research_plan.get('objective', 'Unknown')}",
                "session_id": session_id,
                "next_thought_needed": True
            }
        })
        
        # Execute research plan
        yield json.dumps({
            "type": "research_progress",
            "phase": "execution",
            "progress": 40,
            "description": "Executing research plan"
        })
        
        # Use sequential thinking for the research
        thinking_result = await think_complex_research(
            f"Research the following: {message}",
            {"session_id": session_id, "research_type": "comprehensive"}
        )
        
        # Send sequential thinking events for each reasoning step
        for i, step in enumerate(thinking_result.get("reasoning_steps", [])):
            yield json.dumps({
                "type": "sequential_thinking",
                "step": {
                    "thought_number": i + 1,
                    "total_thoughts": len(thinking_result.get("reasoning_steps", [])),
                    "thought": step,
                    "session_id": session_id,
                    "next_thought_needed": i < len(thinking_result.get("reasoning_steps", [])) - 1
                }
            })
            
            # Simulate evidence collection for research steps
            if i % 2 == 0:  # Every other step collects evidence
                yield json.dumps({
                    "type": "evidence_collected",
                    "evidence_type": "research_insight",
                    "domain": "research_analysis",
                    "quality_score": 0.8,
                    "content": f"Research insight: {step[:100]}..."
                })
                
                # Store evidence in Graphitti
                try:
                    graphiti = get_graphiti()
                    episode_name = f"research_{session_id}_insight_{i}_{datetime.now().timestamp()}"
                    episode_body = f"Evidence Type: research_insight\nContent: {step}\nDomain: research_analysis\nQuality Score: 0.8"
                    graphiti.add_episode(
                        name=episode_name,
                        episode_body=episode_body,
                        source="sequential_thinking",
                        source_description=f"Research insight from sequential thinking step {i+1}",
                        reference_time=datetime.now().isoformat(),
                        links=[session_id]
                    )
                    logger.info(f"📚 Evidence stored in Graphitti: {episode_name}")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to store evidence in Graphitti: {e}")
        
        # Execute research with the agent
        yield json.dumps({
            "type": "research_progress",
            "phase": "research",
            "progress": 60,
            "description": "Conducting comprehensive research"
        })
        
        research_result = await research_agent.execute_research(message)
        
        # Stream research findings
        if research_result and "findings" in research_result:
            for finding in research_result["findings"]:
                yield json.dumps({
                    "type": "message_chunk",
                    "content": f"📊 Finding: {finding}\n\n"
                })
        
        # Handle evidence collection
        if research_result and "evidence" in research_result:
            for evidence in research_result["evidence"]:
                yield json.dumps({
                    "type": "evidence_collected",
                    "evidence_type": evidence.get("type", "research"),
                    "domain": evidence.get("domain", "unknown"),
                    "quality_score": evidence.get("quality_score", 0.5),
                    "content": evidence.get("summary", "")
                })
                
                # Store evidence in Graphitti
                try:
                    graphiti = get_graphiti()
                    episode_name = f"research_{session_id}_{evidence.get('type', 'research')}_{datetime.now().timestamp()}"
                    episode_body = f"Evidence Type: {evidence.get('type', 'research')}\nContent: {evidence.get('summary', '')}\nDomain: {evidence.get('domain', 'unknown')}\nQuality Score: {evidence.get('quality_score', 0.5)}"
                    graphiti.add_episode(
                        name=episode_name,
                        episode_body=episode_body,
                        source=evidence.get('type', 'research'),
                        source_description=f"Research evidence from {evidence.get('domain', 'unknown')}",
                        reference_time=datetime.now().isoformat(),
                        links=[session_id]
                    )
                    logger.info(f"📚 Evidence stored in Graphitti: {episode_name}")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to store evidence in Graphitti: {e}")
        
        # Complete with synthesis
        yield json.dumps({
            "type": "research_progress",
            "phase": "synthesis",
            "progress": 90,
            "description": "Synthesizing research findings"
        })
        
        # Final summary
        final_summary = research_result.get("summary", f"Research completed for: {message}")
        yield json.dumps({
            "type": "message_chunk",
            "content": f"\n\n## Research Summary\n\n{final_summary}\n\n"
        })
        
        # Complete the message
        yield json.dumps({
            "type": "message_complete",
            "content": final_summary,
            "session_id": session_id
        })
        
    except Exception as e:
        logger.error(f"Error in research processing: {e}")
        yield json.dumps({
            "type": "error",
            "content": f"Research processing error: {str(e)}"
        })


def _detect_research_intent(message: str) -> bool:
    """
    Detect if a message indicates research intent.
    """
    research_keywords = [
        'research', 'investigate', 'find information', 'look up',
        'search for', 'explore', 'analyze', 'study', 'examine',
        'what is', 'how to', 'tell me about', 'information about'
    ]
    
    message_lower = message.lower()
    return any(keyword in message_lower for keyword in research_keywords)


@router.get("/research-chat")
async def get_research_chat_info():
    """
    Returns information about the research chat endpoint with system prompt access
    and available programs integration
    """
    return {
        "name": "Research Chat",
        "description": "Direct conversational interface optimized for research tasks with access to all tools",
        "endpoint": "/api/research-chat",
        "method": "GET",
        "usage": "Get system prompt and available programs for research conversations",
        "system_prompt_endpoint": "/api/system_prompt",
        "available_programs": [
            {
                "name": "web_chromedev_tools",
                "description": "Chrome DevTools Protocol (CDP) - 27 low-level browser tools",
                "endpoint": "/api/web_chromedev_tools"
            },
            {
                "name": "browser-use",
                "description": "High-level browser automation tool for research and web interaction",
                "endpoint": "/api/browser-use"
            },
            {
                "name": "terminal",
                "description": "Terminal command execution and file system operations",
                "endpoint": "/api/terminal"
            },
            {
                "name": "code",
                "description": "Code editor for development after documentation/PRD phase",
                "endpoint": "/api/code"
            },
            {
                "name": "sequential_thinking",
                "description": "Dynamic reasoning over complex multi-step tasks",
                "endpoint": "/api/sequential_thinking"
            }
        ],
        "integration": {
            "gets_system_prompt": "from /api/system_prompt",
            "lists_programs": "from /api/chat",
            "natural_conversation": "for research and Q&A without MetaGPT workflow constraints",
            "streaming": "supports real-time responses"
        },
        "curl_example": "curl -X GET http://localhost:8002/api/research-chat"
    }


@router.get("/chat/research")
async def chat_research_stream(message: str, session_id: Optional[str] = None):
    """
    SSE endpoint for research chat with streaming responses and tool access.
    Optimized for research tasks with browser, terminal, and code analysis tools.
    
    Usage:
    GET /api/chat/research?message=Research%20the%20latest%20AI%20breakthroughs
    """
    from sse_starlette.sse import EventSourceResponse
    
    # Generate session ID if not provided
    if not session_id:
        session_id = str(uuid.uuid4())
    
    # Initialize session if new
    if session_id not in research_sessions:
        research_sessions[session_id] = {
            "created_at": datetime.now(),
            "message_count": 0
        }
    
    # Get conversation history for this session
    history = research_sessions[session_id].get("history", [])
    
    return EventSourceResponse(
        research_stream(message, history, session_id)
    )


@router.post("/chat/research")
async def chat_research_post(request: ResearchChatRequest):
    """
    POST endpoint for research chat (non-streaming).
    Returns complete response after processing.
    """
    try:
        from app.llm import LLM
        
        config_name = list(config.llm.keys())[0]
        llm = LLM(config_name=config_name)
        
        # Use shared system prompt that includes the proxy statement
        from app.api.system_prompt import SYSTEM_PROMPT
        
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        for msg in request.conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({"role": "user", "content": request.message})
        
        # Get complete response
        response = await llm.ask(messages, stream=False)
        
        # Update session
        session_id = request.session_id or str(uuid.uuid4())
        if session_id not in research_sessions:
            research_sessions[session_id] = {
                "created_at": datetime.now(),
                "history": [],
                "message_count": 0
            }
        
        # Add to session history
        research_sessions[session_id]["history"].append(
            ResearchChatMessage(role="user", content=request.message)
        )
        research_sessions[session_id]["history"].append(
            ResearchChatMessage(role="assistant", content=response)
        )
        
        # Ensure message_count exists before incrementing
        if "message_count" not in research_sessions[session_id]:
            research_sessions[session_id]["message_count"] = 0
        research_sessions[session_id]["message_count"] += 1
        
        return {
            "success": True,
            "response": response,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "tools_used": ["browser", "terminal", "code"]  # Available tools
        }
        
    except Exception as e:
        logger.error(f"Research chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/chat/research/{session_id}")
async def clear_research_session(session_id: str):
    """
    Clear a research chat session.
    """
    if session_id in research_sessions:
        del research_sessions[session_id]
        return {"success": True, "message": "Session cleared"}
    else:
        return {"success": False, "message": "Session not found"}


@router.get("/chat/research/sessions")
async def list_research_sessions():
    """
    List all active research sessions.
    """
    sessions = []
    for session_id, data in research_sessions.items():
        sessions.append({
            "session_id": session_id,
            "created_at": data["created_at"].isoformat(),
            "message_count": data.get("message_count", 0)
        })
    return {"sessions": sessions}