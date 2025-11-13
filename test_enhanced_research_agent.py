#!/usr/bin/env python3
"""
Test suite for Enhanced Research Agent
Validates browser integration, tool selection, and comprehensive research capabilities
"""

import asyncio
import sys
import os
from pathlib import Path

# Add OpenManus to Python path for imports
project_root = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(project_root))

from app.agent.research_agent import ResearchAgent, execute_research_query, create_research_agent
from app.browser_service import get_browser_service
from app.tool.browser_use_tool import BrowserUseTool
from app.tool.web_search import WebSearch


class TestResults:
    """Store test results for reporting"""
    
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.failures = []
    
    def record_success(self, test_name: str):
        self.tests_run += 1
        self.tests_passed += 1
        print(f"✅ {test_name}")
    
    def record_failure(self, test_name: str, error: str):
        self.tests_run += 1
        self.tests_failed += 1
        self.failures.append(f"{test_name}: {error}")
        print(f"❌ {test_name}: {error}")
    
    def get_summary(self) -> str:
        return f"""
🧪 Enhanced Research Agent Test Results
======================================
Tests Run: {self.tests_run}
✅ Passed: {self.tests_passed}
❌ Failed: {self.tests_failed}

Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%

{f'❌ Failures:\n' + '\n'.join(self.failures) if self.failures else '🎉 All tests passed!'}
"""


async def test_research_agent_creation(results: TestResults):
    """Test basic research agent creation and initialization"""
    try:
        agent = await create_research_agent()
        
        # Verify basic attributes
        assert agent.name == "research_agent", f"Expected name 'research_agent', got '{agent.name}'"
        assert agent.max_steps == 30, f"Expected max_steps 30, got {agent.max_steps}"
        assert agent.max_observe == 20000, f"Expected max_observe 20000, got {agent.max_observe}"
        
        # Verify tool collection
        assert len(agent.available_tools.tools) > 0, "No tools available in agent"
        
        # Verify browser helper
        assert agent.browser_context_helper is not None, "Browser context helper not initialized"
        
        results.record_success("Research Agent Creation & Initialization")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Research Agent Creation & Initialization", str(e))


async def test_browser_service_integration(results: TestResults):
    """Test browser service integration and accessibility"""
    try:
        # Test browser service
        browser_service = get_browser_service()
        assert browser_service is not None, "Browser service not accessible"
        
        # Test browser use tool integration
        agent = await create_research_agent()
        browser_tool = agent.available_tools.get_tool(BrowserUseTool().name)
        assert browser_tool is not None, "BrowserUseTool not found in agent tools"
        
        results.record_success("Browser Service Integration")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Browser Service Integration", str(e))


async def test_web_search_integration(results: TestResults):
    """Test web search tool integration"""
    try:
        agent = await create_research_agent()
        web_search_tool = agent.available_tools.get_tool(WebSearch().name)
        assert web_search_tool is not None, "WebSearch tool not found in agent tools"
        
        results.record_success("Web Search Integration")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Web Search Integration", str(e))


async def test_research_query_execution(results: TestResults):
    """Test comprehensive research query execution"""
    try:
        # Test simple research query
        test_query = "What is artificial intelligence?"
        result = await execute_research_query(test_query)
        
        assert result["success"], f"Research query failed: {result.get('error', 'Unknown error')}"
        assert len(result["result"]) > 50, "Response too short"
        assert "🔍 Research Report" in result["result"], "Research report format not found"
        
        results.record_success("Research Query Execution")
        
    except Exception as e:
        results.record_failure("Research Query Execution", str(e))


async def test_multiple_research_methods(results: TestResults):
    """Test that research agent can handle different types of queries"""
    try:
        test_queries = [
            "Research machine learning trends 2024",
            "Analyze browser automation capabilities", 
            "Find information about AI research papers",
            "Study web development frameworks"
        ]
        
        for query in test_queries:
            result = await execute_research_query(query)
            assert result["success"], f"Query failed: {query}"
            
            # Verify response format
            response = result["result"]
            assert "🔍 Research Report" in response, f"Invalid format for query: {query}"
        
        results.record_success("Multiple Research Methods")
        
    except Exception as e:
        results.record_failure("Multiple Research Methods", str(e))


