#!/usr/bin/env python
"""
Test to verify the original two parameter extraction test failures are fixed:
1. Case sensitivity preservation
2. Unquoted target parsing
"""

import sys
import os

# Add the OpenManus directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'OpenManus'))

from app.api.conversational_chat import _extract_parameters

def test_case_sensitivity_fix():
    """Test that the case sensitivity issue is fixed."""
    print("Testing case sensitivity preservation fix...")
    
    # Test cases from the original test failures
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

def test_unquoted_target_fix():
    """Test that unquoted target parsing is fixed."""
    print("\nTesting unquoted target parsing fix...")
    
    # Test cases for unquoted targets
    test_cases = [
        ('Click on search button', 'search button'),
        ('Click search button', 'search button'),
        ('Target login link', 'login link'),
        ('Extract content from page', 'content from page'),
        ('Navigate to home page', 'home page'),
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

def main():
    """Run the specific tests for the original failures."""
    print("VERIFYING ORIGINAL PARAMETER EXTRACTION TEST FAILURES ARE FIXED")
    print("=" * 60)
    
    test1_passed = test_case_sensitivity_fix()
    test2_passed = test_unquoted_target_fix()
    
    print("\n" + "=" * 60)
    print("ORIGINAL FAILURES TEST SUMMARY:")
    print(f"Case sensitivity preservation: {'PASS' if test1_passed else 'FAIL'}")
    print(f"Unquoted target parsing: {'PASS' if test2_passed else 'FAIL'}")
    
    if test1_passed and test2_passed:
        print("\n✅ SUCCESS: Both original parameter extraction test failures are now fixed!")
        print("   - Case sensitivity is preserved in extracted parameters")
        print("   - Unquoted targets are properly parsed")
        return 0
    else:
        print("\n❌ FAILURE: Some original test failures are not fixed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())