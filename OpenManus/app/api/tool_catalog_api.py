"""
Tool Catalog API Router
Exposes tool discovery and management endpoints for the OpenManus system
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models for API requests
class ToolSearchRequest(BaseModel):
    query: str
    limit: int = 10

class ToolByModuleRequest(BaseModel):
    module: str

class ToolByProxyRequest(BaseModel):
    proxy_id: str

# Import tool catalog functions
try:
    from app.memory.tool_catalog import (
        get_all_tools,
        get_tool_by_uuid,
        get_tool_by_id,
        get_tool_by_name,
        get_tools_by_module,
        get_tools_for_proxy,
        search_tools_by_description
    )
    TOOL_CATALOG_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Tool catalog not available: {e}")
    TOOL_CATALOG_AVAILABLE = False


@router.get("/tools")
async def list_all_tools():
    """Get all available tools in the catalog"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_all_tools()
        return {
            "total_tools": len(tools),
            "tools": tools
        }
    except Exception as e:
        logger.error(f"Error listing tools: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list tools: {str(e)}")


@router.get("/tools/{tool_uuid}")
async def get_tool_by_uuid_endpoint(tool_uuid: str):
    """Get specific tool by UUID"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tool = get_tool_by_uuid(tool_uuid)
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool with UUID '{tool_uuid}' not found")
        return tool
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tool by UUID {tool_uuid}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tool: {str(e)}")


@router.get("/tools/name/{tool_name}")
async def get_tool_by_name_endpoint(tool_name: str):
    """Get specific tool by name"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tool = get_tool_by_name(tool_name)
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
        return tool
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tool by name {tool_name}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tool: {str(e)}")


@router.post("/tools/search")
async def search_tools(request: ToolSearchRequest):
    """Search tools by natural language query"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = search_tools_by_description(request.query, request.limit)
        return {
            "query": request.query,
            "limit": request.limit,
            "tools_found": len(tools),
            "tools": tools
        }
    except Exception as e:
        logger.error(f"Error searching tools with query '{request.query}': {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/tools/module")
async def get_tools_by_module_endpoint(request: ToolByModuleRequest):
    """Get all tools for a specific module"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_tools_by_module(request.module)
        return {
            "module": request.module,
            "tools_found": len(tools),
            "tools": tools
        }
    except Exception as e:
        logger.error(f"Error getting tools for module '{request.module}': {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tools by module: {str(e)}")


@router.post("/tools/proxy")
async def get_tools_for_proxy_endpoint(request: ToolByProxyRequest):
    """Get all tools for a specific proxy identifier"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_tools_for_proxy(request.proxy_id)
        return {
            "proxy_id": request.proxy_id,
            "tools_found": len(tools),
            "tools": tools
        }
    except Exception as e:
        logger.error(f"Error getting tools for proxy '{request.proxy_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tools by proxy: {str(e)}")


@router.get("/tools/modules")
async def list_all_modules():
    """Get list of all available modules"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_all_tools()
        modules = set()
        for tool in tools:
            if "module" in tool:
                modules.add(tool["module"])
        
        return {
            "modules": sorted(list(modules)),
            "total_modules": len(modules)
        }
    except Exception as e:
        logger.error(f"Error listing modules: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list modules: {str(e)}")


@router.get("/tools/proxies")
async def list_all_proxies():
    """Get list of all available proxy identifiers"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_all_tools()
        proxies = set()
        for tool in tools:
            if "proxy_ids" in tool and isinstance(tool["proxy_ids"], list):
                proxies.update(tool["proxy_ids"])
        
        return {
            "proxies": sorted(list(proxies)),
            "total_proxies": len(proxies)
        }
    except Exception as e:
        logger.error(f"Error listing proxies: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list proxies: {str(e)}")


@router.get("/tools/categories")
async def get_tool_categories():
    """Get categorized overview of all tools"""
    if not TOOL_CATALOG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Tool catalog not available")
    
    try:
        tools = get_all_tools()
        
        # Categorize tools by module
        categories = {}
        for tool in tools:
            module = tool.get("module", "uncategorized")
            if module not in categories:
                categories[module] = []
            
            categories[module].append({
                "name": tool.get("name", "unknown"),
                "description": tool.get("description", ""),
                "uuid": tool.get("uuid", ""),
                "proxy_ids": tool.get("proxy_ids", [])
            })
        
        # Add counts
        for module, tools_list in categories.items():
            categories[module] = {
                "tools": tools_list,
                "count": len(tools_list)
            }
        
        return {
            "categories": categories,
            "total_categories": len(categories),
            "total_tools": len(tools)
        }
    except Exception as e:
        logger.error(f"Error categorizing tools: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to categorize tools: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check for tool catalog API"""
    return {
        "status": "healthy" if TOOL_CATALOG_AVAILABLE else "unavailable",
        "tool_catalog_available": TOOL_CATALOG_AVAILABLE,
        "service": "Tool Catalog API"
    }

@router.post("/tools/sync")
async def sync_tools_endpoint(reset: bool = False):
    """
    Sync tools from catalog to Qdrant index.
    
    Args:
        reset: If True, recreate the collection before syncing.
    """
    try:
        # Import inside handler to avoid potential startup circular dependencies
        # though tool_indexer handles its own imports carefully now.
        from app.memory.tool_indexer import sync_tools_to_qdrant
        
        count = sync_tools_to_qdrant(reset=reset)
        return {
            "success": True,
            "indexed_count": count,
            "message": f"Successfully indexed {count} tools to Qdrant"
        }
    except Exception as e:
        logger.error(f"Error syncing tools: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to sync tools: {str(e)}")