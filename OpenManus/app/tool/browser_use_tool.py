"""
Browser Use Tool - The "Driver" of the Agent.
Wraps the high-level BrowserService to provide navigation and interaction.
EXPLICITLY EXCLUDES extraction to force usage of the dedicated Crawl4AI sidecar.
"""

import asyncio
import base64
import json
import time
import traceback
from typing import Generic, Optional, TypeVar, Any

from pydantic import Field, field_validator
from pydantic_core.core_schema import ValidationInfo

from app.config import config
from app.llm import LLM
from app.tool.base import BaseTool, ToolResult
from app.browser_service import get_browser_service
from app.utils.logger import logger


_BROWSER_DESCRIPTION = """\
The primary driver for browser automation. Use this tool to NAVIGATE and INTERACT.
* It maintains a persistent session (cookies, login state, history).
* It provides visual feedback via screenshots and Rango element numbering.

✅ **USE THIS TOOL FOR:**
* Navigation: `go_to_url`, `go_back`, `refresh`, `web_search`
* Interaction: `click_element`, `input_text`, `select_dropdown_option`, `send_keys`
* Tab Management: `open_tab`, `switch_tab`, `close_tab`
* Visuals: Seeing the page layout via screenshots

❌ **DO NOT USE THIS TOOL FOR:**
* Content Extraction: This tool CANNOT read page text. You MUST use the `crawl4ai` tool to extract content after navigating.

CRITICAL: When using 'index' for 'click_element' or 'input_text', REFER TO THE NUMBERED BADGES (e.g., [1], [2]) visible in the screenshot.
"""

Context = TypeVar("Context")


# ============================================================================
# SINGLETON PATTERN - Prevent multiple browser instances
# ============================================================================

_browser_use_tool_instance: Optional['BrowserUseTool'] = None
_instance_creation_count = 0
_instance_requests: list = []


def get_browser_use_tool(caller: str = None) -> 'BrowserUseTool':
    """
    Get or create the singleton BrowserUseTool instance.
    """
    global _browser_use_tool_instance, _instance_creation_count, _instance_requests
    
    if caller is None:
        stack = traceback.extract_stack()
        if len(stack) >= 2:
            caller_frame = stack[-2]
            caller = f"{caller_frame.filename.split('/')[-1]}:{caller_frame.lineno}"
    
    _instance_creation_count += 1
    _instance_requests.append({
        'request_num': _instance_creation_count,
        'caller': caller,
        'timestamp': time.time()
    })
    
    if _browser_use_tool_instance is None:
        logger.info(f"🆕 Creating NEW BrowserUseTool singleton instance (request #{_instance_creation_count})")
        _browser_use_tool_instance = BrowserUseTool()
    else:
        logger.info(f"♻️ Reusing EXISTING BrowserUseTool singleton (request #{_instance_creation_count})")
    
    return _browser_use_tool_instance


# ============================================================================


