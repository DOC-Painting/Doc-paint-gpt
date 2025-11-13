#!/usr/bin/env python3
"""
MetaGPT MCP Tools Integration
Exposes OpenManus MCP tools directly as MetaGPT Actions
"""

import sys
from pathlib import Path
from typing import Optional

# Add OpenManus to Python path
openmanus_path = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(openmanus_path))

from metagpt.actions import Action
from metagpt.logs import logger
import asyncio


class MCPToolManager:
    """Singleton manager for MCP connection"""
    _instance = None
    _mcp_clients = None
    _initialized = False
    
    @classmethod
    async def get_clients(cls):
        """Get or create MCP clients instance"""
        if not cls._initialized:
            from app.tool.mcp import MCPClients
            
            cls._mcp_clients = MCPClients()
            
            # Connect to MCP server via stdio
            await cls._mcp_clients.connect_stdio(
                command=sys.executable,
                args=["-m", "app.mcp.server"],
                server_id="openmanus"
            )
            
            cls._initialized = True
            logger.info("✅ MCP Tools initialized and ready")
        
        return cls._mcp_clients
    
    @classmethod
    async def cleanup(cls):
        """Cleanup MCP connection"""
        if cls._mcp_clients:
            await cls._mcp_clients.disconnect()
            cls._initialized = False


class BashAction(Action):
    """
    Execute bash commands directly via MCP bash tool
    MetaGPT can use this for any shell operations
    """
    
    name: str = "BashAction"
    
    async def run(self, command: str, working_dir: Optional[str] = None) -> str:
        """
        Execute a bash command
        
        Args:
            command: Shell command to execute
            working_dir: Optional working directory
            
        Returns:
            Command output
        """
        logger.info(f"🔧 Executing bash: {command}")
        
        try:
            mcp_clients = await MCPToolManager.get_clients()
            
            # Call bash tool directly
            params = {"command": command}
            if working_dir:
                params["working_dir"] = working_dir
            
            # Find the bash tool
            bash_tool = None
            for tool_name, tool in mcp_clients.tool_map.items():
                if "bash" in tool_name.lower():
                    bash_tool = tool
                    break
            
            if not bash_tool:
                return "❌ Bash tool not found"
            
            result = await bash_tool.execute(**params)
            
            if result.error:
                logger.error(f"Bash error: {result.error}")
                return f"Error: {result.error}"
            
            logger.info(f"✅ Bash completed")
            return result.output or "Command completed successfully"
            
        except Exception as e:
            error_msg = f"❌ Bash execution error: {str(e)}"
            logger.error(error_msg)
            return error_msg


class BrowserAction(Action):
    """
    Browser automation directly via MCP browser tool
    MetaGPT can use this for web scraping, research, etc.
    """
    
    name: str = "BrowserAction"
    
    async def run(self, task: str, url: Optional[str] = None) -> str:
        """
        Perform browser automation
        
        Args:
            task: What to do in the browser
            url: Optional starting URL
            
        Returns:
            Browser task result
        """
        logger.info(f"🌐 Browser task: {task}")
        
        try:
            mcp_clients = await MCPToolManager.get_clients()
            
            # Call browser tool directly
            params = {"task": task}
            if url:
                params["url"] = url
            
            # Find the browser tool
            browser_tool = None
            for tool_name, tool in mcp_clients.tool_map.items():
                if "browser" in tool_name.lower():
                    browser_tool = tool
                    break
            
            if not browser_tool:
                return "❌ Browser tool not found"
            
            result = await browser_tool.execute(**params)
            
            if result.error:
                logger.error(f"Browser error: {result.error}")
                return f"Error: {result.error}"
            
            logger.info(f"✅ Browser task completed")
            return result.output or "Browser task completed"
            
        except Exception as e:
            error_msg = f"❌ Browser error: {str(e)}"
            logger.error(error_msg)
            return error_msg


