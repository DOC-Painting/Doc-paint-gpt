#!/usr/bin/env python3
"""
MetaGPT Tool Bridge
Routes MetaGPT tool expectations to OpenManus API calls

This provides:
1. Tool call routing from MetaGPT to OpenManus endpoints
2. Response transformation between systems
3. Async tool execution for better performance
4. Error handling and fallback mechanisms
"""

import asyncio
import aiohttp
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

# Add OpenManus to path
openmanus_path = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(openmanus_path))

from metagpt.actions import Action
from metagpt.logs import logger
from app.config import config


class OpenManusToolBridge:
    """
    Bridge that routes MetaGPT tool calls to OpenManus APIs
    
    Configured for optimal performance with:
    - Global LLM: deepseek-chat (fast, efficient)
    - Vision LLM: qwen3-vl:4b (browser screenshots, visual tasks)
    - Embedding: nomic-embed-text:v1.5 (768D, high quality)
    
    This enables MetaGPT agents to use OpenManus tools seamlessly
    while maintaining the OpenManus API structure and capabilities.
    """
    
    def __init__(self, base_url: str = "http://localhost:8002"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.configured_models = {
            "global_llm": "deepseek-chat",
            "vision_llm": "qwen3-vl:4b",
            "embedding_model": "nomic-embed-text:v1.5",
            "embedding_dimensions": 768
        }
        self.tool_mappings = {
            # Browser tools (use vision LLM for screenshots)
            "browser_navigate": "/api/browser/command",
            "browser_screenshot": "/api/browser/screenshot",
            "browser_interact": "/api/browser/command",
            
            # Terminal tools
            "terminal_execute": "/api/terminal",
            "bash_command": "/api/terminal",
            
            # Code tools
            "code_edit": "/api/code",
            "file_write": "/api/code",
            "file_read": "/api/code",
            
            # Search tools
            "web_search": "/api/research",
            "web_research": "/api/research",
            
            # Sequential thinking
            "sequential_think": "/api/sequential_thinking",
            
            # Embedding tools
            "create_embeddings": "/api/embeddings",
            "similarity_search": "/api/search",
        }
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def execute_tool(
        self, 
        tool_name: str, 
        params: Dict[str, Any],
        agent_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Execute a tool call by routing to appropriate OpenManus API
        
        Args:
            tool_name: Name of the tool to execute
            params: Tool parameters
            agent_context: Optional context from the MetaGPT agent
            
        Returns:
            Tool execution result
        """
        if not self.session:
            raise RuntimeError("ToolBridge not initialized. Use async context manager.")
        
        try:
            # Map tool name to OpenManus endpoint
            endpoint = self.tool_mappings.get(tool_name)
            if not endpoint:
                return {
                    "success": False,
                    "error": f"Tool '{tool_name}' not mapped to any OpenManus endpoint",
                    "available_tools": list(self.tool_mappings.keys())
                }
            
            # Build full URL
            url = f"{self.base_url}{endpoint}"
            
            # Route to appropriate handler based on tool type
            if "browser" in tool_name:
                return await self._handle_browser_tool(tool_name, params, url)
            elif "terminal" in tool_name or "bash" in tool_name:
                return await self._handle_terminal_tool(tool_name, params, url)
            elif "code" in tool_name or "file" in tool_name:
                return await self._handle_code_tool(tool_name, params, url)
            elif "search" in tool_name or "research" in tool_name:
                return await self._handle_search_tool(tool_name, params, url)
            elif "think" in tool_name:
                return await self._handle_thinking_tool(tool_name, params, url)
            else:
                return await self._handle_generic_tool(tool_name, params, url)
        
        except Exception as e:
            logger.error(f"Tool execution error for {tool_name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name,
                "params": params
            }
    
    async def _handle_browser_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle browser-related tool calls"""
        if tool_name == "browser_navigate":
            data = {"action": "execute", "method": "goto", "args": [params.get("url", "")]}
        elif tool_name == "browser_screenshot":
            data = {"action": "execute", "method": "screenshot"}
        elif tool_name == "browser_interact":
            # Handle complex browser interactions
            action = params.get("action", "click")
            if action == "click":
                data = {"action": "execute", "method": "click", "args": [params.get("selector", "")]}
            elif action == "type":
                data = {"action": "execute", "method": "fill", "args": [params.get("selector", ""), params.get("text", "")]}
            else:
                data = {"action": "execute", "method": action, "args": params.get("args", [])}
        else:
            data = {"action": "execute", "method": tool_name.replace("browser_", ""), "args": [params]}
        
        async with self.session.post(url, json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "result": result.get("result"),
                "vision_analysis": result.get("vision_analysis"),
                "screenshot_path": result.get("screenshot_path"),
                "raw_response": result
            }
    
    async def _handle_terminal_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle terminal-related tool calls"""
        command = params.get("command", "")
        
        data = {"command": command}
        if "working_dir" in params:
            data["working_dir"] = params["working_dir"]
        
        async with self.session.post(url, json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "output": result.get("output", ""),
                "error": result.get("error"),
                "raw_response": result
            }
    
    async def _handle_code_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle code/file-related tool calls"""
        if tool_name == "file_read":
            data = {"action": "read", "path": params.get("path", "")}
        elif tool_name == "file_write":
            data = {
                "action": "write", 
                "path": params.get("path", ""),
                "content": params.get("content", "")
            }
        elif tool_name == "code_edit":
            data = {
                "action": "str_replace",
                "path": params.get("path", ""),
                "old_str": params.get("old_str", ""),
                "new_str": params.get("new_str", "")
            }
        else:
            data = {"action": tool_name.replace("code_", ""), **params}
        
        async with self.session.post(url, json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "content": result.get("content"),
                "path": result.get("path"),
                "error": result.get("error"),
                "raw_response": result
            }
    
    async def _handle_search_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle search/research-related tool calls"""
        query = params.get("query", params.get("search_term", ""))
        
        data = {
            "message": query,
            "stream": False
        }
        
        async with self.session.post(f"{url}/chat/research", json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "response": result.get("response", ""),
                "session_id": result.get("session_id"),
                "raw_response": result
            }
    
    async def _handle_thinking_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle sequential thinking tool calls"""
        problem = params.get("problem", params.get("query", ""))
        
        data = {
            "problem": problem,
            "initial_thoughts": params.get("initial_thoughts", 1),
            "enable_self_reflection": params.get("enable_self_reflection", True)
        }
        
        async with self.session.post(url, json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "thoughts": result.get("thoughts", []),
                "final_solution": result.get("final_solution"),
                "raw_response": result
            }
    
    async def _handle_generic_tool(self, tool_name: str, params: Dict, url: str) -> Dict:
        """Handle generic tool calls"""
        data = params
        
        async with self.session.post(url, json=data) as response:
            result = await response.json()
            return {
                "success": result.get("success", False),
                "result": result,
                "raw_response": result
            }


# MetaGPT Actions that use the tool bridge
class OpenManusAction(Action):
    """
    MetaGPT Action that routes to OpenManus via tool bridge
    """
    
    name: str = "OpenManusAction"
    
    async def run(self, instruction: str, **kwargs) -> str:
        """
        Execute instruction using OpenManus tools
        
        Args:
            instruction: Natural language instruction
            **kwargs: Additional parameters for tool execution
            
        Returns:
            Tool execution result as string
        """
        logger.info(f"🤖 OpenManusAction executing: {instruction}")
        
        try:
            async with OpenManusToolBridge() as bridge:
                # Parse instruction to determine tool usage
                tool_result = await bridge.execute_tool(
                    tool_name="web_search",  # Default to search
                    params={"query": instruction}
                )
                
                if tool_result.get("success"):
                    return tool_result.get("response", "Action completed successfully")
                else:
                    return f"Error: {tool_result.get('error', 'Unknown error')}"
        
        except Exception as e:
            error_msg = f"❌ OpenManusAction error: {str(e)}"
            logger.error(error_msg)
            return error_msg


class BrowserAutomationAction(Action):
    """
    MetaGPT Action for browser automation using OpenManus
    """
    
    name: str = "BrowserAutomation"
    
    async def run(self, task: str, url: Optional[str] = None) -> str:
        """Perform browser automation task"""
        try:
            async with OpenManusToolBridge() as bridge:
                if url:
                    # Navigate to URL first
                    nav_result = await bridge.execute_tool(
                        "browser_navigate", 
                        {"url": url}
                    )
                    if not nav_result.get("success"):
                        return f"Failed to navigate to {url}: {nav_result.get('error')}"
                
                # Execute browser task
                tool_result = await bridge.execute_tool(
                    "browser_interact",
                    {"action": "analyze", "task": task}
                )
                
                if tool_result.get("success"):
                    analysis = tool_result.get("vision_analysis", "")
                    return f"Browser automation completed: {analysis}"
                else:
                    return f"Browser automation failed: {tool_result.get('error')}"
        
        except Exception as e:
            return f"Browser automation error: {str(e)}"


class TerminalAction(Action):
    """
    MetaGPT Action for terminal operations using OpenManus
    """
    
    name: str = "TerminalAction"
    
    async def run(self, command: str, working_dir: Optional[str] = None) -> str:
        """Execute terminal command"""
        try:
            async with OpenManusToolBridge() as bridge:
                tool_result = await bridge.execute_tool(
                    "terminal_execute",
                    {"command": command, "working_dir": working_dir}
                )
                
                if tool_result.get("success"):
                    return tool_result.get("output", "Command executed")
                else:
                    return f"Terminal error: {tool_result.get('error')}"
        
        except Exception as e:
            return f"Terminal execution error: {str(e)}"


# Example MetaGPT Role that uses OpenManus tools
from metagpt.roles import Role
from metagpt.schema import Message


class OpenManusEnabledRole(Role):
    """
    MetaGPT Role with integrated OpenManus tool access
    """
    
    name: str = "OpenManusExpert"
    profile: str = "Expert with OpenManus Tool Access"
    goal: str = "Use OpenManus tools to accomplish complex tasks efficiently"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Set up OpenManus-enabled actions
        self.set_actions([
            OpenManusAction,
            BrowserAutomationAction,
            TerminalAction
        ])
        
        self._watch([Message])
    
    async def _act(self) -> Message:
        """Enhanced act method with OpenManus tool access"""
        logger.info(f"{self.name} is acting with OpenManus tools...")
        
        # Get the latest message
        todo = self.rc.todo
        
        if not todo:
            return Message(content="No action needed", role=self.profile)
        
        # Execute the action with OpenManus tools
        result = await todo.run(self.rc.important_memory)
        
        return Message(content=result, role=self.profile, cause_by=type(todo))


# Example usage
async def example_metagpt_with_bridge():
    """
    Example of MetaGPT using OpenManus via tool bridge
    """
    print("🧪 Testing MetaGPT + OpenManus Tool Bridge")
    print("=" * 50)
    
    try:
        async with OpenManusToolBridge() as bridge:
            # Test browser automation
            print("\n📝 Test 1: Browser automation")
            result = await bridge.execute_tool(
                "browser_navigate",
                {"url": "https://example.com"}
            )
            print(f"Result: {result}")
            
            # Test terminal command
            print("\n📝 Test 2: Terminal command")
            result = await bridge.execute_tool(
                "terminal_execute", 
                {"command": "echo 'Hello from MetaGPT bridge!'"}
            )
            print(f"Result: {result}")
            
            # Test search
            print("\n📝 Test 3: Web search")
            result = await bridge.execute_tool(
                "web_search",
                {"query": "MetaGPT framework capabilities"}
            )
            print(f"Result: {result}")
    
    except Exception as e:
        print(f"❌ Bridge test error: {e}")


if __name__ == "__main__":
    asyncio.run(example_metagpt_with_bridge())