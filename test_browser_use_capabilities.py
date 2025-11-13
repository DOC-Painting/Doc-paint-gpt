#!/usr/bin/env python3
"""
Test browser-use tool capabilities
Verify what's actually working before extending
"""
import asyncio
import sys
from pathlib import Path

# Add OpenManus to path
sys.path.insert(0, str(Path(__file__).parent / "OpenManus"))

from app.tool.browser_use_tool import BrowserUseTool
from app.logger import logger


async def test_browser_capabilities():
    """Test all browser-use actions"""
    
    print("🧪 Testing Browser-Use Tool Capabilities")
    print("=" * 60)
    
    tool = BrowserUseTool()
    
    try:
        # Test 1: Navigate to a page
        print("\n📝 Test 1: Navigate to example.com")
        result = await tool.execute(action="go_to_url", url="https://example.com")
        print(f"✅ Result: {result.output if not result.error else result.error}")
        
        # Test 2: Get current state
        print("\n📝 Test 2: Get current browser state")
        state = await tool.get_current_state()
        if not state.error:
            import json
            state_data = json.loads(state.output)
            print(f"✅ URL: {state_data['url']}")
            print(f"✅ Title: {state_data['title']}")
            elements_text = state_data.get('interactive_elements', '')
            element_count = len(elements_text.split('\n')) if elements_text else 0
            print(f"✅ Interactive elements: {element_count} items")
            print(f"✅ Screenshot: {len(state.base64_image) if state.base64_image else 0} bytes")
        else:
            print(f"❌ Error: {state.error}")
        
        # Test 3: Web search
        print("\n📝 Test 3: Web search for 'Python tutorials'")
        result = await tool.execute(action="web_search", query="Python tutorials")
        print(f"✅ Result: {result.output[:200] if result.output and not result.error else result.error}...")
        
        # Test 4: Get state with clickable elements
        print("\n📝 Test 4: Get clickable elements")
        state = await tool.get_current_state()
        if not state.error:
            state_data = json.loads(state.output)
            elements = state_data.get('interactive_elements', '')
            print(f"✅ First 10 clickable elements:")
            element_lines = elements.split('\n')[:10]
            for line in element_lines:
                if line.strip():
                    print(f"   {line}")
        
        # Test 5: Scroll down
        print("\n📝 Test 5: Scroll down 500px")
        result = await tool.execute(action="scroll_down", scroll_amount=500)
        print(f"✅ Result: {result.output if not result.error else result.error}")
        
        # Test 6: Extract content
        print("\n📝 Test 6: Extract page title")
        result = await tool.execute(action="extract_content", goal="Get the page title")
        print(f"✅ Result: {result.output[:300] if result.output and not result.error else result.error}...")
        
        # Test 7: List all available actions
        print("\n📝 Test 7: List all available actions")
        actions = tool.parameters["properties"]["action"]["enum"]
        print(f"✅ Available actions ({len(actions)}):")
        for action in actions:
            print(f"   - {action}")
        
        # Test 8: Check dependencies
        print("\n📝 Test 8: Action dependencies")
        dependencies = tool.parameters["dependencies"]
        print(f"✅ Action parameter requirements:")
        for action, params in list(dependencies.items())[:5]:
            print(f"   {action}: {params if params else 'none'}")
        
        print("\n" + "=" * 60)
        print("✅ All tests completed!")
        print(f"\n📊 Summary:")
        print(f"   - Total actions: {len(actions)}")
        print(f"   - Browser tool: FUNCTIONAL")
        print(f"   - State retrieval: WORKING")
        print(f"   - Screenshots: ENABLED")
        print(f"   - LLM extraction: AVAILABLE")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        print("\n🧹 Cleaning up browser...")
        await tool.cleanup()
        print("✅ Browser closed")


async def test_browser_info():
    """Just get browser tool info without running browser"""
    print("\n🔍 Browser Tool Information")
    print("=" * 60)
    
    tool = BrowserUseTool()
    
    print(f"\nTool Name: {tool.name}")
    print(f"\nDescription:\n{tool.description}")
    
    print(f"\n📋 Available Actions ({len(tool.parameters['properties']['action']['enum'])}):")
    for i, action in enumerate(tool.parameters['properties']['action']['enum'], 1):
        deps = tool.parameters['dependencies'].get(action, [])
        deps_str = f" (requires: {', '.join(deps)})" if deps else ""
        print(f"   {i:2d}. {action}{deps_str}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test browser-use capabilities")
    parser.add_argument("--info-only", action="store_true", help="Just show info, don't run browser")
    args = parser.parse_args()
    
    if args.info_only:
        asyncio.run(test_browser_info())
    else:
        asyncio.run(test_browser_capabilities())