class FileEditorAction(Action):
    """
    File editing directly via MCP editor tool
    MetaGPT can use this for precise file modifications
    """
    
    name: str = "FileEditorAction"
    
    async def run(
        self,
        command: str,
        path: str,
        file_text: Optional[str] = None,
        old_str: Optional[str] = None,
        new_str: Optional[str] = None,
        insert_line: Optional[int] = None,
        view_range: Optional[list] = None,
        fim_prefix: Optional[str] = None,
        fim_suffix: Optional[str] = None,
        fim_max_tokens: Optional[int] = None,
        fim_temperature: Optional[float] = None,
    ) -> str:
        """
        Edit files using str_replace_editor
        
        Args:
            command: view, create, str_replace, insert, undo_edit
            path: File path
            file_text: Content for create command
            old_str: String to replace
            new_str: Replacement string
            insert_line: Line number for insert
            view_range: Line range for view
            
        Returns:
            Operation result
        """
        logger.info(f"📝 File operation: {command} on {path}")
        
        try:
            mcp_clients = await MCPToolManager.get_clients()
            
            # Build parameters
            params = {"command": command, "path": path}
            if file_text is not None:
                params["file_text"] = file_text
            if old_str is not None:
                params["old_str"] = old_str
            if new_str is not None:
                params["new_str"] = new_str
            if insert_line is not None:
                params["insert_line"] = insert_line
            if view_range is not None:
                params["view_range"] = view_range
            if fim_prefix is not None:
                params["fim_prefix"] = fim_prefix
            if fim_suffix is not None:
                params["fim_suffix"] = fim_suffix
            if fim_max_tokens is not None:
                params["fim_max_tokens"] = fim_max_tokens
            if fim_temperature is not None:
                params["fim_temperature"] = fim_temperature
            
            # Find the editor tool
            editor_tool = None
            for tool_name, tool in mcp_clients.tool_map.items():
                if "editor" in tool_name.lower() or "str_replace" in tool_name.lower():
                    editor_tool = tool
                    break
            
            if not editor_tool:
                return "❌ Editor tool not found"
            
            result = await editor_tool.execute(**params)
            
            if result.error:
                logger.error(f"Editor error: {result.error}")
                return f"Error: {result.error}"
            
            logger.info(f"✅ File operation completed")
            return result.output or "File operation completed"
            
        except Exception as e:
            error_msg = f"❌ File editor error: {str(e)}"
            logger.error(error_msg)
            return error_msg


# Example: Enhanced MetaGPT Role with direct MCP tool access
from metagpt.roles import Role
from metagpt.schema import Message


class EnhancedEngineer(Role):
    """
    MetaGPT Engineer with direct access to MCP tools
    Can execute bash, browse web, and edit files directly
    """
    
    name: str = "EnhancedEngineer"
    profile: str = "Software Engineer with System Access"
    goal: str = "Develop software with full system and web access"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Add MCP tools to engineer's capabilities
        self.set_actions([
            BashAction,
            BrowserAction,
            FileEditorAction
        ])
        
        self._watch([Message])
    
    async def _act(self) -> Message:
        """
        Enhanced act method that can use MCP tools
        """
        logger.info(f"{self.name} is acting...")
        
        # Get the latest message
        todo = self.rc.todo
        
        if not todo:
            return Message(content="No action needed", role=self.profile)
        
        # Execute the action
        result = await todo.run(self.rc.important_memory)
        
        return Message(content=result, role=self.profile, cause_by=type(todo))


# Convenience functions for direct tool access
async def bash(command: str, working_dir: Optional[str] = None) -> str:
    """Execute bash command directly"""
    action = BashAction()
    return await action.run(command, working_dir)


async def browser(task: str, url: Optional[str] = None) -> str:
    """Perform browser automation directly"""
    action = BrowserAction()
    return await action.run(task, url)


async def edit_file(
    command: str,
    path: str,
    **kwargs
) -> str:
    """Edit file directly"""
    action = FileEditorAction()
    return await action.run(command, path, **kwargs)


# Example usage
async def example_direct_tool_usage():
    """
    Example showing MetaGPT using MCP tools directly
    """
    print("🧪 Testing Direct MCP Tool Access from MetaGPT")
    print("=" * 60)
    
    # Test 1: Direct bash command
    print("\n📝 Test 1: Execute bash command")
    result = await bash("ls -la /home/thedoc/metagpt")
    print(f"Result: {result[:200]}...")
    
    # Test 2: Direct browser automation
    print("\n📝 Test 2: Browser automation")
    result = await browser(
        task="Search for 'MetaGPT' and get the first result title",
        url="https://google.com"
    )
    print(f"Result: {result}")
    
    # Test 3: Direct file editing
    print("\n📝 Test 3: Create a file")
    result = await edit_file(
        command="create",
        path="/tmp/test_metagpt.txt",
        file_text="Hello from MetaGPT with direct MCP tool access!"
    )
    print(f"Result: {result}")
    
    # Test 4: View the file
    print("\n📝 Test 4: View the file")
    result = await edit_file(
        command="view",
        path="/tmp/test_metagpt.txt"
    )
    print(f"Result: {result}")
    
    # Cleanup
    await MCPToolManager.cleanup()
    print("\n✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(example_direct_tool_usage())
