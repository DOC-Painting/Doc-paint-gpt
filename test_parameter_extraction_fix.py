#!/usr/bin/env python
"""
Test script to verify parameter extraction fixes work correctly.
This tests the two specific issues mentioned:
1. Case sensitivity preservation
2. Unquoted target parsing
"""

import sys
import os

# Add the OpenManus directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'OpenManus'))

from app.api.conversational_chat import _extract_parameters

def test_case_sensitivity():
    """Test that parameter extraction preserves original casing."""
    print("Testing case sensitivity preservation...")
    
    test_cases = [
        ('I will search for "Artificial Intelligence"', 'Artificial Intelligence'),
        ('Run web_search with query "Machine Learning"', 'Machine Learning'),
        ('Look up "Neural Networks"', 'Neural Networks'),
        ('Find "Deep Learning Models"', 'Deep Learning Models'),
        ('Search "Transformers Architecture"', 'Transformers Architecture'),
    ]
    
    all_passed = True
    for thought, expected_query in test_cases:
        params = _extract_parameters(thought)
        extracted_query = params['query']
        
        if extracted_query == expected_query:
            print(f"✓ PASS: '{thought}' -> '{extracted_query}'")
        else:
            print(f"✗ FAIL: '{thought}' -> '{extracted_query}' (expected: '{expected_query}')")
            all_passed = False
    
    return all_passed

def test_unquoted_targets():
    """Test that unquoted targets are properly extracted."""
    print("\nTesting unquoted target parsing...")
    
    test_cases = [
        ('Click on search button', 'search button'),
        ('Click search button', 'search button'),
        ('Target login link', 'login link'),
        ('Extract content from page', 'content from page'),
        ('Navigate to home page', 'home page'),
        ('Click on the search button', 'the search button'),
        ('Click the submit form', 'the submit form'),
    ]
    
    all_passed = True
    for thought, expected_target in test_cases:
        params = _extract_parameters(thought)
        extracted_target = params['target']
        
        if extracted_target == expected_target:
            print(f"✓ PASS: '{thought}' -> '{extracted_target}'")
        else:
            print(f"✗ FAIL: '{thought}' -> '{extracted_target}' (expected: '{expected_target}')")
            all_passed = False
    
    return all_passed

def test_mixed_quoted_unquoted():
    """Test mixed quoted and unquoted patterns."""
    print("\nTesting mixed quoted and unquoted patterns...")
    
    test_cases = [
        ('I will run web_search with query "AI Agents" and then click on results', 'AI Agents', 'results'),
        ('Navigate to "https://Example.com" and click login button', 'https://Example.com', 'login button'),
    ]
    
    all_passed = True
    for thought, expected_query, expected_target in test_cases:
        params = _extract_parameters(thought)
        extracted_query = params['query']
        extracted_target = params['target']
        
        # For the second test case, the URL should be in the 'url' field, not 'query'
        if 'Navigate to' in thought:
            extracted_url = params['url']
            url_ok = extracted_url == expected_query  # expected_query is actually the URL in this case
            target_ok = extracted_target == expected_target
            
            if url_ok and target_ok:
                print(f"✓ PASS: '{thought}' -> url:'{extracted_url}', target:'{extracted_target}'")
            else:
                print(f"✗ FAIL: '{thought}' -> url:'{extracted_url}' (expected:'{expected_query}'), target:'{extracted_target}' (expected:'{expected_target}')")
                all_passed = False
        else:
            query_ok = extracted_query == expected_query
            target_ok = extracted_target == expected_target
            
            if query_ok and target_ok:
                print(f"✓ PASS: '{thought}' -> query:'{extracted_query}', target:'{extracted_target}'")
            else:
                print(f"✗ FAIL: '{thought}' -> query:'{extracted_query}' (expected:'{expected_query}'), target:'{extracted_target}' (expected:'{expected_target}')")
                all_passed = False
    
    return all_passed

def main():
    """Run all tests."""
    print("Testing parameter extraction fixes...")
    print("=" * 50)
    
    test1_passed = test_case_sensitivity()
    test2_passed = test_unquoted_targets()
    test3_passed = test_mixed_quoted_unquoted()
    
    print("\n" + "=" * 50)
    print("TEST SUMMARY:")
    print(f"Case sensitivity preservation: {'PASS' if test1_passed else 'FAIL'}")
    print(f"Unquoted target parsing: {'PASS' if test2_passed else 'FAIL'}")
    print(f"Mixed quoted/unquoted patterns: {'PASS' if test3_passed else 'FAIL'}")
    
    if test1_passed and test2_passed and test3_passed:
        print("\n🎉 ALL TESTS PASSED! Parameter extraction fixes are working correctly.")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED! Parameter extraction needs more work.")
        return 1

if __name__ == "__main__":
    sys.exit(main())