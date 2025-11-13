#!/usr/bin/env python3
"""
Simple test for research intent detection and auto-synthesis logic.
This is a standalone test that doesn't import the full OpenManus modules.
"""

import re
from typing import Dict, Optional, List, Any

# Copy the functions directly for testing
def _detect_research_intent(message: str) -> bool:
    """
    Detect if user message is a research query that requires sequential thinking.
    Returns True if research intent is detected, False otherwise.
    """
    _RESEARCH_INTENT_PATTERNS = [
        r'\b(research|explore|find|search|investigate|look up|information about|discover|learn about)\b',
        r'\b(jobs?|careers?|opportunities?|companies?|salary|salaries|market|industry)\b',
        r'\b(latest|current|recent|new|trends?|breakthroughs?|updates?|news)\b',
        r'\b(what|how|why|when|where)\b.*\b(is|are|was|were|can|should|do|does)\b',
        r'\b(compare|difference|versus|vs|best|top|review|analysis)\b',
        r'\b(guide|tutorial|how to|steps?|process|method)\b'
    ]
    
    message_lower = message.lower()
    return any(re.search(pattern, message_lower, re.IGNORECASE) for pattern in _RESEARCH_INTENT_PATTERNS)

def _auto_extract_parameters_from_query(message: str) -> Dict[str, Optional[str]]:
    """
    Auto-extract search parameters from user research query.
    Returns dict with query, location, and topic parameters.
    """
    params = {
        'query': None,
        'location': None,
        'topic': None
    }
    
    message_lower = message.lower()
    
    # Extract location patterns (common in job searches)
    location_patterns = [
        r'\b(?:in|near|around|close to)\s+([A-Za-z\s]+(?:,\s*[A-Z]{2})?)',  # "in Boston MA" or "near New York"
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b(?=.*\b(jobs?|careers?|opportunities?)\b)',  # City name before job keywords
    ]
    
    for pattern in location_patterns:
        match = re.search(pattern, message)
        if match:
            params['location'] = match.group(1).strip()
            break
    
    # Extract main topic/query
    # Remove common question words and phrases
    query = message
    query = re.sub(r'^(can you|could you|please|help me|i want to|i need to)\s+', '', query, flags=re.IGNORECASE)
    query = re.sub(r'\b(explore|research|find|search for|look for|investigate)\b', '', query, flags=re.IGNORECASE)
    query = query.strip()
    
    if query:
        params['query'] = query
    
    # Determine topic category
    if any(word in message_lower for word in ['job', 'career', 'opportunity', 'salary']):
        params['topic'] = 'jobs'
    elif any(word in message_lower for word in ['news', 'trends', 'breakthrough', 'latest']):
        params['topic'] = 'news'
    elif any(word in message_lower for word in ['tutorial', 'guide', 'how to', 'learn']):
        params['topic'] = 'tutorial'
    else:
        params['topic'] = 'general_research'
    
    return params

def _auto_synthesize_research_plan(message: str, extracted_params: Dict[str, Optional[str]]) -> str:
    """
    Auto-synthesize a compliant research plan from user query.
    Returns a compliant thought with explicit execution language.
    """
    query = extracted_params.get('query', message)
    location = extracted_params.get('location')
    topic = extracted_params.get('topic', 'general_research')
    
    # Build specific search query
    search_query = query
    if location and location.lower() not in query.lower():
        search_query = f"{query} {location}"
    
    # Clean up the query
    search_query = re.sub(r'\s+', ' ', search_query).strip()
    
    # Create compliant thought based on topic
    if topic == 'jobs':
        return f"I will run web_search with query '{search_query}'"
    elif topic == 'news':
        return f"I will run web_search with query '{search_query} 2024 latest'"
    elif topic == 'tutorial':
        return f"I will run youtube_search with query '{search_query}'"
    else:
        return f"I will run web_search with query '{search_query}'"

