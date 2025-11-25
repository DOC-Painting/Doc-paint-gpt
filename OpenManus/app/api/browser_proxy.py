"""
Browser Use Proxy - Routes browser automation requests to browser service
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models for API requests
class BrowserActionRequest(BaseModel):
    action: str
    params: Dict[str, Any] = {}

class BrowserSearchRequest(BaseModel):
    query: str
    max_results: int = 5

class BrowserExecuteRequest(BaseModel):
    js_code: str
    return_result: bool = True

# Import real browser service
from app.browser_service import get_browser_service

# Global browser service instance
browser_service = get_browser_service()

@router.get("/browser/status")
async def get_browser_status():
    """Get browser service status"""
    try:
        page_state = await browser_service.get_page_state()
        return {
            "status": "ready",
            "browser_service": "connected",
            "page": page_state
        }
    except Exception as e:
        return {
            "status": "error",
            "browser_service": "disconnected",
            "error": str(e)
        }

@router.post("/browser/execute")
async def execute_browser_action(request: BrowserActionRequest):
    """Execute browser action via proxy"""
    try:
        # Initialize browser service if needed
        if not browser_service.is_ready():
            await browser_service.initialize()
        
        # Dispatch actions to real browser service methods
        action = request.action
        params = request.params
        
        # Action mapping with tips for model guidance
        if action == "go_to_url":
            if "url" not in params:
                raise HTTPException(status_code=400, detail="Missing 'url' parameter for go_to_url action")
            result = await browser_service.navigate(params["url"])
            result["tip"] = "Load URL, capture screenshot+vision summary."
        
        elif action == "click_element":
            if "index" not in params:
                raise HTTPException(status_code=400, detail="Missing 'index' parameter for click_element action")
            iframe_selector = params.get("iframe_selector")
            result = await browser_service.click_element(params["index"], iframe_selector=iframe_selector)
            if iframe_selector:
                result["tip"] = f"Clicked element inside iframe '{iframe_selector}'; follow with screenshot check."
            else:
                result["tip"] = "Clicks via Rango index; follow with screenshot check."
        
        elif action == "input_text":
            if "text" not in params:
                raise HTTPException(status_code=400, detail="Missing 'text' parameter for input_text action")
            selector = params.get("selector")
            index = params.get("index")
            iframe_selector = params.get("iframe_selector")
            result = await browser_service.input_text(
                selector=selector,
                index=index,
                text=params["text"],
                iframe_selector=iframe_selector
            )
            if iframe_selector:
                result["tip"] = f"Filled input inside iframe '{iframe_selector}', then proceed."
            else:
                result["tip"] = "Fill inputs with selectors or Rango index, then proceed."
        
        elif action == "send_keys":
            if "keys" not in params:
                raise HTTPException(status_code=400, detail="Missing 'keys' parameter for send_keys action")
            result = await browser_service.send_keys(params["keys"])
            result["tip"] = "Use for shortcuts ENTER/TAB when selectors unavailable."
        
        elif action == "press_key":
            if "key" not in params:
                raise HTTPException(status_code=400, detail="Missing 'key' parameter for press_key action")
            result = await browser_service.press_key(params["key"])
            result["tip"] = "Target single key (e.g., 'Enter' or 'ArrowDown')."
        
        elif action == "scroll_down":
            amount = params.get("scroll_amount", 300)
            result = await browser_service.scroll(amount, "down")
            result["tip"] = "Scroll page by px for content reveal."
        
        elif action == "scroll_up":
            amount = params.get("scroll_amount", 300)
            result = await browser_service.scroll(amount, "up")
            result["tip"] = "Scroll page by px for content reveal."
        
        elif action == "scroll_to_text":
            if "text" not in params:
                raise HTTPException(status_code=400, detail="Missing 'text' parameter for scroll_to_text action")
            result = await browser_service.scroll_to_text(params["text"])
            result["tip"] = "Center text in viewport before interacting."
        
        elif action == "get_screenshot":
            result = await browser_service.get_screenshot()
            result["tip"] = "Captures screenshot & vision analysis for caching."
        
        elif action == "web_search":
            if "query" not in params:
                raise HTTPException(status_code=400, detail="Missing 'query' parameter for web_search action")
            result = await browser_service.web_search(params["query"])
            result["tip"] = "Performs Google search, returns top results summary."
        
        elif action == "youtube_search":
            if "query" not in params:
                raise HTTPException(status_code=400, detail="Missing 'query' parameter for youtube_search action")
            result = await browser_service.youtube_search(params["query"])
            result["tip"] = "Performs YouTube search, returns video results with thumbnails and transcripts."
        
        elif action == "get_youtube_transcript":
            if "url" not in params:
                raise HTTPException(status_code=400, detail="Missing 'url' parameter for get_youtube_transcript action")
            result = await browser_service.get_youtube_transcript(params["url"])
            result["tip"] = "Fetches full transcript from YouTube video URL."
        
        elif action == "get_console_errors":
            include_warnings = params.get("include_warnings", False)
            include_logs = params.get("include_logs", False)
            result = await browser_service.get_console_errors(include_warnings, include_logs)
            result["tip"] = "Critical for debugging failed JavaScript execution. Check this after execute_js failures."
        
        elif action == "clear_console_messages":
            result = await browser_service.clear_console_messages()
            result["tip"] = "Clear console history to start fresh debugging session."
        
        elif action == "block_resource_types":
            if "types" not in params:
                raise HTTPException(status_code=400, detail="Missing 'types' parameter for block_resource_types action")
            result = await browser_service.block_resource_types(params["types"])
            result["tip"] = "Speeds up research 2-5x by blocking images, CSS, ads. Use ['image', 'stylesheet'] for max speed."
        
        elif action == "unblock_resources":
            result = await browser_service.unblock_resources()
            result["tip"] = "Restore normal resource loading after blocking."
        
        elif action == "wait":
            if "seconds" not in params:
                raise HTTPException(status_code=400, detail="Missing 'seconds' parameter for wait action")
            result = await browser_service.wait(params["seconds"])
            result["tip"] = "Pause when next element needs async load."
        
        elif action == "go_back":
            result = await browser_service.go_back()
            result["tip"] = "Use browser history navigation."
        
        elif action == "go_forward":
            result = await browser_service.go_forward()
            result["tip"] = "Use browser history navigation."
        
        elif action == "refresh":
            result = await browser_service.refresh()
            result["tip"] = "Reload page when DOM stale."

        elif action == "get_performance_metrics":
            result = await browser_service.get_performance_metrics()
            if result.get("success"):
                result["tip"] = "Chrome DevTools metrics captured (Core Web Vitals, resources)."
            else:
                result["tip"] = "Chrome DevTools metrics unavailable; check browser readiness or permissions."

        elif action == "get_dropdown_options":
            selector = params.get("selector")
            index = params.get("index")
            result = await browser_service.get_dropdown_options(
                selector=selector,
                index=index
            )
            result["tip"] = "Returns option list for dropdown decisions."
        
        elif action == "select_dropdown_option":
            selector = params.get("selector")
            index = params.get("index")
            text = params.get("text")
            value = params.get("value")
            if not text and not value:
                raise HTTPException(status_code=400, detail="Missing 'text' or 'value' parameter for select_dropdown_option action")
            result = await browser_service.select_dropdown_option(
                selector=selector,
                index=index,
                text=text,
                value=value
            )
            result["tip"] = "Select via label/value from dropdown."
        
        elif action == "execute_js":
            if "js_code" not in params:
                raise HTTPException(status_code=400, detail="Missing 'js_code' parameter for execute_js action")
            return_result = params.get("return_result", True)
            result = await browser_service.execute_javascript(params["js_code"], return_result)
            result["tip"] = "Run custom JS for edge cases."
        
        elif action == "extract_content":
            goal = params.get("goal", "Extract page content")
            result = await browser_service.extract_content(goal)
            result["tip"] = "Fetch raw HTML/body text for parsing."
        
        elif action == "open_tab":
            url = params.get("url")
            result = await browser_service.open_tab(url)
            result["tip"] = "Open new tab (optionally with URL) and switch."
        
        elif action == "close_tab":
            index = params.get("index")
            result = await browser_service.close_tab(index)
            result["tip"] = "Close tab and focus remaining."
        
        elif action == "switch_tab":
            if "index" not in params:
                raise HTTPException(status_code=400, detail="Missing 'index' parameter for switch_tab action")
            result = await browser_service.switch_tab(params["index"])
            result["tip"] = "Bring specific tab to front before actions."
        
        else:
            # For unsupported actions, return error
            raise HTTPException(status_code=400, detail=f"Action '{action}' not yet implemented in real browser service")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Browser action failed: {str(e)}")

@router.get("/browser/state")
async def get_browser_state():
    """Get current browser state"""
    try:
        # Initialize browser service if needed
        if not browser_service.is_ready():
            await browser_service.initialize()
        
        # Get screenshot with vision analysis as current state
        result = await browser_service.get_screenshot()
        
        # Add additional state information
        if browser_service.page:
            current_url = browser_service.page.url
            title = await browser_service.page.title()
            result.update({
                "url": current_url,
                "title": title,
                "action": "get_state"
            })
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get browser state: {str(e)}")

@router.post("/browser/execute-js")
async def execute_javascript(request: BrowserExecuteRequest):
    """Execute JavaScript in browser"""
    try:
        result = await browser_service.execute_javascript(request.js_code, request.return_result)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JavaScript execution failed: {str(e)}")

@router.get("/browser/tools")
async def list_browser_tools():
    """List available browser automation tools"""
    return {
        "name": "Browser Automation Tools",
        "description": "High-level browser automation for research, data extraction, and web interaction",
        "tools": [
            {
                "action": "go_to_url",
                "description": "Navigate to any URL",
                "params": {"url": "string (required)"}
            },
            {
                "action": "click_element",
                "description": "Click element by index. Supports iFrames: if element is inside an iframe, provide iframe_selector.",
                "params": {
                    "index": "integer (required)",
                    "iframe_selector": "string (optional, e.g., '#my-iframe' or 'iframe[name=\"content\"]')"
                }
            },
            {
                "action": "input_text",
                "description": "Fill input fields by index or selector. Supports iFrames: if element is inside an iframe, provide iframe_selector.",
                "params": {
                    "index": "integer (optional)",
                    "selector": "string (optional)",
                    "text": "string (required)",
                    "iframe_selector": "string (optional, e.g., '#my-iframe' or 'iframe[name=\"content\"]')"
                }
            },
            {
                "action": "scroll_down",
                "description": "Scroll down by pixels",
                "params": {"scroll_amount": "integer (required)"}
            },
            {
                "action": "scroll_up",
                "description": "Scroll up by pixels",
                "params": {"scroll_amount": "integer (required)"}
            },
            {
                "action": "scroll_to_text",
                "description": "Scroll until specific text is visible",
                "params": {"text": "string (required)"}
            },
            {
                "action": "send_keys",
                "description": "Send keyboard shortcuts/keys",
                "params": {"keys": "string (required)"}
            },
            {
                "action": "get_dropdown_options",
                "description": "Get available options from dropdown by index",
                "params": {"index": "integer (required)"}
            },
            {
                "action": "select_dropdown_option",
                "description": "Select option from dropdown",
                "params": {"index": "integer (required)", "text": "string (required)"}
            },
            {
                "action": "go_back",
                "description": "Navigate back in browser history",
                "params": {}
            },
            {
                "action": "web_search",
                "description": "Google search and auto-navigate to first result",
                "params": {"query": "string (required)"}
            },
            {
                "action": "youtube_search",
                "description": "YouTube search for videos, tutorials, and demonstrations",
                "params": {"query": "string (required)"}
            },
            {
                "action": "get_youtube_transcript",
                "description": "Extract full transcript from YouTube video URL",
                "params": {"url": "string (required)"}
            },
            {
                "action": "get_console_errors",
                "description": "Get JavaScript console errors for debugging failed execute_js calls",
                "params": {
                    "include_warnings": "boolean (optional, default: false)",
                    "include_logs": "boolean (optional, default: false)"
                }
            },
            {
                "action": "clear_console_messages",
                "description": "Clear all stored console messages to start fresh debugging",
                "params": {}
            },
            {
                "action": "block_resource_types",
                "description": "Block resource types (image, stylesheet, font, media) to speed up research 2-5x",
                "params": {"types": "array of strings (required, e.g., ['image', 'stylesheet'])"}
            },
            {
                "action": "unblock_resources",
                "description": "Remove all resource blocking and restore normal loading",
                "params": {}
            },
            {
                "action": "wait",
                "description": "Wait for specified seconds",
                "params": {"seconds": "integer (required)"}
            },
            {
                "action": "extract_content",
                "description": "AI-powered content extraction with LLM",
                "params": {"goal": "string (required)"}
            },
            {
                "action": "switch_tab",
                "description": "Switch to different browser tab",
                "params": {"tab_id": "integer (required)"}
            },
            {
                "action": "open_tab",
                "description": "Open new browser tab with URL",
                "params": {"url": "string (required)"}
            },
            {
                "action": "close_tab",
                "description": "Close current browser tab",
                "params": {}
            },
            {
                "action": "execute_js",
                "description": "Execute ANY JavaScript - unlocks 700+ Playwright capabilities",
                "params": {"js_code": "string (required)"}
            }
        ]
    }

@router.post("/browser/search")
async def search_browser_tools(request: BrowserSearchRequest):
    """Search for browser tools using natural language"""
    # Import both functions from tool catalog
    try:
        from app.memory.tool_catalog import find_browser_tools_for_query, get_browser_use_tools
        
        # Use the existing search function
        tools = find_browser_tools_for_query(request.query)
        
        return {
            "query": request.query,
            "tools_found": len(tools),
            "tools": [
                {
                    "name": tool["name"],
                    "module": tool["module"],
                    "description": tool["description"],
                    "proxy_ids": tool.get("proxy_ids", []),
                    "parameters": tool.get("parameters", {}),
                    "example": tool.get("example", {})
                }
                for tool in tools[:request.max_results]
            ]
        }
    except ImportError:
        raise HTTPException(status_code=500, detail="Tool catalog not available")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tool search failed: {str(e)}")

@router.get("/browser/tool/{tool_name}")
async def get_tool_by_name(tool_name: str):
    """Get specific tool by name"""
    try:
        from app.memory.tool_catalog import get_tool_by_name
        tool = get_tool_by_name(tool_name)
        
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
            
        return tool
    except ImportError:
        raise HTTPException(status_code=500, detail="Tool catalog not available")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tool: {str(e)}")
