import json
from typing import TYPE_CHECKING, Optional, Any

from pydantic import Field, model_validator

from app.agent.toolcall import ToolCallAgent
from app.logger import logger
from app.prompt.browser import NEXT_STEP_PROMPT, SYSTEM_PROMPT
from app.prompt.crawl4ai import CRAWL4AI_TOOL_USAGE
from app.schema import Message, ToolChoice
from app.tool import BrowserUseTool, Terminate, ToolCollection
from app.tool.base import BaseTool, ToolResult
from app.tool.sandbox.sb_browser_tool import SandboxBrowserTool
from app.tool.crawl4ai import Crawl4aiTool

# Import the integration we just fixed
from app.agent.sequential_thinking_integration import get_sequential_thinking

if TYPE_CHECKING:
    from app.agent.base import BaseAgent


# --- Wrapper to make Sequential Thinking a Standard Tool ---
class SequentialThinkingTool(BaseTool):
    name: str = "sequentialthinking"
    description: str = "A tool for dynamic reasoning. Use this to plan, analyze, or correct your thinking steps. Supports revisions and branching."
    parameters: dict = {
        "type": "object",
        "properties": {
            "thought": {
                "type": "string",
                "description": "Your current reasoning step",
            },
            "thoughtNumber": {
                "type": "integer",
                "description": "Current step number",
            },
            "totalThoughts": {
                "type": "integer",
                "description": "Estimated total steps",
            },
            "nextThoughtNeeded": {
                "type": "boolean",
                "description": "True if you need to think more before acting",
            },
            "isRevision": {
                "type": "boolean",
                "description": "Whether this revises previous thinking",
            },
            "revisesThought": {
                "type": "integer",
                "description": "Which thought is being reconsidered",
            },
            "needsMoreThoughts": {
                "type": "boolean",
                "description": "If more thoughts are needed than originally estimated",
            }
        },
        "required": ["thought", "thoughtNumber", "totalThoughts", "nextThoughtNeeded"]
    }

    async def execute(self, **kwargs) -> ToolResult:
        # Connect to the Dockerized MCP server logic
        integration = await get_sequential_thinking()
        
        # Use the new generic execute_thought method to pass all params (including optional ones)
        result = await integration.execute_thought(**kwargs)
        
        # Return the full thought process structure so the LLM sees the history
        thought_data = result.get("thought_process", {})
        
        # Format output nicely for the LLM
        if "thought_history" in thought_data:
            history = thought_data["thought_history"]
            return ToolResult(output=json.dumps(history, indent=2))
        
        return ToolResult(output=json.dumps(thought_data, indent=2))


class BrowserContextHelper:
    def __init__(self, agent: "BaseAgent"):
        self.agent = agent
        self._current_base64_image: Optional[str] = None

    async def get_browser_state(self) -> Optional[dict]:
        browser_tool = self.agent.available_tools.get_tool(BrowserUseTool().name)
        if not browser_tool:
            browser_tool = self.agent.available_tools.get_tool(
                SandboxBrowserTool().name
            )
        if not browser_tool or not hasattr(browser_tool, "get_current_state"):
            logger.warning("BrowserUseTool not found or doesn't have get_current_state")
            return None
        try:
            result = await browser_tool.get_current_state()
            if result.error:
                logger.debug(f"Browser state error: {result.error}")
                return None
            if hasattr(result, "base64_image") and result.base64_image:
                self._current_base64_image = result.base64_image
            else:
                self._current_base64_image = None
            return json.loads(result.output)
        except Exception as e:
            logger.debug(f"Failed to get browser state: {str(e)}")
            return None

    async def format_next_step_prompt(self) -> str:
        """Gets browser state and formats the browser prompt."""
        browser_state = await self.get_browser_state()
        url_info, tabs_info, content_above_info, content_below_info = "", "", "", ""
        results_info = ""

        if browser_state and not browser_state.get("error"):
            url_info = f"\n   URL: {browser_state.get('url', 'N/A')}\n   Title: {browser_state.get('title', 'N/A')}"
            tabs = browser_state.get("tabs", [])
            if tabs:
                tabs_info = f"\n   {len(tabs)} tab(s) available"
            
            # Provide scroll context so the agent knows if it needs to scroll down
            scroll_info = browser_state.get("scroll_info", {})
            if scroll_info:
                if scroll_info.get("hasMoreContentBelow"):
                    content_below_info = " (Content available below - scroll_down)"
                if scroll_info.get("hasMoreContentAbove"):
                    content_above_info = " (Content available above - scroll_up)"
            else:
                pixels_above = browser_state.get("pixels_above", 0)
                pixels_below = browser_state.get("pixels_below", 0)
                if pixels_above > 0:
                    content_above_info = f" ({pixels_above} pixels above)"
                if pixels_below > 0:
                    content_below_info = f" ({pixels_below} pixels below)"

            if self._current_base64_image:
                image_message = Message.user_message(
                    content="Current browser screenshot:",
                    base64_image=self._current_base64_image,
                )
                self.agent.memory.add_message(image_message)
                self._current_base64_image = None

        return NEXT_STEP_PROMPT.format(
            url_placeholder=url_info,
            tabs_placeholder=tabs_info,
            content_above_placeholder=content_above_info,
            content_below_placeholder=content_below_info,
            results_placeholder=results_info,
        )

    async def cleanup_browser(self):
        browser_tool = self.agent.available_tools.get_tool(BrowserUseTool().name)
        if browser_tool and hasattr(browser_tool, "cleanup"):
            await browser_tool.cleanup()


class BrowserAgent(ToolCallAgent):
    """
    A browser agent that uses the browser_use library to control a browser.
    Uses Sequential Thinking for planning and BrowserUseTool for execution.
    """

    name: str = "browser"
    description: str = "A browser agent that can control a browser to accomplish tasks"

    system_prompt: str = SYSTEM_PROMPT
    next_step_prompt: str = NEXT_STEP_PROMPT

    max_observe: int = 10000
    max_steps: int = 20

    # Configure the available tools
    available_tools: ToolCollection = Field(
        default_factory=lambda: ToolCollection(
            BrowserUseTool(),
            Crawl4aiTool(),  # <--- Added the Sidecar Tool
            SequentialThinkingTool(), 
            Terminate()
        )
    )

    # Use Auto for tool choice to allow both tool usage and free-form responses
    tool_choices: ToolChoice = ToolChoice.AUTO
    special_tool_names: list[str] = Field(default_factory=lambda: [Terminate().name])

    browser_context_helper: Optional[BrowserContextHelper] = None

    @model_validator(mode="after")
    def initialize_helper(self) -> "BrowserAgent":
        self.browser_context_helper = BrowserContextHelper(self)
        
        # Inject crawl4ai usage guide into system prompt
        self.system_prompt = self.system_prompt + "\n\n" + CRAWL4AI_TOOL_USAGE
        logger.info("📝 Crawl4AI usage guide added to browser agent system prompt")
        
        return self

    async def think(self) -> bool:
        """Process current state and decide next actions using tools, with browser state info added"""
        self.next_step_prompt = (
            await self.browser_context_helper.format_next_step_prompt()
        )
        return await super().think()

    async def cleanup(self):
        """Clean up browser agent resources by calling parent cleanup."""
        await self.browser_context_helper.cleanup_browser()
        integration = await get_sequential_thinking()
        await integration.cleanup()
