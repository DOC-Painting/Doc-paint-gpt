"""
Enhanced Research Chat API - Uses Advanced Research Agent
Routes research queries to the enhanced research agent with holistic integration
"""
import asyncio
import json
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime

from app.logger import logger
from app.config import config

router = APIRouter()

class SimpleResearchRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class EnhancedResearchResponse(BaseModel):
    success: bool
    response: str
    timestamp: str
    research_agent_used: bool = True
    research_methods: list = []
    visual_analysis: Optional[str] = None
    build_handoff_available: bool = False
    # Optional structured data-understanding packet from the research TASK loop
    structured_synthesis: Optional[dict] = None

async def process_enhanced_research(message: str, session_id: Optional[str] = None) -> dict:
    """
    Process research using the enhanced research agent
    """
    try:
        logger.info(f"🔍 Processing enhanced research: {message[:100]}...")
        
        # Import and use the enhanced research agent
        from app.agent.research_agent import execute_research_query
        
        # Execute comprehensive research
        research_result = await execute_research_query(message)
        
        if research_result["success"]:
            # Parse the research result
            result_text = research_result["result"]
            agent_state = research_result.get("agent_state", {})
            
            # Extract research methods from the response
            research_methods = []
            if "Research Methods Used:" in result_text:
                methods_part = result_text.split("Research Methods Used:")[1].split("\n")[0].strip()
                research_methods = [m.strip() for m in methods_part.split(",")]
            
            # Check for visual analysis
            visual_analysis = None
            if "👁️ Visual Analysis:" in result_text:
                visual_part = result_text.split("👁️ Visual Analysis:")[1].split("🔄 Next Steps:")[0].strip()
                visual_analysis = visual_part
            
            # Check for build handoff availability
            build_handoff_available = "🏗️ Build Phase Available:" in result_text
            
            return {
                "success": True,
                "response": result_text,
                "research_methods": research_methods,
                "visual_analysis": visual_analysis,
                "build_handoff_available": build_handoff_available,
                "structured_synthesis": research_result.get("structured_synthesis"),
                "session_info": {
                    "session_id": session_id or f"session_{int(datetime.now().timestamp())}",
                    "research_plan": agent_state.get("research_plan", []),
                    "learned_patterns": agent_state.get("learned_patterns", [])
                }
            }
        else:
            return {
                "success": False,
                "response": f"Research failed: {research_result.get('error', 'Unknown error')}",
                "research_methods": [],
                "visual_analysis": None,
                "build_handoff_available": False
            }
        
    except Exception as e:
        logger.error(f"Enhanced research processing error: {e}")
        return {
            "success": False,
            "response": f"I encountered an error while conducting comprehensive research: {str(e)}. Please try again.",
            "research_methods": [],
            "visual_analysis": None,
            "build_handoff_available": False
        }

@router.post("/api/simple-research-chat")
async def enhanced_research_chat(request: SimpleResearchRequest) -> EnhancedResearchResponse:
    """
    Enhanced research chat using the advanced research agent
    
    Takes natural language input and routes to the enhanced research agent
    Returns comprehensive research results with visual analysis and build handoff options
    """
    try:
        logger.info(f"📨 Enhanced research chat request: {request.message[:50]}...")
        
        # Generate session ID if not provided
        session_id = request.session_id or f"session_{int(datetime.now().timestamp())}"
        
        # Process with enhanced research agent
        result = await process_enhanced_research(request.message, session_id)
        
        return EnhancedResearchResponse(
            success=result["success"],
            response=result["response"],
            timestamp=datetime.now().isoformat(),
            research_agent_used=True,
            research_methods=result.get("research_methods", []),
            visual_analysis=result.get("visual_analysis"),
            build_handoff_available=result.get("build_handoff_available", False)
        )
        
    except Exception as e:
        logger.error(f"Enhanced research chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/simple-research-chat/info")
