#!/usr/bin/env python
"""
Comprehensive test for all browser action parameter extraction.
Tests all the browser actions that browser-use allows.
"""

import sys
import os

# Add the OpenManus directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'OpenManus'))

from app.api.conversational_chat import _extract_parameters

def test_all_browser_actions():
    """Test parameter extraction for all browser actions."""
    print("Testing comprehensive browser action parameter extraction...")
    print("=" * 60)
    
    test_cases = [
        # Web search actions
        ('I will run web_search with query "artificial intelligence"', {
            'action_type': 'web_search',
            'query': 'artificial intelligence'
        }),
        ('Search for "machine learning algorithms"', {
            'action_type': 'search',
            'query': 'machine learning algorithms'
        }),
        
        # YouTube search actions
        ('I will run youtube_search with query "neural networks tutorial"', {
            'action_type': 'youtube_search',
            'query': 'neural networks tutorial'
        }),
        
        # Navigation actions
        ('Navigate to "https://example.com"', {
            'action_type': 'navigate',
            'url': 'https://example.com'
        }),
        ('Go to www.google.com', {
            'action_type': 'go_to_url',
            'url': 'www.google.com'
        }),
        ('Visit the homepage', {
            'action_type': 'visit',
            'url': 'the homepage'
        }),
        
        # Click actions
        ('Click on "search button"', {
            'action_type': 'click',
            'target': 'search button'
        }),
        ('Click the login link', {
            'action_type': 'click',
            'target': 'the login link'
        }),
        ('Click on index 2', {
            'action_type': 'click',
            'index': 2
        }),
        
        # Extract actions
        ('Extract content from the page', {
            'action_type': 'extract',
            'target': 'content from the page'
        }),
        ('Extract content with goal "get all headings"', {
            'action_type': 'extract',
            'goal': 'get all headings'
        }),
        
        # Send keys actions
        ('Send keys "username"', {
            'action_type': 'send_keys',
            'keys': 'username'
        }),
        ('Type "password123"', {
            'action_type': 'send_keys',
            'keys': 'password123'
        }),
        
        # JavaScript execution
        ('Execute js "document.title"', {
            'action_type': 'execute_js',
            'js_code': 'document.title'
        }),
        ('Run JavaScript "alert(\'hello\')"', {
            'action_type': 'execute_js',
            'js_code': 'alert(\'hello\')'
        }),
        
        # Scroll actions
        ('Scroll down', {
            'action_type': 'scroll',
            'direction': 'down'
        }),
        ('Scroll up 300 pixels', {
            'action_type': 'scroll',
            'direction': 'up',
            'amount': 300
        }),
        
        # YouTube transcript
        ('Get YouTube transcript for video', {
            'action_type': 'get_youtube_transcript'
        }),
        
        # Mixed actions with multiple parameters
        ('I will run web_search with query "AI agents" and then click on results', {
            'action_type': 'web_search',
            'query': 'AI agents',
            'target': 'results'
        }),
    ]
    
    all_passed = True
    
    for thought, expected_params in test_cases:
        print(f"\nTesting: '{thought}'")
        params = _extract_parameters(thought)
        
        case_passed = True
        for key, expected_value in expected_params.items():
            actual_value = params.get(key)
            
            if actual_value == expected_value:
                print(f"  ✓ {key}: '{actual_value}'")
            else:
                print(f"  ✗ {key}: '{actual_value}' (expected: '{expected_value}')")
                case_passed = False
                all_passed = False
        
        if case_passed:
            print("  ✅ PASS")
        else:
            print("  ❌ FAIL")
    
    print("\n" + "=" * 60)
    print("COMPREHENSIVE TEST SUMMARY:")
    print(f"Overall result: {'ALL TESTS PASSED! 🎉' if all_passed else 'SOME TESTS FAILED! ❌'}")
    
    return all_passed

def test_case_sensitivity_comprehensive():
    """Test case sensitivity preservation across all action types."""
    print("\n" + "=" * 60)
    print("Testing case sensitivity preservation...")
    
    test_cases = [
        ('Search for "Artificial Intelligence"', 'Artificial Intelligence', 'query'),
        ('Click on "Search Button"', 'Search Button', 'target'),
        ('Navigate to "https://Example.COM"', 'https://Example.COM', 'url'),
        ('Send keys "UserName"', 'UserName', 'keys'),
        ('Execute js "Document.Title"', 'Document.Title', 'js_code'),
        ('Extract with goal "Main Content"', 'Main Content', 'goal'),
    ]
    
    all_passed = True
    
    for thought, expected_value, param_key in test_cases:
        params = _extract_parameters(thought)
        actual_value = params.get(param_key)
        
        if actual_value == expected_value:
            print(f"✓ PASS: '{thought}' -> {param_key}:'{actual_value}'")
        else:
            print(f"✗ FAIL: '{thought}' -> {param_key}:'{actual_value}' (expected:'{expected_value}')")
            all_passed = False
    
    return all_passed

def main():
    """Run all comprehensive tests."""
    print("COMPREHENSIVE BROWSER ACTION PARAMETER EXTRACTION TESTS")
    print("=" * 60)
    
    test1_passed = test_all_browser_actions()
    test2_passed = test_case_sensitivity_comprehensive()
    
    print("\n" + "=" * 60)
    print("FINAL SUMMARY:")
    print(f"All browser actions: {'PASS' if test1_passed else 'FAIL'}")
    print(f"Case sensitivity: {'PASS' if test2_passed else 'FAIL'}")
    
    if test1_passed and test2_passed:
        print("\n🎉 ALL COMPREHENSIVE TESTS PASSED!")
        print("Parameter extraction now handles all browser actions with proper case sensitivity.")
        return 0
    else:
        print("\n❌ SOME COMPREHENSIVE TESTS FAILED!")
        return 1

if __name__ == "__main__":
    sys.exit(main())