def _is_actionable_thought(thought: str, session_id: Optional[str] = None) -> tuple[bool, str, Optional[str]]:
    """
    Enhanced validation for actionable thoughts with parameter extraction and validation.
    Returns (is_actionable, reason, rejection_reason) tuple where rejection_reason maps to progressive assistance templates.
    """
    thought_lower = thought.lower()
    
    # Check for planning phrases (reject if found)
    _PLANNING_PHRASES = {
        'i should', 'i need to', 'let me', 'i would', 'i might', 'i could', 'i am going to',
        'i plan to', 'i intend to', 'i want to', 'i would like to', 'i am thinking of', 'i am considering',
        'maybe i', 'perhaps i', 'possibly i', 'i guess i', 'i suppose i'
    }
    
    for phrase in _PLANNING_PHRASES:
        if phrase in thought_lower:
            rejection_reason = "planning_language"
            reason = f"thought contains planning language ('{phrase}') - use direct action statements like 'I will run web_search with query X'"
            return False, reason, rejection_reason
    
    # Check for explicit execution statements
    _EXECUTION_STATEMENTS = {
        'run', 'execute', 'perform', 'call', 'invoke', 'trigger', 'launch', 'start', 'use the',
        'i will run', 'i will execute', 'i will perform', 'i will call', 'i will invoke'
    }
    
    has_execution_statement = any(stmt in thought_lower for stmt in _EXECUTION_STATEMENTS)
    if not has_execution_statement:
        rejection_reason = "missing_execution"
        reason = "thought must include explicit execution language (e.g., 'run', 'execute', 'perform', 'call')"
        return False, reason, rejection_reason
    
    # Check for browser verbs
    _BROWSER_VERBS = {
        'search', 'click', 'extract', 'navigate', 'go_to_url', 'goto', 'scroll', 'web_search', 'youtube_search',
        'send_keys', 'execute_js', 'get_youtube_transcript', 'extract_content'
    }
    
    has_browser_verb = any(verb in thought_lower for verb in _BROWSER_VERBS)
    if not has_browser_verb:
        rejection_reason = "missing_browser_verb"
        reason = "thought must specify a browser action (search, click, extract, navigate, etc.)"
        return False, reason, rejection_reason
    
    # Extract and validate parameters
    def _extract_parameters(thought: str) -> Dict[str, Optional[str]]:
        thought_lower = thought.lower()
        params = {
            'query': None,
            'url': None,
            'target': None,
            'action_type': None
        }
        
        # Extract query patterns
        query_patterns = [
            r'search for ["\']([^"\']+)["\']',
            r'query ["\']([^"\']+)["\']',
            r'search ["\']([^"\']+)["\']',
            r'with query ["\']([^"\']+)["\']',
            r'for ["\']([^"\']+)["\']',
        ]
        
        for pattern in query_patterns:
            match = re.search(pattern, thought_lower)
            if match:
                start_pos = match.start(1)
                end_pos = match.end(1)
                params['query'] = thought[start_pos:end_pos].strip()
                break
        
        # Extract URL patterns
        url_patterns = [
            r'url ["\']([^"\']+)["\']',
            r'go to ["\']([^"\']+)["\']',
            r'navigate to ["\']([^"\']+)["\']',
        ]
        
        for pattern in url_patterns:
            match = re.search(pattern, thought_lower)
            if match:
                start_pos = match.start(1)
                end_pos = match.end(1)
                params['url'] = thought[start_pos:end_pos].strip()
                break
        
        # Determine action type
        for verb in _BROWSER_VERBS:
            if verb in thought_lower:
                params['action_type'] = verb
                break
        
        return params
    
    params = _extract_parameters(thought)
    
    # Check for concrete parameters
    has_concrete_param = any(params[key] for key in ['query', 'url', 'target'])
    if not has_concrete_param:
        rejection_reason = "vague_parameters"
        reason = "thought must specify concrete parameters (query, URL, or target) - avoid vague terms like 'it', 'something', 'the results'"
        return False, reason, rejection_reason
    
    # Check for concrete next steps (not just summaries)
    summary_indicators = ['summary', 'conclusion', 'overview', 'recap', 'so far', 'in summary', 'to summarize']
    is_summary = any(indicator in thought_lower for indicator in summary_indicators)
    
    if is_summary:
        rejection_reason = "summary_thought"
        reason = "thought must propose the exact next step, not summarize previous actions"
        return False, reason, rejection_reason
    
    return True, "valid actionable thought with concrete parameters", None

def test_research_intent_detection():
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

def test_parameter_extraction():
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

def test_auto_synthesis():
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

def test_actionable_thought_validation():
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

def test_integration_flow():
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
    
    print("✅ PASS: Integration flow test completed successfully")
    return True

def main():
    """Run all tests."""
    print("🧪 Testing Manus Research Intent Fix Implementation")
    print("=" * 60)
    
    # Run all test suites
    tests = [
        ("Research Intent Detection", test_research_intent_detection),
        ("Parameter Extraction", test_parameter_extraction),
        ("Auto-Synthesis", test_auto_synthesis),
        ("Actionable Thought Validation", test_actionable_thought_validation),
        ("Integration Flow", test_integration_flow),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ ERROR in {test_name}: {e}")
            import traceback
            traceback.print_exc()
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
    exit_code = main()
    exit(exit_code)