async def get_enhanced_research_info():
    """
    Get information about enhanced research chat
    """
    return {
        "name": "Enhanced Research Chat",
        "description": "Advanced research with browser automation, visual analysis, and MetaGPT integration",
        "endpoint": "/api/simple-research-chat",
        "method": "POST",
        "capabilities": [
            "Browser automation with visual understanding",
            "Multi-method research (web, data, code, visual)",
            "Sequential thinking for complex tasks",
            "Cross-session learning and pattern recognition",
            "MetaGPT handoff for build/development phases"
        ],
        "integration_features": {
            "browser_manager": "Direct BrowserUseTool API integration",
            "visual_analysis": "qwen3-vl:4b vision model for screenshot understanding",
            "tool_ecosystem": "Access to all OpenManus tools and capabilities",
            "memory_systems": "Neo4j, Qdrant, and lessons learning",
            "metagpt_coordination": "Seamless handoff to development teams"
        },
        "research_types": {
            "web_research": "Browser automation, content extraction, web search",
            "data_analysis": "Statistical analysis, visualization, insights",
            "code_research": "Documentation, examples, API research",
            "visual_research": "Screenshot analysis, UI/UX patterns"
        },
        "usage_example": {
            "method": "POST",
            "body": {
                "message": "Research the latest AI breakthroughs and their implementation",
                "session_id": "optional_session_id"
            },
            "response": {
                "success": True,
                "response": "🔍 Research Report: Comprehensive analysis with multiple methods...",
                "research_methods": ["web_browser_automation", "visual_analysis"],
                "visual_analysis": "AI breakthrough overview with visual elements...",
                "build_handoff_available": True,
                "timestamp": "2024-01-01T12:00:00"
            }
        }
    }

@router.post("/api/simple-research-chat/handoff-to-metagpt")
async def handoff_to_metagpt(request: dict):
    """
    Handoff research results to MetaGPT for build/development phase
    """
    try:
        logger.info("🔄 Initiating MetaGPT handoff for build/development")
        
        # Extract research summary from request
        research_summary = request.get("research_summary", {})
        original_query = request.get("original_query", "")
        
        if not research_summary:
            raise HTTPException(status_code=400, detail="No research summary provided")
        
        # Import MetaGPT wrapper
        from metagpt_openmanus_wrapper import MetaGPTOpenManusWrapper
        
        # Create MetaGPT wrapper instance
        wrapper = MetaGPTOpenManusWrapper()
        
        # Prepare handoff data
        handoff_data = {
            "research_summary": research_summary,
            "original_idea": original_query,
            "recommended_approach": research_summary.get("recommended_approach", "web_application"),
            "technical_requirements": research_summary.get("technical_requirements", []),
            "handoff_timestamp": datetime.now().isoformat(),
            "source": "enhanced_research_agent"
        }
        
        logger.info(f"📦 Handoff data prepared for: {handoff_data['recommended_approach']}")
        
        # Start MetaGPT build process
        build_result = await wrapper.start_build_process(handoff_data)
        
        if build_result.get("success"):
            return {
                "success": True,
                "metagpt_session_started": True,
                "build_process_id": build_result.get("process_id", "unknown"),
                "handoff_details": {
                    "original_query": original_query,
                    "build_approach": handoff_data["recommended_approach"],
                    "technical_requirements": handoff_data["technical_requirements"],
                    "metagpt_workflow": build_result.get("workflow_type", "full_stream")
                },
                "next_steps": [
                    "MetaGPT team is analyzing requirements",
                    "Design phase will begin shortly",
                    "You can monitor progress through the agent stream",
                    "Approval gates will be presented for key decisions"
                ],
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"MetaGPT handoff failed: {build_result.get('error', 'Unknown error')}")
            return {
                "success": False,
                "metagpt_session_started": False,
                "error": build_result.get("error", "MetaGPT handoff failed"),
                "fallback_options": [
                    "Continue with research to gather more requirements",
                    "Try handoff again with refined specifications",
                    "Manually specify build requirements"
                ],
                "timestamp": datetime.now().isoformat()
            }
        
    except ImportError as e:
        logger.error(f"MetaGPT wrapper import failed: {e}")
        return {
            "success": False,
            "metagpt_session_started": False,
            "error": f"MetaGPT integration not available: {str(e)}",
            "fallback_options": [
                "MetaGPT wrapper not available - check installation",
                "Use alternative build approach",
                "Continue research for more detailed requirements"
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"MetaGPT handoff error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/simple-research-chat/handoff-status/{process_id}")
async def get_handoff_status(process_id: str):
    """
    Get status of MetaGPT handoff process
    """
    try:
        # Import MetaGPT wrapper
        from metagpt_openmanus_wrapper import MetaGPTOpenManusWrapper
        
        wrapper = MetaGPTOpenManusWrapper()
        status = await wrapper.get_build_status(process_id)
        
        return {
            "success": True,
            "process_id": process_id,
            "status": status,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Handoff status check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))