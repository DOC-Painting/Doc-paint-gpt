"""
Conversational Chat Router - Natural chat with real-time tool access.
No structured workflow - just chat with terminal/browser capabilities.
"""
from dataclasses import asdict
from enum import Enum
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, AsyncGenerator, Set, Tuple
from collections import defaultdict
import json
from datetime import datetime
import re
import numpy as np
import httpx

from app.logger import logger
from app.config import config
from app.exploration_tracker import get_exploration_tracker
from app.serp_parser import get_serp_parser
from app.evidence_collector import get_evidence_collector
from app.evidence_normalizer import get_evidence_normalizer
from app.evidence_store import get_evidence_store
from app.synthesis_guard import get_synthesis_guard
from app.citation_engine import get_citation_engine
from app.telemetry.trace import (
    HEADER_NAME as TRACE_HEADER_NAME,
    generate_trace_id,
)
from app.telemetry.sequential_thinking_metrics import (
    ThoughtValidationTimer,
    RejectionReason,
    ThoughtValidationResult,
    log_thought_validation_metric,
    log_embedding_generation_metric
)


def _sanitize_enums(obj: Any) -> Any:
    """Recursively convert Enum instances to their underlying values."""
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, dict):
        return {key: _sanitize_enums(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_enums(item) for item in obj]
    if isinstance(obj, tuple):
        return tuple(_sanitize_enums(item) for item in obj)
    return obj


_TOOL_BLOCK_PATTERN = re.compile(r"```execute(?:-[^\n]*)?[\s\S]*?```", re.IGNORECASE)
_TOOL_START_PATTERN = re.compile(r"```execute(?:-[^\n`]*)?", re.IGNORECASE)

# Sequential thinking normalization patterns
_STOP_WORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were',
    'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might',
    'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'my', 'your', 'his',
    'her', 'its', 'our', 'their', 'me', 'him', 'us', 'them'
}

# Enhanced browser verbs with explicit execution language
_BROWSER_VERBS = {
    'search', 'click', 'extract', 'navigate', 'go_to_url', 'goto', 'scroll', 'web_search', 'youtube_search',
    'send_keys', 'execute_js', 'get_youtube_transcript', 'extract_content'
}

# Explicit execution statements that indicate actual tool usage
_EXECUTION_STATEMENTS = {
    'run', 'execute', 'perform', 'call', 'invoke', 'trigger', 'launch', 'start', 'use the',
    'i will run', 'i will execute', 'i will perform', 'i will call', 'i will invoke'
}

# Planning phrases to reject (must NOT contain these)
# Note: "i will" is excluded here because it's used in execution statements like "i will run"
_PLANNING_PHRASES = {
    'i should', 'i need to', 'let me', 'i would', 'i might', 'i could', 'i am going to',
    'i plan to', 'i intend to', 'i want to', 'i would like to', 'i am thinking of', 'i am considering',
    'maybe i', 'perhaps i', 'possibly i', 'i guess i', 'i suppose i'
}

# Vague parameter indicators that should be rejected
_VAGUE_PARAMETERS = {
    'look it up', 'search for it', 'find information', 'get details', 'check the site',
    'browse around', 'explore further', 'investigate more', 'look into it', 'research this'
}

# Session-based tool action tracking with progressive assistance
_session_tool_tracking: Dict[str, Dict[str, Any]] = {}

# Research intent detection patterns
_RESEARCH_INTENT_PATTERNS = [
    r'\b(research|explore|find|search|investigate|look up|information about|discover|learn about|check)\b',
    r'\b(jobs?|careers?|opportunities?|companies?|salary|salaries|market|industry|positions?|roles?|openings?|hire|hiring)\b',
    r'\b(latest|current|recent|new|trends?|breakthroughs?|updates?|news|what\'s new)\b',
    r'\b(what|how|why|when|where)\b.*\b(is|are|was|were|can|should|do|does|work|happen|occur|mean|function|operate)\b',
    r'\b(compare|difference|versus|vs|best|top|review|analysis|pros and cons)\b',
    r'\b(guide|tutorial|how to|steps?|process|method|learn|teach|explain)\b'
]

# Non-research patterns (negative filters) - must match entire message
_NON_RESEARCH_PATTERNS = [
    r'^\s*(hello|hi|hey|good morning|good afternoon|good evening)\s*$',
    r'^\s*(thank|thanks|thank you|appreciate it|appreciate you)\b',
    r'^\s*(goodbye|bye|see you|talk to you later|catch you later)\s*$',
    r'^\s*(how are you|what\'s up|how\'s it going|how are you doing)\s*$',
    r'^\s*(what is your|what\'s your|tell me about yourself|who are you)\s*$'
]

