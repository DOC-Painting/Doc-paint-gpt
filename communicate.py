#!/usr/bin/env python3
"""
Communication Interface for MetaGPT + OpenManus Integration
Simple CLI to interact with the integrated system
"""

import asyncio
import sys
from pathlib import Path
from loguru import logger

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "OpenManus"))


class IntegratedSystemCommunicator:
    """Communication interface for the integrated system"""
    
    def __init__(self):
        self.mcp_clients = None
        self.connected = False
        
    async def connect(self):
        """Connect to OpenManus MCP server"""
        logger.info("🔌 Connecting to OpenManus MCP server...")
        
        try:
            from app.tool.mcp import MCPClients
            
            self.mcp_clients = MCPClients()
            
            # Connect to MCP server
            openmanus_dir = str(project_root / "OpenManus")
            await self.mcp_clients.connect_stdio(
                command="sh",
                args=["-c", f"cd {openmanus_dir} && {sys.executable} -m app.mcp.server"],
                server_id="openmanus_mcp"
            )
            
            # Get available tools
            tools = list(self.mcp_clients.tool_map.keys())
            logger.success(f"✅ Connected! Available tools: {len(tools)}")
            for tool in tools:
                logger.info(f"   - {tool}")
                
            self.connected = True
            return True
            
        except Exception as e:
            logger.error(f"❌ Connection failed: {e}")
            return False
            
    async def execute_bash(self, command: str) -> str:
        """Execute a bash command"""
        if not self.connected:
            return "❌ Not connected to MCP server"
            
        try:
            tool_name = "mcp_openmanus_mcp_bash"
            if tool_name in self.mcp_clients.tool_map:
                tool = self.mcp_clients.tool_map[tool_name]
                result = await tool.execute(command=command)
                return result.output if hasattr(result, 'output') else str(result)
            else:
                return f"❌ Tool {tool_name} not found"
        except Exception as e:
            return f"❌ Error: {e}"
            
    async def execute_browser(self, instruction: str, start_url: str = "https://google.com") -> str:
        """Execute browser automation"""
        if not self.connected:
            return "❌ Not connected to MCP server"
            
        try:
            tool_name = "mcp_openmanus_mcp_browser_use"
            if tool_name in self.mcp_clients.tool_map:
                tool = self.mcp_clients.tool_map[tool_name]
                result = await tool.execute(
                    instruction=instruction,
                    start_url=start_url
                )
                return result.output if hasattr(result, 'output') else str(result)
            else:
                return f"❌ Tool {tool_name} not found"
        except Exception as e:
            return f"❌ Error: {e}"
            
    async def view_file(self, path: str) -> str:
        """View a file using the editor tool"""
        if not self.connected:
            return "❌ Not connected to MCP server"
            
        try:
            tool_name = "mcp_openmanus_mcp_str_replace_editor"
            if tool_name in self.mcp_clients.tool_map:
                tool = self.mcp_clients.tool_map[tool_name]
                result = await tool.execute(
                    command="view",
                    path=path
                )
                return result.output if hasattr(result, 'output') else str(result)
            else:
                return f"❌ Tool {tool_name} not found"
        except Exception as e:
            return f"❌ Error: {e}"
            
    async def create_file(self, path: str, content: str) -> str:
        """Create a file using the editor tool"""
        if not self.connected:
            return "❌ Not connected to MCP server"
            
        try:
            tool_name = "mcp_openmanus_mcp_str_replace_editor"
            if tool_name in self.mcp_clients.tool_map:
                tool = self.mcp_clients.tool_map[tool_name]
                result = await tool.execute(
                    command="create",
                    path=path,
                    file_text=content
                )
                return result.output if hasattr(result, 'output') else str(result)
            else:
                return f"❌ Tool {tool_name} not found"
        except Exception as e:
            return f"❌ Error: {e}"
            
    async def disconnect(self):
        """Disconnect from MCP server"""
        if self.mcp_clients:
            try:
                await self.mcp_clients.disconnect("openmanus_mcp")
                logger.info("👋 Disconnected from MCP server")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
                
    async def interactive_mode(self):
        """Interactive CLI mode"""
        logger.info("\n" + "=" * 60)
        logger.info("💬 MetaGPT + OpenManus Interactive Mode")
        logger.info("=" * 60)
        logger.info("\nCommands:")
        logger.info("  bash <command>           - Execute bash command")
        logger.info("  browser <instruction>    - Browser automation")
        logger.info("  view <path>              - View file")
        logger.info("  create <path> <content>  - Create file")
        logger.info("  help                     - Show this help")
        logger.info("  quit                     - Exit")
        logger.info("=" * 60 + "\n")
        
        while True:
            try:
                user_input = input("🤖 > ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ["quit", "exit", "q"]:
                    logger.info("👋 Goodbye!")
                    break
                    
                if user_input.lower() == "help":
                    logger.info("\nAvailable commands:")
                    logger.info("  bash <command>           - Execute bash command")
                    logger.info("  browser <instruction>    - Browser automation")
                    logger.info("  view <path>              - View file")
                    logger.info("  create <path> <content>  - Create file")
                    logger.info("  help                     - Show this help")
                    logger.info("  quit                     - Exit\n")
                    continue
                    
                parts = user_input.split(maxsplit=1)
                command = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
                if command == "bash":
                    if not args:
                        logger.warning("Usage: bash <command>")
                        continue
                    logger.info(f"⚙️  Executing: {args}")
                    result = await self.execute_bash(args)
                    print(result)
                    
                elif command == "browser":
                    if not args:
                        logger.warning("Usage: browser <instruction>")
                        continue
                    logger.info(f"🌐 Browser task: {args}")
                    result = await self.execute_browser(args)
                    print(result)
                    
                elif command == "view":
                    if not args:
                        logger.warning("Usage: view <path>")
                        continue
                    logger.info(f"📄 Viewing: {args}")
                    result = await self.view_file(args)
                    print(result)
                    
                elif command == "create":
                    parts = args.split(maxsplit=1)
                    if len(parts) < 2:
                        logger.warning("Usage: create <path> <content>")
                        continue
                    path, content = parts
                    logger.info(f"📝 Creating: {path}")
                    result = await self.create_file(path, content)
                    print(result)
                    
                else:
                    logger.warning(f"Unknown command: {command}. Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                logger.info("\n👋 Goodbye!")
                break
            except Exception as e:
                logger.error(f"Error: {e}")


async def main():
    """Main entry point"""
    communicator = IntegratedSystemCommunicator()
    
    # Connect to system
    if not await communicator.connect():
        logger.error("Failed to connect to system. Please ensure services are running.")
        logger.info("Run: ./start_integrated_system.sh --mode=integrated")
        sys.exit(1)
        
    try:
        # Start interactive mode
        await communicator.interactive_mode()
    finally:
        # Cleanup
        await communicator.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
