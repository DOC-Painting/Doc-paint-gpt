#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Unit tests for sequential-thinking loop prevention validation functions.

Tests for:
- _normalize_thought_text
- _extract_parameters
- _validate_parameters
- _is_actionable_thought
- _check_thought_similarity
- _cosine_similarity
- _update_tool_tracking
"""

import pytest
import numpy as np
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime

# Import the functions from conversational_chat
from OpenManus.app.api.conversational_chat import (
    _normalize_thought_text,
    _extract_parameters,
    _validate_parameters,
    _is_actionable_thought,
    _check_thought_similarity,
    _cosine_similarity,
    _update_tool_tracking,
    _session_tool_tracking
)


class TestNormalizeThoughtText:
    """Test _normalize_thought_text function for text normalization and de-duplication."""
    
    def test_normalize_basic_text(self):
        """Test basic text normalization with punctuation and stop words."""
        thought = "I will search for information about AI agents and then analyze the results."
        normalized = _normalize_thought_text(thought)
        
        # Should remove stop words and punctuation, sort alphabetically
        expected_words = sorted(['search', 'information', 'about', 'agents', 'analyze', 'results'])
        normalized_words = normalized.split()
        
        assert normalized_words == expected_words
    
    def test_normalize_with_punctuation(self):
        """Test normalization with various punctuation marks."""
        thought = "Let's search for: 'AI agents', then analyze (the results); maybe?"
        normalized = _normalize_thought_text(thought)
        
        # Should remove punctuation and stop words
        assert "'" not in normalized
        assert '"' not in normalized
        assert ":" not in normalized
        assert "(" not in normalized
        assert ")" not in normalized
        assert ";" not in normalized
        assert "?" not in normalized
    
    def test_normalize_short_words(self):
        """Test that short words (<= 2 chars) are removed."""
        thought = "I am to be or not to be that is the question"
        normalized = _normalize_thought_text(thought)
        
        # Should only keep words longer than 2 characters
        assert "am" not in normalized
        assert "to" not in normalized
        assert "be" not in normalized
        assert "or" not in normalized
        assert "is" not in normalized
        assert "the" not in normalized


class TestExtractParameters:
    """Test _extract_parameters function for parameter extraction from thoughts."""
    
    def test_extract_query_parameters(self):
        """Test extraction of search query parameters."""
        test_cases = [
            ('I will search for "artificial intelligence"', 'artificial intelligence'),
            ('Run web_search with query "machine learning"', 'machine learning'),
            ('Look up "neural networks"', 'neural networks'),
            ('Find "deep learning models"', 'deep learning models'),
            ('Search "transformers architecture"', 'transformers architecture'),
        ]
        
        for thought, expected_query in test_cases:
            params = _extract_parameters(thought)
            assert params['query'] == expected_query
    
    def test_extract_url_parameters(self):
        """Test extraction of URL parameters."""
        test_cases = [
            ('Navigate to "https://example.com"', 'https://example.com'),
            ('Go to "www.google.com"', 'www.google.com'),
            ('Visit "http://localhost:8000"', 'http://localhost:8000'),
            ('Open "https://github.com"', 'https://github.com'),
        ]
        
        for thought, expected_url in test_cases:
            params = _extract_parameters(thought)
            assert params['url'] == expected_url
    
    def test_extract_target_parameters(self):
        """Test extraction of target element parameters."""
        test_cases = [
            ('Click on "search button"', 'search button'),
            ('Click "submit form"', 'submit form'),
            ('Target "login link"', 'login link'),
            ('Element "navigation menu"', 'navigation menu'),
        ]
        
        for thought, expected_target in test_cases:
            params = _extract_parameters(thought)
            assert params['target'] == expected_target
    
    def test_extract_action_type(self):
        """Test extraction of action type from browser verbs."""
        test_cases = [
            ('I will search for something', 'search'),
            ('Run web_search with query', 'web_search'),
            ('Click on the button', 'click'),
            ('Navigate to URL', 'navigate'),
            ('Extract content from page', 'extract'),
            ('Scroll down the page', 'scroll'),
        ]
        
        for thought, expected_action in test_cases:
            params = _extract_parameters(thought)
            assert params['action_type'] == expected_action


class TestValidateParameters:
    """Test _validate_parameters function for parameter validation."""
    
    def test_validate_vague_parameters(self):
        """Test rejection of vague parameter values."""
        vague_params = [
            {'query': 'look it up', 'url': None, 'target': None, 'action_type': 'search'},
            {'query': 'search for it', 'url': None, 'target': None, 'action_type': 'search'},
            {'query': 'find information', 'url': None, 'target': None, 'action_type': 'search'},
            {'query': 'get details', 'url': None, 'target': None, 'action_type': 'search'},
        ]
        
        for params in vague_params:
            is_valid, reason = _validate_parameters(params)
            assert not is_valid
            assert "too vague" in reason
    
    def test_validate_query_parameters(self):
        """Test validation of query parameters."""
        test_cases = [
            ({'query': 'it', 'url': None, 'target': None, 'action_type': 'search'}, False, "must be specific"),
            ({'query': 'that', 'url': None, 'target': None, 'action_type': 'search'}, False, "must be specific"),
            ({'query': 'ab', 'url': None, 'target': None, 'action_type': 'search'}, False, "at least 3 characters"),
            ({'query': 'artificial intelligence', 'url': None, 'target': None, 'action_type': 'search'}, True, "valid"),
        ]
        
        for params, expected_valid, expected_reason in test_cases:
            is_valid, reason = _validate_parameters(params)
            assert is_valid == expected_valid
            if not expected_valid:
                assert expected_reason in reason
    
    def test_validate_url_parameters(self):
        """Test validation of URL parameters."""
        test_cases = [
            ({'query': None, 'url': 'example.com', 'target': None, 'action_type': 'navigate'}, False, "must include protocol"),
            ({'query': None, 'url': 'http://test', 'target': None, 'action_type': 'navigate'}, False, "too short"),
            ({'query': None, 'url': 'https://example.com/page', 'target': None, 'action_type': 'navigate'}, True, "valid"),
        ]
        
        for params, expected_valid, expected_reason in test_cases:
            is_valid, reason = _validate_parameters(params)
            assert is_valid == expected_valid
            if not expected_valid:
                assert expected_reason in reason
    
    def test_validate_target_parameters(self):
        """Test validation of target parameters."""
        test_cases = [
            ({'query': None, 'url': None, 'target': 'it', 'action_type': 'click'}, False, "must specify which specific"),
            ({'query': None, 'url': None, 'target': 'button', 'action_type': 'click'}, False, "must specify which specific"),
            ({'query': None, 'url': None, 'target': 'submit button', 'action_type': 'click'}, True, "valid"),
        ]
        
        for params, expected_valid, expected_reason in test_cases:
            is_valid, reason = _validate_parameters(params)
            assert is_valid == expected_valid
            if not expected_valid:
                assert expected_reason in reason


class TestIsActionableThought:
    """Test _is_actionable_thought function for actionable thought validation."""
    
    def test_reject_planning_phrases(self):
        """Test rejection of thoughts containing planning language."""
        planning_thoughts = [
            "I should search for AI agents",
            "I need to look up information",
            "Let me check the website",
            "I would search for it",
            "I might look into this",
        ]
        
        for thought in planning_thoughts:
            is_actionable, reason = _is_actionable_thought(thought)
            assert not is_actionable
            assert "planning language" in reason
    
    def test_require_execution_statements(self):
        """Test requirement of explicit execution statements."""
        thoughts_without_execution = [
            "Search for AI agents",
            "Looking up information",
            "Checking the website",
        ]
        
        for thought in thoughts_without_execution:
            is_actionable, reason = _is_actionable_thought(thought)
            assert not is_actionable
            assert "explicit execution language" in reason
    
    def test_require_browser_verbs(self):
        """Test requirement of browser action verbs."""
        thoughts_without_browser_verbs = [
            "I will run something",
            "I will execute the plan",
            "I will perform the task",
        ]
        
        for thought in thoughts_without_browser_verbs:
            is_actionable, reason = _is_actionable_thought(thought)
            assert not is_actionable
            assert "browser action" in reason
    
    def test_require_concrete_parameters(self):
        """Test requirement of concrete parameters."""
        thoughts_without_parameters = [
            "I will run web_search",
            "I will execute click",
            "I will perform navigate",
        ]
        
        for thought in thoughts_without_parameters:
            is_actionable, reason = _is_actionable_thought(thought)
            assert not is_actionable
            assert "concrete parameters" in reason
    
    def test_reject_summary_thoughts(self):
        """Test rejection of summary/recap thoughts."""
        summary_thoughts = [
            "In summary, I have searched for AI agents",
            "To summarize the findings so far",
            "Here's an overview of what we've done",
            "Let me recap the progress",
        ]
        
        for thought in summary_thoughts:
            is_actionable, reason = _is_actionable_thought(thought)
            assert not is_actionable
            assert "summarize" in reason.lower()
    
    def test_accept_valid_actionable_thoughts(self):
        """Test acceptance of valid actionable thoughts."""
        valid_thoughts = [
            'I will run web_search with query "artificial intelligence agents"',
            'I will execute click on "search button"',
            'I will perform navigate to "https://example.com"',
            'I will run youtube_search with query "machine learning tutorials"',
        ]
        
        for thought in valid_thoughts:
            is_actionable, reason = _is_actionable_thought(thought)
            assert is_actionable, f"Thought '{thought}' rejected: {reason}"
            assert "valid" in reason


class TestCosineSimilarity:
    """Test _cosine_similarity function for vector similarity calculation."""
    
    def test_cosine_similarity_identical_vectors(self):
        """Test cosine similarity with identical vectors."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [1.0, 2.0, 3.0]
        
        similarity = _cosine_similarity(vec1, vec2)
        assert abs(similarity - 1.0) < 1e-10
    
    def test_cosine_similarity_orthogonal_vectors(self):
        """Test cosine similarity with orthogonal vectors."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]
        
        similarity = _cosine_similarity(vec1, vec2)
        assert abs(similarity - 0.0) < 1e-10
    
    def test_cosine_similarity_opposite_vectors(self):
        """Test cosine similarity with opposite vectors."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [-1.0, -2.0, -3.0]
        
        similarity = _cosine_similarity(vec1, vec2)
        assert abs(similarity - (-1.0)) < 1e-10
    
    def test_cosine_similarity_empty_vectors(self):
        """Test cosine similarity with empty vectors."""
        similarity = _cosine_similarity([], [])
        assert similarity == 0.0
    
    def test_cosine_similarity_different_lengths(self):
        """Test cosine similarity with vectors of different lengths."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [1.0, 2.0]
        
        similarity = _cosine_similarity(vec1, vec2)
        assert similarity == 0.0


class TestCheckThoughtSimilarity:
    """Test _check_thought_similarity function for semantic similarity checking."""
    
    @pytest.mark.asyncio
    async def test_no_cached_embeddings(self):
        """Test similarity check with no cached embeddings."""
        thought = "I will search for AI agents"
        session_embeddings = []
        
        is_duplicate, similarity_score = await _check_thought_similarity(thought, session_embeddings)
        
        assert not is_duplicate
        assert similarity_score == 0.0
    
    @pytest.mark.asyncio
    @patch('OpenManus.app.api.conversational_chat._get_embedding')
    async def test_embedding_generation_failure(self, mock_get_embedding):
        """Test similarity check when embedding generation fails."""
        mock_get_embedding.return_value = []
        thought = "I will search for AI agents"
        session_embeddings = [[0.1, 0.2, 0.3]]
        
        is_duplicate, similarity_score = await _check_thought_similarity(thought, session_embeddings)
        
        assert not is_duplicate
        assert similarity_score == 0.0
    
    @pytest.mark.asyncio
    @patch('OpenManus.app.api.conversational_chat._get_embedding')
    async def test_high_similarity_detection(self, mock_get_embedding):
        """Test detection of high similarity thoughts."""
        # Mock embedding that's very similar to cached one
        mock_get_embedding.return_value = [0.9, 0.8, 0.7]
        thought = "I will search for AI agents"
        session_embeddings = [[0.91, 0.81, 0.71]]  # Very similar
        
        is_duplicate, similarity_score = await _check_thought_similarity(thought, session_embeddings)
        
        assert is_duplicate
        assert similarity_score >= 0.80


class TestUpdateToolTracking:
    """Test _update_tool_tracking function for session-based tool action tracking."""
    
    def setup_method(self):
        """Clear session tracking before each test."""
        _session_tool_tracking.clear()
    
    def test_initial_session_tracking(self):
        """Test initial session tracking setup."""
        session_id = "test_session_123"
        
        result = _update_tool_tracking(session_id, thought_actionable=True)
        
        assert session_id in _session_tool_tracking
        tracking = _session_tool_tracking[session_id]
        assert tracking['total_thoughts'] == 1
        assert tracking['actionable_thoughts'] == 1
        assert tracking['consecutive_non_actions'] == 0
        assert result is None
    
    def test_consecutive_non_actions_tracking(self):
        """Test tracking of consecutive non-actionable thoughts."""
        session_id = "test_session_456"
        
        # Add two consecutive non-actionable thoughts
        result1 = _update_tool_tracking(session_id, thought_actionable=False)
        result2 = _update_tool_tracking(session_id, thought_actionable=False)
        
        tracking = _session_tool_tracking[session_id]
        assert tracking['consecutive_non_actions'] == 2
        assert tracking['total_thoughts'] == 2
        assert tracking['actionable_thoughts'] == 0
        
        # Should return enforcement message after 2 consecutive non-actions
        assert result2 is not None
        assert "EXECUTION ENFORCEMENT" in result2 or "ACTIONABILITY WARNING" in result2
    
    def test_action_ratio_enforcement(self):
        """Test enforcement based on action ratio threshold."""
        session_id = "test_session_789"
        
        # Add many non-actionable thoughts (low action ratio)
        for _ in range(5):
            _update_tool_tracking(session_id, thought_actionable=False)
        
        # Add one actionable thought
        _update_tool_tracking(session_id, thought_actionable=True)
        
        # Add two more non-actionable thoughts to trigger enforcement
        result = _update_tool_tracking(session_id, thought_actionable=False)
        
        tracking = _session_tool_tracking[session_id]
        action_ratio = tracking['actionable_thoughts'] / tracking['total_thoughts']
        
        assert action_ratio < 0.3  # Below threshold
        assert result is not None
        assert "EXECUTION ENFORCEMENT" in result
    
    def test_reset_consecutive_non_actions(self):
        """Test reset of consecutive non-actions counter."""
        session_id = "test_session_reset"
        
        # Add non-actionable thought
        _update_tool_tracking(session_id, thought_actionable=False)
        tracking = _session_tool_tracking[session_id]
        assert tracking['consecutive_non_actions'] == 1
        
        # Add actionable thought - should reset counter
        _update_tool_tracking(session_id, thought_actionable=True)
        tracking = _session_tool_tracking[session_id]
        assert tracking['consecutive_non_actions'] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])