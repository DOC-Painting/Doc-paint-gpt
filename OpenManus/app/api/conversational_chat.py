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
from app.synthesis_guard import get_synthesis_guard, get_synthesis_guard_with_flexible_domains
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
from app.flow.planning import PlanningTool, PlanningFlow
from app.agent.research_synthesis import synthesize_structured_understanding
from app.agent.analyst_core import AnalystEvidenceItem
from app.api.sequential_thinking_helper import emit_sequential_thinking_event

SEQUENTIAL_THINKING_ENABLED = True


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


class MessageIntent(str, Enum):
    """High-level intent classification for conversational messages."""

    TASK = "task"       # "go do work" (research/build/coding/browsing)
    INSIGHTS = "insights"  # "tell me what happened / what you know"
    CHAT = "chat"       # small talk or generic Q&A without tools


def classify_message_intent(message: str, history: List["ChatMessage"]) -> MessageIntent:
    """Classify a user message as TASK, INSIGHTS, or CHAT.

    This is a lightweight, deterministic router that separates:
    - TASK: research/build/coding actions that may use tools
    - INSIGHTS: analyst/reporting queries over internal memory only
    - CHAT: general conversation
    """

    msg_lower = message.lower().strip()

    # 1) Explicit small-talk patterns -> CHAT
    for pattern in _NON_RESEARCH_PATTERNS:
        if re.match(pattern, msg_lower, re.IGNORECASE):
            return MessageIntent.CHAT

    # 2) Short history-dependent phrases like "summarize that" -> INSIGHTS
    short_insights_phrases = {
        "summarize that",
        "summarize this",
        "give me a recap",
        "quick recap",
        "recap that",
        "recap this",
        "what happened",
    }
    if msg_lower in short_insights_phrases:
        return MessageIntent.INSIGHTS

    # 3) Keyword-based INSIGHTS detection
    insights_keywords = [
        "summary",
        "summarize",
        "recap",
        "overview",
        "report",
        "postmortem",
        "lessons",
        "insights",
        "what did you learn",
        "what did we learn",
        "what have you learned",
        "what have we learned",
        "show me the failures",
        "show me failures",
        "show me errors",
    ]
    if any(keyword in msg_lower for keyword in insights_keywords):
        return MessageIntent.INSIGHTS

    # 4) TASK detection (explicit action language or general research intent)
    task_keywords = [
        "research",
        "explore",
        "investigate",
        "look up",
        "search",
        "build",
        "implement",
        "design",
        "create",
        "debug",
        "fix",
        "refactor",
        "write code",
        "open the browser",
        "run tests",
        "deploy",
        "scrape",
    ]
    if any(keyword in msg_lower for keyword in task_keywords) or _detect_research_intent(message):
        return MessageIntent.TASK

    # 5) Fallback to CHAT for everything else
    return MessageIntent.CHAT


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
        return f"Execute web_search for '{search_query}'"
    elif topic == 'news':
        current_year = datetime.now().year
        return f"Execute web_search for '{search_query} {current_year} latest'"
    elif topic == 'tutorial':
        return f"Execute youtube_search for '{search_query}'"
    else:
        return f"Execute web_search for '{search_query}'"

