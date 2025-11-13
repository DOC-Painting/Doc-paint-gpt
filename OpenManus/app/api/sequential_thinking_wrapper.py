"""
Sequential Thinking MCP Wrapper - Integrates reasoning with browser control.
Connects to sequential-thinking MCP server running in Docker.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio

from app.logger import logger
from app.tool.mcp import MCPClients


class SequentialThinkingSession:
    """
    Manages a sequential thinking session for browser automation.
    Combines reasoning with browser actions.
    """
    
    def __init__(self, session_id: str, goal: str):
        self.session_id = session_id
        self.goal = goal
        self.thoughts: List[Dict[str, Any]] = []
        self.current_thought_number = 0
        self.total_thoughts_estimate = 5
        self.is_complete = False
        
    def add_thought(
        self,
        thought: str,
        next_thought_needed: bool,
        is_revision: bool = False,
        revises_thought: Optional[int] = None
    ):
        """Record a reasoning step."""
        self.current_thought_number += 1
        
        thought_entry = {
            "thought_number": self.current_thought_number,
            "thought": thought,
            "next_thought_needed": next_thought_needed,
            "is_revision": is_revision,
            "revises_thought": revises_thought,
            "timestamp": datetime.now().isoformat()
        }
        
        self.thoughts.append(thought_entry)
        self.is_complete = not next_thought_needed
        
        return thought_entry


class SequentialThinkingBrowserAgent:
    """
    Autonomous browser agent with sequential thinking.
    Reasons through tasks dynamically and executes browser actions.
    """
    
    def __init__(self):
        self.sequential_thinking_client: Optional[MCPClients] = None
    
    async def connect_sequential_thinking(self):
        """Connect to sequential-thinking MCP server in Docker."""
        if self.sequential_thinking_client:
            return self.sequential_thinking_client
        
        try:
            self.sequential_thinking_client = MCPClients()
            
            # Connect to sequential-thinking via Docker exec
            # The MCP server runs in the sequential-thinking container
            await self.sequential_thinking_client.connect_stdio(
                command="docker",
                args=[
                    "exec",
                    "-i",
                    "manus-sequential-thinking",
                    "node",
                    "dist/index.js"
                ],
                server_id="sequential-thinking"
            )
            
            logger.info("✅ Connected to sequential-thinking MCP server")
            return self.sequential_thinking_client
            
        except Exception as e:
            logger.error(f"Failed to connect to sequential-thinking: {e}")
            return None
    
    async def think_and_act(
        self,
        goal: str,
        current_context: Dict[str, Any],
        session_id: str
    ) -> Dict[str, Any]:
        """
        Execute one reasoning step and determine next action.
        
        Args:
            goal: Overall task objective
            current_context: Current browser state, available tools, etc.
            session_id: Browser session ID
        
        Returns:
            {
                "thought": "...",
                "action": {"tool": "...", "parameters": {...}},
                "next_thought_needed": bool,
                "thought_number": int
            }
        """
        client = await self.connect_sequential_thinking()
        if not client:
            return {
                "error": "Sequential thinking not available",
                "fallback": True
            }
        
        try:
            # Get sequential thinking tool
            think_tool = None
            for tool_name, tool in client.tool_map.items():
                if "sequentialthinking" in tool_name.lower():
                    think_tool = tool
                    break
            
            if not think_tool:
                logger.warning("Sequential thinking tool not found")
                return {"error": "Tool not found", "fallback": True}
            
            # Build reasoning context
            context_summary = self._build_context_summary(goal, current_context)
            
            # Execute reasoning step
            result = await think_tool.execute(
                thought=context_summary,
                thoughtNumber=current_context.get("thought_number", 1),
                totalThoughts=current_context.get("total_thoughts", 5),
                nextThoughtNeeded=True
            )
            
            if result.error:
                logger.error(f"Thinking error: {result.error}")
                return {"error": result.error, "fallback": True}
            
            # Parse reasoning result
            reasoning_output = self._parse_reasoning(result.output)

            thought_text = reasoning_output.get("thought_text") or reasoning_output.get("thought", "")

            # Determine action from thought
            action = self._extract_action_from_thought(
                thought_text,
                current_context
            )

            return {
                "thought": thought_text,
                "action": action,
                "next_thought_needed": reasoning_output.get("nextThoughtNeeded", True),
                "thought_number": reasoning_output.get("thoughtNumber", 1),
                "reasoning_mode": "sequential"
            }
            
        except Exception as e:
            logger.error(f"Error in think_and_act: {e}")
            return {"error": str(e), "fallback": True}
    
    def _build_context_summary(
        self,
        goal: str,
        context: Dict[str, Any]
    ) -> str:
        """Build concise context for reasoning."""
        summary = f"Goal: {goal}\n\n"
        
        # Add browser state summary
        if "browser_state" in context:
            state = context["browser_state"]
            summary += f"Current State:\n"
            
            if "url" in state.get("current_page", {}):
                summary += f"- URL: {state['current_page']['url']}\n"
            
            if "snapshot" in state:
                snapshot_info = state["snapshot"]
                if snapshot_info.get("changed"):
                    summary += f"- Page structure changed\n"
                else:
                    summary += f"- Page unchanged from last action\n"
        
        # Add available tools summary
        if "available_tools" in context:
            tools = context["available_tools"]
            if tools.get("mode") == "reminder":
                summary += "\nAvailable: take_snapshot, click, fill, navigate, evaluate_script\n"
            else:
                summary += f"\n{tools.get('total_count', 0)} browser tools available\n"
        
        # Add action result if present
        if "action_result" in context and context["action_result"]:
            result = context["action_result"]
            if result.get("success"):
                summary += f"\nLast action ({result['tool']}) succeeded\n"
            else:
                summary += f"\nLast action ({result['tool']}) failed: {result.get('error')}\n"
        
        # Add hints if present
        if "hints" in context and context["hints"]:
            summary += f"\nHints: {'; '.join(context['hints'][:2])}\n"
        
        return summary
    
    def _parse_reasoning(self, output: str) -> Dict[str, Any]:
        """Parse reasoning output from sequential thinking."""
        # Output may be JSON or text
        try:
            import json
            parsed = json.loads(output) if isinstance(output, str) else output

            current = parsed.get("currentThought", {})
            history = parsed.get("thought_history", [])

            thought_text = current.get("text") or self._latest_history_text(history) or ""

            return {
                "mode": parsed.get("mode", "sequential_thinking"),
                "thought": current,
                "thought_history": history,
                "thought_text": thought_text,
                "nextThoughtNeeded": current.get("next_thought_needed", True),
                "thoughtNumber": current.get("number", 1),
            }
        except Exception:
            # Fallback: treat as text thought
            return {
                "thought": output,
                "thought_text": output,
                "nextThoughtNeeded": True,
                "thoughtNumber": 1
            }

    @staticmethod
    def _latest_history_text(history: List[Dict[str, Any]]) -> Optional[str]:
        if not history:
            return None
        latest = history[-1]
        return latest.get("text")
    
    def _extract_action_from_thought(
        self,
        thought: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Extract actionable intent from thought.
        Uses simple pattern matching (could be enhanced with NLP).
        """
        thought_lower = thought.lower()
        
        # Pattern: "take snapshot" or "get snapshot"
        if "snapshot" in thought_lower or "see" in thought_lower:
            return {
                "tool": "take_snapshot",
                "parameters": {"verbose": False}
            }
        
        # Pattern: "click element X" or "click on X"
        if "click" in thought_lower:
            # Try to extract element number/uid
            import re
            match = re.search(r"element (\d+)", thought_lower)
            if match:
                element_num = match.group(1)
                return {
                    "tool": "click",
                    "parameters": {"element_number": int(element_num)}
                }
        
        # Pattern: "fill X with Y" or "enter Y into X"
        if "fill" in thought_lower or "enter" in thought_lower or "type" in thought_lower:
            import re
            match = re.search(r"element (\d+)", thought_lower)
            if match:
                element_num = match.group(1)
                # Extract value (simple heuristic)
                value_match = re.search(r'["\']([^"\']+)["\']', thought)
                if value_match:
                    return {
                        "tool": "fill",
                        "parameters": {
                            "element_number": int(element_num),
                            "value": value_match.group(1)
                        }
                    }
        
        # Pattern: "navigate to X" or "go to X"
        if "navigate" in thought_lower or "go to" in thought_lower:
            # Extract URL
            import re
            url_match = re.search(r"https?://[^\s]+", thought)
            if url_match:
                return {
                    "tool": "navigate_page",
                    "parameters": {"url": url_match.group(0)}
                }
        
        # Pattern: "wait for X"
        if "wait" in thought_lower:
            import re
            text_match = re.search(r"wait for ['\"]([^'\"]+)['\"]", thought_lower)
            if text_match:
                return {
                    "tool": "wait_for",
                    "parameters": {"text": text_match.group(1)}
                }
        
        # No clear action - continue reasoning
        return None


# Global instance
_browser_agent: Optional[SequentialThinkingBrowserAgent] = None


def get_browser_agent() -> SequentialThinkingBrowserAgent:
    """Get or create global browser agent."""
    global _browser_agent
    if _browser_agent is None:
        _browser_agent = SequentialThinkingBrowserAgent()
    return _browser_agent
