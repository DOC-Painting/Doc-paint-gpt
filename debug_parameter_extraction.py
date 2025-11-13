#!/usr/bin/env python
"""
Debug script to understand parameter extraction issues.
"""

import sys
import os
import re

# Add the OpenManus directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'OpenManus'))

from app.api.conversational_chat import _extract_parameters

def debug_specific_cases():
    """Debug the specific failing cases."""
    
    print("Debugging specific failing cases...")
    print("=" * 50)
    
    # Case 1: "Click the submit form" - why is it capturing "the submit" instead of "the submit form"?
    thought1 = "Click the submit form"
    print(f"\nCase 1: '{thought1}'")
    params1 = _extract_parameters(thought1)
    print(f"Extracted target: '{params1['target']}'")
    
    # Let's debug the regex matching
    thought_lower = thought1.lower()
    print(f"Lowercased: '{thought_lower}'")
    
    # Test the specific pattern
    pattern = r'click\s+([^\.\n]+?)(?=\s*(?:and|then|with|for|$|\.))'
    match = re.search(pattern, thought_lower)
    if match:
        print(f"Pattern matched: groups={match.groups()}")
        print(f"Match group 1: '{match.group(1)}'")
        print(f"Match positions: start={match.start(1)}, end={match.end(1)}")
        print(f"Original text at positions: '{thought1[match.start(1):match.end(1)]}'")
    
    # Case 2: "Navigate to \"https://Example.com\" and click login button" - why is URL not extracted?
    thought2 = 'Navigate to "https://Example.com" and click login button'
    print(f"\nCase 2: '{thought2}'")
    params2 = _extract_parameters(thought2)
    print(f"Extracted URL: '{params2['url']}'")
    print(f"Extracted target: '{params2['target']}'")
    
    # Debug URL extraction
    thought_lower2 = thought2.lower()
    print(f"Lowercased: '{thought_lower2}'")
    
    # Test URL patterns
    url_patterns = [
        r'url ["\']([^"\']+)["\']',
        r'go to ["\']([^"\']+)["\']',
        r'navigate to ["\']([^"\']+)["\']',
        r'visit ["\']([^"\']+)["\']',
        r'open ["\']([^"\']+)["\']',
        # Unquoted URL patterns
        r'go to\s+([^\.\n]+?)(?=\s*(?:and|then|with|for|$|\.))',
        r'navigate to\s+([^\.\n]+?)(?=\s*(?:and|then|with|for|$|\.))',
        r'visit\s+([^\.\n]+?)(?=\s*(?:and|then|with|for|$|\.))',
        r'open\s+([^\.\n]+?)(?=\s*(?:and|then|with|for|$|\.))',
        r'https?://[^\s]+',
        r'www\.[^\s]+'
    ]
    
    for i, pattern in enumerate(url_patterns):
        match = re.search(pattern, thought_lower2)
        if match:
            print(f"URL pattern {i} matched: '{pattern}'")
            if match.groups():
                print(f"Match group 1: '{match.group(1)}'")
                print(f"Match positions: start={match.start(1)}, end={match.end(1)}")
                print(f"Original text at positions: '{thought2[match.start(1):match.end(1)]}'")
            else:
                print(f"Match group 0: '{match.group(0)}'")
                print(f"Match positions: start={match.start(0)}, end={match.end(0)}")
                print(f"Original text at positions: '{thought2[match.start(0):match.end(0)]}'")
            break

if __name__ == "__main__":
    debug_specific_cases()