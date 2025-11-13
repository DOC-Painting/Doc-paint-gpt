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
    Stream research chat responses with tool-calling capability optimized for research tasks.
    """
    try:
        from app.llm import LLM
        
        # Get LLM instance
        config_name = list(config.llm.keys())[0]
        llm = LLM(config_name=config_name)
        
        # Use shared system prompt that includes the proxy statement
        from app.api.system_prompt import SYSTEM_PROMPT
        
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # Add conversation history
        for msg in history:
            messages.append({"role": msg.role, "content": msg.content})
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Stream response from LLM
        response_content = ""
        async for chunk in llm.ask_stream(messages):
            response_content += chunk
            
            # Send chunk to client
            yield json.dumps({
                "type": "message_chunk",
                "content": chunk
            })
        
        logger.info(f"🔍 Research chat response: {response_content[:200]}...")
        
        # Check if response contains research tool execution requests
        if "```research-browser" in response_content:
            # Extract and execute browser research
            browser_data = response_content.split("```research-browser")[1].split("```")[0].strip()
            logger.info(f"🌐 Detected browser research action: {browser_data}")
            try:
                browser_action = json.loads(browser_data)
                
                # Emit browser_action event for frontend visibility
                yield json.dumps({
                    "type": "browser_action",
                    "action": browser_action.get('action', 'unknown'),
                    "url": browser_action.get('url', ''),
                    "content": f"Research browser action: {browser_action.get('action', 'unknown')}"
                })
                
                yield json.dumps({
                    "type": "tool_execution",
                    "tool": "browser",
                    "action": browser_action
                })
                
                # Actually execute the browser action
                try:
                    from app.browser_service import get_browser_service
                    browser_service = get_browser_service()
                    
                    if browser_action.get('action') == 'web_search':
                        query = browser_action.get('query')
                        if query:
                            logger.info(f"🔍 Executing web search: {query}")
                            # Execute search via browser service
                            result = await browser_service.navigate(f"https://www.google.com/search?q={query}")
                            yield json.dumps({
                                "type": "tool_result",
                                "tool": "browser",
                                "status": "success",
                                "message": f"Executed search: {query}",
                                "details": result
                            })
                    elif browser_action.get('action') == 'go_to_url':
                        url = browser_action.get('url')
                        if url:
                            logger.info(f"🌐 Navigating to URL: {url}")
                            result = await browser_service.navigate(url)
                            yield json.dumps({
                                "type": "tool_result",
                                "tool": "browser",
                                "status": "success",
                                "message": f"Navigated to: {url}",
                                "details": result
                            })
                except Exception as e:
                    logger.error(f"❌ Browser action execution failed: {e}")
                    yield json.dumps({
                        "type": "tool_result",
                        "tool": "browser",
                        "status": "error",
                        "message": f"Browser action failed: {str(e)}"
                    })
                
            except Exception as e:
                logger.error(f"Failed to parse browser research action: {e}")
                yield json.dumps({
                    "type": "tool_result",
                    "tool": "browser",
                    "status": "error",
                    "message": f"Failed to parse browser action: {str(e)}"
                })
        
        elif "```research-terminal" in response_content:
            # Extract and execute terminal command
            command = response_content.split("```research-terminal")[1].split("```")[0].strip()
            
            yield json.dumps({
                "type": "tool_execution",
                "tool": "terminal",
                "command": command
            })
            
            yield json.dumps({
                "type": "tool_result",
                "tool": "terminal",
                "status": "pending",
                "message": f"Executing research command: {command}"
            })
        
        elif "```research-code" in response_content:
            # Extract and execute code analysis
            code_data = response_content.split("```research-code")[1].split("```")[0].strip()
            
            yield json.dumps({
                "type": "tool_execution",
                "tool": "code",
                "action": code_data
            })
            
            yield json.dumps({
                "type": "tool_result",
                "tool": "code",
                "status": "pending",
                "message": "Analyzing code or files for research"
            })
        
        # Complete the message
        yield json.dumps({
            "type": "message_complete",
            "content": response_content,
            "session_id": session_id
        })
        
    except Exception as e:
        logger.error(f"Error in research stream: {e}")
        yield json.dumps({
            "type": "error",
            "content": str(e)
        })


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