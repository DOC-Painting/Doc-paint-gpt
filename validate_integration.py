#!/usr/bin/env python3
"""
Integration Validation Script
Tests the structure and API compatibility of the MetaGPT + OpenManus integration
without requiring full MetaGPT dependencies
"""

import os
import sys
import json
from pathlib import Path
import importlib.util


def test_file_structure():
    """Test that all integration files exist and have correct structure"""
    print("🧪 Testing File Structure")
    print("=" * 50)
    
    required_files = [
        "metagpt_openmanus_wrapper.py",
        "metagpt_tool_bridge.py", 
        "OpenManus/app/api/metagpt_chat_endpoints.py",
        "METAGPT_OPENMANUS_INTEGRATION_GUIDE.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"   ✅ {file_path}")
        else:
            print(f"   ❌ {file_path} - MISSING")
            missing_files.append(file_path)
    
    if missing_files:
        print(f"\n⚠️  Missing files: {missing_files}")
        return False
    else:
        print("\n✅ All required files present!")
        return True


def test_api_endpoint_structure():
    """Test that API endpoints have correct structure"""
    print("\n\n🧪 Testing API Endpoint Structure")
    print("=" * 50)
    
    api_file = Path("OpenManus/app/api/metagpt_chat_endpoints.py")
    if not api_file.exists():
        print("   ❌ API endpoints file not found")
        return False
    
    content = api_file.read_text()
    
    # Check for required endpoints
    required_endpoints = [
        "/api/metagpt/info",
        "/api/metagpt/design-stream", 
        "/api/metagpt/full-stream",
        "/api/metagpt/sessions",
        "/api/metagpt/approve"
    ]
    
    found_endpoints = []
    for endpoint in required_endpoints:
        if endpoint in content:
            print(f"   ✅ {endpoint}")
            found_endpoints.append(endpoint)
        else:
            print(f"   ❌ {endpoint} - NOT FOUND")
    
    # Check for required imports
    required_imports = [
        "from metagpt_openmanus_wrapper import get_wrapper",
        "from sse_starlette.sse import EventSourceResponse"
    ]
    
    missing_imports = []
    for imp in required_imports:
        if imp in content:
            print(f"   ✅ Import: {imp}")
        else:
            print(f"   ❌ Import missing: {imp}")
            missing_imports.append(imp)
    
    success = len(found_endpoints) == len(required_endpoints) and len(missing_imports) == 0
    if success:
        print("\n✅ API endpoint structure validated!")
    else:
        print("\n❌ API endpoint structure has issues")
    
    return success


def test_wrapper_structure():
    """Test MetaGPT wrapper has correct structure"""
    print("\n\n🧪 Testing Wrapper Structure")
    print("=" * 50)
    
    wrapper_file = Path("metagpt_openmanus_wrapper.py")
    if not wrapper_file.exists():
        print("   ❌ Wrapper file not found")
        return False
    
    content = wrapper_file.read_text()
    
    # Check for required classes and methods
    required_components = [
        "class MetaGPTOpenManusWrapper",
        "async def execute_design_phase",
        "async def execute_build_phase", 
        "async def full_workflow",
        "async def create_team_session",
        "def get_wrapper()"
    ]
    
    missing_components = []
    for component in required_components:
        if component in content:
            print(f"   ✅ {component}")
        else:
            print(f"   ❌ {component} - NOT FOUND")
            missing_components.append(component)
    
    success = len(missing_components) == 0
    if success:
        print("\n✅ Wrapper structure validated!")
    else:
        print("\n❌ Wrapper structure has missing components")
    
    return success


def test_tool_bridge_structure():
    """Test tool bridge has correct structure"""
    print("\n\n🧪 Testing Tool Bridge Structure")
    print("=" * 50)
    
    bridge_file = Path("metagpt_tool_bridge.py")
    if not bridge_file.exists():
        print("   ❌ Tool bridge file not found")
        return False
    
    content = bridge_file.read_text()
    
    # Check for required components
    required_components = [
        "class OpenManusToolBridge",
        "async def execute_tool",
        "tool_mappings",
        "async def __aenter__",
        "async def __aexit__"
    ]
    
    missing_components = []
    for component in required_components:
        if component in content:
            print(f"   ✅ {component}")
        else:
            print(f"   ❌ {component} - NOT FOUND")
            missing_components.append(component)
    
    # Check tool mappings
    if "browser_navigate" in content and "/api/browser/command" in content:
        print("   ✅ Browser tool mapping")
    else:
        print("   ❌ Browser tool mapping missing")
        missing_components.append("browser_tool_mapping")
    
    if "terminal_execute" in content and "/api/terminal" in content:
        print("   ✅ Terminal tool mapping")
    else:
        print("   ❌ Terminal tool mapping missing")
        missing_components.append("terminal_tool_mapping")
    
    success = len(missing_components) == 0
    if success:
        print("\n✅ Tool bridge structure validated!")
    else:
        print("\n❌ Tool bridge structure has missing components")
    
    return success


def test_documentation_completeness():
    """Test that documentation is comprehensive"""
    print("\n\n🧪 Testing Documentation Completeness")
    print("=" * 50)
    
    doc_file = Path("METAGPT_OPENMANUS_INTEGRATION_GUIDE.md")
    if not doc_file.exists():
        print("   ❌ Documentation file not found")
        return False
    
    content = doc_file.read_text()
    
    # Check for required sections
    required_sections = [
        "Overview",
        "Architecture", 
        "Core Components",
        "Workflow Phases",
        "Frontend Integration",
        "API Endpoints",
        "Configuration",
        "Examples"
    ]
    
    missing_sections = []
    for section in required_sections:
        if section in content:
            print(f"   ✅ {section}")
        else:
            print(f"   ❌ {section} - NOT FOUND")
            missing_sections.append(section)
    
    # Check for code examples
    if "```python" in content or "```bash" in content:
        print("   ✅ Code examples present")
    else:
        print("   ❌ Code examples missing")
        missing_sections.append("code_examples")
    
    success = len(missing_sections) == 0
    if success:
        print("\n✅ Documentation completeness validated!")
    else:
        print("\n❌ Documentation has missing sections")
    
    return success


def test_api_server_integration():
    """Test that api_server.py includes the new endpoints"""
    print("\n\n🧪 Testing API Server Integration")
    print("=" * 50)
    
    api_server_file = Path("OpenManus/app/api_server.py")
    if not api_server_file.exists():
        print("   ❌ API server file not found")
        return False
    
    content = api_server_file.read_text()
    
    # Check for MetaGPT endpoint inclusion
    if "from app.api.metagpt_chat_endpoints import router as metagpt_chat_router" in content:
        print("   ✅ MetaGPT router import")
    else:
        print("   ❌ MetaGPT router import missing")
        return False
    
    if 'app.include_router(metagpt_chat_router, prefix="/api", tags=["metagpt"])' in content:
        print("   ✅ MetaGPT router inclusion")
    else:
        print("   ❌ MetaGPT router inclusion missing")
        return False
    
    print("\n✅ API server integration validated!")
    return True


def generate_usage_examples():
    """Generate example usage files"""
    print("\n\n🧪 Generating Usage Examples")
    print("=" * 50)
    
    examples_dir = Path("integration_examples")
    examples_dir.mkdir(exist_ok=True)
    
    # Frontend usage example
    frontend_example = '''// Frontend Integration Example
// Update your chat hooks to use MetaGPT endpoints

// Example 1: MetaGPT Design Stream
const useMetaGPTDesign = () => {
  const [events, setEvents] = useState([]);
  
  const startDesign = async (idea) => {
    const response = await fetch(`/api/metagpt/design-stream?idea=${encodeURIComponent(idea)}`);
    const reader = response.body.getReader();
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const event = JSON.parse(value);
      setEvents(prev => [...prev, event]);
      
      // Handle different event types
      switch(event.type) {
        case "design_thought":
          console.log(`${event.agent}: ${event.content}`);
          break;
        case "file_update":
          console.log(`Generated: ${event.filename}`);
          break;
        case "approval_required":
          // Show approval modal
          showApprovalModal(event);
          break;
      }
    }
  };
  
  return { startDesign, events };
};

// Example 2: MetaGPT Full Workflow
const useMetaGPTFull = () => {
  const [events, setEvents] = useState([]);
  
  const startFullWorkflow = async (idea) => {
    const response = await fetch(`/api/metagpt/full-stream?idea=${encodeURIComponent(idea)}`);
    const reader = response.body.getReader();
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const event = JSON.parse(value);
      setEvents(prev => [...prev, event]);
    }
  };
  
  return { startFullWorkflow, events };
};

// Example 3: Session Management
const useMetaGPTSessions = () => {
  const [sessions, setSessions] = useState([]);
  
  const loadSessions = async () => {
    const response = await fetch('/api/metagpt/sessions');
    const data = await response.json();
    setSessions(data.sessions);
  };
  
  const getSession = async (sessionId) => {
    const response = await fetch(`/api/metagpt/sessions/${sessionId}`);
    return response.json();
  };
  
  const deleteSession = async (sessionId) => {
    await fetch(`/api/metagpt/sessions/${sessionId}`, { method: 'DELETE' });
    await loadSessions();
  };
  
  return { sessions, loadSessions, getSession, deleteSession };
};
'''
    
    # Python usage example
    python_example = '''# Python Integration Example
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
    print("\\nRunning design phase...")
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
'''
    
    # Write examples
    (examples_dir / "frontend_integration.js").write_text(frontend_example)
    (examples_dir / "python_integration.py").write_text(python_example)
    
    print("   ✅ Generated frontend_integration.js")
    print("   ✅ Generated python_integration.py")
    print(f"\n📁 Examples saved to: {examples_dir}")
    
    return True


def main():
    """Run all validation tests"""
    print("🚀 MetaGPT + OpenManus Integration Validation")
    print("=" * 60)
    
    tests = [
        ("File Structure", test_file_structure),
        ("API Endpoint Structure", test_api_endpoint_structure), 
        ("Wrapper Structure", test_wrapper_structure),
        ("Tool Bridge Structure", test_tool_bridge_structure),
        ("Documentation Completeness", test_documentation_completeness),
        ("API Server Integration", test_api_server_integration),
        ("Usage Examples", generate_usage_examples)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with error: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n\n📊 VALIDATION SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:<30} {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n📈 Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n🎉 All validation tests passed! Integration is ready.")
        print("\n📋 Next Steps:")
        print("   1. Configure LLM settings in config/config2.yaml")
        print("   2. Start OpenManus server: cd OpenManus && python app/api_server.py")
        print("   3. Test endpoints: curl http://localhost:8002/api/metagpt/info")
        print("   4. Update frontend hooks to use new endpoints")
    else:
        print(f"\n⚠️  {failed} validation tests failed. Check output above.")
    
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)