async def test_memory_and_learning(results: TestResults):
    """Test memory and learning capabilities"""
    try:
        agent = await create_research_agent()
        
        # Add some test memory
        agent.update_memory("user", "Test research query")
        agent.update_memory("assistant", "Test research response")
        
        # Verify memory is stored
        assert len(agent.memory.messages) >= 2, "Memory not stored correctly"
        
        # Test session learning preparation
        agent.current_research_plan = ["web", "data"]
        await agent._learn_from_session()
        
        assert len(agent.learned_patterns) > 0, "No patterns learned"
        
        results.record_success("Memory and Learning")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Memory and Learning", str(e))


async def test_build_handoff_detection(results: TestResults):
    """Test MetaGPT handoff criteria detection"""
    try:
        agent = await create_research_agent()
        
        # Test build handoff detection
        test_messages = [
            "I need to build a web application",
            "Create a data analysis tool", 
            "Develop an AI system"
        ]
        
        for message in test_messages:
            agent.update_memory("user", message)
            handoff_needed = await agent._check_build_handoff_criteria()
            assert handoff_needed, f"Build handoff not detected for: {message}"
        
        results.record_success("Build Handoff Detection")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Build Handoff Detection", str(e))


async def test_visual_analysis_capability(results: TestResults):
    """Test visual analysis and screenshot integration"""
    try:
        agent = await create_research_agent()
        
        # Test screenshot manager access
        assert agent.screenshot_manager is not None, "Screenshot manager not available"
        
        # Test browser service visual capabilities
        browser_service = agent.browser_service
        assert browser_service is not None, "Browser service not available for visual analysis"
        
        results.record_success("Visual Analysis Capability")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Visual Analysis Capability", str(e))


async def test_sequential_thinking_activation(results: TestResults):
    """Test sequential thinking for complex tasks"""
    try:
        agent = await create_research_agent()
        
        # Add complex task message
        agent.update_memory("user", "Please provide a comprehensive analysis of AI development trends with detailed investigation")
        
        # Check if complex task is detected
        is_complex = await agent._is_complex_task()
        assert is_complex, "Complex task not detected correctly"
        
        # Test sequential thinking activation
        await agent._activate_sequential_thinking()
        assert agent.sequential_thinking_active, "Sequential thinking not activated"
        
        results.record_success("Sequential Thinking Activation")
        await agent.cleanup()
        
    except Exception as e:
        results.record_failure("Sequential Thinking Activation", str(e))


async def test_api_endpoint_integration(results: TestResults):
    """Test API endpoint integration"""
    try:
        # Test that the research agent can be imported by API endpoints
        from app.api.simple_research_chat import process_enhanced_research
        
        # Test API function exists and is callable
        assert callable(process_enhanced_research), "process_enhanced_research not callable"
        
        # Test basic API functionality
        test_result = await process_enhanced_research("Test API research")
        assert "success" in test_result, "API response missing success field"
        assert "response" in test_result, "API response missing response field"
        
        results.record_success("API Endpoint Integration")
        
    except Exception as e:
        results.record_failure("API Endpoint Integration", str(e))


async def run_all_tests():
    """Run all test suites"""
    print("🚀 Starting Enhanced Research Agent Test Suite")
    print("=" * 60)
    
    results = TestResults()
    
    # Test suites to run
    test_functions = [
        test_research_agent_creation,
        test_browser_service_integration,
        test_web_search_integration,
        test_research_query_execution,
        test_multiple_research_methods,
        test_memory_and_learning,
        test_build_handoff_detection,
        test_visual_analysis_capability,
        test_sequential_thinking_activation,
        test_api_endpoint_integration,
    ]
    
    # Run all tests
    for test_func in test_functions:
        try:
            await test_func(results)
        except Exception as e:
            results.record_failure(test_func.__name__, f"Test execution failed: {str(e)}")
    
    # Print final results
    print("\n" + results.get_summary())
    
    return results.tests_failed == 0


if __name__ == "__main__":
    # Run the test suite
    success = asyncio.run(run_all_tests())
    
    if success:
        print("🎉 All tests passed! Enhanced Research Agent is working correctly.")
        sys.exit(0)
    else:
        print("❌ Some tests failed. Please check the logs and fix issues.")
        sys.exit(1)