# Progressive assistance templates and examples
_PROGRESSIVE_ASSISTANCE_TEMPLATES = {
    "planning_language": {
        "initial": "Avoid planning language like 'I should', 'I need to', 'Let me' - use direct action statements",
        "progressive": "Use direct execution language: 'Execute web_search for \"specific terms\"' instead of 'I should search for something'",
        "template": "```execute-browser{\"action\": \"web_search\", \"query\": \"concrete search terms here\"}```",
        "auto_synthesis_example": "Auto-synthesis: 'I need to research Graphitti Agent Memory' → 'Execute web_search for \"Graphitti Agent Memory\"'"
    },
    "missing_execution": {
        "initial": "Thought must include explicit execution language (e.g., 'run', 'execute', 'perform', 'call')",
        "progressive": "Start with 'Execute' followed by the browser action and parameters",
        "template": "Execute web_search for \"specific search terms\"",
        "auto_synthesis_example": "Auto-synthesis: 'Search for AI agents' → 'Execute web_search for \"AI agents\"'"
    },
    "missing_browser_verb": {
        "initial": "Thought must specify a browser action (search, click, extract, navigate, etc.)",
        "progressive": "Include specific browser verbs: web_search, youtube_search, go_to_url, click_element, extract_content",
        "template": "Execute web_search for \"terms\" OR Execute go_to_url for \"https://example.com\"",
        "auto_synthesis_example": "Auto-synthesis: 'Go to website' → 'Execute go_to_url for \"https://example.com\"'"
    },
    "vague_parameters": {
        "initial": "Thought must specify concrete parameters (query, URL, or target) - avoid vague terms",
        "progressive": "Be specific: Instead of 'search for it', use 'search for \"artificial intelligence agents\"'",
        "template": "Use specific search terms, full URLs, or element descriptions like 'search button' or 'login link'",
        "auto_synthesis_example": "Auto-synthesis: 'Search for it' → 'Execute web_search for \"artificial intelligence agents\"'"
    },
    "summary_thought": {
        "initial": "Thought must propose the exact next step, not summarize previous actions",
        "progressive": "Focus on the next action: 'Execute click_element on the next search result' instead of summarizing what was done",
        "template": "Execute click_element on index 2 to open the next search result",
        "auto_synthesis_example": "Auto-synthesis: 'Summary of previous steps' → 'Execute click_element on the next search result'"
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
        
        # === FIX: Prioritize interaction over search if we see "results" or "page" ===
        # This prevents the loop where "analyze results" → web_search (again)
        if any(noun in thought_lower for noun in ['results', 'result', 'page', 'list', 'links', 'link']):
            if any(verb in thought_lower for verb in ['scroll', 'down', 'view', 'see more']):
                action_type = 'scroll_down'
            else:
                # Assume they want to click a result (most common action after search)
                action_type = 'click_element'
                # Default to index 1 (usually the first organic result)
                if not params.get('index') and not params.get('target'):
                    params['index'] = 1
        # =========================================================================
        
        elif any(verb in thought_lower for verb in ['search', 'look up', 'find', 'research']):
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
            # CONTEXT-AWARE DEFAULT: After search → click, otherwise → search
            exploration_tracker = get_exploration_tracker()
            session = exploration_tracker.get_current_session()
            if session and session.current_phase == 'exploring':
                # We're in exploration phase (after web_search) - default to clicking results
                action_type = 'click_element'
                if not params.get('index'):
                    params['index'] = 2  # Default to first organic result (index 2)
            else:
                # Still searching - default to web search
                action_type = 'web_search'
    
    # Handle different rejection reasons with specific synthesis strategies
    if rejection_reason == "planning_language":
        # Convert planning phrases to execution statements
        if action_type in ['web_search', 'search']:
            # For planning language rejections, ALWAYS use the original user query for parameter extraction
            # This avoids contamination from the rejected thought's troubleshooting language
            clean_params = _auto_extract_parameters_from_query(user_query)
            query = clean_params.get('query', '')
            
            # If parameter extraction failed or returned problematic content, extract domain directly
            if not query or any(troubleshooting in query.lower() for troubleshooting in ['but i', 'timeout', 'issue', 'problem', 'trouble']):
                # Direct domain extraction from user query - bypass complex parameter extraction
                domain_patterns = [
                    r'([a-zA-Z0-9-]+\.netlify\.app)',
                    r'([a-zA-Z0-9-]+\.github\.io)',
                    r'([a-zA-Z0-9-]+\.vercel\.app)',
                    r'([a-zA-Z0-9-]+\.herokuapp\.com)',
                    r'(https?://[^\s]+)',
                    r'(www\.[^\s]+)'
                ]
                
                for pattern in domain_patterns:
                    match = re.search(pattern, user_query)
                    if match:
                        query = match.group(1)
                        break
            
            # Final fallback and cleanup
            if not query:
                query = "docpainting.netlify.app"
            
            # Ensure the query is clean and doesn't contain troubleshooting language
            query = re.sub(r'\s+', ' ', query).strip()
            
            # Final validation - if query still contains problematic content, use just the domain
            if any(word in query.lower() for word in ['but', 'timeout', 'issue', 'problem', 'trouble']):
                # Extract just the domain part
                domain_match = re.search(r'([a-zA-Z0-9-]+\.[a-zA-Z0-9-]+\.[a-zA-Z]+)', query)
                if domain_match:
                    query = domain_match.group(1)
                else:
                    query = "docpainting.netlify.app"
                
            return f"Execute web_search for '{query}'"
        
        elif action_type == 'go_to_url':
            url = params.get('url')
            if not url:
                # For single-domain research, try to extract URL from user query
                domain_patterns = [
                    r'([a-zA-Z0-9-]+\.netlify\.app)',
                    r'([a-zA-Z0-9-]+\.github\.io)',
                    r'([a-zA-Z0-9-]+\.vercel\.app)',
                    r'([a-zA-Z0-9-]+\.herokuapp\.com)'
                ]
                
                for pattern in domain_patterns:
                    match = re.search(pattern, user_query)
                    if match:
                        url = f"https://{match.group(1)}"
                        break
                
                if not url:
                    url = "https://example.com"
            return f"Execute go_to_url for '{url}'"
        
        elif action_type == 'click_element':
            # Check if we have an index (e.g., from auto-detected "analyze results")
            index = params.get('index')
            if index:
                return f"Execute click_element on index {index}"
            else:
                target = params.get('target') or "the next result"
                return f"Execute click_element on '{target}'"
        
        elif action_type == 'scroll_down':
            return "Execute scroll_down to view more content"
        
        elif action_type == 'youtube_search':
            query = params.get('query')
            if not query or any(troubleshooting in query.lower() for troubleshooting in ['but i', 'timeout', 'issue']):
                clean_params = _auto_extract_parameters_from_query(user_query)
                query = clean_params.get('query', 'relevant videos')
            return f"Execute youtube_search for '{query}'"
        
        else:
            query = params.get('query')
            if not query or any(troubleshooting in query.lower() for troubleshooting in ['but i', 'timeout', 'issue']):
                clean_params = _auto_extract_parameters_from_query(user_query)
                query = clean_params.get('query', 'specific terms')
            return f"Execute web_search for '{query}'"
    
    elif rejection_reason == "missing_execution":
        # Add explicit execution language
        if action_type in ['web_search', 'search']:
            query = params.get('query') or user_query or "concrete search terms"
            return f"Execute web_search for '{query}'"
        elif action_type == 'go_to_url':
            url = params.get('url') or "https://example.com"
            return f"Execute go_to_url for '{url}'"
        elif action_type == 'click_element':
            index = params.get('index') or 2
            return f"Execute click_element on index {index}"
        else:
            # Fallback to scroll if no clear action
            return "Execute scroll_down to view more content"
    
    elif rejection_reason == "missing_browser_verb":
        # Ensure browser verb is present and add execution language
        if action_type in ['web_search', 'search']:
            query = params.get('query') or user_query or "search terms"
            return f"Execute web_search for '{query}'"
        elif action_type == 'go_to_url':
            url = params.get('url') or "https://example.com"
            return f"Execute go_to_url for '{url}'"
        elif action_type == 'click_element':
            index = params.get('index') or 2
            return f"Execute click_element on index {index}"
        else:
            # Fallback to scroll if no clear action
            return "Execute scroll_down to view more content"
    
    elif rejection_reason == "vague_parameters":
        # Replace vague parameters with concrete ones
        if action_type in ['web_search', 'search']:
            query = params.get('query')
            if not query or query in ['it', 'that', 'this', 'something']:
                query = user_query or "detailed search terms"
            return f"Execute web_search for '{query}'"
        
        elif action_type == 'go_to_url':
            url = params.get('url')
            if not url or len(url) < 10:
                url = "https://example.com"
            return f"Execute go_to_url for '{url}'"
        
        elif action_type == 'click_element':
            index = params.get('index')
            if index:
                return f"Execute click_element on index {index}"
            else:
                # Default to first organic result
                return "Execute click_element on index 2"
        
        else:
            # Fallback to scroll if no clear action
            return "Execute scroll_down to view more content"
    
    elif rejection_reason == "summary_thought":
        # Convert summary to next action
        if action_type == 'web_search':
            query = user_query or "next aspect to research"
            return f"Execute web_search for '{query}'"
        elif action_type == 'click_element':
            return "Execute click_element on the next search result"
        elif action_type == 'scroll_down':
            return "Execute scroll_down to view more content"
        else:
            return f"Execute {action_type} to continue exploration"
    
    # Default fallback for unknown rejection reasons
    query = params.get('query') or user_query or "specific terms"
    return f"Execute web_search for '{query}'"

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
    elif action_lower in {"get_performance_metrics", "performance_metrics", "performance_audit"}:
        payload = {"action": "get_performance_metrics", "params": {}}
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
        
        # Classify high-level intent before heavy tool routing
        try:
            intent = classify_message_intent(message, history)
            logger.info(f"🧭 Message intent classified as {intent.value}")
        except Exception as e:
            logger.warning(f"Intent classification failed, defaulting to standard flow: {e}")
            intent = None
        
        # Route INSIGHTS messages directly to the Data Analyst & Insights Core,
        # avoiding browser/terminal/code tools.
        if intent == MessageIntent.INSIGHTS:
            from app.agent.analyst_core import run_analyst_query_stream
            
            history_payload: List[Dict[str, Any]] = []
            for msg in history:
                try:
                    history_payload.append(msg.dict())  # pydantic BaseModel compatibility
                except AttributeError:
                    history_payload.append(msg)
            
            async for analyst_event in run_analyst_query_stream(
                message=message,
                history=history_payload,
                session_id=session_id,
            ):
                yield emit_event(analyst_event, trace_id)
            return
        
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

        if not SEQUENTIAL_THINKING_ENABLED:
            raw_response = ""
            streamed_length = 0

            async for chunk in llm.ask_stream(messages):
                raw_response += chunk
                sanitized = _remove_tool_blocks(raw_response)
                current_length = len(sanitized)

                if current_length > streamed_length:
                    new_content = sanitized[streamed_length:]
                    if new_content:
                        yield emit_event(
                            {
                                "type": "message_chunk",
                                "content": new_content,
                            },
                            trace_id,
                        )
                    streamed_length = current_length

            sanitized_response = _remove_tool_blocks(raw_response)
            messages.append({"role": "assistant", "content": sanitized_response})

            yield emit_event(
                {
                    "type": "message_complete",
                    "content": sanitized_response,
                },
                trace_id,
            )
            return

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
        
        # Detect single-domain research targets (e.g. specific hosted apps)
        domain_patterns = [
            r'([a-zA-Z0-9-]+\.netlify\.app)',
            r'([a-zA-Z0-9-]+\.github\.io)',
            r'([a-zA-Z0-9-]+\.vercel\.app)',
            r'([a-zA-Z0-9-]+\.herokuapp\.com)'
        ]
        
        single_domain = None
        for pattern in domain_patterns:
            match = re.search(pattern, message)
            if match:
                single_domain = match.group(1)
                break
        
        if single_domain:
            logger.info(f"🎯 Single domain detected: {single_domain} - enforcing research workflow")
            # Treat single-domain requests as research (no bypass)
            research_intent_detected = True

        if research_intent_detected:
            logger.info(f"🔍 Research intent detected in message: {message}")
            extracted_params = _auto_extract_parameters_from_query(message)

            # For single-domain queries with empty extracted query, default to the domain itself
            if single_domain and not extracted_params.get('query'):
                extracted_params['query'] = single_domain
                extracted_params['topic'] = extracted_params.get('topic') or 'specific_site'
            
            # ===== INJECT RESEARCH PLAN UPFRONT =====
            # Generate multi-step plan that enforces: Search → Click top 3 → Extract → Repeat
            research_plan = f"""RESEARCH WORKFLOW PLAN (MANDATORY):

You MUST follow this exact sequence for '{extracted_params.get('query', message)[:100]}':

STEP 1: Initial Search
- Execute web_search for '{extracted_params.get('query', message)[:100]}'
- Wait for SERP results with clickable indices

STEP 2: Explore Top 3 Results (MANDATORY - NOT OPTIONAL)
- Execute click_element on index 2 (first organic result)
- Execute extract_content with goal "gather key information"
- Execute click_element on index 3 (second result)  
- Execute extract_content
- Execute click_element on index 4 (third result)
- Execute extract_content

STEP 3: Complementary Search (if needed)
- Execute web_search for related aspect
- Repeat Step 2 exploration

CRITICAL ENFORCEMENT:
- You CANNOT skip clicking - it's mandatory after every search
- SERP results show: [1] → index 2, [2] → index 3, [3] → index 4
- Extract content from EACH page visited
- Compare information from multiple sources before concluding"""

            # Inject as first system message
            messages.insert(0, {
                "role": "system",
                "content": research_plan
            })
            logger.info(f"📋 Injected mandatory research plan into LLM context")
            
            # Emit plan to UI
            yield emit_sequential_thinking_event(
                thought=f"Research plan: Search → Click indices 2,3,4 → Extract → Compare sources",
                thought_number=1,
                total_thoughts=4,
                next_thought_needed=True,
                session_id=sequential_session_id,
                metadata={"plan_type": "research_workflow", "clicks_mandatory": True}
            )
            # ===== END RESEARCH PLAN INJECTION =====
        
        iteration = 0
        max_iterations = 40
        sequential_thinking_used = False
        sequential_session_id: Optional[str] = None
        sequential_thought_counter = 0
        sequential_planning_cycle = 1  # Track which planning cycle we're in
        planning_cycle_complete = False  # Track if current cycle is finished
        executed_sequential_thinking: Set[str] = set()  # Track executed sequential thinking to prevent duplicates
        executed_normalized_thoughts: Set[str] = set()  # Track normalized thoughts for de-duplication
        accepted_thought_embeddings: List[List[float]] = []  # Track embeddings for semantic similarity checks
        
        # Research flow enforcement components
        exploration_tracker = get_exploration_tracker()
        evidence_collector = get_evidence_collector()
        evidence_normalizer = get_evidence_normalizer()
        evidence_store = get_evidence_store()
        
        # Use flexible synthesis guard for single-domain research
        # Detect if this is a single-domain research request (e.g., specific website)
        message_lower = message.lower()
        is_single_domain_research = any(pattern in message_lower for pattern in [
            'netlify.app', 'github.io', 'vercel.app', 'herokuapp.com',
            'specific website', 'this site', 'that page', 'the page', 'this page',
            'docpainting.netlify.app'  # Specific domain from user request
        ]) or any(message_lower.startswith(prefix) for prefix in [
            'can you research', 'research the', 'explore the', 'check the', 'look at the'
        ])
        
        # DIAGNOSTIC: Log domain detection
        logger.info(f"🔍 DIAGNOSTIC - Domain detection for message: '{message}'")
        logger.info(f"   - Single domain patterns matched: {is_single_domain_research}")
        logger.info(f"   - Message lower: {message_lower}")
        
        # Check for malformed [object Object] message
        if message == "[object Object]" or message_lower == "[object object]":
            logger.warning("⚠️  MALFORMED MESSAGE DETECTED: [object Object] - likely JavaScript serialization issue")
            yield json.dumps({
                "type": "error",
                "content": "I notice there seems to be an issue with the message format. The system received '[object Object]' which typically happens when a JavaScript object isn't properly serialized. Could you please rephrase your question or try sending the message again?"
            })
            return
        
        if is_single_domain_research:
            synthesis_guard = get_synthesis_guard_with_flexible_domains()
            logger.info(f"🔓 Using flexible synthesis guard for single-domain research: {message}")
        else:
            synthesis_guard = get_synthesis_guard()
            logger.info(f"🛡️ Using standard synthesis guard for multi-domain research: {message}")

        if not synthesis_guard.requirements.require_performance_evidence:
            synthesis_guard.requirements.require_performance_evidence = True
            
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
                    metrics_payload = execution_result.get("metrics") or {}
                    security_payload = execution_result.get("security_report") or {}
                    if metrics_payload:
                        url = execution_result.get("page_url") or execution_result.get("current_url") or metrics_payload.get("url")
                        try:
                            navigation = metrics_payload.get("navigation", {})
                            paints = metrics_payload.get("paints", [])
                            resource_summary = metrics_payload.get("resourceSummary", {})
                            dom_content_loaded = navigation.get("domContentLoadedEventEnd") or navigation.get("domContentLoadedEventStart")
                            load_complete = navigation.get("loadEventEnd")
                            first_paint = next((paint for paint in paints if paint.get("name") == "first-paint"), None)
                            lcp_paint = next((paint for paint in paints if paint.get("name") == "largest-contentful-paint"), None)
                            metrics_overview = {
                                "dom_content_loaded_ms": dom_content_loaded,
                                "load_event_ms": load_complete,
                                "first_paint_ms": first_paint.get("startTime") if first_paint else None,
                                "largest_paint_ms": lcp_paint.get("startTime") if lcp_paint else None,
                                "resource_count": resource_summary.get("count"),
                                "transfer_bytes": resource_summary.get("totalTransferSize"),
                            }
                            performance_evidence = await evidence_collector.collect_performance_report(
                                research_session_id,
                                url,
                                metrics_payload,
                            )
                            normalized_perf = await evidence_normalizer.normalize_evidence(_sanitize_enums(asdict(performance_evidence)))
                            await evidence_store.store_evidence(research_session_id, normalized_perf)
                            citation_key = await citation_engine.register_evidence(research_session_id, performance_evidence)

                            yield emit_event(
                                {
                                    "type": "evidence_collected",
                                    "evidence_type": "performance_report",
                                    "citation_key": citation_key,
                                    "domain": performance_evidence.domain,
                                    "quality_score": normalized_perf.content_score,
                                    "summary": performance_evidence.summary,
                                    "metrics_overview": metrics_overview,
                                    "timestamp": execution_result.get("captured_at") or datetime.now().isoformat(),
                                },
                                trace_id,
                            )

                            # Update research progress with performance summary
                            message = "Performance audit captured"
                            if load_complete is not None:
                                message += f" · Load event {int(load_complete)}ms"

                            yield emit_event(
                                {
                                    "type": "research_progress",
                                    "phase": "performance_analysis",
                                    "message": message,
                                    "details": metrics_overview,
                                    "timestamp": execution_result.get("captured_at") or datetime.now().isoformat(),
                                },
                                trace_id,
                            )
                        except Exception as perf_error:
                            logger.error(f"❌ Failed to process performance metrics for {url}: {perf_error}")

                    if security_payload:
                        try:
                            security_url = execution_result.get("page_url") or execution_result.get("current_url") or security_payload.get("url")
                            security_state = (
                                security_payload.get("securityState")
                                or security_payload.get("overallSecurityState")
                                or security_payload.get("state")
                            )
                            is_secure = security_payload.get("secure") or security_payload.get("isSecure")
                            issues = security_payload.get("issues") or security_payload.get("findings") or []

                            severity_counts: Dict[str, int] = {}
                            top_issues: List[str] = []

                            if isinstance(issues, list):
                                for issue in issues:
                                    severity = issue.get("severity") or issue.get("level") or "unknown"
                                    severity_str = str(severity).lower()
                                    severity_counts[severity_str] = severity_counts.get(severity_str, 0) + 1

                                    description = (
                                        issue.get("description")
                                        or issue.get("summary")
                                        or issue.get("message")
                                    )
                                    if description:
                                        prefix = severity_str.upper() if severity_str != "unknown" else "ISSUE"
                                        top_issues.append(f"[{prefix}] {description}")

                            security_summary = {
                                "security_state": security_state,
                                "is_secure": is_secure,
                                "severity_counts": severity_counts,
                                "top_issues": top_issues,
                            }

                            security_evidence = await evidence_collector.collect_security_report(
                                research_session_id,
                                security_url,
                                security_payload,
                            )

                            normalized_security = await evidence_normalizer.normalize_evidence(_sanitize_enums(asdict(security_evidence)))
                            await evidence_store.store_evidence(research_session_id, normalized_security)
                            citation_key = await citation_engine.register_evidence(research_session_id, security_evidence)

                            yield emit_event(
                                {
                                    "type": "evidence_collected",
                                    "evidence_type": "security_report",
                                    "citation_key": citation_key,
                                    "domain": security_evidence.domain,
                                    "quality_score": normalized_security.content_score,
                                    "summary": security_evidence.summary,
                                    "security_summary": security_summary,
                                    "timestamp": execution_result.get("captured_at") or datetime.now().isoformat(),
                                },
                                trace_id,
                            )

                            yield emit_event(
                                {
                                    "type": "research_progress",
                                    "phase": "security_analysis",
                                    "message": "Security audit captured",
                                    "details": security_summary,
                                    "timestamp": execution_result.get("captured_at") or datetime.now().isoformat(),
                                },
                                trace_id,
                            )

                        except Exception as security_error:
                            logger.error(f"❌ Failed to process security report for {url}: {security_error}")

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
                        
                        # Store in Graphitti for learning
                        try:
                            graphiti = get_graphiti()
                            episode_name = f"research_{research_session_id}_youtube_search_{datetime.now().timestamp()}"
                            episode_body = f"Evidence Type: youtube_search\nContent: {evidence.title}\nDescription: {evidence.snippet_or_transcript}\nDomain: youtube.com\nChannel: {evidence.tool_metadata.get('channel', 'Unknown')}"
                            graphiti.add_episode(
                                name=episode_name,
                                episode_body=episode_body,
                                source="youtube_search",
                                source_description=f"YouTube search result for {query}",
                                reference_time=datetime.now().isoformat(),
                                links=[research_session_id]
                            )
                            logger.info(f"📚 YouTube search result stored in Graphitti: {episode_name}")
                        except Exception as e:
                            logger.warning(f"⚠️ Failed to store YouTube search in Graphitti: {e}")
                        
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
                
                # DIAGNOSTIC: Log synthesis guard check details
                logger.info(f"🔍 DIAGNOSTIC - Synthesis guard check for {research_session_id}:")
                logger.info(f"   - Status: {synthesis_check.status.value}")
                logger.info(f"   - Ready: {is_ready}")
                logger.info(f"   - Missing requirements: {synthesis_check.missing_requirements}")
                logger.info(f"   - Current state: {synthesis_check.current_state}")
                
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
                
                # DIAGNOSTIC: Log event data being sent to frontend
                logger.info(f"🔍 DIAGNOSTIC - Research progress event data:")
                logger.info(f"   - Type: {event_data['type']}")
                logger.info(f"   - Phase: {event_data['phase']}")
                logger.info(f"   - Message: {event_data['message']}")
                logger.info(f"   - Synthesis status: {event_data['synthesis_status']}")
                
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
            # === HYBRID STREAMING: Handle both text chunks and tool calls ===
            pending_tool_calls = []  # Accumulate tool calls from stream
            
            async for chunk in llm.ask_stream(messages):
                # Check if chunk is a dict (tool calls) or string (text)
                if isinstance(chunk, dict) and chunk.get("type") == "tool_calls":
                    # NEW: Handle OpenAI-style tool calls
                    pending_tool_calls = chunk.get("tool_calls", [])
                    logger.info(f"🔧 Received {len(pending_tool_calls)} tool calls from LLM")
                    # Don't stream tool calls to UI - they'll be executed
                    continue
                
                # Handle text chunks (backward compatible)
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
            
            # === PROCESS OPENAI-STYLE TOOL CALLS (NEW: hybrid mode) ===
            if pending_tool_calls:
                logger.info(f"🔧 Processing {len(pending_tool_calls)} OpenAI-style tool calls")
                for tool_call in pending_tool_calls:
                    function_name = tool_call.get("function", {}).get("name")
                    function_args_str = tool_call.get("function", {}).get("arguments", "{}")
                    
                    try:
                        function_args = json.loads(function_args_str)
                        logger.info(f"🔧 Executing tool via API: {function_name} with args: {function_args}")
                        
                        # Map function names to browser API payloads
                        browser_action = None
                        if function_name == "web_search":
                            browser_action = {
                                "action": "web_search",
                                "query": function_args.get("query", "")
                            }
                        elif function_name == "click_element":
                            browser_action = {
                                "action": "click_element",
                                "index": function_args.get("index", 0)
                            }
                        elif function_name == "navigate":
                            browser_action = {
                                "action": "navigate",
                                "url": function_args.get("url", "")
                            }
                        elif function_name == "extract_content":
                            browser_action = {
                                "action": "extract_content",
                                "goal": function_args.get("goal", "")
                            }
                        elif function_name == "youtube_search":
                            browser_action = {
                                "action": "youtube_search",
                                "query": function_args.get("query", "")
                            }
                        
                        # Execute via browser API if mapped
                        if browser_action:
                            yield emit_event({
                                "type": "tool_call_executing",
                                "function": function_name,
                                "arguments": function_args
                            }, trace_id)
                            
                            # Call the browser API endpoint (same as code fence execution)
                            execution_result = await _execute_browser_action(browser_action, trace_id)
                            
                            # Emit result
                            yield emit_event({
                                "type": "browser_action",
                                "action": browser_action.get("action"),
                                "result": execution_result,
                            }, trace_id)
                            
                            # Store evidence and update context (same as code fence flow)
                            if execution_result.get("success"):
                                action_name = browser_action.get("action", "browser")
                                async for evidence_event in store_evidence_from_browser_action(action_name, execution_result, browser_action):
                                    yield evidence_event
                                
                                # Add observation to messages
                                messages.append({
                                    "role": "system",
                                    "content": f"Tool {function_name} executed successfully. Result: {execution_result.get('payload', {})}"
                                })
                        else:
                            logger.warning(f"Unknown function name from LLM: {function_name}")
                        
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse tool arguments for {function_name}: {e}")
                        continue
                    except Exception as e:
                        logger.error(f"Failed to execute tool {function_name}: {e}")
                        continue
                
                handled_tool = True
            # === END OPENAI-STYLE TOOL CALLS ===
            
            # Use raw content for tool detection (contains execute-* blocks) - BACKWARD COMPATIBLE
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
                    
                    # Handle both formats: flat {"thought": "..."} and nested {"currentThought": {"text": "..."}}
                    thought = seq_payload.get("thought") or seq_payload.get("summary")
                    if not thought:
                        # Check for MCP server format: currentThought.text
                        current_thought = seq_payload.get("currentThought", {})
                        thought = current_thought.get("text") if isinstance(current_thought, dict) else None
                    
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
                            
                            # Emit sequential_thinking event using standardized helper
                            yield emit_sequential_thinking_event(
                                thought=auto_synthesized_thought,
                                thought_number=sequential_thought_counter + 1,
                                total_thoughts=max(sequential_thought_counter + 1, 3),
                                next_thought_needed=True,
                                session_id=sequential_session_id,
                                metadata={"auto_synthesized": True, "trace_id": trace_id}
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
                                    # Match both "query 'X'" and "for 'X'" patterns
                                    query_match = re.search(r"(?:query|for) '([^']+)'", auto_synthesized_thought)
                                    if query_match:
                                        auto_params["query"] = query_match.group(1)
                                elif "click_element" in auto_synthesized_thought:
                                    auto_action_type = "click_element"
                                    # Try to extract index from "index N" or "index: N" format
                                    index_match = re.search(r"index:?\s*(\d+)", auto_synthesized_thought)
                                    if index_match:
                                        auto_params["index"] = int(index_match.group(1))
                                    else:
                                        # Default to index 1 if not specified
                                        auto_params["index"] = 1
                                elif "scroll_down" in auto_synthesized_thought:
                                    auto_action_type = "scroll_down"
                                    auto_params["scroll_amount"] = 500
                                elif "go_to_url" in auto_synthesized_thought:
                                    auto_action_type = "go_to_url"
                                    url_match = re.search(r"url '([^']+)'", auto_synthesized_thought)
                                    if url_match:
                                        auto_params["url"] = url_match.group(1)
                                elif "youtube_search" in auto_synthesized_thought:
                                    auto_action_type = "youtube_search"
                                    # Match both "query 'X'" and "for 'X'" patterns
                                    query_match = re.search(r"(?:query|for) '([^']+)'", auto_synthesized_thought)
                                    if query_match:
                                        auto_params["query"] = query_match.group(1)
                                
                                if auto_action_type and auto_params:
                                    logger.info(f"✅ Extracted action: {auto_action_type} with params: {auto_params}")
                                    # === DUPLICATE SEARCH PREVENTION ===
                                    # If this is a web_search, check if we already executed this query
                                    duplicate_search_prevented = False
                                    if auto_action_type == "web_search":
                                        query = auto_params.get("query", "")
                                        if is_query_executed(research_session_id, query):
                                            logger.warning(f"🚫 Duplicate search prevented: '{query}' already executed")
                                            logger.info(f"💡 Skipping duplicate search - LLM must choose a different action")
                                            
                                            # Emit rejection feedback to LLM (as warning, not error)
                                            yield emit_event(
                                                {
                                                    "type": "warning",
                                                    "message": f"🔄 Search already executed. Exploring results instead...",
                                                    "duplicate_search": True,
                                                    "suggestion": "Click on search results or scroll to find relevant links"
                                                },
                                                trace_id
                                            )
                                            
                                            # Skip this iteration and force LLM to re-plan
                                            duplicate_search_prevented = True
                                            continue  # Skip to next iteration
                                    # ====================================
                                    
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
                                    
                                    # Build strong message if duplicate search was prevented
                                    tool_message = execution_result.get("error") or f"Executed {auto_action_type}"
                                    if duplicate_search_prevented:
                                        tool_message = (
                                            "🛑 DUPLICATE SEARCH PREVENTED.\n"
                                            "ACTION ALTERED: The system automatically clicked the first search result.\n"
                                            "CURRENT STATE: You are now on a website page.\n"
                                            "NEXT STEP: Do NOT search again. Use extract_content or analyze the current page."
                                        )
                                    
                                    yield emit_event(
                                        {
                                            "type": "tool_result",
                                            "tool": "browser",
                                            "status": status_text,
                                            "message": tool_message,
                                            "details": tool_details,
                                            "auto_synthesized": True,
                                            "duplicate_prevented": duplicate_search_prevented
                                        },
                                        trace_id,
                                    )
                                    
                                    # Emit browser state with Rango hints for frontend overlay
                                    if execution_result.get("success"):
                                        yield emit_event(
                                            {
                                                "type": "browser_state",
                                                "url": execution_result.get("url"),
                                                "title": execution_result.get("title"),
                                                "screenshot": execution_result.get("screenshot_path"),
                                                "rango_hints": execution_result.get("rango_hints", []),
                                                "page_metrics": execution_result.get("page_metrics", {})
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
                                                    serp_results = execution_result.get("serp_results", {})
                                                    if serp_results.get("success"):
                                                        results = serp_results.get("results", [])
                                                        if results:
                                                            # Create a comprehensive summary of TOP 10 search results
                                                            result_summary = f"✅ SEARCH COMPLETE: Found {len(results)} results for '{query}'\n\n"
                                                            result_summary += "📋 TOP 10 SEARCH RESULTS:\n"
                                                            result_summary += "=" * 80 + "\n\n"
                                                            
                                                            # Show up to 10 results with full details
                                                            for i, result in enumerate(results[:10], 1):
                                                                result_summary += f"[{i}] **{result.get('title', 'No title')}**\n"
                                                                result_summary += f"    🔗 URL: {result.get('url', 'No URL')}\n"
                                                                snippet = result.get('snippet', '')
                                                                if snippet:
                                                                    result_summary += f"    📝 Snippet: {snippet[:400]}{'...' if len(snippet) > 400 else ''}\n"
                                                                result_summary += "\n"
                                                            
                                                            result_summary += "=" * 80 + "\n\n"
                                                            result_summary += "🎯 NEXT STEPS - IMPORTANT INSTRUCTIONS:\n"
                                                            result_summary += "1. **ANALYZE** the 10 results above carefully\n"
                                                            result_summary += "2. **SELECT** the top 3 most relevant websites that will best answer the query\n"
                                                            result_summary += "3. **EXPLAIN** your selection reasoning in 1-2 sentences\n"
                                                            result_summary += "4. **SCRAPE** those 3 websites by using click_element for each:\n"
                                                            result_summary += "   - First: click_element index <N> (where N is the result number + 1, e.g., result [1] = index 2)\n"
                                                            result_summary += "   - Wait for page load and DOM capture\n"
                                                            result_summary += "   - Then click the next selected result\n"
                                                            result_summary += "   - Repeat for all 3 selections\n"
                                                            result_summary += "5. **SYNTHESIZE** findings from all 3 sources into a comprehensive answer\n\n"
                                                            result_summary += "⚠️ DO NOT run another web_search for this query - the results are already here!\n"
                                                            result_summary += "⚠️ NOTE: Result [1] maps to click_element index 2, [2] → index 3, [3] → index 4, etc."
                                                            
                                                            # CRITICAL: Add search results to conversation so LLM can see them
                                                            messages.append({
                                                                "role": "system",
                                                                "content": result_summary
                                                            })
                                                            logger.info(f"📥 Injected search results into conversation: {len(results)} results")
                                                            
                                                            # Mark this query as executed AFTER injecting results
                                                            add_to_executed_searches(session_id, query)
                                                            
                                                        else:
                                                            logger.warning(f"⚠️ SERP parsing succeeded but found 0 results for '{query}'")
                                                            # Still mark as executed to prevent infinite retries
                                                            add_to_executed_searches(session_id, query)
                                                    else:
                                                        logger.warning(f"⚠️ SERP parsing failed for '{query}': {serp_results.get('error', 'Unknown error')}")
                                                        # Still mark as executed to prevent infinite retries
                                                        add_to_executed_searches(session_id, query)
                                    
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
                                    logger.warning(f"⚠️ Failed to extract action from auto-synthesized thought: '{auto_synthesized_thought}' | action_type={auto_action_type} | params={auto_params}")
                                    messages.append({
                                        "role": "system",
                                        "content": (
                                            f"Observation: Plan step auto-synthesized: {auto_synthesized_thought}\n\n"
                                            f"⚠️ Could not extract executable parameters. Use exact format: 'Execute web_search for 'your query here''"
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
                    
                    # === DETECT NEW PLANNING CYCLE ===
                    # If previous cycle completed and LLM starts with thought_number=1, it's a new cycle
                    incoming_thought_number = seq_payload.get("thought_number")
                    if planning_cycle_complete and (not incoming_thought_number or incoming_thought_number == 1):
                        # Start new planning cycle
                        sequential_planning_cycle += 1
                        sequential_thought_counter = 0
                        planning_cycle_complete = False
                        logger.info(f"🔄 Starting NEW planning cycle {sequential_planning_cycle} (counter reset)")
                        
                        # Emit cycle transition event
                        yield emit_event({
                            "type": "planning_cycle_transition",
                            "new_cycle": sequential_planning_cycle,
                            "message": f"Starting Planning Cycle {sequential_planning_cycle}"
                        }, trace_id)
                    # === END NEW CYCLE DETECTION ===
                    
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

                        # Emit sequential thinking step for sidebar display using standardized helper
                        thought_record = seq_result.get("thought_recorded", {})
                        thought_summary = thought_record.get("thought") or thought
                        yield emit_sequential_thinking_event(
                            thought=thought_summary,
                            thought_number=thought_record.get('thought_number', seq_payload['thought_number']),
                            total_thoughts=seq_payload.get('total_thoughts', 3),
                            next_thought_needed=seq_payload.get('next_thought_needed', True),
                            session_id=sequential_session_id,
                            metadata={"trace_id": trace_id}
                        )
                        
                        # === SEQUENTIAL THINKING PROGRESS TRACKING ===
                        # Track completed steps and provide feedback like click quota
                        current_step = seq_payload.get('thought_number', sequential_thought_counter)
                        total_steps = seq_payload.get('total_thoughts', 3)
                        steps_remaining = total_steps - current_step
                        next_thought_needed = seq_payload.get('next_thought_needed', True)
                        
                        # Detect if this cycle is complete
                        cycle_complete = (current_step >= total_steps or not next_thought_needed)
                        if cycle_complete and not planning_cycle_complete:
                            planning_cycle_complete = True
                            logger.info(f"✅ Planning cycle {sequential_planning_cycle} complete! Ready for execution phase.")
                        
                        # Emit progress event to UI
                        yield emit_event({
                            "type": "sequential_thinking_progress",
                            "current_step": current_step,
                            "total_steps": total_steps,
                            "steps_remaining": steps_remaining,
                            "planning_cycle": sequential_planning_cycle,
                            "planning_complete": cycle_complete
                        }, trace_id)
                        
                        if next_thought_needed and steps_remaining > 0:
                            progress_msg = (
                                f"✅ Planning Cycle {sequential_planning_cycle}: Step {current_step}/{total_steps} complete.\n"
                                f"🎯 Continue with {steps_remaining} more planning steps, then execute browser actions."
                            )
                        elif cycle_complete:
                            progress_msg = (
                                f"✅ Planning Cycle {sequential_planning_cycle} COMPLETE! All {total_steps} planning steps finished.\n"
                                f"🚀 Execute browser actions from your plan now.\n\n"
                                f"💡 After execution, you may:\n"
                                f"   - Synthesize findings and respond to user\n"
                                f"   - Start Planning Cycle {sequential_planning_cycle + 1} with ```execute-sequential-thinking``` (thought_number: 1) if more research needed"
                            )
                        else:
                            progress_msg = (
                                f"✅ Cycle {sequential_planning_cycle}, Step {current_step}/{total_steps} complete. Execute the next browser action from your plan."
                            )
                        
                        # Only add system observation to conversation, not the sequential thinking content
                        messages.append({
                            "role": "system",
                            "content": progress_msg
                        })
                        # === END PROGRESS TRACKING ===
                        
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
            
            # === FIX: Changed from elif to if - allows parallel processing ===
            # LLM can now output both sequential-thinking AND browser action in one turn
            if "```execute-browser" in raw_response_content:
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
                
                # Optional sequential thinking reminder for complex workflows
                # Only remind on FIRST browser action if no thinking was used
                browser_actions_count = len([m for m in messages if m.get("role") == "system" and "browser" in m.get("content", "").lower()])
                if not sequential_thinking_used and browser_actions_count == 0:
                    # Soft reminder for first action only - don't block execution
                    reminder = (
                        "💡 Tip: For complex multi-step workflows, consider using ```execute-sequential-thinking``` first to plan your approach. "
                        "For simple actions, you can proceed directly with ```execute-browser```."
                    )
                    messages.append({"role": "system", "content": reminder})
                    # Don't block - let the action proceed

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
                    
                    # === FIX #2: DUPLICATE SEARCH PREVENTION IN MAIN EXECUTION PATH ===
                    if action_name == "web_search":
                        query = browser_action.get("query", "")
                        
                        # Check duplicate
                        if is_query_executed(research_session_id, query):
                            logger.warning(f"🚫 Duplicate search prevented in main path: '{query}' already executed")
                            yield emit_event(
                                {
                                    "type": "warning",
                                    "message": f"🔄 Search '{query[:50]}...' already executed. Choose a different action: click_element, scroll_down, or go_to_url.",
                                    "duplicate_search": True,
                                    "suggestion": "Click on search results or explore existing page content"
                                },
                                trace_id
                            )
                            messages.append({
                                "role": "system",
                                "content": f"The search '{query[:50]}...' was already executed. You have the results. Now explore them by clicking links, scrolling, or extracting content. Do NOT search again."
                            })
                            handled_tool = True
                            continue
                        
                        # === CLICK QUOTA ENFORCEMENT ===
                        # Block searches if click quota not met (3 clicks per search minimum)
                        total_searches = len(pending_search_queries)
                        total_clicks = sum(search_follow_up_counts.values())
                        clicks_needed = total_searches * 3
                        
                        if total_searches > 0 and total_clicks < clicks_needed:
                            clicks_short = clicks_needed - total_clicks
                            logger.warning(f"🚫 Search blocked: {total_searches} searches done, {total_clicks} clicks done. Need {clicks_short} more clicks!")
                            yield emit_event(
                                {
                                    "type": "warning",
                                    "message": f"🚨 Search blocked! You must click {clicks_short} more results before searching again.",
                                    "clicks_required": clicks_short,
                                    "quota_enforcement": True
                                },
                                trace_id
                            )
                            messages.append({
                                "role": "system",
                                "content": (
                                    f"🚫 SEARCH BLOCKED BY QUOTA ENFORCEMENT\n\n"
                                    f"You have performed {total_searches} searches but only {total_clicks} clicks.\n"
                                    f"Minimum required: {clicks_needed} clicks ({total_searches} × 3)\n"
                                    f"YOU MUST COMPLETE {clicks_short} MORE CLICKS before you can search again.\n\n"
                                    f"Execute click_element on indices 2, 3, 4 from your last SERP results.\n"
                                    f"This is enforced by your research plan and is non-negotiable."
                                )
                            })
                            handled_tool = True
                            continue
                        # === END CLICK QUOTA ENFORCEMENT ===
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
                    
                    # Emit browser state with Rango hints for frontend overlay
                    if execution_result.get("success"):
                        yield emit_event(
                            {
                                "type": "browser_state",
                                "url": execution_result.get("url"),
                                "title": execution_result.get("title"),
                                "screenshot": execution_result.get("screenshot_path"),
                                "rango_hints": rango_hints,
                                "page_metrics": page_metrics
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
                                    
                                    # Inject actual SERP results into conversation history with clickable indices
                                    top_results = serp_results.get("results", [])[:5]  # Top 5 results
                                    rango_hints = execution_result.get("rango_hints", [])
                                    
                                    serp_summary = "SERP Results (with clickable indices):\n"
                                    for i, result in enumerate(top_results, 1):
                                        # Map SERP result position to click_element index
                                        # Result [1] = index 2, [2] = index 3, etc. (system prompt line 23)
                                        click_index = i + 1
                                        serp_summary += f"[{i}] {result.get('title', 'No title')} → click_element index {click_index}\n"
                                        serp_summary += f"    URL: {result.get('url', 'No URL')}\n"
                                        serp_summary += f"    Snippet: {result.get('snippet', 'No snippet')[:200]}...\n"
                                        serp_summary += f"    Relevance: {result.get('relevance_score', 'N/A')}\n\n"
                                    
                                    # Add summary of available clickable elements
                                    if rango_hints:
                                        serp_summary += f"\n📍 {len(rango_hints)} clickable elements detected on page.\n"
                                        serp_summary += f"To click a search result: use click_element with index 2-{len(top_results)+1}\n"
                                    
                                    messages.append({
                                        "role": "system",
                                        "content": serp_summary
                                    })
                                    logger.info(f"📋 Added SERP summary with {len(top_results)} clickable results to conversation context")
                                
                                pending_search_queries.add(query)
                                search_follow_up_counts[query] = 0
                                last_search_query = query
                                
                                # Track total clicks vs searches to enforce exploration
                                total_searches = len(pending_search_queries)
                                total_clicks = sum(search_follow_up_counts.values())
                                
                                click_directive = (
                                    "Observation: Search results captured. SERP analysis complete. "
                                    f"\n\n🚨 MANDATORY EXPLORATION CHECKPOINT 🚨\n"
                                    f"Total searches: {total_searches} | Total clicks: {total_clicks}\n"
                                    f"Minimum required: {total_searches * 3} clicks ({total_searches} searches × 3 clicks each)\n"
                                    f"YOU ARE SHORT BY {(total_searches * 3) - total_clicks} CLICKS\n\n"
                                    f"NEXT ACTION REQUIRED: Execute click_element on the top 3 promising results.\n"
                                    "Use exact indices from SERP:\n"
                                    f"  - First result: Execute click_element on index 2\n"
                                    f"  - Second result: Execute click_element on index 3\n"
                                    f"  - Third result: Execute click_element on index 4\n\n"
                                    "After EACH click, execute extract_content to gather information.\n\n"
                                    "🔒 SEARCH BLOCKED: You CANNOT execute another web_search until you complete "
                                    f"{(total_searches * 3) - total_clicks} more clicks. This is non-negotiable per your research plan.\n"
                                    "Click → Extract → Click → Extract → Click → Extract → THEN you may search again."
                                )
                                messages.append({
                                    "role": "system",
                                    "content": click_directive
                                })
                                logger.info(f"📌 HARD ENFORCEMENT: {total_searches} searches, {total_clicks} clicks. Need {(total_searches * 3) - total_clicks} more clicks before next search.")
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
                            
                            # === INCREMENT CLICK COUNTER FOR QUOTA TRACKING ===
                            # Track clicks to enforce exploration quota (3 clicks per search)
                            if last_search_query and last_search_query in pending_search_queries:
                                search_follow_up_counts[last_search_query] += 1
                                total_searches = len(pending_search_queries)
                                total_clicks = sum(search_follow_up_counts.values())
                                clicks_needed = total_searches * 3
                                logger.info(f"✅ Click registered! Total: {total_clicks}/{clicks_needed} clicks for {total_searches} searches")
                                
                                # Emit progress update to UI
                                yield emit_event({
                                    "type": "click_quota_progress",
                                    "total_searches": total_searches,
                                    "total_clicks": total_clicks,
                                    "clicks_needed": clicks_needed,
                                    "clicks_remaining": max(0, clicks_needed - total_clicks)
                                }, trace_id)
                            # === END CLICK COUNTER INCREMENT ===
                            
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
                            
                            # Add quota progress message after successful click
                            if last_search_query and last_search_query in pending_search_queries:
                                total_searches = len(pending_search_queries)
                                total_clicks = sum(search_follow_up_counts.values())
                                clicks_needed = total_searches * 3
                                clicks_remaining = clicks_needed - total_clicks
                                
                                if clicks_remaining > 0:
                                    quota_msg = (
                                        f"✅ Click registered! Exploration progress: {total_clicks}/{clicks_needed} clicks completed.\n"
                                        f"🎯 Continue clicking {clicks_remaining} more results before your next search is allowed."
                                    )
                                else:
                                    quota_msg = (
                                        f"✅ Click quota MET! {total_clicks}/{clicks_needed} clicks completed.\n"
                                        f"🚀 You may now execute your next web_search or synthesize your findings."
                                    )
                                
                                messages.append({
                                    "role": "system",
                                    "content": quota_msg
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
                
                # NEW: Generate structured synthesis packet after research completes
                try:
                    logger.info("🔬 Generating structured synthesis for research session...")
                    
                    # Build evidence items from collected evidence
                    evidence_items = []
                    if evidence_store:
                        # Query evidence from the session
                        from app.evidence_store import EvidenceQuery
                        evidence_query = EvidenceQuery(
                            session_id=research_session_id,
                            min_content_score=0.5,  # Correct parameter name
                            limit=20
                        )
                        session_evidence = await evidence_store.query_evidence(evidence_query)
                        
                        # Convert to AnalystEvidenceItem format
                        for i, ev in enumerate(session_evidence):
                            evidence_items.append(AnalystEvidenceItem(
                                id=ev.id or f"evidence_{i}",
                                source=ev.source or "research_session",
                                type=ev.type or "knowledge",
                                summary=ev.summary or ev.content[:500] if ev.content else "",
                                created_at=ev.created_at.isoformat() if hasattr(ev, 'created_at') and ev.created_at else datetime.now().isoformat(),
                                quality_score=ev.quality_score,
                                metadata=ev.metadata or {}
                            ))
                    
                    # Build telemetry from session
                    telemetry = {
                        "search_queries_used": list(pending_search_queries) if pending_search_queries else [],
                        "tasks_completed": [],
                        "session_id": research_session_id
                    }
                    
                    # Generate structured synthesis
                    structured_synthesis = await synthesize_structured_understanding(
                        goal=message,
                        evidence=evidence_items,
                        telemetry=telemetry
                    )
                    
                    # Emit structured synthesis event
                    if structured_synthesis:
                        logger.info(f"✅ Structured synthesis generated with {len(structured_synthesis.build_plan)} build steps")
                        yield emit_event(
                            {
                                "type": "structured_synthesis",
                                "data": structured_synthesis.model_dump()
                            },
                            trace_id,
                        )
                    else:
                        logger.warning("⚠️ Structured synthesis returned None")
                        
                except Exception as synth_err:
                    logger.error(f"❌ Failed to generate structured synthesis: {synth_err}", exc_info=True)
                    # Don't fail the whole research session if synthesis fails
        
        if iteration >= max_iterations:
            logger.warning("⚠️ conversational_stream reached max tool iterations; stopping to prevent loops.")
            
            # === EMERGENCY SYNTHESIS PARACHUTE ===
            # Don't just stop! Try to synthesize what we have so the user doesn't wait for nothing.
            try:
                logger.info("🚨 Max iterations reached - attempting emergency synthesis with available evidence...")
                
                # 1. Gather whatever evidence we have collected so far
                evidence_items = []
                if evidence_store:
                    from app.evidence_store import EvidenceQuery
                    # Use a LOWER quality threshold (0.3 instead of 0.5) for emergency synthesis
                    evidence_query = EvidenceQuery(
                        session_id=research_session_id,
                        min_content_score=0.3,  # Accept lower quality evidence in emergency (correct parameter name)
                        limit=20
                    )
                    session_evidence = await evidence_store.query_evidence(evidence_query)
                    
                    # Convert to AnalystEvidenceItem format (same as normal synthesis)
                    for i, ev in enumerate(session_evidence):
                        # CRITICAL FIX: Handle SQLAlchemy objects, Pydantic models, or Dicts
                        # ------------------------------------------------------------------
                        if isinstance(ev, dict):
                            ev_id = ev.get('id') or ev.get('evidence_id')
                            ev_content = ev.get('summary') or ev.get('content', '')
                            ev_quality = ev.get('quality_score')
                            ev_meta = ev.get('metadata', {})
                            ev_source = ev.get('source', 'unknown')
                            ev_created = ev.get('created_at')
                        else:
                            # It's an object (NormalizedEvidence)
                            ev_id = getattr(ev, 'id', None) or getattr(ev, 'evidence_id', None)
                            ev_content = getattr(ev, 'summary', None) or getattr(ev, 'content', '')
                            ev_quality = getattr(ev, 'quality_score', None)
                            ev_meta = getattr(ev, 'metadata', {})
                            ev_source = getattr(ev, 'source', 'unknown')
                            ev_created = getattr(ev, 'created_at', None)

                        # Fallback ID if everything fails
                        ev_id = str(ev_id) if ev_id else f"emergency_ev_{i}"
                        
                        # Safe created_at handling
                        if ev_created and hasattr(ev_created, 'isoformat'):
                            ev_created_str = ev_created.isoformat()
                        else:
                            ev_created_str = datetime.now().isoformat()
                        
                        evidence_items.append(AnalystEvidenceItem(
                            id=ev_id,
                            source=str(ev_source),
                            type="knowledge",
                            summary=str(ev_content)[:500],  # Truncate to save context
                            created_at=ev_created_str,
                            quality_score=float(ev_quality or 0.5),
                            metadata=ev_meta if isinstance(ev_meta, dict) else {}
                        ))
                        # ------------------------------------------------------------------
                
                # 2. Only attempt synthesis if we have SOME evidence
                if evidence_items:
                    logger.info(f"🔍 Emergency synthesis: Found {len(evidence_items)} evidence items")
                    
                    # Build telemetry marking this as emergency synthesis
                    telemetry = {
                        "search_queries_used": list(pending_search_queries) if pending_search_queries else [],
                        "tasks_completed": ["max_iterations_reached_emergency_synthesis"],
                        "session_id": research_session_id,
                        "emergency_synthesis": True,
                        "iterations_used": iteration
                    }
                    
                    # 3. Run synthesis with whatever we have
                    structured_synthesis = await synthesize_structured_understanding(
                        goal=message,
                        evidence=evidence_items,
                        telemetry=telemetry
                    )
                    
                    # 4. Emit the result so the UI doesn't break
                    if structured_synthesis:
                        logger.info(f"✅ Emergency synthesis generated with {len(structured_synthesis.build_plan)} build steps")
                        
                        # Emit warning FIRST so user knows what happened
                        yield emit_event({
                            "type": "research_warning",
                            "message": "⏱️ Research time limit reached. Generating spec based on available data. You may need to refine it manually.",
                            "severity": "warning",
                            "iterations_used": iteration,
                            "evidence_count": len(evidence_items)
                        }, trace_id)
                        
                        # Then emit the synthesis
                        yield emit_event({
                            "type": "structured_synthesis",
                            "data": structured_synthesis.model_dump(),
                            "emergency_synthesis": True
                        }, trace_id)
                    else:
                        logger.warning("⚠️ Emergency synthesis returned None")
                        yield emit_event({
                            "type": "error",
                            "content": "Research session timed out and could not generate spec. Please try a more specific query.",
                            "emergency_synthesis_failed": True
                        }, trace_id)
                else:
                    logger.warning("⚠️ No evidence collected - cannot perform emergency synthesis")
                    yield emit_event({
                        "type": "error",
                        "content": "Research session timed out with no usable data. Please try again with a different approach.",
                        "no_evidence": True
                    }, trace_id)
                    
            except Exception as emergency_err:
                logger.error(f"❌ Emergency synthesis failed: {emergency_err}", exc_info=True)
                yield emit_event({
                    "type": "error",
                    "content": f"Research session timed out and emergency synthesis failed: {str(emergency_err)}",
                    "emergency_synthesis_error": True
                }, trace_id)
            # ====================================
        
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