class BrowserUseTool(BaseTool, Generic[Context]):
    name: str = "browser_use"
    description: str = _BROWSER_DESCRIPTION
    parameters: dict = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": [
                    "go_to_url",
                    "click_element",
                    "input_text",
                    "scroll_down",
                    "scroll_up",
                    "scroll_to_text",
                    "send_keys",
                    "get_dropdown_options",
                    "select_dropdown_option",
                    "go_back",
                    "web_search",
                    "wait",
                    # "extract_content",  <-- EXPLICITLY REMOVED
                    "switch_tab",
                    "open_tab",
                    "close_tab",
                    "execute_js",
                ],
                "description": "The browser action to perform",
            },
            "url": {
                "type": "string",
                "description": "URL for 'go_to_url' or 'open_tab' actions",
            },
            "index": {
                "type": "integer",
                "description": "Element index for 'click_element', 'input_text', 'get_dropdown_options', or 'select_dropdown_option' actions",
            },
            "text": {
                "type": "string",
                "description": "Text for 'input_text', 'scroll_to_text', or 'select_dropdown_option' actions",
            },
            "scroll_amount": {
                "type": "integer",
                "description": "Pixels to scroll (positive for down, negative for up) for 'scroll_down' or 'scroll_up' actions",
            },
            "tab_id": {
                "type": "integer",
                "description": "Tab ID for 'switch_tab' action",
            },
            "query": {
                "type": "string",
                "description": "Search query for 'web_search' action",
            },
            # "goal": { ... } <-- EXPLICITLY REMOVED
            "keys": {
                "type": "string",
                "description": "Keys to send for 'send_keys' action",
            },
            "seconds": {
                "type": "integer",
                "description": "Seconds to wait for 'wait' action",
            },
            "js_code": {
                "type": "string",
                "description": "JavaScript code to execute for 'execute_js' action.",
            },
        },
        "required": ["action"],
        "dependencies": {
            "go_to_url": ["url"],
            "click_element": ["index"],
            "input_text": ["index", "text"],
            "switch_tab": ["tab_id"],
            "open_tab": ["url"],
            "scroll_down": ["scroll_amount"],
            "scroll_up": ["scroll_amount"],
            "scroll_to_text": ["text"],
            "send_keys": ["keys"],
            "get_dropdown_options": ["index"],
            "select_dropdown_option": ["index", "text"],
            "go_back": [],
            "web_search": ["query"],
            "wait": ["seconds"],
            "execute_js": ["js_code"],
        },
    }

    lock: asyncio.Lock = Field(default_factory=asyncio.Lock)
    tool_context: Optional[Context] = Field(default=None, exclude=True)
    llm: Optional[LLM] = Field(default_factory=lambda: LLM(config_name="browser"))

    @field_validator("parameters", mode="before")
    def validate_parameters(cls, v: dict, info: ValidationInfo) -> dict:
        if not v:
            raise ValueError("Parameters cannot be empty")
        return v

    async def execute(
        self,
        action: str,
        url: Optional[str] = None,
        index: Optional[int] = None,
        text: Optional[str] = None,
        scroll_amount: Optional[int] = None,
        tab_id: Optional[int] = None,
        query: Optional[str] = None,
        keys: Optional[str] = None,
        seconds: Optional[int] = None,
        js_code: Optional[str] = None,
        **kwargs,
    ) -> ToolResult:
        """
        Execute a specified browser action by delegating to BrowserService.
        """
        queue_start_time = time.time()
        if self.lock.locked():
            logger.info(f"⏳ Action queued: {action} (waiting for tool lock)")
        
        async with self.lock:
            wait_time = time.time() - queue_start_time
            if wait_time > 0.1:
                logger.info(f"🔓 Lock acquired: {action} (waited {wait_time:.2f}s)")
            
            try:
                service = get_browser_service()
                
                # Acquire usage lock to prevent conflict with Crawl4AI
                logger.info("⏳ Waiting for browser usage lock...")
                await service.usage_lock.acquire()
                logger.info("🔒 Browser usage lock acquired")
                
                if not await service._ensure_initialized():
                    return ToolResult(error="Failed to initialize Browser Service")

                result = None
                output_msg = ""

                # --- Navigation ---
                if action == "go_to_url":
                    if not url: return ToolResult(error="URL is required")
                    result = await service.navigate(url)
                    output_msg = f"Navigated to {url}"

                elif action == "go_back":
                    result = await service.go_back()
                    output_msg = "Navigated back"

                elif action == "refresh":
                    result = await service.refresh()
                    output_msg = "Refreshed page"

                elif action == "web_search":
                    if not query: return ToolResult(error="Query is required")
                    result = await service.web_search(query)
                    output_msg = f"Searched for '{query}'"

                # --- Interaction ---
                elif action == "click_element":
                    if index is None: return ToolResult(error="Index is required")
                    result = await service.click_element(index)
                    if result.get("success"):
                        output_msg = f"Clicked element [{index}]"
                    else:
                        return ToolResult(error=result.get("error", "Click failed"))

                elif action == "input_text":
                    if index is None or text is None: return ToolResult(error="Index and Text required")
                    result = await service.input_text(index=index, text=text)
                    output_msg = f"Input '{text}' into element [{index}]"

                elif action == "send_keys":
                    if not keys: return ToolResult(error="Keys required")
                    result = await service.send_keys(keys)
                    output_msg = f"Sent keys: {keys}"

                # --- Scrolling ---
                elif action == "scroll_down" or action == "scroll_up":
                    direction = "down" if action == "scroll_down" else "up"
                    amount = scroll_amount if scroll_amount is not None else 500
                    result = await service.scroll(amount, direction)
                    output_msg = f"Scrolled {direction} by {amount}px"

                elif action == "scroll_to_text":
                    if not text: return ToolResult(error="Text required")
                    result = await service.scroll_to_text(text)
                    output_msg = f"Scrolled to text: '{text}'"

                # --- Tabs ---
                elif action == "switch_tab":
                    if tab_id is None: return ToolResult(error="Tab ID required")
                    result = await service.switch_tab(tab_id)
                    output_msg = f"Switched to tab {tab_id}"

                elif action == "open_tab":
                    if not url: return ToolResult(error="URL required")
                    result = await service.open_tab(url)
                    output_msg = f"Opened new tab: {url}"

                elif action == "close_tab":
                    result = await service.close_tab()
                    output_msg = "Closed tab"

                # --- Utils ---
                elif action == "execute_js":
                    if not js_code: return ToolResult(error="JS Code required")
                    result = await service.execute_javascript(js_code)
                    output_msg = "JavaScript executed"

                elif action == "wait":
                    seconds_to_wait = seconds if seconds is not None else 3
                    await service.wait(seconds_to_wait)
                    return ToolResult(output=f"Waited {seconds_to_wait} seconds")
                
                # --- SAFEGUARD: Force Crawl4AI Usage ---
                elif action == "extract_content":
                    return ToolResult(error="❌ THIS ACTION IS DISABLED. You must use the `crawl4ai` tool to extract content.")

                else:
                    return ToolResult(error=f"Unknown action: {action}")

                # --- Format Result ---
                if isinstance(result, dict):
                    if not result.get("success", True):
                        return ToolResult(error=result.get("error", "Unknown error"))
                    
                    if "message" in result:
                        output_msg = result["message"]
                    
                    base64_img = None
                    state_res = await self._get_current_state_internal()
                    if state_res.base64_image:
                        base64_img = state_res.base64_image
                        
                    return ToolResult(output=output_msg, base64_image=base64_img)

                return ToolResult(output=output_msg or str(result))

            except Exception as e:
                logger.error(f"❌ Browser action '{action}' failed: {str(e)}")
                return ToolResult(error=f"Browser action failed: {str(e)}")
            finally:
                if 'service' in locals() and service.usage_lock.locked():
                    service.usage_lock.release()
                logger.info(f"✅ Lock released: {action} (browser free for next request)")

    async def get_current_state(self, context: Optional[Any] = None) -> ToolResult:
        """
        Get the current browser state (Screenshot + DOM).
        Acquires usage lock to ensure safety.
        """
        service = get_browser_service()
        async with service.usage_lock:
            return await self._get_current_state_internal()

    async def _get_current_state_internal(self) -> ToolResult:
        """
        Internal implementation of get_current_state.
        Assumes usage lock is already held.
        """
        try:
            service = get_browser_service()
            if not await service._ensure_initialized():
                return ToolResult(error="Browser not initialized")

            if service.page:
                try:
                    await service._refresh_enhanced_overlays()
                    await asyncio.sleep(0.1)
                except Exception:
                    pass

            page = service.page
            if not page:
                 return ToolResult(error="No active page")

            # Use fast JPEG screenshot
            screenshot_bytes = await service._capture_viewport_screenshot(full_page=True)
            screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")

            try:
                url = service.page.url
                title = await service.page.title()
            except Exception as e:
                if "Target page, context or browser has been closed" in str(e) or "Target closed" in str(e):
                    logger.warning(f"⚠️ Target page closed during state retrieval: {e}. Returning fallback.")
                    return ToolResult(output="Browser page closed.", base64_image="")
                raise e
            
            browser_state = await service._export_enhanced_browser_state()
            hints = browser_state.get("hints", [])
            visible_count = len([h for h in hints if h.get("visible")])
            
            state_info = {
                "url": url,
                "title": title,
                "visible_interactive_elements": visible_count,
                "help": f"Detected {visible_count} interactive elements. Use 'click_element' with the [Index] shown in the screenshot.",
                "scroll_info": browser_state.get("metrics", {})
            }

            return ToolResult(
                output=json.dumps(state_info, indent=2),
                base64_image=screenshot_b64
            )

        except Exception as e:
            logger.error(f"Failed to get state: {e}")
            return ToolResult(error=f"Failed to get browser state: {str(e)}")

    async def cleanup(self):
        pass
    
    @classmethod
    def create_with_context(cls, context: Context) -> "BrowserUseTool[Context]":
        tool = cls()
        tool.tool_context = context
        return tool