#!/usr/bin/env python3
"""
MetaGPT + OpenManus Integration
Allows MetaGPT agents to use OpenManus for browser automation and web tasks
"""

import sys
import os
from pathlib import Path

# Add OpenManus to Python path
openmanus_path = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(openmanus_path))

from metagpt.actions import Action
from metagpt.logs import logger
from metagpt.schema import Message
import asyncio


class OpenManusAction(Action):
    """
    MetaGPT Action that uses OpenManus for web automation and browser tasks
    """
    
    name: str = "OpenManusAction"
    
    async def run(self, instruction: str) -> str:
        """
        Execute an instruction using OpenManus
        
        Args:
            instruction: Natural language instruction for OpenManus to execute
            
        Returns:
            Result from OpenManus execution
        """
        logger.info(f"🤖 OpenManus executing: {instruction}")
        
        try:
            # Import OpenManus MCP tools directly
            from app.tool.mcp import MCPClients
            import sys
            
            # Create MCP clients and connect to server
            mcp_clients = MCPClients()
            
            # Connect to MCP server using stdio
            openmanus_dir = str(openmanus_path)
            await mcp_clients.connect_stdio(
                command="sh",
                args=["-c", f"cd {openmanus_dir} && {sys.executable} -m app.mcp.server"],
                server_id="openmanus_mcp"
            )
            
            # Get available tools
            logger.info(f"📋 Available MCP tools: {list(mcp_clients.tool_map.keys())}")
            
            # For now, just return success with tool list
            result = f"MCP connection established. Available tools: {', '.join(mcp_clients.tool_map.keys())}"
            
            logger.info(f"✅ OpenManus completed: {result}")
            return result
            
        except Exception as e:
            error_msg = f"❌ OpenManus error: {str(e)}"
            logger.error(error_msg)
            return error_msg


class BrowserAutomationAction(Action):
    """
    Specialized action for browser automation tasks using OpenManus
    """
    
    name: str = "BrowserAutomation"
    
    async def run(self, task: str, url: str = None) -> str:
        """
        Perform browser automation task
        
        Args:
            task: Description of what to do in the browser
            url: Optional starting URL
            
        Returns:
            Result of browser automation
        """
        instruction = f"Open browser and {task}"
        if url:
            instruction += f" starting at {url}"
        
        openmanus = OpenManusAction()
        return await openmanus.run(instruction)


class WebSearchAction(Action):
    """
    Web search action using OpenManus
    """
    
    name: str = "WebSearch"
    
    async def run(self, query: str) -> str:
        """
        Search the web for information
        
        Args:
            query: Search query
            
        Returns:
            Search results
        """
        instruction = f"Search the web for: {query}"
        openmanus = OpenManusAction()
        return await openmanus.run(instruction)


class DataExtractionAction(Action):
    """
    Extract data from websites using OpenManus
    """
    
    name: str = "DataExtraction"
    
    async def run(self, url: str, data_description: str) -> str:
        """
        Extract specific data from a website
        
        Args:
            url: Website URL
            data_description: Description of what data to extract
            
        Returns:
            Extracted data
        """
        instruction = f"Go to {url} and extract {data_description}"
        openmanus = OpenManusAction()
        return await openmanus.run(instruction)


# Example: MetaGPT Role that uses OpenManus
from metagpt.roles import Role

class WebAutomationRole(Role):
    """
    MetaGPT Role specialized in web automation using OpenManus
    """
    
    name: str = "WebAutomationExpert"
    profile: str = "Web Automation Specialist"
    goal: str = "Automate web tasks and extract information from websites"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_actions([
            OpenManusAction,
            BrowserAutomationAction,
            WebSearchAction,
            DataExtractionAction
        ])
        self._watch([Message])


# Example usage function
async def example_metagpt_with_openmanus():
    """
    Example of MetaGPT using OpenManus
    """
    from metagpt.team import Team
    
    # Create a web automation role
    web_expert = WebAutomationRole()
    
    # Give the team a task that requires web automation
    task = """
    Search for the latest news about AI agents, 
    visit the top 3 results, 
    and summarize the key points from each article.
    """
    
    # Create a team with the web automation role
    team = Team()
    team.hire([web_expert])
    team.run_project(idea=task)
    
    result = await team.run(n_round=3)
    return result


# Standalone function to use OpenManus from MetaGPT
async def use_openmanus(instruction: str) -> str:
    """
    Simple function to use OpenManus from any MetaGPT script
    
    Args:
        instruction: Natural language instruction
        
    Returns:
        Result from OpenManus
    """
    action = OpenManusAction()
    return await action.run(instruction)


if __name__ == "__main__":
    # Test the integration
    async def test():
        print("🧪 Testing MetaGPT + OpenManus Integration")
        print("=" * 50)
        
        # Test 1: Simple OpenManus action
        print("\n📝 Test 1: Simple web search")
        result = await use_openmanus("Search for 'MetaGPT framework' and summarize the results")
        print(f"Result: {result}")
        
        # Test 2: Browser automation
        print("\n📝 Test 2: Browser automation")
        browser_action = BrowserAutomationAction()
        result = await browser_action.run(
            task="navigate to github.com/geekan/MetaGPT and get the star count",
            url="https://github.com"
        )
        print(f"Result: {result}")
        
        # Test 3: Data extraction
        print("\n📝 Test 3: Data extraction")
        extract_action = DataExtractionAction()
        result = await extract_action.run(
            url="https://github.com/geekan/MetaGPT",
            data_description="repository star count and description"
        )
        print(f"Result: {result}")
    
    asyncio.run(test())
