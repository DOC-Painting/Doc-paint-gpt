#!/usr/bin/env python3
"""
Test script for auto-synthesis of compliant plans.
This script tests the _auto_synthesize_compliant_plan function with various rejection scenarios.
"""

import sys
import os

# Add the OpenManus directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'OpenManus'))

from app.api.conversational_chat import _auto_synthesize_compliant_plan, _extract_parameters

def test_auto_synthesis():
    """Test the auto-synthesis function with various rejection scenarios."""
    
    test_cases = [
        {
            "description": "Planning language rejection - research intent",
            "thought": "I need to research Graphitti Agent Memory",
            "rejection_reason": "planning_language",
            "user_query": "What is Graphitti Agent Memory?",
            "expected_action": "web_search"
        },
        {
            "description": "Missing execution language - search intent",
            "thought": "Search for AI agents",
            "rejection_reason": "missing_execution",
            "user_query": "Find information about AI agents",
            "expected_action": "web_search"
        },
        {
            "description": "Missing browser verb - navigation intent",
            "thought": "Go to example.com",
            "rejection_reason": "missing_browser_verb",
            "user_query": "Navigate to example.com",
            "expected_action": "go_to_url"
        },
        {
            "description": "Vague parameters - search intent",
            "thought": "Search for it",
            "rejection_reason": "vague_parameters",
            "user_query": "Find information about artificial intelligence",
            "expected_action": "web_search"
        },
        {
            "description": "Summary thought - next action intent",
            "thought": "Summary of previous steps",
            "rejection_reason": "summary_thought",
            "user_query": "Continue research",
            "expected_action": "web_search"
        }
    ]
    
    print("🧪 Testing Auto-Synthesis Function")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['description']}")
        print(f"Input: '{test_case['thought']}'")
        print(f"Rejection Reason: {test_case['rejection_reason']}")
        
        try:
            # Test auto-synthesis
            result = _auto_synthesize_compliant_plan(
                test_case['thought'],
                test_case['rejection_reason'],
                test_case['user_query']
            )
            
            print(f"Output: '{result}'")
            
            # Basic validation
            if result and isinstance(result, str):
                # Check if it contains execution language
                has_execution = any(phrase in result.lower() for phrase in ['i will run', 'i will execute', 'i will perform'])
                # Check if it contains expected action
                has_expected_action = test_case['expected_action'] in result.lower()
                
                if has_execution and has_expected_action:
                    print("✅ PASSED - Contains execution language and expected action")
                    passed += 1
                else:
                    print(f"❌ FAILED - Missing execution language or expected action")
                    print(f"   Has execution: {has_execution}")
                    print(f"   Has expected action '{test_case['expected_action']}': {has_expected_action}")
                    failed += 1
            else:
                print("❌ FAILED - Invalid output format")
                failed += 1
                
        except Exception as e:
            print(f"❌ FAILED - Exception: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed} passed, {failed} failed")
    
    # Test parameter extraction separately
    print("\n🧪 Testing Parameter Extraction")
    print("=" * 60)
    
    param_test_cases = [
        ("I need to research Graphitti Agent Memory", "Graphitti Agent Memory", None),
        ("Search for artificial intelligence agents", "artificial intelligence agents", None),
        ("Go to https://example.com", None, "https://example.com"),
        ("Click on the search button", "search button", None),
    ]
    
    for thought, expected_query, expected_url in param_test_cases:
        params = _extract_parameters(thought)
        print(f"\nInput: '{thought}'")
        print(f"Extracted: query='{params['query']}', url='{params['url']}', target='{params['target']}'")
        
        if expected_query and params['query'] == expected_query:
            print("✅ Query extraction PASSED")
        elif expected_url and params['url'] == expected_url:
            print("✅ URL extraction PASSED")
        else:
            print("❌ Parameter extraction FAILED")
    
    return passed, failed

if __name__ == "__main__":
    passed, failed = test_auto_synthesis()
    sys.exit(1 if failed > 0 else 0)