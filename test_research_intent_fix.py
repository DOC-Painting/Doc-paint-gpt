#!/usr/bin/env python3
"""
Test script to validate the research intent detection and auto-synthesis fixes
for the Manus conversational chat system.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from OpenManus.app.api.conversational_chat import (
    _detect_research_intent,
    _auto_extract_parameters_from_query,
    _auto_synthesize_research_plan,
    _is_actionable_thought,
    _track_rejection_pattern,
    _generate_progressive_guidance
)

async def test_research_intent_detection():
    """Test research intent detection with various query types."""
    print("=" * 60)
    print("TESTING RESEARCH INTENT DETECTION")
    print("=" * 60)
    
    test_cases = [
        # Job search queries
        ("can you explore jobs for accounting and finance around boston ma", True, "jobs"),
        ("find software engineering positions in san francisco", True, "jobs"),
        ("research data scientist opportunities", True, "jobs"),
        
        # Informational queries
        ("what is the capital of france", True, "general_research"),
        ("how does photosynthesis work", True, "tutorial"),
        ("why is the sky blue", True, "general_research"),
        
        # News/trends queries
        ("latest ai breakthroughs 2024", True, "news"),
        ("current trends in machine learning", True, "news"),
        
        # Tutorial queries
        ("how to learn python programming", True, "tutorial"),
        ("guide to building web applications", True, "tutorial"),
        
        # Comparison queries
        ("compare react vs vue", True, "general_research"),
        ("difference between sql and nosql", True, "general_research"),
        
        # Non-research queries (should return False)
        ("hello how are you", False, None),
        ("thank you for your help", False, None),
        ("goodbye", False, None),
        ("what's your name", False, None),
    ]
    
    passed = 0
    total = len(test_cases)
    
    for query, expected_intent, expected_topic in test_cases:
        detected = _detect_research_intent(query)
        params = _auto_extract_parameters_from_query(query)
        topic = params.get('topic')
        
        status = "✅ PASS" if detected == expected_intent and (not expected_intent or topic == expected_topic) else "❌ FAIL"
        print(f"{status} Query: '{query}'")
        print(f"   Detected: {detected}, Topic: {topic}")
        if detected != expected_intent or (expected_intent and topic != expected_topic):
            print(f"   Expected: intent={expected_intent}, topic={expected_topic}")
        print()
        
        if detected == expected_intent and (not expected_intent or topic == expected_topic):
            passed += 1
    
    print(f"Research Intent Detection: {passed}/{total} tests passed")
    return passed == total

async def test_parameter_extraction():
    """Test parameter extraction from research queries."""
    print("=" * 60)
    print("TESTING PARAMETER EXTRACTION")
    print("=" * 60)
    
    test_cases = [
        (
            "can you explore jobs for accounting and finance around boston ma",
            {"query": "jobs for accounting and finance around boston ma", "location": "Boston ma", "topic": "jobs"}
        ),
        (
            "find software engineering positions in san francisco",
            {"query": "software engineering positions in san francisco", "location": "san francisco", "topic": "jobs"}
        ),
        (
            "research latest ai trends",
            {"query": "latest ai trends", "location": None, "topic": "news"}
        ),
        (
            "how to learn python programming",
            {"query": "python programming", "location": None, "topic": "tutorial"}
        ),
    ]
    
    passed = 0
    total = len(test_cases)
    
    for query, expected in test_cases:
        params = _auto_extract_parameters_from_query(query)
        
        status = "✅ PASS" if params == expected else "❌ FAIL"
        print(f"{status} Query: '{query}'")
        print(f"   Extracted: {params}")
        print(f"   Expected:  {expected}")
        print()
        
        if params == expected:
            passed += 1
    
    print(f"Parameter Extraction: {passed}/{total} tests passed")
    return passed == total

async def test_auto_synthesis():
    """Test auto-synthesis of compliant research plans."""
    print("=" * 60)
    print("TESTING AUTO-SYNTHESIS")
    print("=" * 60)
    
    test_cases = [
        (
            "can you explore jobs for accounting and finance around boston ma",
            "I will run web_search with query 'jobs for accounting and finance around boston ma Boston ma'"
        ),
        (
            "find software engineering positions in san francisco",
            "I will run web_search with query 'software engineering positions in san francisco san francisco'"
        ),
        (
            "research latest ai trends",
            "I will run web_search with query 'latest ai trends 2024 latest'"
        ),
        (
            "how to learn python programming",
            "I will run youtube_search with query 'python programming'"
        ),
    ]
    
    passed = 0
    total = len(test_cases)
    
    for query, expected_plan in test_cases:
        params = _auto_extract_parameters_from_query(query)
        synthesized = _auto_synthesize_research_plan(query, params)
        
        status = "✅ PASS" if synthesized == expected_plan else "❌ FAIL"
        print(f"{status} Query: '{query}'")
        print(f"   Synthesized: '{synthesized}'")
        print(f"   Expected:    '{expected_plan}'")
        print()
        
        if synthesized == expected_plan:
            passed += 1
    
    print(f"Auto-Synthesis: {passed}/{total} tests passed")
    return passed == total

async def test_actionable_thought_validation():
    """Test actionable thought validation with progressive assistance."""
    print("=" * 60)
    print("TESTING ACTIONABLE THOUGHT VALIDATION")
    print("=" * 60)
    
    session_id = "test_session_123"
    
    test_cases = [
        # Should be accepted
        ("I will run web_search with query 'accounting jobs Boston'", True, None),
        ("I will execute go_to_url with url 'https://example.com'", True, None),
        ("I will perform click_element on 'search button'", True, None),
        
        # Should be rejected - planning language
        ("I should search for information", False, "planning_language"),
        ("I need to research this topic", False, "planning_language"),
        ("Let me look up some data", False, "planning_language"),
        
        # Should be rejected - missing execution
        ("Search for jobs", False, "missing_execution"),
        ("Go to website", False, "missing_execution"),
        
        # Should be rejected - vague parameters
        ("I will run web_search with query 'it'", False, "vague_parameters"),
        ("I will execute go_to_url with url 'something'", False, "vague_parameters"),
    ]
    
    passed = 0
    total = len(test_cases)
    
    for thought, expected_actionable, expected_rejection in test_cases:
        is_actionable, reason, rejection_reason = _is_actionable_thought(thought, session_id)
        
        status = "✅ PASS" if is_actionable == expected_actionable and rejection_reason == expected_rejection else "❌ FAIL"
        print(f"{status} Thought: '{thought}'")
        print(f"   Actionable: {is_actionable}, Rejection: {rejection_reason}")
        print(f"   Reason: {reason}")
        print()
        
        if is_actionable == expected_actionable and rejection_reason == expected_rejection:
            passed += 1
    
    print(f"Actionable Thought Validation: {passed}/{total} tests passed")
    return passed == total

async def test_progressive_assistance():
    """Test progressive assistance escalation."""
    print("=" * 60)
    print("TESTING PROGRESSIVE ASSISTANCE")
    print("=" * 60)
    
    session_id = "test_session_progressive"
    
    # Simulate multiple rejections to test escalation
    rejection_reason = "planning_language"
    
    print("Simulating 3 consecutive rejections...")
    for i in range(3):
        pattern_data = _track_rejection_pattern(session_id, rejection_reason)
        guidance = _generate_progressive_guidance(session_id, rejection_reason)
        
        print(f"Rejection #{i+1}:")
        print(f"   Count: {pattern_data['count']}")
        print(f"   Escalation Level: {pattern_data['escalation_level']}")
        print(f"   Guidance: {guidance[:100]}...")
        print()
        
        # Check if auto-synthesis should trigger (level 2)
        if pattern_data['escalation_level'] >= 2:
            print("✅ Auto-synthesis should trigger at this level")
        else:
            print("❌ Auto-synthesis not yet triggered")
    
    # Test that guidance becomes more specific with each level
    print("\nTesting guidance progression:")
    for level in range(3):
        # Manually set escalation level for testing
        if session_id in _REJECTION_PATTERN_TRACKING:
            _REJECTION_PATTERN_TRACKING[session_id][rejection_reason]['escalation_level'] = level
        
        guidance = _generate_progressive_guidance(session_id, rejection_reason)
        print(f"Level {level}: {guidance[:80]}...")
    
    return True

async def test_integration_flow():
    """Test the complete integration flow with a realistic scenario."""
    print("=" * 60)
    print("TESTING INTEGRATION FLOW")
    print("=" * 60)
    
    # Simulate the failing query from the original issue
    user_query = "can you explore jobs for accounting and finance around boston ma"
    
    print(f"User Query: '{user_query}'")
    
    # Step 1: Detect research intent
    research_detected = _detect_research_intent(user_query)
    print(f"Research Intent Detected: {research_detected}")
    
    if not research_detected:
        print("❌ FAIL: Research intent not detected")
        return False
    
    # Step 2: Extract parameters
    params = _auto_extract_parameters_from_query(user_query)
    print(f"Extracted Parameters: {params}")
    
    # Step 3: Auto-synthesize plan
    synthesized_plan = _auto_synthesize_research_plan(user_query, params)
    print(f"Auto-Synthesized Plan: '{synthesized_plan}'")
    
    # Step 4: Validate the synthesized plan is actionable
    is_actionable, reason, rejection_reason = _is_actionable_thought(synthesized_plan)
    print(f"Plan Actionable: {is_actionable}")
    print(f"Rejection Reason: {rejection_reason}")
    
    if not is_actionable:
        print("❌ FAIL: Auto-synthesized plan is not actionable")
        return False
    
    # Step 5: Simulate what happens if LLM generates non-compliant thought
    non_compliant_thought = "I need to research accounting jobs in Boston"
    print(f"\nSimulating non-compliant thought: '{non_compliant_thought}'")
    
    is_actionable, reason, rejection_reason = _is_actionable_thought(non_compliant_thought)
    print(f"Non-compliant thought actionable: {is_actionable}")
    print(f"Rejection reason: {rejection_reason}")
    
    if is_actionable:
        print("❌ FAIL: Non-compliant thought should have been rejected")
        return False
    
    # Step 6: Track rejection and check if auto-synthesis triggers
    session_id = "integration_test_session"
    pattern_data = _track_rejection_pattern(session_id, rejection_reason)
    print(f"After 1 rejection - Escalation level: {pattern_data['escalation_level']}")
    
    # Simulate second rejection
    pattern_data = _track_rejection_pattern(session_id, rejection_reason)
    print(f"After 2 rejections - Escalation level: {pattern_data['escalation_level']}")
    
    # Check if auto-synthesis should trigger
    should_auto_synthesize = pattern_data['escalation_level'] >= 2
    print(f"Auto-synthesis should trigger: {should_auto_synthesize}")
    
    if not should_auto_synthesize:
        print("❌ FAIL: Auto-synthesis should trigger after 2 rejections")
        return False
    
    print("✅ PASS: Integration flow test completed successfully")
    return True

async def main():
    """Run all tests."""
    print("🧪 Testing Manus Research Intent Fix Implementation")
    print("=" * 60)
    
    # Run all test suites
    tests = [
        ("Research Intent Detection", test_research_intent_detection),
        ("Parameter Extraction", test_parameter_extraction),
        ("Auto-Synthesis", test_auto_synthesis),
        ("Actionable Thought Validation", test_actionable_thought_validation),
        ("Progressive Assistance", test_progressive_assistance),
        ("Integration Flow", test_integration_flow),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ ERROR in {test_name}: {e}")
            results.append((test_name, False))
        print("\n")
    
    # Summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} test suites passed")
    
    if passed == total:
        print("\n🎉 All tests passed! The research intent fix is working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test suite(s) failed. Please review the implementation.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)