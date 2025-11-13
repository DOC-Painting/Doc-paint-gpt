"""
Discovery Research API - REST endpoint for Discovery Research Agent
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio
from datetime import datetime

from app.logger import logger

router = APIRouter()


class DiscoveryResearchRequest(BaseModel):
    query: str
    session_id: Optional[str] = None


class DiscoveryResearchResponse(BaseModel):
    success: bool
    result: str
    discoveries_made: int
    experiments_run: int
    session_id: str
    timestamp: str
    metrics: Dict[str, Any]


@router.post("/api/discovery-research", response_model=DiscoveryResearchResponse)
async def discovery_research_endpoint(request: DiscoveryResearchRequest):
    """
    Discovery Research API endpoint
    
    This endpoint provides access to the Discovery Research Agent,
    which discovers and implements novel browser research logic
    through systematic experimentation and learning.
    """
    try:
        logger.info(f"🔬 Discovery research request: {request.query[:50]}...")
        
        # Import the agent (lazy import to avoid baidusearch dependency issues at startup)
        try:
            from app.agent.discovery_research_agent import DiscoveryResearchAgent
        except ImportError as import_error:
            logger.error(f"❌ Failed to import DiscoveryResearchAgent: {import_error}")
            return DiscoveryResearchResponse(
                success=False,
                result=f"Discovery Research Agent not available: {str(import_error)}",
                discoveries_made=0,
                experiments_run=0,
                session_id="error",
                timestamp=datetime.now().isoformat(),
                metrics={"error": str(import_error)}
            )
        
        # Create agent instance
        agent = await DiscoveryResearchAgent.create()
        
        # Add query to agent memory
        agent.update_memory("user", request.query)
        
        # Run discovery research
        discovery_results = await agent.discover_new_research_logic(request.query)
        
        # Get step result for user-friendly output
        step_result = await agent.step()
        
        # Cleanup
        await agent.cleanup()
        
        # Prepare response
        response = DiscoveryResearchResponse(
            success=True,
            result=step_result,
            discoveries_made=agent.discoveries_made,
            experiments_run=agent.experiments_run,
            session_id=agent.current_session_id,
            timestamp=datetime.now().isoformat(),
            metrics={
                "experiments_completed": len(discovery_results.get("experiments", [])),
                "patterns_identified": len(discovery_results.get("patterns_identified", [])),
                "capabilities_discovered": len(discovery_results.get("new_capabilities_found", [])),
                "novel_logic_generated": len(discovery_results.get("novel_research_logic", [])),
                "query_analysis": discovery_results.get("query_analysis", {}),
                "knowledge_base_updates": len(discovery_results.get("knowledge_base_updates", []))
            }
        )
        
        logger.info(f"✅ Discovery research completed: {agent.discoveries_made} discoveries, {agent.experiments_run} experiments")
        
        return response
        
    except Exception as e:
        logger.error(f"❌ Discovery research failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/discovery-research/status")
async def discovery_research_status():
    """
    Get status of Discovery Research Agent capabilities
    """
    try:
        # Lazy import to avoid startup issues
        try:
            from app.agent.discovery_research_agent import ResearchStrategy
            strategies = [strategy.value for strategy in ResearchStrategy]
        except ImportError:
            strategies = ["direct_extraction", "multi_hop_browsing", "comparative_analysis",
                         "visual_verification", "structured_data_mining", "adaptive_depth_search"]
        
        return {
            "success": True,
            "agent": "discovery_research_agent",
            "status": "operational",
            "strategies": strategies,
            "strategy_count": len(strategies),
            "capabilities": [
                "self_learning",
                "browser_capability_discovery",
                "pattern_analysis",
                "novel_logic_generation",
                "knowledge_base_persistence"
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Status check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/discovery-research/knowledge-base")
async def discovery_research_knowledge_base():
    """
    Get the current knowledge base from discovery research sessions
    """
    try:
        import json
        from pathlib import Path
        
        kb_file = Path("/tmp/discovery_knowledge_base.json")
        
        if kb_file.exists():
            with open(kb_file, 'r') as f:
                knowledge_base = json.load(f)
            return {
                "success": True,
                "knowledge_base": knowledge_base,
                "file_path": str(kb_file),
                "file_size": kb_file.stat().st_size
            }
        else:
            return {
                "success": True,
                "knowledge_base": {},
                "file_path": str(kb_file),
                "note": "No knowledge base file found - agent hasn't run yet"
            }
            
    except Exception as e:
        logger.error(f"❌ Knowledge base retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    # Test the endpoint
    import uvicorn
    from fastapi import FastAPI
    
    app = FastAPI()
    app.include_router(router)
    
    uvicorn.run(app, host="0.0.0.0", port=8003)