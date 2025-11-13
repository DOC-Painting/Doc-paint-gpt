#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test data for sequential-thinking loop prevention system testing.

Contains sample thoughts, rejection scenarios, and test cases for:
- Duplicate thoughts
- Semantic duplicates
- Non-actionable thoughts
- Planning language examples
- Valid actionable thoughts
- Parameter extraction test cases
"""

from typing import Dict, List, Any, Tuple
from OpenManus.app.telemetry.sequential_thinking_metrics import RejectionReason


# Sample thoughts for duplicate detection testing
DUPLICATE_THOUGHTS = [
    "I will run web_search with query \"artificial intelligence agents\"",
    "I will run web_search with query \"artificial intelligence agents\"",  # Exact duplicate
    "I will execute web_search with query \"artificial intelligence agents\"",  # Semantic duplicate
]

# Thoughts with high semantic similarity
SEMANTIC_DUPLICATES = [
    (
        "I will search for information about machine learning algorithms",
        "I will look up details on ML algorithm implementations",
        0.85  # Expected high similarity score
    ),
    (
        "I will navigate to the website about AI research",
        "I will go to the AI research website",
        0.82  # Expected high similarity score
    ),
    (
        "I will click on the search results for neural networks",
        "I will select the neural network search results",
        0.78  # Expected moderate-high similarity
    ),
]

# Non-actionable thoughts (should be rejected)
NON_ACTIONABLE_THOUGHTS = [
    {
        "thought": "I should search for AI agents",
        "expected_reason": RejectionReason.PLANNING_LANGUAGE,
        "expected_message_contains": "planning language"
    },
    {
        "thought": "Let me think about what to search for",
        "expected_reason": RejectionReason.PLANNING_LANGUAGE,
        "expected_message_contains": "planning language"
    },
    {
        "thought": "I need to look up information",
        "expected_reason": RejectionReason.PLANNING_LANGUAGE,
        "expected_message_contains": "planning language"
    },
    {
        "thought": "Search for AI agents",  # Missing execution statement
        "expected_reason": RejectionReason.MISSING_EXECUTION,
        "expected_message_contains": "explicit execution language"
    },
    {
        "thought": "I will run something",  # Missing browser verb
        "expected_reason": RejectionReason.MISSING_BROWSER_VERB,
        "expected_message_contains": "browser action"
    },
    {
        "thought": "I will execute web_search",  # Missing parameters
        "expected_reason": RejectionReason.NOT_ACTIONABLE,
        "expected_message_contains": "concrete parameters"
    },
    {
        "thought": "I will perform click",  # Missing target
        "expected_reason": RejectionReason.NOT_ACTIONABLE,
        "expected_message_contains": "concrete parameters"
    },
    {
        "thought": "In summary, I have searched for AI agents",
        "expected_reason": RejectionReason.SUMMARY_THOUGHT,
        "expected_message_contains": "summarize"
    },
    {
        "thought": "To summarize the findings so far",
        "expected_reason": RejectionReason.SUMMARY_THOUGHT,
        "expected_message_contains": "summarize"
    },
    {
        "thought": "I will run web_search with query \"it\"",  # Vague parameter
        "expected_reason": RejectionReason.VAGUE_PARAMETERS,
        "expected_message_contains": "too vague"
    },
    {
        "thought": "I will click on \"that\"",  # Vague target
        "expected_reason": RejectionReason.VAGUE_PARAMETERS,
        "expected_message_contains": "too vague"
    },
]

# Valid actionable thoughts (should be accepted)
VALID_ACTIONABLE_THOUGHTS = [
    'I will run web_search with query "artificial intelligence agents"',
    'I will execute web_search with query "machine learning tutorials"',
    'I will perform navigate to "https://example.com"',
    'I will run click on "search button"',
    'I will execute extract_content with goal "extract main article content"',
    'I will perform youtube_search with query "AI tutorials"',
    'I will run get_youtube_transcript with url "https://youtube.com/watch?v=abc123"',
    'I will execute scroll_down with amount 500',
    'I will perform send_keys with keys "search query"',
]

# Test cases for parameter extraction
PARAMETER_EXTRACTION_TEST_CASES = [
    {
        "thought": 'I will run web_search with query "neural networks"',
        "expected_params": {
            "query": "neural networks",
            "url": None,
            "target": None,
            "action_type": "web_search"
        }
    },
    {
        "thought": 'I will execute navigate to "https://github.com"',
        "expected_params": {
            "query": None,
            "url": "https://github.com",
            "target": None,
            "action_type": "navigate"
        }
    },
    {
        "thought": 'I will perform click on "submit button"',
        "expected_params": {
            "query": None,
            "url": None,
            "target": "submit button",
            "action_type": "click"
        }
    },
    {
        "thought": 'I will run youtube_search with query "machine learning"',
        "expected_params": {
            "query": "machine learning",
            "url": None,
            "target": None,
            "action_type": "youtube_search"
        }
    },
    {
        "thought": 'Visit "http://localhost:8000" and extract content',
        "expected_params": {
            "query": None,
            "url": "http://localhost:8000",
            "target": None,
            "action_type": "extract"
        }
    },
]

# Test cases for normalization
NORMALIZATION_TEST_CASES = [
    {
        "input": "I will search for AI agents and then analyze results",
        "expected_keywords": ["search", "agents", "analyze", "results"]
    },
    {
        "input": "Let's search for: 'AI agents', then analyze (the results); maybe?",
        "expected_keywords": ["search", "agents", "analyze", "results"]
    },
    {
        "input": "I am to be or not to be that is the question",
        "expected_keywords": ["question"]  # Only words > 2 chars
    },
    {
        "input": "RUN WEB_SEARCH WITH QUERY \"TEST\"",  # Uppercase
        "expected_keywords": ["run", "web_search", "query", "test"]
    },
]

# Session patterns for action ratio testing
SESSION_PATTERNS = [
    {
        "name": "Healthy session",
        "thought_pattern": [True, True, False, True, False, True],  # True = actionable
        "expected_enforcement": False,
        "expected_action_ratio": 0.67  # 4/6
    },
    {
        "name": "Low action ratio session",
        "thought_pattern": [False, False, False, True, False, False],  # True = actionable
        "expected_enforcement": True,
        "expected_action_ratio": 0.17  # 1/6
    },
    {
        "name": "Consecutive non-actions",
        "thought_pattern": [False, False, True, False, False, True],  # True = actionable
        "expected_enforcement": True,  # Due to consecutive non-actions
        "expected_action_ratio": 0.33  # 2/6
    },
    {
        "name": "All actionable",
        "thought_pattern": [True, True, True, True, True],
        "expected_enforcement": False,
        "expected_action_ratio": 1.0
    },
    {
        "name": "All non-actionable",
        "thought_pattern": [False, False, False, False, False],
        "expected_enforcement": True,
        "expected_action_ratio": 0.0
    },
]

# Embedding test data
EMBEDDING_TEST_VECTORS = [
    {
        "name": "Identical vectors",
        "vec1": [1.0, 2.0, 3.0, 4.0, 5.0],
        "vec2": [1.0, 2.0, 3.0, 4.0, 5.0],
        "expected_similarity": 1.0
    },
    {
        "name": "Orthogonal vectors",
        "vec1": [1.0, 0.0, 0.0],
        "vec2": [0.0, 1.0, 0.0],
        "expected_similarity": 0.0
    },
    {
        "name": "Opposite vectors",
        "vec1": [1.0, 2.0, 3.0],
        "vec2": [-1.0, -2.0, -3.0],
        "expected_similarity": -1.0
    },
    {
        "name": "Similar vectors",
        "vec1": [0.9, 0.8, 0.7],
        "vec2": [0.85, 0.75, 0.65],
        "expected_similarity": 0.995  # Very high similarity
    },
]

# Browser action test cases
BROWSER_ACTION_TEST_CASES = [
    {
        "action_payload": {
            "action": "web_search",
            "query": "artificial intelligence"
        },
        "expected_translation": {
            "action": "web_search",
            "params": {"query": "artificial intelligence"}
        }
    },
    {
        "action_payload": {
            "action": "navigate",
            "url": "https://example.com"
        },
        "expected_translation": {
            "action": "go_to_url",
            "params": {"url": "https://example.com"}
        }
    },
    {
        "action_payload": {
            "action": "click",
            "index": 2
        },
        "expected_translation": {
            "action": "click_element",
            "params": {"index": 2}
        }
    },
    {
        "action_payload": {
            "action": "youtube_search",
            "query": "machine learning tutorials"
        },
        "expected_translation": {
            "action": "youtube_search",
            "params": {"query": "machine learning tutorials"}
        }
    },
]

# Sequential thinking block examples
SEQUENTIAL_THINKING_BLOCKS = [
    {
        "name": "Basic planning block",
        "block": '''```execute-sequential
        {
            "thought": "I will run web_search with query \"AI agents\"",
            "thought_number": 1,
            "total_thoughts": 3,
            "next_thought_needed": true
        }
        ```''',
        "expected_thought": "I will run web_search with query \"AI agents\"",
        "expected_thought_number": 1,
        "expected_total_thoughts": 3
    },
    {
        "name": "Complex planning block",
        "block": '''```execute-sequential-thinking
        {
            "thought": "First, I will search for background information, then analyze specific implementations",
            "thought_number": 2,
            "total_thoughts": 5,
            "next_thought_needed": true,
            "session_id": "test_session_123"
        }
        ```''',
        "expected_thought": "First, I will search for background information, then analyze specific implementations",
        "expected_thought_number": 2,
        "expected_total_thoughts": 5
    },
]

def get_test_thoughts_by_reason(reason: RejectionReason) -> List[Dict[str, Any]]:
    """Get test thoughts filtered by rejection reason."""
    return [t for t in NON_ACTIONABLE_THOUGHTS if t["expected_reason"] == reason]

def get_all_rejection_test_cases() -> List[Dict[str, Any]]:
    """Get all rejection test cases organized by reason."""
    test_cases = {}
    for reason in RejectionReason:
        test_cases[reason.value] = get_test_thoughts_by_reason(reason)
    return test_cases

def generate_session_test_data(session_count: int = 5) -> List[Dict[str, Any]]:
    """Generate realistic session test data."""
    sessions = []
    for i in range(session_count):
        session = {
            "session_id": f"test_session_{i}",
            "total_thoughts": 10 + i * 5,
            "actionable_thoughts": 6 + i * 3,
            "rejected_thoughts": 4 + i * 2,
            "embedding_cache_size": 8 + i * 4,
            "duration_minutes": 15 + i * 10,
        }
        session["action_ratio"] = session["actionable_thoughts"] / session["total_thoughts"]
        sessions.append(session)
    return sessions

if __name__ == "__main__":
    # Print summary of test data
    print("🧪 Sequential Thinking Test Data Summary")
    print(f"Duplicate thoughts: {len(DUPLICATE_THOUGHTS)}")
    print(f"Semantic duplicate pairs: {len(SEMANTIC_DUPLICATES)}")
    print(f"Non-actionable thoughts: {len(NON_ACTIONABLE_THOUGHTS)}")
    print(f"Valid actionable thoughts: {len(VALID_ACTIONABLE_THOUGHTS)}")
    print(f"Parameter extraction test cases: {len(PARAMETER_EXTRACTION_TEST_CASES)}")
    print(f"Normalization test cases: {len(NORMALIZATION_TEST_CASES)}")
    print(f"Session patterns: {len(SESSION_PATTERNS)}")
    print(f"Embedding test vectors: {len(EMBEDDING_TEST_VECTORS)}")
    print(f"Browser action test cases: {len(BROWSER_ACTION_TEST_CASES)}")
    print(f"Sequential thinking blocks: {len(SEQUENTIAL_THINKING_BLOCKS)}")
    
    # Print rejection reason breakdown
    print("\n📊 Rejection Reason Breakdown:")
    for reason in RejectionReason:
        count = len(get_test_thoughts_by_reason(reason))
        print(f"  {reason.value}: {count} test cases")