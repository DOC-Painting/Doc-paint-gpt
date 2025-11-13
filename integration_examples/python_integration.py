# Python Integration Example
# Using MetaGPT wrapper directly from Python

import asyncio
import aiohttp
from metagpt_openmanus_wrapper import get_wrapper

async def example_python_integration():
    """Example of using MetaGPT wrapper from Python"""
    
    # Get wrapper instance
    wrapper = get_wrapper()
    
    # Create a session
    idea = "Create a simple web app for managing tasks"
    session_id = await wrapper.create_team_session(idea)
    print(f"Created session: {session_id}")
    
    # Run design phase only
    print("\nRunning design phase...")
    async for event in wrapper.execute_design_phase(session_id, idea):
        print(f"Event: {event}")
        
        # Parse event
        try:
            import json
            data = json.loads(event)
            if data.get("type") == "design_complete":
                design_doc = data.get("design")
                print(f"Design completed with {len(design_doc.get('files_to_create', []))} files")
        except:
            pass
    
    # Get session status
    status = await wrapper.get_session_status(session_id)
    print(f"Session status: {status}")
    
    # Clean up
    await wrapper.cleanup_session(session_id)
    print("Session cleaned up")

# Alternative: Using tool bridge directly
async def example_tool_bridge():
    """Example of using tool bridge directly"""
    from metagpt_tool_bridge import OpenManusToolBridge
    
    async with OpenManusToolBridge() as bridge:
        # Execute browser tool
        result = await bridge.execute_tool(
            "browser_navigate",
            {"url": "https://example.com"}
        )
        print(f"Browser result: {result}")
        
        # Execute terminal tool
        result = await bridge.execute_tool(
            "terminal_execute", 
            {"command": "echo 'Hello World'"}
        )
        print(f"Terminal result: {result}")

if __name__ == "__main__":
    # asyncio.run(example_python_integration())
    # asyncio.run(example_tool_bridge())
    pass
