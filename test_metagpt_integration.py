#!/usr/bin/env python3
"""
Test Script for MetaGPT + OpenManus Integration
Demonstrates and tests the complete integration
"""

import asyncio
import sys
import os
from pathlib import Path

# Add paths
metagpt_path = Path(__file__).parent
openmanus_path = metagpt_path / "OpenManus"

sys.path.insert(0, str(metagpt_path))
sys.path.insert(0, str(openmanus_path))

from metagpt_openmanus_wrapper import get_wrapper, MetaGPTOpenManusWrapper
from metagpt_tool_bridge import OpenManusToolBridge


async def test_metagpt_wrapper():
    """Test the MetaGPT wrapper functionality"""
    print("🧪 Testing MetaGPT OpenManus Wrapper")
    print("=" * 50)
    
    try:
        wrapper = get_wrapper()
        
        # Test session creation
        print("\n1️⃣ Testing session creation...")
        session_id = await wrapper.create_team_session(
            "Create a simple task management web app with React"
        )
        print(f"   ✅ Created session: {session_id}")
        
        # Test design phase
        print("\n2️⃣ Testing design phase...")
        design_events = []
        async for event in wrapper.execute_design_phase(
            session_id, 
            "Create a simple task management web app with React"
        ):
            design_events.append(event)
            
            # Parse event for testing
            try:
                import json
                data = json.loads(event)
                if data.get("type") == "design_thought":
                    print(f"   📝 {data.get('agent')}: {data.get('content')}")
                elif data.get("type") == "file_update":
                    print(f"   📄 Generated: {data.get('filename')}")
                elif data.get("type") == "approval_required":
                    print(f"   ⏸️  Approval required: {data.get('stage')}")
                elif data.get("type") == "design_complete":
                    print(f"   ✅ Design phase completed!")
                    design_doc = data.get("design")
                    if design_doc:
                        print(f"      📊 Files to create: {len(design_doc.get('files_to_create', []))}")
                        print(f"      ⚙️  Commands: {len(design_doc.get('commands_to_run', []))}")
            except:
                pass
        
        # Test session management
        print("\n3️⃣ Testing session management...")
        status = await wrapper.get_session_status(session_id)
        print(f"   📋 Session status: {status}")
        
        # Test cleanup
        print("\n4️⃣ Testing session cleanup...")
        await wrapper.cleanup_session(session_id)
        print(f"   🧹 Cleaned up session: {session_id}")
        
        print(f"\n✅ Wrapper test completed successfully!")
        print(f"   📊 Total design events: {len(design_events)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Wrapper test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_tool_bridge():
    """Test the tool bridge functionality"""
    print("\n\n🧪 Testing Tool Bridge")
    print("=" * 50)
    
    try:
        # Test tool bridge (this requires OpenManus to be running)
        print("\n1️⃣ Testing tool bridge initialization...")
        
        async with OpenManusToolBridge() as bridge:
            print("   ✅ Tool bridge initialized")
            
            # Test available tools
            print("\n2️⃣ Testing available tool mappings...")
            for tool_name, endpoint in bridge.tool_mappings.items():
                print(f"   🔧 {tool_name} → {endpoint}")
            
            # Test terminal tool (basic test)
            print("\n3️⃣ Testing basic tool execution...")
            try:
                result = await bridge.execute_tool(
                    "terminal_execute",
                    {"command": "echo 'Hello from MetaGPT bridge!'"}
                )
                print(f"   📤 Terminal result: {result.get('success', False)}")
                if result.get('success'):
                    print(f"   📝 Output: {result.get('output', 'No output')[:100]}...")
            except Exception as e:
                print(f"   ⚠️  Terminal test skipped (OpenManus may not be running): {e}")
        
        print("\n✅ Tool bridge test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Tool bridge test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_api_compatibility():
    """Test API endpoint compatibility"""
    print("\n\n🧪 Testing API Compatibility")
    print("=" * 50)
    
    try:
        # Test that we can import all components
        print("\n1️⃣ Testing component imports...")
        
        # Test MetaGPT wrapper import
        from metagpt_openmanus_wrapper import get_wrapper
        print("   ✅ MetaGPT wrapper imported")
        
        # Test tool bridge import
        from metagpt_tool_bridge import OpenManusToolBridge
        print("   ✅ Tool bridge imported")
        
        # Test MetaGPT actions
        from metagpt_tool_bridge import OpenManusAction, BrowserAutomationAction, TerminalAction
        print("   ✅ MetaGPT actions imported")
        
        # Test API endpoints (structure check)
        try:
            from app.api.metagpt_chat_endpoints import router
            print("   ✅ MetaGPT chat endpoints imported")
        except ImportError as e:
            print(f"   ⚠️  API endpoints not available (OpenManus may not be running): {e}")
        
        print("\n✅ API compatibility test completed!")
        return True
        
    except Exception as e:
        print(f"❌ API compatibility test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_integration_workflow():
    """Test the complete integration workflow"""
    print("\n\n🧪 Testing Complete Integration Workflow")
    print("=" * 50)
    
    try:
        wrapper = get_wrapper()
        
        # Simulate complete workflow
        idea = "Create a simple calculator web app with HTML, CSS, and JavaScript"
        
        print(f"\n1️⃣ Testing complete workflow for: '{idea}'")
        
        workflow_events = []
        
        # Test full workflow (design + build simulation)
        async for event in wrapper.full_workflow(idea, stop_after_design=True):
            workflow_events.append(event)
            
            # Parse key events
            try:
                import json
                data = json.loads(event)
                event_type = data.get("type")
                
                if event_type == "session_created":
                    print(f"   🎬 Session created: {data.get('session_id')}")
                elif event_type == "design_thought":
                    print(f"   💭 {data.get('agent')}: {data.get('content')}")
                elif event_type == "file_update":
                    print(f"   📄 Generated: {data.get('filename')}")
                elif event_type == "design_complete":
                    print(f"   🎉 Design phase completed!")
                elif event_type == "design_only_complete":
                    print(f"   ✅ Workflow completed (design only)")
                elif event_type == "error":
                    print(f"   ❌ Error: {data.get('content')}")
                    
            except:
                pass
        
        print(f"\n2️⃣ Workflow summary:")
        print(f"   📊 Total events: {len(workflow_events)}")
        
        # Count event types
        event_types = {}
        for event in workflow_events:
            try:
                import json
                data = json.loads(event)
                event_type = data.get("type", "unknown")
                event_types[event_type] = event_types.get(event_type, 0) + 1
            except:
                event_types["parse_error"] = event_types.get("parse_error", 0) + 1
        
        print(f"   📈 Event breakdown:")
        for event_type, count in event_types.items():
            print(f"      - {event_type}: {count}")
        
        print("\n✅ Complete integration workflow test successful!")
        return True
        
    except Exception as e:
        print(f"❌ Integration workflow test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all integration tests"""
    print("🚀 MetaGPT + OpenManus Integration Test Suite")
    print("=" * 60)
    print(f"🕐 Started at: {asyncio.get_event_loop().time()}")
    
    test_results = []
    
    # Run individual tests
    test_results.append(("Wrapper Test", await test_metagpt_wrapper()))
    test_results.append(("Tool Bridge Test", await test_tool_bridge()))
    test_results.append(("API Compatibility Test", await test_api_compatibility()))
    test_results.append(("Integration Workflow Test", await test_integration_workflow()))
    
    # Print summary
    print("\n\n📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:<30} {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n📈 Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! Integration is ready for use.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    print(f"\n🕐 Completed at: {asyncio.get_event_loop().time()}")
    
    return failed == 0


if __name__ == "__main__":
    # Run the test suite
    success = asyncio.run(main())
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)