def _detect_research_intent(message: str) -> bool:
    """
    Detect if user message is a research query that requires sequential thinking.
    Returns True if research intent is detected, False otherwise.
    """
    message_lower = message.lower()
    message_stripped = message.strip()
    
    # First check if it's a non-research greeting/conversation (exact match)
    for pattern in _NON_RESEARCH_PATTERNS:
        if re.match(pattern, message_stripped, re.IGNORECASE):
            return False
    
    # Then check for research patterns
    has_research_intent = any(re.search(pattern, message_lower, re.IGNORECASE) for pattern in _RESEARCH_INTENT_PATTERNS)
    
    # Special case: "hello how are you" should NOT be research
    if re.search(r'\bhello\b.*\bhow are you\b', message_lower):
        return False
    
    return has_research_intent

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
    original_message = message
    
    # Extract location patterns (common in job searches) - preserve original case
    location_patterns = [
        (r'\b(?:in|near|around|close to)\s+([A-Za-z\s]+(?:,\s*[A-Z]{2})?)', 1),  # "in Boston MA" or "near New York"
        (r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b(?=.*\b(jobs?|careers?|opportunities?|positions?)\b)', 1),  # City name before job keywords
    ]
    
    for pattern, group_idx in location_patterns:
        match = re.search(pattern, message)
        if match:
            # Extract from original message to preserve case
            start_pos = match.start(group_idx)
            end_pos = match.end(group_idx)
            params['location'] = message[start_pos:end_pos].strip()
            break
    
    # Extract main topic/query
    # Remove common question words and phrases
    query = message
    query = re.sub(r'^(can you|could you|please|help me|i want to|i need to)\s+', '', query, flags=re.IGNORECASE)
    query = re.sub(r'\b(explore|research|find|search for|look for|investigate|check)\b', '', query, flags=re.IGNORECASE)
    
    # For tutorial queries, also remove "how to" patterns and similar phrases
    tutorial_indicators = ['tutorial', 'guide', 'how to', 'learn', 'step by step', 'explain']
    if any(word in message_lower for word in tutorial_indicators):
        query = re.sub(r'\b(how to|guide to|learn to|tutorial for|explain how|explain)\b', '', query, flags=re.IGNORECASE)
        # Also remove "how does X work" patterns
        query = re.sub(r'\bhow does\b(.*)\bwork\b', r'\1', query, flags=re.IGNORECASE)
        # Remove "how to" from the beginning
        query = re.sub(r'^how to\s+', '', query, flags=re.IGNORECASE)
    
    query = query.strip()
    
    if query:
        params['query'] = query
    
    # Determine topic category - check for job-related words more broadly
    job_indicators = ['job', 'career', 'opportunity', 'salary', 'position', 'role', 'opening', 'hire', 'hiring', 'work', 'jobs', 'careers', 'opportunities', 'positions', 'roles']
    if any(word in message_lower for word in job_indicators):
        params['topic'] = 'jobs'
    elif any(word in message_lower for word in ['news', 'trends', 'breakthrough', 'latest', 'current', 'update']):
        params['topic'] = 'news'
    elif any(word in message_lower for word in tutorial_indicators):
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
    if location:
        # Check if location is already in query (case-insensitive)
        location_lower = location.lower()
        query_lower = query.lower()
        
        # Check if location is already contained in query
        location_found = location_lower in query_lower
        
        if not location_found:
            search_query = f"{query} {location}"
    
    # Clean up the query
    search_query = re.sub(r'\s+', ' ', search_query).strip()
    
    # Create compliant thought based on topic
    if topic == 'jobs':
        return f"I will run web_search with query '{search_query}'"
    elif topic == 'news':
        current_year = datetime.now().year
        return f"I will run web_search with query '{search_query} {current_year} latest'"
    elif topic == 'tutorial':
        return f"I will run youtube_search with query '{search_query}'"
    else:
        return f"I will run web_search with query '{search_query}'"

# Progressive assistance templates and examples
_PROGRESSIVE_ASSISTANCE_TEMPLATES = {
    "planning_language": {
        "initial": "Avoid planning language like 'I should', 'I need to', 'Let me' - use direct action statements",
        "progressive": "Use direct execution language: 'I will run web_search with query \"specific terms\"' instead of 'I should search for something'",
        "template": "```execute-browser{\"action\": \"web_search\", \"query\": \"concrete search terms here\"}```",
        "auto_synthesis_example": "Auto-synthesis: 'I need to research Graphitti Agent Memory' → 'I will run web_search with query \"Graphitti Agent Memory\"'"
    },
    "missing_execution": {
        "initial": "Thought must include explicit execution language (e.g., 'run', 'execute', 'perform', 'call')",
        "progressive": "Start with 'I will run', 'I will execute', or 'I will perform' followed by the browser action",
        "template": "I will run web_search with query \"specific search terms\"",
        "auto_synthesis_example": "Auto-synthesis: 'Search for AI agents' → 'I will run web_search with query \"AI agents\"'"
    },
    "missing_browser_verb": {
        "initial": "Thought must specify a browser action (search, click, extract, navigate, etc.)",
        "progressive": "Include specific browser verbs: web_search, youtube_search, go_to_url, click_element, extract_content",
        "template": "I will run web_search with query \"terms\" OR I will execute go_to_url with url \"https://example.com\"",
        "auto_synthesis_example": "Auto-synthesis: 'Go to website' → 'I will execute go_to_url with url \"https://example.com\"'"
    },
    "vague_parameters": {
        "initial": "Thought must specify concrete parameters (query, URL, or target) - avoid vague terms",
        "progressive": "Be specific: Instead of 'search for it', use 'search for \"artificial intelligence agents\"'",
        "template": "Use specific search terms, full URLs, or element descriptions like 'search button' or 'login link'",
        "auto_synthesis_example": "Auto-synthesis: 'Search for it' → 'I will run web_search with query \"artificial intelligence agents\"'"
    },
    "summary_thought": {
        "initial": "Thought must propose the exact next step, not summarize previous actions",
        "progressive": "Focus on the next action: 'I will click on the next search result' instead of summarizing what was done",
        "template": "I will run click_element on index 2 to open the next search result",
        "auto_synthesis_example": "Auto-synthesis: 'Summary of previous steps' → 'I will run click_element on the next search result'"
    }
}

# Rejection pattern tracking for progressive assistance
_REJECTION_PATTERN_TRACKING: Dict[str, Dict[str, Any]] = {}

def _normalize_thought_text(text: str) -> str:
    """
    Normalize thought text for de-duplication:
    - Convert to lowercase
    - Remove punctuation
    - Remove stop words
    - Sort words alphabetically
    """
    import string
    
    # Remove punctuation and convert to lowercase
    text = text.lower().translate(str.maketrans('', '', string.punctuation))
    
    # Split into words and remove stop words
    words = [word for word in text.split() if word not in _STOP_WORDS and len(word) > 2]
    
    # Sort words alphabetically and join
    return ' '.join(sorted(words))

def _extract_parameters(thought: str) -> Dict[str, Optional[str]]:
    """
    Extract specific parameters from thought text.
    Returns dict with query, url, target, and action_type.
    """
    thought_lower = thought.lower()
    params = {
        'query': None,
        'url': None,
        'target': None,
        'action_type': None
    }
    
    # Extract query patterns - preserve original casing from thought text
    query_patterns = [
        r'search for ["\']([^"\']+)["\']',
        r'query ["\']([^"\']+)["\']',
        r'search ["\']([^"\']+)["\']',
        r'look up ["\']([^"\']+)["\']',
        r'find ["\']([^"\']+)["\']',
        r'with query ["\']([^"\']+)["\']',
        r'for ["\']([^"\']+)["\']',
        r'research\s+([^"\']+)',
        r'search for\s+([^"\']+)',
        r'find\s+([^"\']+)',
        r'look up\s+([^"\']+)'
    ]
    
    for pattern in query_patterns:
        match = re.search(pattern, thought_lower)
        if match:
            # Use match positions to extract from original thought text
            start_pos = match.start(1)
            end_pos = match.end(1)
            params['query'] = thought[start_pos:end_pos].strip()
            break
    
    # Extract URL patterns - preserve original casing from thought text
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
    
    for pattern in url_patterns:
        match = re.search(pattern, thought_lower)
        if match:
            if match.groups():
                # Use match positions to extract from original thought text
                start_pos = match.start(1)
                end_pos = match.end(1)
                params['url'] = thought[start_pos:end_pos].strip()
            else:
                # For URL patterns without groups (like http:// patterns)
                start_pos = match.start(0)
                end_pos = match.end(0)
                params['url'] = thought[start_pos:end_pos].strip()
            break
    
    # Extract target patterns - preserve original casing and add unquoted variants
    target_patterns = [
        r'click on ["\']([^"\']+)["\']',
        r'click ["\']([^"\']+)["\']',
        r'target ["\']([^"\']+)["\']',
        r'element ["\']([^"\']+)["\']',
        r'button ["\']([^"\']+)["\']',
        r'link ["\']([^"\']+)["\']',
        # Unquoted target patterns - use greedy matching to capture full phrases
        r'click on\s+([^\.\n]+)(?=\s*(?:and|then|with|for|$|\.))',
        r'click\s+([^\.\n]+)(?=\s*(?:and|then|with|for|$|\.))',
        r'target\s+([^\.\n]+)(?=\s*(?:and|then|with|for|$|\.))',
        r'extract\s+([^\.\n]+)(?=\s*(?:and|then|with|for|$|\.))',
        r'navigate to\s+([^\.\n]+)(?=\s*(?:and|then|with|for|$|\.))'
    ]
    
    for pattern in target_patterns:
        match = re.search(pattern, thought_lower)
        if match:
            # Use match positions to extract from original thought text
            start_pos = match.start(1)
            end_pos = match.end(1)
            params['target'] = thought[start_pos:end_pos].strip()
            break
    
    # Determine action type based on browser verbs (case-insensitive)
    for verb in _BROWSER_VERBS:
        if verb in thought_lower:
            params['action_type'] = verb
            break
    
    return params


def _auto_synthesize_compliant_plan(thought: str, rejection_reason: str, user_query: str) -> str:
    """
    Auto-synthesize a compliant plan from rejected thought.
    Converts planning language and vague intent into executable browser actions.
    Returns compliant thought with explicit execution language and concrete parameters.
    """
    thought_lower = thought.lower()
    
    # Extract parameters from the rejected thought
    params = _extract_parameters(thought)
    
    # Determine the most appropriate browser action based on intent
    action_type = params.get('action_type')
    if not action_type:
        # Infer action type from context
        if any(verb in thought_lower for verb in ['search', 'look up', 'find', 'research']):
            action_type = 'web_search'
        elif any(verb in thought_lower for verb in ['navigate', 'go to', 'visit']):
            action_type = 'go_to_url'
        elif any(verb in thought_lower for verb in ['click', 'select']):
            action_type = 'click_element'
        elif any(verb in thought_lower for verb in ['extract', 'get content']):
            action_type = 'extract_content'
        elif any(verb in thought_lower for verb in ['youtube', 'video']):
            action_type = 'youtube_search'
        else:
            # Default to web search if no clear intent
            action_type = 'web_search'
    
    # Handle different rejection reasons with specific synthesis strategies
    if rejection_reason == "planning_language":
        # Convert planning phrases to execution statements
        if action_type in ['web_search', 'search']:
            query = params.get('query')
            if not query:
                # Extract query from user query or thought text
                query = user_query or "relevant information"
            return f"I will run web_search with query '{query}'"
        
        elif action_type == 'go_to_url':
            url = params.get('url')
            if not url:
                # Use a default URL or extract from context
                url = "https://example.com"
            return f"I will execute go_to_url with url '{url}'"
        
        elif action_type == 'click_element':
            target = params.get('target') or "the next result"
            return f"I will perform click_element on '{target}'"
        
        elif action_type == 'youtube_search':
            query = params.get('query') or user_query or "relevant videos"
            return f"I will run youtube_search with query '{query}'"
        
        else:
            query = params.get('query') or user_query or "specific terms"
            return f"I will run web_search with query '{query}'"
    
    elif rejection_reason == "missing_execution":
        # Add explicit execution language
        if action_type in ['web_search', 'search']:
            query = params.get('query') or user_query or "concrete search terms"
            return f"I will run web_search with query '{query}'"
        elif action_type == 'go_to_url':
            url = params.get('url') or "https://example.com"
            return f"I will execute go_to_url with url '{url}'"
        else:
            query = params.get('query') or user_query or "specific parameters"
            return f"I will run web_search with query '{query}'"
    
    elif rejection_reason == "missing_browser_verb":
        # Ensure browser verb is present and add execution language
        if action_type in ['web_search', 'search']:
            query = params.get('query') or user_query or "search terms"
            return f"I will run web_search with query '{query}'"
        elif action_type == 'go_to_url':
            url = params.get('url') or "https://example.com"
            return f"I will execute go_to_url with url '{url}'"
        else:
            query = params.get('query') or user_query or "target"
            return f"I will run web_search with query '{query}'"
    
    elif rejection_reason == "vague_parameters":
        # Replace vague parameters with concrete ones
        if action_type in ['web_search', 'search']:
            query = params.get('query')
            if not query or query in ['it', 'that', 'this', 'something']:
                query = user_query or "detailed search terms"
            return f"I will run web_search with query '{query}'"
        
        elif action_type == 'go_to_url':
            url = params.get('url')
            if not url or len(url) < 10:
                url = "https://example.com"
            return f"I will execute go_to_url with url '{url}'"
        
        elif action_type == 'click_element':
            target = params.get('target')
            if not target or target in ['it', 'that', 'this']:
                target = "the specific element"
            return f"I will perform click_element on '{target}'"
        
        else:
            query = params.get('query') or user_query or "concrete parameters"
            return f"I will run web_search with query '{query}'"
    
    elif rejection_reason == "summary_thought":
        # Convert summary to next action
        if action_type == 'web_search':
            query = user_query or "next aspect to research"
            return f"I will run web_search with query '{query}'"
        elif action_type == 'click_element':
            return "I will perform click_element on the next search result"
        elif action_type == 'scroll_down':
            return "I will execute scroll_down to view more content"
        else:
            return f"I will run {action_type} to continue exploration"
    
    # Default fallback for unknown rejection reasons
    query = params.get('query') or user_query or "specific terms"
    return f"I will run web_search with query '{query}'"

def _validate_parameters(params: Dict[str, Optional[str]]) -> tuple[bool, str]:
    """
    Validate that extracted parameters are concrete and not vague.
    Returns (is_valid, reason) tuple.
    """
    # Check for vague parameters
    for vague in _VAGUE_PARAMETERS:
        for param_value in params.values():
            if param_value and vague in param_value:
                return False, f"parameter '{param_value}' is too vague - specify concrete search terms, URLs, or targets"
    
    # Validate query parameter
    if params['query']:
        if len(params['query']) < 3:
            return False, "search query must be at least 3 characters long"
        vague_terms = ['it', 'that', 'this', 'something', 'information', 'stuff', 'things', 'data', 'button', 'website']
        query_lower = params['query'].lower()
        # Check if the ENTIRE query is a vague term (not just contains it)
        if query_lower in vague_terms:
            return False, "search query must be specific, not vague references like 'it' or 'something'"
        
        # Also reject queries that are just "search for X" where X is vague
        if query_lower.startswith('search for '):
            search_target = query_lower[11:].strip()
            if search_target in vague_terms:
                return False, "search query must be specific, not vague references like 'it' or 'something'"
    
    # Validate URL parameter
    if params['url']:
        if not any(proto in params['url'] for proto in ['http://', 'https://', 'www.']):
            return False, "URL must include protocol (http:// or https://) or www. prefix"
        if len(params['url']) < 10:
            return False, "URL appears to be incomplete or too short"
    
    # Validate target parameter
    if params['target']:
        if len(params['target']) < 2:
            return False, "target element description must be more specific"
        if params['target'] in ['it', 'that', 'this', 'button', 'link']:
            return False, "target must specify which specific element to interact with"
    
    return True, "parameters are valid"

def _is_actionable_thought(thought: str, session_id: Optional[str] = None) -> tuple[bool, str, Optional[str]]:
    """
    Enhanced validation for actionable thoughts with parameter extraction and validation.
    Returns (is_actionable, reason, rejection_reason) tuple where rejection_reason maps to progressive assistance templates.
    """
    thought_lower = thought.lower()
    
    # Check for planning phrases (reject if found)
    for phrase in _PLANNING_PHRASES:
        if phrase in thought_lower:
            rejection_reason = "planning_language"
            reason = f"thought contains planning language ('{phrase}') - use direct action statements like 'I will run web_search with query X'"
            return False, reason, rejection_reason
    
    # Check for explicit execution statements
    has_execution_statement = any(stmt in thought_lower for stmt in _EXECUTION_STATEMENTS)
    if not has_execution_statement:
        rejection_reason = "missing_execution"
        reason = "thought must include explicit execution language (e.g., 'run', 'execute', 'perform', 'call')"
        return False, reason, rejection_reason
    
    # Check for browser verbs
    has_browser_verb = any(verb in thought_lower for verb in _BROWSER_VERBS)
    if not has_browser_verb:
        rejection_reason = "missing_browser_verb"
        reason = "thought must specify a browser action (search, click, extract, navigate, etc.)"
        return False, reason, rejection_reason
    
    # Extract and validate parameters
    params = _extract_parameters(thought)
    is_params_valid, param_reason = _validate_parameters(params)
    if not is_params_valid:
        rejection_reason = "vague_parameters"
        return False, param_reason, rejection_reason
    
    # Check that at least one concrete parameter is present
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
    
    # Update session tracking
    if session_id:
        _update_tool_tracking(session_id, thought_actionable=True, rejection_reason=None)
    
    return True, "valid actionable thought with concrete parameters", None

def _get_fallback_tool_template(rejection_reason: str, research_topic: Optional[str] = None) -> str:
    """
    Generate fallback tool call templates for direct use after multiple rejections.
    Returns a complete tool call template that can be copied and used.
    """
    if rejection_reason == "planning_language":
        if research_topic:
            return f"```execute-browser{{\"action\": \"web_search\", \"query\": \"{research_topic}\"}}```"
        else:
            return "```execute-browser{\"action\": \"web_search\", \"query\": \"specific search terms\"}```"
    
    elif rejection_reason == "missing_execution":
        return "```execute-browser{\"action\": \"web_search\", \"query\": \"concrete search terms\"}```"
    
    elif rejection_reason == "missing_browser_verb":
        return "```execute-browser{\"action\": \"web_search\", \"query\": \"specific terms\"}``` OR ```execute-browser{\"action\": \"go_to_url\", \"url\": \"https://example.com\"}```"
    
    elif rejection_reason == "vague_parameters":
        if research_topic:
            return f"```execute-browser{{\"action\": \"web_search\", \"query\": \"{research_topic} detailed aspects\"}}```"
        else:
            return "```execute-browser{\"action\": \"web_search\", \"query\": \"detailed specific search terms\"}```"
    
    elif rejection_reason == "summary_thought":
        return "```execute-browser{\"action\": \"click_element\", \"index\": 2}``` OR ```execute-browser{\"action\": \"scroll_down\"}```"
    
    # Default fallback
    return "```execute-browser{\"action\": \"web_search\", \"query\": \"specific search terms\"}```"

def _track_rejection_pattern(session_id: str, rejection_reason: str) -> Dict[str, Any]:
    """
    Track rejection patterns for progressive assistance.
    Returns pattern data including count and escalation level.
    """
    if session_id not in _REJECTION_PATTERN_TRACKING:
        _REJECTION_PATTERN_TRACKING[session_id] = {}
    
    pattern_tracking = _REJECTION_PATTERN_TRACKING[session_id]
    
    if rejection_reason not in pattern_tracking:
        pattern_tracking[rejection_reason] = {
            'count': 0,
            'first_occurrence': datetime.now(),
            'last_occurrence': datetime.now(),
            'escalation_level': 0
        }
    
    pattern_data = pattern_tracking[rejection_reason]
    pattern_data['count'] += 1
    pattern_data['last_occurrence'] = datetime.now()
    
    # Determine escalation level based on consecutive rejections
    # REDUCED THRESHOLDS: Trigger auto-synthesis earlier for research queries
    if pattern_data['count'] >= 2:  # Changed from 3
        pattern_data['escalation_level'] = 2  # Template injection + auto-synthesis
    elif pattern_data['count'] >= 1:  # Changed from 2
        pattern_data['escalation_level'] = 1  # Progressive guidance
    else:
        pattern_data['escalation_level'] = 0  # Initial feedback
    
    return pattern_data

def _generate_progressive_guidance(session_id: str, rejection_reason: str) -> str:
    """
    Generate progressive guidance based on rejection pattern and escalation level.
    """
    if session_id not in _REJECTION_PATTERN_TRACKING:
        pattern_data = {'escalation_level': 0, 'count': 1}
    else:
        pattern_data = _REJECTION_PATTERN_TRACKING[session_id].get(rejection_reason, {'escalation_level': 0, 'count': 1})
    
    escalation_level = pattern_data['escalation_level']
    
    if rejection_reason not in _PROGRESSIVE_ASSISTANCE_TEMPLATES:
        # Fallback for unknown rejection reasons
        if escalation_level >= 2:
            fallback_template = _get_fallback_tool_template(rejection_reason)
            return f"EXECUTION TEMPLATE: After 3 similar rejections, copy and use this exact format:\n{fallback_template}"
        elif escalation_level >= 1:
            return "PROGRESSIVE GUIDANCE: Ensure thoughts include explicit execution language, browser verbs, and concrete parameters."
        else:
            return "ACTIONABILITY REJECTION: Thought failed validation. Review requirements and try again."
    
    template = _PROGRESSIVE_ASSISTANCE_TEMPLATES[rejection_reason]
    
    if escalation_level >= 2:
        # Template injection - provide direct tool call template with fallback and auto-synthesis info
        fallback_template = _get_fallback_tool_template(rejection_reason)
        auto_synthesis_example = template.get('auto_synthesis_example', 'Auto-synthesis will convert your intent to executable format')
        return f"EXECUTION TEMPLATE: After 2 similar rejections, copy and use this exact format:\n{fallback_template}\n\nOr use this alternative:\n{template['template']}\n\nAUTO-SYNTHESIS: {auto_synthesis_example}"
    elif escalation_level >= 1:
        # Progressive guidance - provide specific examples including auto-synthesis
        auto_synthesis_example = template.get('auto_synthesis_example', '')
        if auto_synthesis_example:
            return f"PROGRESSIVE GUIDANCE: {template['progressive']}\nExample: {template['template']}\nAuto-synthesis example: {auto_synthesis_example}"
        else:
            return f"PROGRESSIVE GUIDANCE: {template['progressive']}\nExample: {template['template']}"
    else:
        # Initial feedback
        return f"ACTIONABILITY REJECTION: {template['initial']}"

def _update_tool_tracking(session_id: str, thought_actionable: bool, rejection_reason: Optional[str] = None) -> Optional[str]:
    """
    Enhanced tracking with progressive assistance and rejection pattern detection.
    Returns system message if execution should be forced, otherwise None.
    """
    if session_id not in _session_tool_tracking:
        _session_tool_tracking[session_id] = {
            'consecutive_non_actions': 0,
            'last_tool_action': datetime.now(),
            'total_thoughts': 0,
            'actionable_thoughts': 0,
            'last_rejection_reason': None
        }
    
    tracking = _session_tool_tracking[session_id]
    tracking['total_thoughts'] += 1
    
    if thought_actionable:
        tracking['consecutive_non_actions'] = 0
        tracking['actionable_thoughts'] += 1
        tracking['last_tool_action'] = datetime.now()
        tracking['last_rejection_reason'] = None
        
        # Clear rejection patterns when an actionable thought is processed
        if session_id in _REJECTION_PATTERN_TRACKING:
            _REJECTION_PATTERN_TRACKING[session_id] = {}
    else:
        tracking['consecutive_non_actions'] += 1
        tracking['last_rejection_reason'] = rejection_reason
        
        # Track rejection pattern for progressive assistance
        if rejection_reason:
            _track_rejection_pattern(session_id, rejection_reason)
    
    # Check if we need to force execution
    if tracking['consecutive_non_actions'] >= 2:
        action_ratio = tracking['actionable_thoughts'] / max(1, tracking['total_thoughts'])
        
        # Generate progressive assistance based on rejection patterns
        last_rejection = tracking.get('last_rejection_reason')
        if last_rejection and tracking['consecutive_non_actions'] >= 3:
            # After 3 consecutive rejections, provide template injection with direct tool call
            fallback_template = _get_fallback_tool_template(last_rejection)
            guidance = _generate_progressive_guidance(session_id, last_rejection)
            return f"EXECUTION ENFORCEMENT: Three consecutive rejections detected. {guidance}\n\nDIRECT TOOL CALL: Copy and use this exact format:\n{fallback_template}"
        elif action_ratio < 0.3:  # Less than 30% of thoughts are actionable
            # Low action ratio enforcement - provide multiple template options
            fallback_templates = [
                "```execute-browser{\"action\": \"web_search\", \"query\": \"specific search terms\"}```",
                "```execute-browser{\"action\": \"go_to_url\", \"url\": \"https://example.com\"}```",
                "```execute-browser{\"action\": \"click_element\", \"index\": 2}```"
            ]
            templates_text = "\n".join(fallback_templates)
            return (
                "EXECUTION ENFORCEMENT: Two consecutive thoughts failed with low action ratio (<30%). "
                "You must immediately execute a browser tool. Choose one of these templates:\n" +
                templates_text
            )
        else:
            # Provide specific guidance based on last rejection reason
            if last_rejection:
                guidance = _generate_progressive_guidance(session_id, last_rejection)
                return f"ACTIONABILITY WARNING: Two consecutive rejections. {guidance}"
            else:
                return (
                    "ACTIONABILITY WARNING: Two consecutive thoughts failed validation. "
                    "Ensure thoughts include: 1) Explicit execution statements ('run', 'execute'), "
                    "2) Browser action verbs, 3) Concrete parameters (specific queries, URLs, targets)."
                )
    
    return None


def _remove_tool_blocks(text: str) -> str:
    """
    Remove execute-* tool blocks from text to prevent them from appearing in chat.
    Preserves all other content including regular text and other tool execution blocks.
    """
    if not text:
        return text

    sanitized = _TOOL_BLOCK_PATTERN.sub("", text)

    while True:
        start_match = _TOOL_START_PATTERN.search(sanitized)
        if not start_match:
            break
        sanitized = sanitized[: start_match.start()]

    sanitized = re.sub(r"`{3,}", "", sanitized)

    return sanitized.strip()


from starlette.responses import StreamingResponse
import httpx

# Embedding service integration
async def _get_embedding(text: str) -> List[float]:
    """
    Generate embedding for text using the configured embedding model (nomic-embed-text:v1.5).
    Returns a list of floats representing the embedding vector.
    """
    try:
        embedding_config = config.llm.get("embeddings", config.llm["default"])
        
        # Use Ollama embedding API
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{embedding_config.base_url}/embeddings",
                json={
                    "model": embedding_config.model,
                    "prompt": text
                },
                headers={"Authorization": f"Bearer {embedding_config.api_key}"}
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("embedding", [])
            else:
                logger.error(f"Embedding API error: {response.status_code} - {response.text}")
                return []
                
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        return []

def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Compute cosine similarity between two vectors.
    Returns similarity score between -1 and 1.
    """
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    
    vec1_np = np.array(vec1)
    vec2_np = np.array(vec2)
    
    dot_product = np.dot(vec1_np, vec2_np)
    norm1 = np.linalg.norm(vec1_np)
    norm2 = np.linalg.norm(vec2_np)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    return dot_product / (norm1 * norm2)

async def _check_thought_similarity(thought: str, session_embeddings: List[List[float]]) -> Tuple[bool, float]:
    """
    Check if a thought is semantically similar to any cached embeddings.
    Returns (is_duplicate, similarity_score) tuple.
    """
    if not session_embeddings:
        logger.debug("No cached embeddings for similarity check")
        return False, 0.0
    
    # Generate embedding for the new thought
    new_embedding = await _get_embedding(thought)
    if not new_embedding:
        logger.warning("Failed to generate embedding for thought similarity check")
        return False, 0.0
    
    # Compare with all cached embeddings
    max_similarity = 0.0
    for i, cached_embedding in enumerate(session_embeddings):
        similarity = _cosine_similarity(new_embedding, cached_embedding)
        max_similarity = max(max_similarity, similarity)
        
        # Early exit if we find a high similarity
        if similarity >= 0.80:
            logger.info(f"🔍 High semantic similarity detected: {similarity:.3f} (threshold: 0.80)")
            logger.info(f"📝 Thought rejected due to similarity with cached embedding #{i+1}")
            return True, similarity
    
    # Log similarity metrics for monitoring
    if max_similarity >= 0.60:
        logger.info(f"📊 Notable semantic similarity: {max_similarity:.3f} (below rejection threshold)")
    elif max_similarity >= 0.30:
        logger.debug(f"📊 Moderate semantic similarity: {max_similarity:.3f}")
    else:
        logger.debug(f"📊 Low semantic similarity: {max_similarity:.3f}")
    
    return False, max_similarity

async def _execute_browser_action(
    action_payload: Dict[str, Any],
    trace_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Translate high-level browser instructions to BrowserUse API calls."""

    action = (action_payload or {}).get("action")
    if not action:
        return {"success": False, "error": "Missing action"}

    payload: Dict[str, Any] = {"action": None, "params": {}}
    action_lower = action.lower()

    if action_lower in {"navigate", "go_to_url", "goto"}:
        url = action_payload.get("url") or action_payload.get("target")
        payload = {"action": "go_to_url", "params": {"url": url}}
    elif action_lower in {"search", "web_search"}:
        query = action_payload.get("query") or action_payload.get("text")
        payload = {"action": "web_search", "params": {"query": query}}
    elif action_lower in {"youtube_search", "search_youtube"}:
        query = action_payload.get("query") or action_payload.get("text")
        payload = {"action": "youtube_search", "params": {"query": query}}
    elif action_lower in {"click", "click_element"}:
        index = action_payload.get("index")
        payload = {"action": "click_element", "params": {"index": index}}
    elif action_lower in {"extract", "extract_content"}:
        goal = action_payload.get("goal") or action_payload.get("instruction")
        payload = {"action": "extract_content", "params": {"goal": goal}}
    elif action_lower in {"send_keys", "keys"}:
        keys = action_payload.get("keys") or action_payload.get("sequence")
        payload = {"action": "send_keys", "params": {"keys": keys}}
    elif action_lower in {"scroll", "scroll_down", "scroll_up"}:
        direction = action_payload.get("direction", "down").lower()
        amount = action_payload.get("amount", 500)
        mapped = "scroll_down" if direction != "up" else "scroll_up"
        payload = {"action": mapped, "params": {"scroll_amount": amount}}
    elif action_lower == "execute_js":
        payload = {"action": "execute_js", "params": {"js_code": action_payload.get("js_code")}}
    elif action_lower in {"get_youtube_transcript", "youtube_transcript"}:
        url = action_payload.get("url") or action_payload.get("video_url")
        payload = {"action": "get_youtube_transcript", "params": {"url": url}}
    else:
        # Pass-through if we already have a BrowserUse action
        payload = action_payload

    if not payload.get("action"):
        return {"success": False, "error": f"Unsupported browser action: {action}"}

    try:
        headers = {TRACE_HEADER_NAME: trace_id} if trace_id else None
        async with httpx.AsyncClient(timeout=90.0) as client:  # Increased from 30s to 90s for heavyweight pages
            resp = await client.post(
                "http://localhost:8002/api/browser/execute",
                json=payload,
                headers=headers
            )
            try:
                result_json = resp.json()
            except json.JSONDecodeError:
                result_json = {"success": False, "error": "Invalid JSON response"}

        result_json.setdefault("status", resp.status_code)
        result_json.setdefault("request_payload", payload)
        return result_json
        
    except httpx.TimeoutException:
        logger.warning(f"⚠️ Browser action timeout after 90s: {payload.get('action')} for {payload.get('params', {}).get('url', 'unknown')}")
        # Return structured failure with last-known browser state
        return {
            "success": False,
            "error": "Browser action timeout after 90 seconds - page may be too heavy",
            "structured_failure": True,
            "timeout": True,
            "request_payload": payload,
            "status": 408,  # Request Timeout
            "last_known_state": {
                "action": payload.get('action'),
                "url": payload.get('params', {}).get('url'),
                "message": "Operation timed out - overlays preserved from last successful state"
            }
        }
    except Exception as e:
        logger.error(f"❌ Browser action network error: {e}")
        return {
            "success": False,
            "error": f"Network error: {str(e)}",
            "structured_failure": True,
            "request_payload": payload,
            "status": 500
        }

router = APIRouter()


def emit_event(data: Dict[str, Any], trace_id: str) -> str:
    """
    Serialize an event payload ensuring trace_id is present.

    Backwards-compatible: if trace_id is falsy, no new key is injected,
    and callers can choose their own behavior.
    """
    if trace_id and "trace_id" not in data:
        data["trace_id"] = trace_id
    return json.dumps(data)


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    tool_calls: Optional[List[Dict[str, Any]]] = None


class ConversationalRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    session_id: Optional[str] = None


# Session state storage for tracking across sequential thinking iterations
_session_state_store: Dict[str, Dict[str, Any]] = {}

def get_session_state(session_id: str) -> Optional[Dict[str, Any]]:
    """Get session state for tracking across sequential thinking iterations"""
    state = _session_state_store.get(session_id)
    if state:
        logger.info(f"📂 Loaded session state for {session_id}: {list(state.keys())}")
    return state

def save_session_state(session_id: str, state: Dict[str, Any]) -> None:
    """Save session state for tracking across sequential thinking iterations"""
    if session_id:
        _session_state_store[session_id] = state
        logger.info(f"💾 Saved session state for {session_id}: {list(state.keys())}")

def add_to_executed_searches(session_id: str, query: str) -> None:
    """Add a query to executed searches in session state"""
    if not session_id or not query:
        return
    
    state = get_session_state(session_id) or {}
    executed = set(state.get('executed_searches', []))
    executed.add(query)
    state['executed_searches'] = list(executed)
    save_session_state(session_id, state)
    logger.info(f"➕ Added '{query}' to executed searches. Total: {len(executed)}")

def is_query_executed(session_id: str, query: str) -> bool:
    """Check if a query has been executed in this session"""
    if not session_id or not query:
        return False
    
    state = get_session_state(session_id)
    if not state:
        return False
    
    executed = set(state.get('executed_searches', []))
    is_executed = query in executed
    logger.info(f"🔍 Query '{query}' executed: {is_executed} (session: {session_id})")
    return is_executed

def add_to_opened_urls(session_id: str, url: str) -> None:
    """Add a URL to opened URLs in session state"""
    if not session_id or not url:
        return
    
    state = get_session_state(session_id) or {}
    opened = set(state.get('opened_urls', []))
    opened.add(url)
    state['opened_urls'] = list(opened)
    save_session_state(session_id, state)
    logger.info(f"🌐 Added '{url}' to opened URLs. Total: {len(opened)}")

def is_url_opened(session_id: str, url: str) -> bool:
    """Check if a URL has been opened in this session"""
    if not session_id or not url:
        return False
    
    state = get_session_state(session_id)
    if not state:
        return False
    
    opened = set(state.get('opened_urls', []))
    is_opened = url in opened
    logger.info(f"🔍 URL '{url}' opened: {is_opened} (session: {session_id})")
    return is_opened

def add_extracted_evidence(session_id: str, evidence_id: str, evidence_type: str) -> None:
    """Add extracted evidence to session state"""
    if not session_id or not evidence_id:
        return
    
    state = get_session_state(session_id) or {}
    evidence = state.get('extracted_evidence', [])
    evidence.append({
        'id': evidence_id,
        'type': evidence_type,
        'timestamp': datetime.now().isoformat()
    })
    state['extracted_evidence'] = evidence
    save_session_state(session_id, state)
    logger.info(f"📄 Added {evidence_type} evidence '{evidence_id}' to session. Total: {len(evidence)}")

def get_evidence_count(session_id: str) -> int:
    """Get count of extracted evidence in session"""
    if not session_id:
        return 0
    
    state = get_session_state(session_id)
    if not state:
        return 0
    
    count = len(state.get('extracted_evidence', []))
    logger.info(f"📊 Evidence count for {session_id}: {count}")
    return count

async def conversational_stream(
    message: str,
    history: List[ChatMessage],
    session_id: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Stream conversational responses with tool-calling capability.
    Model can naturally decide to use terminal or browser tools.
    """
    try:
        from app.llm import LLM

        # Resolve trace_id once per stream; default is stable and per-request.
        if not trace_id:
            # If no trace_id provided (e.g. direct call), generate one.
            trace_id = generate_trace_id()

        logger.bind(trace_id=trace_id).info(
            "Starting conversational_stream",
            extra={"trace_id": trace_id},
        )
        
        # Get LLM instance
        llm = LLM(config_name="chat")
        
        # Use shared system prompt that includes the proxy statement
        from app.api.system_prompt import SYSTEM_PROMPT
        
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # Add conversation history
        for msg in history:
            messages.append({"role": msg.role, "content": msg.content})
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Initialize research-specific state BEFORE any usage
        pending_search_queries: Set[str] = set()
        search_follow_up_counts: Dict[str, int] = defaultdict(int)
        last_search_query: Optional[str] = None
        synthesis_triggered = False
        auto_synthesis_count = 0  # Track how many times we've auto-synthesized
        max_auto_synthesis_attempts = 3  # Force stronger intervention after this many attempts
        
        # Initialize auto-synthesis variables
        auto_synthesized_plan = None
        research_intent_detected = _detect_research_intent(message)
        
        if research_intent_detected:
            logger.info(f"🔍 Research intent detected in message: {message}")
            extracted_params = _auto_extract_parameters_from_query(message)
            query = extracted_params.get('query', '')
            
            # Check if we've already executed this search using session state
            if is_query_executed(session_id, query):
                logger.info(f"⚠️ Search for '{query}' already executed in session {session_id}, skipping")
                messages.append({
                    "role": "system",
                    "content": f"⚠️ You have already searched for '{query}'. Do NOT search again. Use the previous search results to answer the user's question."
                })
            else:
                auto_synthesized_plan = _auto_synthesize_research_plan(message, extracted_params)
                logger.info(f"🤖 Auto-synthesized plan: {auto_synthesized_plan}")
                
                # Add system message to guide LLM
                messages.append({
                    "role": "system",
                    "content": f"Research intent detected. Use this auto-synthesized plan or create your own: {auto_synthesized_plan}"
                })
                
                # Mark this query as executed to prevent duplicates
                add_to_executed_searches(session_id, query)
        
        iteration = 0
        max_iterations = 40
        sequential_thinking_used = False
        sequential_session_id: Optional[str] = None
        sequential_thought_counter = 0
        executed_sequential_thinking: Set[str] = set()  # Track executed sequential thinking to prevent duplicates
        executed_normalized_thoughts: Set[str] = set()  # Track normalized thoughts for de-duplication
        accepted_thought_embeddings: List[List[float]] = []  # Track embeddings for semantic similarity checks
        
        # Research flow enforcement components
        exploration_tracker = get_exploration_tracker()
        evidence_collector = get_evidence_collector()
        evidence_normalizer = get_evidence_normalizer()
        evidence_store = get_evidence_store()
        synthesis_guard = get_synthesis_guard()
        citation_engine = get_citation_engine()
        research_session_id = session_id or f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Initialize research session if not already active
        current_session = exploration_tracker.get_current_session()
        if not current_session:
            exploration_tracker.create_session(research_session_id)
            logger.info(f"🔍 Created research session: {research_session_id}")
        
        # Initialize evidence pipeline components (no per-session initialization needed)
        # These components are already initialized globally and handle session context internally
        pass
        
        # Evidence collection helper functions
        async def store_evidence_from_browser_action(action_name: str, execution_result: Dict[str, Any], browser_action: Dict[str, Any]):
            """Store evidence from browser actions using concrete collector methods"""
            try:
                # Extract common data
                url = execution_result.get("payload", {}).get("url") or execution_result.get("current_url", "")
                query = browser_action.get("query")
                screenshot_path = execution_result.get("screenshot_path")
                
                # Use concrete evidence collector methods based on action type
                if action_name == "web_search":
                    # Get SERP parser and parse results with browser service context
                    serp_parser = get_serp_parser()
                    
                    # Try to get browser service for real DOM parsing
                    from app.browser_service import get_browser_service
                    browser_service = get_browser_service()
                    
                    # Parse SERP results with browser service for real DOM extraction
                    serp_results = await serp_parser.parse_serp_results(execution_result, browser_service)
                    
                    # Update execution result with parsed SERP data
                    execution_result["serp_results"] = serp_results
                    
                    # Collect SERP metadata evidence
                    if serp_results.get("success"):
                        evidence_items = await evidence_collector.collect_serp_metadata(
                            research_session_id, query, serp_results
                        )
                        for evidence in evidence_items:
                            # Normalize and store each SERP result
                            evidence_dict = asdict(evidence)
                            normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                            await evidence_store.store_evidence(research_session_id, normalized)
                            
                            # Register citation
                            citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                            
                            # Emit event
                            yield json.dumps({
                                "type": "evidence_collected",
                                "evidence_type": "serp_metadata",
                                "citation_key": citation_key,
                                "domain": evidence.domain,
                                "quality_score": normalized.content_score
                            })
                    
                elif action_name in ["go_to_url", "navigate", "goto"]:
                    # Collect DOM capture evidence
                    dom_capture = execution_result.get("dom_capture", {})
                    if dom_capture.get("success"):
                        evidence = await evidence_collector.collect_dom_capture(
                            research_session_id, url, dom_capture, screenshot_path
                        )
                        # Normalize and store
                        evidence_dict = _sanitize_enums(asdict(evidence))
                        normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                        await evidence_store.store_evidence(research_session_id, normalized)
                        
                        # Register citation
                        citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                        
                        # Emit event
                        yield json.dumps({
                            "type": "evidence_collected",
                            "evidence_type": "dom_capture",
                            "citation_key": citation_key,
                            "domain": evidence.domain,
                            "quality_score": normalized.content_score
                        })
                    
                elif action_name == "click_element":
                    # Collect DOM capture evidence after click
                    dom_capture = execution_result.get("dom_capture", {})
                    if dom_capture.get("success"):
                        evidence = await evidence_collector.collect_dom_capture(
                            research_session_id, url, dom_capture, screenshot_path
                        )
                        # Normalize and store
                        evidence_dict = asdict(evidence)
                        normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                        await evidence_store.store_evidence(research_session_id, normalized)
                        
                        # Register citation
                        citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                        
                        # Emit event
                        yield json.dumps({
                            "type": "evidence_collected",
                            "evidence_type": "dom_capture",
                            "citation_key": citation_key,
                            "domain": evidence.domain,
                            "quality_score": normalized.content_score
                        })
                    
                elif action_name == "get_youtube_transcript":
                    # Collect YouTube transcript evidence
                    transcript_result = {
                        "video_id": execution_result.get("video_id"),
                        "transcript": execution_result.get("transcript", ""),
                        "summary": execution_result.get("summary", ""),
                        "title": execution_result.get("title", ""),
                        "duration_seconds": execution_result.get("duration_seconds", 0),
                        "language": execution_result.get("language", "en"),
                        "segment_count": execution_result.get("segment_count", 0),
                        "captured_at": datetime.now().isoformat()
                    }
                    evidence = await evidence_collector.collect_youtube_transcript(
                        research_session_id, url, transcript_result
                    )
                    # Normalize and store
                    evidence_dict = asdict(evidence)
                    normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                    await evidence_store.store_evidence(research_session_id, normalized)
                    
                    # Register citation
                    citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                    
                    # Emit event
                    yield json.dumps({
                        "type": "evidence_collected",
                        "evidence_type": "youtube_transcript",
                        "citation_key": citation_key,
                        "domain": "youtube.com",
                        "quality_score": normalized.content_score
                    })
                    
                elif action_name == "youtube_search":
                    # Collect YouTube search result evidence
                    search_result = {
                        "results": execution_result.get("results", []),
                        "total_results": execution_result.get("total_results", 0),
                        "search_type": execution_result.get("search_type", "unknown")
                    }
                    evidence_items = await evidence_collector.collect_youtube_search_result(
                        research_session_id, query, search_result
                    )
                    for evidence in evidence_items:
                        # Normalize and store each YouTube search result
                        evidence_dict = asdict(evidence)
                        normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                        await evidence_store.store_evidence(research_session_id, normalized)
                        
                        # Register citation
                        citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                        
                        # Emit event
                        yield json.dumps({
                            "type": "evidence_collected",
                            "evidence_type": "youtube_search_result",
                            "citation_key": citation_key,
                            "domain": "youtube.com",
                            "quality_score": normalized.content_score
                        })
                
                # Also collect browser action evidence for audit trail
                evidence = await evidence_collector.collect_browser_action(
                    research_session_id, action_name, url, execution_result
                )
                # Normalize and store browser action
                evidence_dict = _sanitize_enums(asdict(evidence))
                normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
                await evidence_store.store_evidence(research_session_id, normalized)
                
                # Register citation for browser action
                citation_key = await citation_engine.register_evidence(research_session_id, evidence)
                
                logger.info(f"📚 Stored evidence: {action_name} -> {citation_key}")
                
            except Exception as e:
                # Capture error message immediately to avoid scoping issues
                error_message = str(e)
                logger.error(f"❌ Failed to store evidence from {action_name}: {error_message}")
        
        async def check_synthesis_guard():
            """Check if synthesis can proceed and return (ready, event_data)"""
            try:
                synthesis_check = await synthesis_guard.check_synthesis_readiness(research_session_id)
                is_ready = synthesis_check.status.value == "ready"
                
                # Create event data for research progress
                event_data = {
                    "type": "research_progress",
                    "phase": "evidence_collection",
                    "message": f"Synthesis readiness: {synthesis_check.status.value}",
                    "synthesis_status": synthesis_check.status.value,
                    "current_state": synthesis_check.current_state,
                    "missing_requirements": synthesis_check.missing_requirements,
                    "recommendations": synthesis_check.recommendations
                }
                
                return is_ready, event_data
                
            except Exception as e:
                # Capture error message immediately to avoid scoping issues
                error_message = str(e)
                logger.error(f"❌ Synthesis guard check failed: {error_message}")
                return False, {
                    "type": "research_progress",
                    "phase": "error",
                    "message": f"Synthesis guard check failed: {e}"
                }
        
        while iteration < max_iterations:
            iteration += 1
            raw_response_content = ""
            sanitized_response_content = ""
            streamed_length = 0
            try:
                redacted_messages = []
                for msg in messages:
                    msg_copy = dict(msg)
                    if "content" in msg_copy and isinstance(msg_copy["content"], str):
                        msg_copy["content"] = msg_copy["content"][:500]
                    if "api_key" in msg_copy:
                        msg_copy["api_key"] = "***"
                    redacted_messages.append(msg_copy)
                logger.debug(f"🧪 Iteration {iteration} message payload: {redacted_messages}")
            except Exception as log_exc:
                logger.warning(f"⚠️ Failed to log message payload: {log_exc}")
            async for chunk in llm.ask_stream(messages):
                raw_response_content += chunk

                # Sanitize the entire raw content to remove execute-* tool fences
                current_sanitized = _remove_tool_blocks(raw_response_content)

                current_length = len(current_sanitized)
                if current_length > streamed_length:
                    new_content = current_sanitized[streamed_length:]
                    if new_content:
                        # Stream only the new sanitized content to the chat
                        yield emit_event(
                            {
                                "type": "message_chunk",
                                "content": new_content,
                            },
                            trace_id,
                        )

                # Update tracking length even when sanitized content shrinks
                streamed_length = current_length
                sanitized_response_content = current_sanitized
            
            # Use sanitized content for the assistant message (visible in chat)
            assistant_message = {"role": "assistant", "content": sanitized_response_content}
            messages.append(assistant_message)
            
            handled_tool = False
            
            # Use raw content for tool detection (contains execute-* blocks)
            seq_match = re.search(r"```execute-sequential[\w-]*", raw_response_content, re.IGNORECASE)
            if seq_match:
                try:
                    seq_body_match = re.search(
                        r"```execute-sequential[\w-]*\s*([\s\S]*?)```",
                        raw_response_content,
                        re.IGNORECASE,
                    )
                    if not seq_body_match:
                        raise ValueError("Sequential thinking block not properly formatted")
                    seq_block = seq_body_match.group(1).strip()
                    
                    # Parse the sequential thinking payload first
                    seq_payload = json.loads(seq_block)
                    thought = seq_payload.get("thought") or seq_payload.get("summary")
                    if not thought:
                        fallback_tool = seq_payload.get("tool") or seq_payload.get("action")
                        if fallback_tool:
                            thought = f"Execute {fallback_tool}"
                            seq_payload["thought"] = thought
                            logger.warning(
                                "Sequential thinking payload missing 'thought'; synthesized from tool/action",
                                extra={"payload": seq_payload},
                            )
                        else:
                            logger.error(
                                "Sequential thinking payload missing 'thought' and tool/action",
                                extra={"raw_payload": seq_payload},
                            )
                            raise ValueError("Sequential thinking payload missing 'thought'")
                    thinking_indicator_started = False

                    # Normalize thought for de-duplication
                    normalized_thought = _normalize_thought_text(thought)
                    import hashlib
                    normalized_hash = hashlib.md5(normalized_thought.encode()).hexdigest()
                    
                    # Check for duplicate normalized thoughts
                    if normalized_hash in executed_normalized_thoughts:
                        if thinking_indicator_started:
                            yield emit_event(
                                {
                                    "type": "thinking_indicator",
                                    "status": "stop",
                                },
                                trace_id,
                            )
                        logger.warning(f"⚠️ Duplicate normalized thought detected, skipping execution: {normalized_thought}")
                        
                        # Emit rejected thought event for duplicate
                        yield emit_event(
                            {
                                "type": "thought_rejected",
                                "reason": "duplicate",
                                "thought_preview": thought[:100] + "..." if len(thought) > 100 else thought,
                                "message": "Thought skipped due to duplicate content",
                                "normalized_content": normalized_thought
                            },
                            trace_id,
                        )
                        
                        messages.append({
                            "role": "system",
                            "content": (
                                "Observation: This plan step has already been executed (normalized content matches previous step). "
                                "Move directly to browser action execution without repeating planning steps."
                            )
                        })
                        handled_tool = True
                        continue

                    # Check for semantic similarity using embeddings
                    is_semantic_duplicate, similarity_score = await _check_thought_similarity(thought, accepted_thought_embeddings)
                    if is_semantic_duplicate:
                        if thinking_indicator_started:
                            yield emit_event(
                                {
                                    "type": "thinking_indicator",
                                    "status": "stop",
                                },
                                trace_id,
                            )
                        logger.warning(f"⚠️ Semantic duplicate thought detected (similarity: {similarity_score:.3f}), skipping execution: {thought[:100]}...")
                        
                        # Emit rejected thought event for semantic duplicate
                        yield emit_event(
                            {
                                "type": "thought_rejected",
                                "reason": "semantic_duplicate",
                                "thought_preview": thought[:100] + "..." if len(thought) > 100 else thought,
                                "message": f"Thought skipped due to semantic similarity (score: {similarity_score:.3f})",
                                "similarity_score": similarity_score
                            },
                            trace_id,
                        )
                        
                        messages.append({
                            "role": "system",
                            "content": (
                                f"Observation: This plan step is semantically similar to a previously executed step (similarity: {similarity_score:.3f}). "
                                "Move directly to browser action execution without repeating planning steps."
                            )
                        })
                        handled_tool = True
                        continue
                    
                    # Validate for actionable content with enhanced parameter validation and progressive assistance
                    is_actionable, reason, rejection_reason = _is_actionable_thought(thought, research_session_id)
                    if not is_actionable:
                        if thinking_indicator_started:
                            yield emit_event(
                                {
                                    "type": "thinking_indicator",
                                    "status": "stop",
                                },
                                trace_id,
                            )
                        logger.warning(f"⚠️ Non-actionable thought rejected: {reason}")
                        
                        # Update tool tracking FIRST to ensure pattern data is current before event emission
                        enforcement_message = _update_tool_tracking(research_session_id, thought_actionable=False, rejection_reason=rejection_reason)
                        
                        # Generate progressive guidance with updated pattern data
                        progressive_guidance = _generate_progressive_guidance(research_session_id, rejection_reason)
                        
                        # Check if we should trigger auto-synthesis (escalation level 2)
                        should_auto_synthesize = False
                        auto_synthesized_thought = None
                        
                        if research_session_id in _REJECTION_PATTERN_TRACKING:
                            pattern_tracking = _REJECTION_PATTERN_TRACKING[research_session_id]
                            if rejection_reason in pattern_tracking:
                                pattern_data = pattern_tracking[rejection_reason]
                                if pattern_data['escalation_level'] >= 2:
                                    should_auto_synthesize = True
                                    auto_synthesized_thought = _auto_synthesize_compliant_plan(thought, rejection_reason, message)
                        
                        # Emit rejected thought event with current escalation level
                        yield emit_event(
                            {
                                "type": "thought_rejected",
                                "reason": "not_actionable",
                                "thought_preview": thought[:100] + "..." if len(thought) > 100 else thought,
                                "message": f"Thought skipped: {reason}",
                                "rejection_details": reason,
                                "rejection_reason": rejection_reason,
                                "progressive_guidance": progressive_guidance,
                                "auto_synthesized": should_auto_synthesize,
                                "auto_synthesized_thought": auto_synthesized_thought if should_auto_synthesize else None
                            },
                            trace_id,
                        )
                        
                        # If auto-synthesis is triggered, emit sequential_thinking event and execute the synthesized plan
                        if should_auto_synthesize and auto_synthesized_thought:
                            logger.info(f"🔄 Auto-synthesizing compliant plan: {auto_synthesized_thought}")
                            
                            # Emit sequential_thinking event for the auto-synthesized plan
                            yield emit_event(
                                {
                                    "type": "sequential_thinking",
                                    "content": auto_synthesized_thought,
                                    "thought_number": sequential_thought_counter + 1,
                                    "total_thoughts": max(sequential_thought_counter + 1, 3),
                                    "session_id": sequential_session_id,
                                    "auto_synthesized": True
                                },
                                trace_id,
                            )
                            
                            # Create a new sequential thinking payload for the auto-synthesized thought
                            auto_seq_payload = {
                                "thought": auto_synthesized_thought,
                                "thought_number": sequential_thought_counter + 1,
                                "total_thoughts": max(sequential_thought_counter + 1, 3),
                                "next_thought_needed": True,
                                "session_id": sequential_session_id
                            }
                            
                            try:
                                async with httpx.AsyncClient(timeout=15.0) as client:
                                    seq_resp = await client.post(
                                        "http://localhost:8002/api/sequential-thinking/execute",
                                        json=auto_seq_payload
                                    )
                                    seq_result = seq_resp.json()
                                
                                sequential_thinking_used = True
                                sequential_session_id = seq_result.get("session_id") or sequential_session_id
                                
                                yield emit_event(
                                    {
                                        "type": "tool_result",
                                        "tool": "sequential-thinking",
                                        "status": "success" if seq_resp.status_code == 200 else "error",
                                        "message": seq_result.get("error") or "Auto-synthesized sequential thinking step recorded",
                                        "details": seq_result,
                                        "auto_synthesized": True
                                    },
                                    trace_id,
                                )
                                
                                # Update tool tracking to mark auto-synthesized thought as actionable
                                _update_tool_tracking(research_session_id, thought_actionable=True, rejection_reason=None)
                                
                                # CRITICAL: Directly execute browser action after auto-synthesis to break the loop
                                auto_action_type = None
                                auto_params = {}
                                
                                if "web_search" in auto_synthesized_thought:
                                    auto_action_type = "web_search"
                                    query_match = re.search(r"query '([^']+)'", auto_synthesized_thought)
                                    if query_match:
                                        auto_params["query"] = query_match.group(1)
                                elif "go_to_url" in auto_synthesized_thought:
                                    auto_action_type = "go_to_url"
                                    url_match = re.search(r"url '([^']+)'", auto_synthesized_thought)
                                    if url_match:
                                        auto_params["url"] = url_match.group(1)
                                elif "youtube_search" in auto_synthesized_thought:
                                    auto_action_type = "youtube_search"
                                    query_match = re.search(r"query '([^']+)'", auto_synthesized_thought)
                                    if query_match:
                                        auto_params["query"] = query_match.group(1)
                                
                                if auto_action_type and auto_params:
                                    logger.info(f"🚀 DIRECT EXECUTION: Auto-synthesized {auto_action_type} with params {auto_params}")
                                    
                                    browser_action = {
                                        "action": auto_action_type,
                                        **auto_params
                                    }
                                    
                                    execution_preview = {
                                        "type": "tool_execution",
                                        "tool": "browser",
                                        "action": auto_action_type,
                                        **auto_params
                                    }
                                    yield emit_event(
                                        {k: v for k, v in execution_preview.items() if v is not None},
                                        trace_id,
                                    )
                                    
                                    browser_event = {
                                        "type": "browser_action",
                                        "action": auto_action_type,
                                        **auto_params
                                    }
                                    yield emit_event(
                                        {k: v for k, v in browser_event.items() if v is not None},
                                        trace_id,
                                    )
                                    
                                    browser_action_with_session = browser_action.copy()
                                    browser_action_with_session["session_id"] = research_session_id
                                    execution_result = await _execute_browser_action(
                                        browser_action_with_session,
                                        trace_id=trace_id,
                                    )
                                    
                                    status_text = "success" if execution_result.get("success") else "error"
                                    tool_details = {
                                        "payload": execution_result,
                                        "vision_analysis": execution_result.get("vision_analysis"),
                                        "screenshot_path": execution_result.get("screenshot_path"),
                                    }
                                    yield emit_event(
                                        {
                                            "type": "tool_result",
                                            "tool": "browser",
                                            "status": status_text,
                                            "message": execution_result.get("error") or f"Executed {auto_action_type}",
                                            "details": tool_details,
                                            "auto_synthesized": True
                                        },
                                        trace_id,
                                    )
                                    
                                    if execution_result.get("success"):
                                        async for evidence_event in store_evidence_from_browser_action(auto_action_type, execution_result, browser_action):
                                            yield evidence_event
                                        
                                        # CRITICAL: Inject search results into conversation so LLM can see them
                                        if auto_action_type == "web_search":
                                            query = auto_params.get('query', '')
                                            if query:
                                                # Mark this search as executed to prevent duplicates
                                                add_to_executed_searches(session_id, query)
                                                
                                                serp_results = execution_result.get("serp_results", {})
                                                if serp_results.get("success"):
                                                    results = serp_results.get("results", [])
                                                    if results:
                                                        # Create a comprehensive summary of search results
                                                        result_summary = f"✅ SEARCH COMPLETE: Found {len(results)} results for '{query}'\n\n"
                                                        result_summary += "TOP RESULTS:\n"
                                                        for i, result in enumerate(results[:5], 1):
                                                            result_summary += f"\n{i}. **{result.get('title', 'No title')}**\n"
                                                            result_summary += f"   URL: {result.get('url', 'No URL')}\n"
                                                            snippet = result.get('snippet', '')
                                                            if snippet:
                                                                result_summary += f"   Snippet: {snippet[:300]}{'...' if len(snippet) > 300 else ''}\n"
                                                        
                                                        result_summary += f"\n\n🔍 RESEARCH STATUS: Search phase complete for '{query}'. "
                                                        result_summary += f"You have {len(results)} sources available. "
                                                        result_summary += "DO NOT run another search for this query. "
                                                        result_summary += "Instead, open 3 of the most relevant results to gather detailed information, "
                                                        result_summary += "then synthesize your findings into a comprehensive answer."
                                                        
                                                        # CRITICAL: Add search results to conversation so LLM can see them
                                                        messages.append({
                                                            "role": "system",
                                                            "content": result_summary
                                                        })
                                                        logger.info(f"📥 Injected search results into conversation: {len(results)} results")
                                                        
                                                        # Mark this query as executed to prevent duplicates
                                                        add_to_executed_searches(session_id, query)
                                                        
                                                        messages.append({
                                                            "role": "system",
                                                            "content": result_summary
                                                        })
                                    
                                    messages.append({
                                        "role": "system",
                                        "content": (
                                            f"✅ DIRECT EXECUTION: Browser action '{auto_action_type}' executed from auto-synthesis. "
                                            f"Research is progressing. Use the results above for your next response."
                                        )
                                    })
                                    
                                    handled_tool = True
                                    
                                    if research_session_id in _REJECTION_PATTERN_TRACKING:
                                        _REJECTION_PATTERN_TRACKING[research_session_id] = {}
                                else:
                                    # Add guidance if we couldn't parse the action
                                    messages.append({
                                        "role": "system",
                                        "content": (
                                            f"Observation: Plan step auto-synthesized: {auto_synthesized_thought}\n\n"
                                            f"Use this exact format for your next thought to avoid rejections."
                                        )
                                    })
                                
                            except Exception as e:
                                logger.error(f"❌ Failed to execute auto-synthesized sequential thinking: {e}")
                                messages.append({
                                    "role": "system",
                                    "content": f"Auto-synthesis failed: {str(e)}. Please provide a valid plan manually."
                                })
                        
                        # Add system message with enforcement or guidance (only if no auto-synthesis occurred)
                        if not should_auto_synthesize:
                            if enforcement_message:
                                messages.append({
                                    "role": "system",
                                    "content": enforcement_message
                                })
                            else:
                                messages.append({
                                    "role": "system",
                                    "content": progressive_guidance
                                })
                        handled_tool = True
                        continue
                    
                    # Emit thinking indicator for every sequential planning cycle
                    seq_hash = hashlib.md5(seq_block.encode()).hexdigest()
                    yield emit_event(
                        {
                            "type": "thinking_indicator",
                            "status": "start",
                            "thought_number": seq_payload.get("thought_number"),
                            "total_thoughts": seq_payload.get("total_thoughts"),
                        },
                        trace_id,
                    )
                    thinking_indicator_started = True
                    
                    # Check for duplicate raw block execution
                    if seq_hash in executed_sequential_thinking:
                        if thinking_indicator_started:
                            yield emit_event(
                                {
                                    "type": "thinking_indicator",
                                    "status": "stop",
                                },
                                trace_id,
                            )
                        logger.warning(f"⚠️ Duplicate sequential thinking detected, skipping execution: {seq_hash}")
                        messages.append({
                            "role": "system",
                            "content": (
                                "Observation: This sequential thinking plan has already been executed. "
                                "Move directly to browser action execution without repeating planning steps."
                            )
                        })
                        handled_tool = True
                        continue
                    
                    executed_sequential_thinking.add(seq_hash)
                    executed_normalized_thoughts.add(normalized_hash)
                    
                    # Add embedding to cache for semantic similarity checks
                    thought_embedding = await _get_embedding(thought)
                    if thought_embedding:
                        accepted_thought_embeddings.append(thought_embedding)
                        logger.info(f"✅ Added thought embedding to cache (total: {len(accepted_thought_embeddings)})")
                        
                        # Emit metrics event for tracking
                        yield emit_event(
                            {
                                "type": "embedding_metrics",
                                "action": "embedding_added",
                                "cache_size": len(accepted_thought_embeddings),
                                "thought_length": len(thought),
                                "embedding_dimensions": len(thought_embedding)
                            },
                            trace_id,
                        )
                    
                    if not seq_payload.get("thought_number"):
                        sequential_thought_counter += 1
                        seq_payload["thought_number"] = sequential_thought_counter
                    else:
                        sequential_thought_counter = seq_payload["thought_number"]
                    if not seq_payload.get("total_thoughts"):
                        seq_payload["total_thoughts"] = max(sequential_thought_counter, 3)
                    seq_payload.setdefault("next_thought_needed", True)
                    if sequential_session_id:
                        seq_payload.setdefault("session_id", sequential_session_id)

                    try:
                        async with httpx.AsyncClient(timeout=15.0) as client:
                            seq_resp = await client.post(
                                "http://localhost:8002/api/sequential-thinking/execute",
                                json=seq_payload
                            )
                            seq_result = seq_resp.json()

                        sequential_thinking_used = True
                        sequential_session_id = seq_result.get("session_id") or sequential_session_id

                        yield emit_event(
                            {
                                "type": "tool_result",
                                "tool": "sequential-thinking",
                                "status": "success" if seq_resp.status_code == 200 else "error",
                                "message": seq_result.get("error") or "Recorded sequential thinking step",
                                "details": seq_result,
                            },
                            trace_id,
                        )

                        # Emit sequential thinking step for sidebar display
                        thought_record = seq_result.get("thought_recorded", {})
                        thought_summary = thought_record.get("thought") or thought
                        yield emit_event(
                            {
                                "type": "sequential_thinking",
                                "content": thought_summary,
                                "thought_number": thought_record.get('thought_number', seq_payload['thought_number']),
                                "total_thoughts": seq_payload.get('total_thoughts', 3),
                                "session_id": sequential_session_id,
                            },
                            trace_id,
                        )
                        # Only add system observation to conversation, not the sequential thinking content
                        messages.append({
                            "role": "system",
                            "content": (
                                "Observation: Plan step recorded. Begin executing the next required tool action now—start with the first browser step in your plan."
                            )
                        })
                        handled_tool = True
                    finally:
                        if thinking_indicator_started:
                            yield emit_event(
                                {
                                    "type": "thinking_indicator",
                                    "status": "stop",
                                },
                                trace_id,
                            )
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse sequential thinking JSON: {e}")
                    if 'thinking_indicator_started' in locals() and thinking_indicator_started:
                        yield emit_event(
                            {
                                "type": "thinking_indicator",
                                "status": "stop",
                            },
                            trace_id,
                        )
                    messages.append({
                        "role": "system",
                        "content": "Sequential thinking execution failed due to invalid JSON format. Ensure the `execute-sequential-thinking` block contains valid JSON."
                    })
                    handled_tool = True
                except Exception as e:
                    logger.error(f"Failed to execute sequential thinking: {e}")
                    if 'thinking_indicator_started' in locals() and thinking_indicator_started:
                        yield emit_event(
                            {
                                "type": "thinking_indicator",
                                "status": "stop",
                            },
                            trace_id,
                        )
                    messages.append({
                        "role": "system",
                        "content": "Sequential thinking execution failed. Provide a valid `execute-sequential-thinking` block with thought, thought_number, total_thoughts, and next_thought_needed."
                    })
                    handled_tool = True

            elif "```execute-terminal" in raw_response_content:
                command = raw_response_content.split("```execute-terminal")[1].split("```")[0].strip()
                
                yield json.dumps({
                    "type": "tool_result",
                    "tool": "terminal",
                    "status": "pending",
                    "message": f"Executing: {command}"
                })
                
                messages.append({
                    "role": "assistant",
                    "content": f"[terminal] Started command `{command}` (pending)."
                })
                handled_tool = True
            elif "```execute-browser" in raw_response_content:
                # Research flow enforcement: Check if we should trigger synthesis
                if exploration_tracker.should_trigger_synthesis() and not synthesis_triggered:
                    synthesis_triggered = True
                    exploration_tracker.update_phase('synthesizing')
                    synthesis_context = exploration_tracker.get_synthesis_prompt_context()
                    
                    yield emit_event(
                        {
                            "type": "research_progress",
                            "phase": "synthesis",
                            "message": "Research quota met - triggering synthesis phase",
                            "sources_count": synthesis_context.get("source_count", 0),
                            "successful_sources": synthesis_context.get("successful_sources", []),
                        },
                        trace_id,
                    )
                    
                    messages.append({
                        "role": "system",
                        "content": (
                            "RESEARCH SYNTHESIS PHASE: You have collected sufficient sources. Now synthesize the findings from the explored sources. "
                            "Compare and contrast information, identify key insights, and provide a comprehensive summary. "
                            "Reference specific sources when presenting information. Use the comparison template: "
                            "For each key finding, identify main claims from each source, compare different perspectives, "
                            "note contradictions or consensus, and cite specific sources."
                        )
                    })
                    handled_tool = True
                    continue
                
                # Sequential thinking enforcement for planning phase
                if not sequential_thinking_used:
                    # Enhanced reminder with YouTube search guidance
                    reminder = (
                        "Reminder: Before executing browser actions you must call the sequential thinking tool. "
                        "When researching trends, tutorials, or how-to content, consider using youtube_search to find relevant videos. "
                        "For video-based evidence, tutorials, or visual demonstrations, prioritize youtube_search over web_search. "
                        "Respond with ```execute-sequential-thinking``` containing your initial plan (thought, thought_number, total_thoughts, next_thought_needed)."
                    )
                    messages.append({"role": "system", "content": reminder})
                    # Don't stream the reminder to chat - keep it as internal system message
                    handled_tool = True
                    continue

                # Parse the execute-browser block
                try:
                    browser_action_json = (
                        raw_response_content.split("```execute-browser")[1]
                        .split("```")[0]
                        .strip()
                    )
                    browser_action = json.loads(browser_action_json)
                    
                    logger.info(f"🎯 Executing browser action: {browser_action}")
                    action_name = browser_action.get("action")
                    if (
                        action_name in {"go_to_url", "navigate", "goto"}
                        and isinstance(browser_action.get("url"), str)
                        and "localhost:3000/api/" in browser_action["url"]
                    ):
                        messages.append({
                            "role": "assistant",
                            "content": (
                                "[browser] Skipping navigation to internal API endpoint. Stay on the live webpage and use scrolling or element interaction instead."
                            )
                        })
                        handled_tool = True
                        continue
                    
                    execution_preview = {
                        "type": "tool_execution",
                        "tool": "browser",
                        "action": action_name or browser_action.get("action", "browser"),
                        "url": browser_action.get("url"),
                        "query": browser_action.get("query"),
                    }
                    yield emit_event(
                        {k: v for k, v in execution_preview.items() if v is not None},
                        trace_id,
                    )

                    browser_event = {
                        "type": "browser_action",
                        "action": action_name or browser_action.get("action", "browser"),
                        "url": browser_action.get("url"),
                        "query": browser_action.get("query"),
                        "description": browser_action.get("goal") or browser_action.get("description"),
                    }
                    yield emit_event(
                        {k: v for k, v in browser_event.items() if v is not None},
                        trace_id,
                    )

                    # Pass session_id to browser action for evidence collection
                    browser_action_with_session = browser_action.copy()
                    browser_action_with_session["session_id"] = research_session_id
                    execution_result = await _execute_browser_action(
                        browser_action_with_session,
                        trace_id=trace_id,
                    )
                    status_text = "success" if execution_result.get("success") else "error"
                    rango_hints = execution_result.get("rango_hints") or []
                    page_metrics = execution_result.get("page_metrics") or {}
                    tool_details = {
                        "payload": execution_result,
                        "vision_analysis": execution_result.get("vision_analysis"),
                        "screenshot_path": execution_result.get("screenshot_path"),
                        "rango_hints": rango_hints,
                        "page_metrics": page_metrics
                    }
                    yield emit_event(
                        {
                            "type": "tool_result",
                            "tool": "browser",
                            "status": status_text,
                            "message": execution_result.get("error")
                            or f"Executed {execution_result.get('request_payload', {}).get('action')}",
                            "details": tool_details,
                        },
                        trace_id,
                    )
                    
                    # Store evidence from browser action if successful
                    if execution_result.get("success"):
                        action_name = browser_action.get("action", "browser")
                        async for evidence_event in store_evidence_from_browser_action(action_name, execution_result, browser_action):
                            yield evidence_event
                        
                        # Check synthesis readiness after storing evidence
                        synthesis_ready, event_data = await check_synthesis_guard()
                        if event_data:
                            yield emit_event(event_data, trace_id)
                        if synthesis_ready and not synthesis_triggered:
                            synthesis_triggered = True
                            exploration_tracker.update_phase('synthesizing')
                            synthesis_prompt = await synthesis_guard.get_synthesis_prompt(research_session_id)
                            
                            yield emit_event(
                                {
                                    "type": "research_progress",
                                    "phase": "synthesis",
                                    "message": "Research quota met - triggering synthesis phase",
                                    "synthesis_prompt": synthesis_prompt,
                                },
                                trace_id,
                            )
                            
                            messages.append({
                                "role": "system",
                                "content": synthesis_prompt
                            })
                    
                    summary_status = status_text
                    action_name = browser_action.get("action", "browser")
                    messages.append({
                        "role": "assistant",
                        "content": (
                            f"[browser] `{action_name}` → {summary_status}; scrollY={page_metrics.get('scrollY')}, "
                            f"hasMoreBelow={page_metrics.get('hasMoreContentBelow')}"
                        )
                    })
                    if action_name == "web_search":
                        if execution_result.get("success"):
                            query = execution_result.get("request_payload", {}).get("params", {}).get("query")
                            if not query:
                                query = browser_action.get("query")
                            if query:
                                # Update exploration tracker for search phase
                                exploration_tracker.update_phase('searching')
                                
                                # Get SERP results for research progress
                                serp_results = execution_result.get("serp_results", {})
                                if serp_results.get("success"):
                                    results_count = len(serp_results.get("results", []))
                                    yield emit_event(
                                        {
                                            "type": "research_progress",
                                            "phase": "search",
                                            "message": f"SERP parsed with {results_count} organic results",
                                            "serp_results": serp_results.get("results", [])[:3],
                                        },
                                        trace_id,
                                    )
                                    
                                    # Inject actual SERP results into conversation history
                                    top_results = serp_results.get("results", [])[:5]  # Top 5 results
                                    serp_summary = "SERP Results:\n"
                                    for i, result in enumerate(top_results, 1):
                                        serp_summary += f"{i}. {result.get('title', 'No title')}\n"
                                        serp_summary += f"   URL: {result.get('url', 'No URL')}\n"
                                        serp_summary += f"   Snippet: {result.get('snippet', 'No snippet')[:200]}...\n"
                                        serp_summary += f"   Relevance: {result.get('relevance_score', 'N/A')}\n\n"
                                    
                                    messages.append({
                                        "role": "system",
                                        "content": serp_summary
                                    })
                                
                                pending_search_queries.add(query)
                                search_follow_up_counts[query] = 0
                                last_search_query = query
                                messages.append({
                                    "role": "system",
                                    "content": (
                                        "Observation: Search results captured. SERP analysis complete. "
                                        "Open at least two promising results from different domains, capture their content (DOM + screenshots), "
                                        "and synthesize findings before concluding. Focus on high-relevance results from the parsed SERP. "
                                        "If this query involves tutorials, demonstrations, or visual content, also consider running youtube_search for video evidence."
                                    )
                                })
                        elif execution_result.get("structured_failure"):
                            # Handle structured failure with retry suggestion
                            error_msg = execution_result.get("error", "Search failed")
                            messages.append({
                                "role": "system",
                                "content": f"Observation: Search failed with structured error: {error_msg}. Consider retrying the search or using a different query."
                            })
                    elif action_name in {"go_to_url", "navigate", "goto"}:
                        if execution_result.get("success"):
                            url = execution_result.get("payload", {}).get("url") or execution_result.get("payload", {}).get("current_url")
                            if last_search_query and last_search_query in pending_search_queries and url and "google." not in url:
                                search_follow_up_counts[last_search_query] += 1
                            
                            # Check if we have fresh DOM capture for research
                            dom_capture = execution_result.get("dom_capture", {})
                            if dom_capture.get("success"):
                                text_excerpt = dom_capture.get("text_excerpt", "")
                                # Warn if content is too short (possible empty capture)
                                if len(text_excerpt) < 100:
                                    logger.warning(f"⚠️ Short DOM capture: {len(text_excerpt)} chars for {url}")
                                    messages.append({
                                        "role": "system",
                                        "content": f"WARNING: DOM capture from {url} is very short ({len(text_excerpt)} characters). This may indicate the page didn't load properly or has minimal content. Consider navigating to a different page or checking if the content requires scrolling/interaction."
                                    })
                                
                                # Inject actual DOM content into conversation history
                                content_summary = f"DOM Capture from {url}:\n"
                                content_summary += f"Text excerpt: {text_excerpt[:500]}{'...' if len(text_excerpt) > 500 else ''}\n"
                                content_summary += f"Size: {dom_capture.get('size_bytes', 0)} bytes, Truncated: {dom_capture.get('truncated', False)}"
                                
                                messages.append({
                                    "role": "system",
                                    "content": content_summary
                                })
                        elif execution_result.get("structured_failure"):
                            # Handle structured failure with retry suggestion
                            error_msg = execution_result.get("error", "Navigation failed")
                            messages.append({
                                "role": "system",
                                "content": f"Observation: Navigation failed with structured error: {error_msg}. Consider retrying or choosing a different URL."
                            })
                    elif action_name == "click_element":
                        if execution_result.get("success"):
                            url = execution_result.get("payload", {}).get("url") or execution_result.get("current_url", "unknown")
                            
                            # Check if fallback was used and surface warning
                            fallback_used = execution_result.get("fallback_used")
                            if fallback_used:
                                fallback_type = "JavaScript" if fallback_used == "javascript" else "force" if fallback_used == "force" else "unknown"
                                warning_msg = f"⚠️ Click on element {browser_action.get('index', 'unknown')} required {fallback_type} fallback. This may indicate the click hit Google's 'Skip to main content' link or other overlay. Navigation may not have occurred - consider choosing the result hint number instead of the accessibility overlay."
                                
                                # Emit warning event
                                yield emit_event(
                                    {
                                        "type": "click_fallback_warning",
                                        "element_index": browser_action.get('index', 'unknown'),
                                        "fallback_type": fallback_type,
                                        "message": warning_msg,
                                        "suggestion": "Choose the target result hint number instead of the 'Skip to main content' link",
                                    },
                                    trace_id,
                                )
                                
                                # Add warning to conversation history
                                messages.append({
                                    "role": "system",
                                    "content": warning_msg
                                })
                            
                            # Check if we have fresh DOM capture for research
                            dom_capture = execution_result.get("dom_capture", {})
                            if dom_capture.get("success"):
                                text_excerpt = dom_capture.get("text_excerpt", "")
                                # Warn if content is too short (possible empty capture)
                                if len(text_excerpt) < 100:
                                    logger.warning(f"⚠️ Short DOM capture after click: {len(text_excerpt)} chars for {url}")
                                    messages.append({
                                        "role": "system",
                                        "content": f"WARNING: DOM capture after click on element {browser_action.get('index', 'unknown')} is very short ({len(text_excerpt)} characters). This may indicate the page didn't load properly or the click didn't navigate to substantial content. Consider choosing a different element or verifying the navigation succeeded."
                                    })
                                
                                # Inject actual DOM content into conversation history
                                content_summary = f"DOM Capture after click on element {browser_action.get('index', 'unknown')}:\n"
                                content_summary += f"URL: {url}\n"
                                content_summary += f"Text excerpt: {text_excerpt[:500]}{'...' if len(text_excerpt) > 500 else ''}\n"
                                content_summary += f"Size: {dom_capture.get('size_bytes', 0)} bytes, Truncated: {dom_capture.get('truncated', False)}"
                                
                                messages.append({
                                    "role": "system",
                                    "content": content_summary
                                })
                        elif execution_result.get("structured_failure"):
                            # Handle structured failure with retry suggestion
                            error_msg = execution_result.get("error", "Click failed")
                            messages.append({
                                "role": "system",
                                "content": f"Observation: Click failed with structured error: {error_msg}. Consider retrying or choosing a different element."
                            })
                    elif action_name == "extract_content" and execution_result.get("success"):
                        if last_search_query and last_search_query in pending_search_queries:
                            search_follow_up_counts[last_search_query] += 1
                            if search_follow_up_counts[last_search_query] >= 2:
                                pending_search_queries.discard(last_search_query)
                                messages.append({
                                    "role": "system",
                                    "content": (
                                        "Observation: Multiple result pages analyzed. Aggregate insights and prepare a user-facing summary."
                                    )
                                })
                    elif action_name == "get_youtube_transcript":
                        if execution_result.get("status") == "success":
                            # Inject YouTube transcript into conversation history
                            transcript_summary = execution_result.get("summary", "")
                            video_id = execution_result.get("video_id", "unknown")
                            language = execution_result.get("language", "unknown")
                            duration = execution_result.get("duration_seconds", 0)
                            
                            transcript_content = f"YouTube Transcript (Video ID: {video_id}):\n"
                            transcript_content += f"Language: {language}, Duration: {duration}s\n"
                            transcript_content += f"Transcript Summary: {transcript_summary}\n"
                            
                            # Also include a snippet of the full transcript if available
                            full_transcript = execution_result.get("transcript", "")
                            if full_transcript:
                                transcript_snippet = full_transcript[:1000] + ("..." if len(full_transcript) > 1000 else "")
                                transcript_content += f"Transcript Snippet: {transcript_snippet}"
                            
                            messages.append({
                                "role": "system",
                                "content": transcript_content
                            })
                            
                            # Update research progress
                            yield emit_event(
                                {
                                    "type": "research_progress",
                                    "phase": "exploring",
                                    "message": f"YouTube transcript captured for video {video_id}",
                                    "source_type": "youtube_transcript",
                                    "video_id": video_id,
                                },
                                trace_id,
                            )
                        elif execution_result.get("status") == "error":
                            error_msg = execution_result.get("message", "Transcript fetch failed")
                            messages.append({
                                "role": "system",
                                "content": f"Observation: YouTube transcript fetch failed: {error_msg}. Consider alternative sources or manual content extraction."
                            })
                    elif action_name == "youtube_search":
                        if execution_result.get("success"):
                            query = execution_result.get("request_payload", {}).get("params", {}).get("query")
                            if not query:
                                query = browser_action.get("query")
                            if query:
                                # Update exploration tracker for search phase
                                exploration_tracker.update_phase('searching')
                                
                                # Get YouTube search results for research progress
                                results = execution_result.get("results", [])
                                total_results = execution_result.get("total_results", 0)
                                search_type = execution_result.get("search_type", "unknown")
                                
                                yield emit_event(
                                    {
                                        "type": "research_progress",
                                        "phase": "search",
                                        "message": f"YouTube search found {total_results} results",
                                        "youtube_results": results[:3],
                                    },
                                    trace_id,
                                )
                                
                                # Inject actual YouTube search results into conversation history
                                youtube_summary = f"YouTube Search Results for '{query}':\n"
                                youtube_summary += f"Search Type: {search_type}, Total Results: {total_results}\n\n"
                                for i, result in enumerate(results[:5], 1):
                                    url = result.get('url', 'No URL')
                                    youtube_summary += f"{i}. {result.get('title', 'No title')}\n"
                                    youtube_summary += f"   Channel: {result.get('channel', 'Unknown')}\n"
                                    youtube_summary += f"   Duration: {result.get('duration', 'Unknown')}\n"
                                    youtube_summary += f"   Views: {result.get('view_count', 'Unknown')}\n"
                                    youtube_summary += f"   URL: {url}\n"
                                    youtube_summary += f"   Description: {result.get('description', 'No description')[:200]}...\n\n"
                                    
                                    # Track opened URLs from YouTube search results
                                    if url and url != 'No URL':
                                        add_to_opened_urls(session_id, url)
                                        logger.info(f"🌐 Auto-tracked opened YouTube URL: {url}")

                                messages.append({
                                    "role": "system",
                                    "content": youtube_summary
                                })
                                
                                pending_search_queries.add(query)
                                search_follow_up_counts[query] = 0
                                last_search_query = query
                                messages.append({
                                    "role": "system",
                                    "content": (
                                        "Observation: YouTube search results captured. "
                                        "Consider fetching transcripts from promising videos for deeper analysis. "
                                        "Focus on high-relevance videos from the search results. "
                                        "YouTube transcripts provide structured, time-stamped content that can be easily cited in research."
                                    )
                                })
                        elif execution_result.get("structured_failure"):
                            # Handle structured failure with retry suggestion
                            error_msg = execution_result.get("error", "YouTube search failed")
                            messages.append({
                                "role": "system",
                                "content": f"Observation: YouTube search failed with structured error: {error_msg}. Consider retrying the search or using a different query."
                            })
                    
                    if (
                        action_name not in {"scroll_down", "scroll_up", "scroll_to_text"}
                        and page_metrics.get("hasMoreContentBelow")
                    ):
                        messages.append({
                            "role": "system",
                            "content": "Observation: Additional page content is available below the viewport. Issue a `scroll_down` to continue exploring before concluding."
                        })
                    handled_tool = True
                except Exception as e:
                    # Capture error message immediately to avoid scoping issues
                    error_message = str(e)
                    logger.exception(
                        "Failed to parse browser action payload",
                        extra={"trace_id": trace_id},
                    )
                    error_message = (
                        "Browser action parsing failed. Ensure the ```execute-browser``` "
                        "block contains valid JSON with an `action` field and required params."
                    )
                    messages.append(
                        {
                            "role": "assistant",
                            "content": error_message,
                        }
                    )
                    yield emit_event(
                        {
                            "type": "tool_result",
                            "tool": "browser",
                            "status": "error",
                            "message": error_message or "Failed to parse browser action payload",
                        },
                        trace_id,
                    )
                    handled_tool = True

            # Research flow gate: Check if we should block final answer
            if not handled_tool and synthesis_triggered:
                # Final answer attempt after synthesis - allow it
                yield emit_event(
                    {
                        "type": "message_complete",
                        "content": sanitized_response_content,
                    },
                    trace_id,
                )
                break
            elif not handled_tool:
                # Check if research is complete before allowing final answer
                synthesis_ready, event_data = await check_synthesis_guard()
                if event_data:
                    yield emit_event(event_data, trace_id)

                if synthesis_ready:
                    # Research complete - allow final answer
                    yield emit_event(
                        {
                            "type": "message_complete",
                            "content": sanitized_response_content,
                        },
                        trace_id,
                    )
                    break
                else:
                    # Block final answer - require more research
                    messages.append(
                        {
                            "role": "system",
                            "content": (
                                "RESEARCH INCOMPLETE: You cannot provide a final answer yet. "
                                "The synthesis guard indicates insufficient evidence has been collected. "
                                "Continue exploring by opening more search results, capturing DOM content, "
                                "or fetching YouTube transcripts to meet the research quota. "
                                "You need at least 2 distinct sources with substantial content."
                            ),
                        }
                    )
                    # Don't break - continue the conversation loop
                    handled_tool = True
        
        # End research session if complete
        if exploration_tracker and exploration_tracker.get_current_session():
            session_ended = exploration_tracker.end_session_if_complete()
            if session_ended:
                # Archive evidence pipeline for this session
                # Note: cleanup_session methods are now async archival operations
                if evidence_store:
                    await evidence_store.cleanup_session(research_session_id)
                if citation_engine:
                    await citation_engine.cleanup_session(research_session_id)
                # evidence_collector doesn't have cleanup_session, skip it
                yield emit_event(
                    {
                        "type": "research_progress",
                        "phase": "complete",
                        "message": "Research session completed and evidence pipeline archived",
                    },
                    trace_id,
                )
        
        if iteration >= max_iterations:
            logger.warning("⚠️ conversational_stream reached max tool iterations; stopping to prevent loops.")
        
    except Exception as e:
        # Capture error message immediately to avoid scoping issues
        error_message = str(e)
        logger.error(f"Error in conversational stream: {error_message}")
        # Ensure session cleanup on error
        if exploration_tracker and exploration_tracker.get_current_session():
            exploration_tracker.end_session()
        yield emit_event(
            {
                "type": "error",
                "content": error_message,
            },
            trace_id or generate_trace_id(),
        )


@router.get("/chat/conversational")
async def chat_conversational_stream(
    request: Request,
    message: str,
    session_id: Optional[str] = None,
):
    """
    SSE endpoint for conversational chat with tool access.
    Simple natural conversation - no design/plan/code workflow.
    
    Usage:
    GET /api/chat/conversational?message=Hey,%20check%20Hacker%20News
    """
    from sse_starlette.sse import EventSourceResponse
    
    # For now, start fresh conversation (later add session management)
    history = []

    # Use trace from middleware if present, else fall back.
    trace_id = getattr(request.state, "correlation_id", generate_trace_id())

    return EventSourceResponse(
        conversational_stream(message, history, session_id, trace_id),
        headers={TRACE_HEADER_NAME: trace_id},
    )


@router.post("/chat/conversational")
async def chat_conversational_post(
    request: Request,
    body: ConversationalRequest,
):
    """
    POST endpoint for conversational chat (non-streaming).
    Returns complete response after processing.
    """
    try:
        from app.llm import LLM

        llm = LLM(config_name="chat")

        # Use shared system prompt that includes the proxy statement
        from app.api.system_prompt import SYSTEM_PROMPT

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        for msg in body.conversation_history:
            messages.append({"role": msg.role, "content": msg.content})

        messages.append({"role": "user", "content": body.message})

        # Resolve trace for this non-streaming call
        trace_id = getattr(request.state, "correlation_id", generate_trace_id())

        # Get complete response
        response = await llm.ask(messages, stream=False)

        return {
            "success": True,
            "response": response,
            "session_id": body.session_id or "new_session",
            "timestamp": datetime.now().isoformat(),
            "trace_id": trace_id,
        }
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/conversational/stream")
async def chat_conversational_stream_post(
    request: Request,
    body: ConversationalRequest,
):
    """POST streaming endpoint for conversational chat."""

    history = body.conversation_history or []

    # Prefer middleware-provided trace; fall back if missing
    trace_id = getattr(request.state, "correlation_id", generate_trace_id())

    async def event_generator():
        async for chunk in conversational_stream(
            body.message,
            history,
            body.session_id,
            trace_id,
        ):
            yield f"{chunk}\n"

    return StreamingResponse(
        event_generator(),
        media_type="application/json",
        headers={TRACE_HEADER_NAME: trace_id},
    )

