#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Integration tests for repetitive sequential-thinking loop prevention system.

Tests complete flow from thought generation to rejection, including:
- Scripted session tests with repetitive thoughts
- Similarity guard activation after multiple attempts
- Browser-action ratio enforcement
- UI feedback for rejected thoughts
- Embedding cache growth and performance
"""

import pytest
import json
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime, timedelta

# Import the conversational stream function and related components
from OpenManus.app.api.conversational_chat import conversational_stream
from OpenManus.app.api.conversational_chat import _session_tool_tracking


class TestRepetitiveThoughtIntegration:
    """Integration tests for repetitive thought prevention system."""
    
    def setup_method(self):
        """Clear session tracking and state before each test."""
        _session_tool_tracking.clear()
    
    @pytest.mark.asyncio
    async def test_duplicate_thought_rejection(self):
        """Test that duplicate thoughts are properly rejected."""
        # Mock the LLM to return the same sequential thinking block multiple times
        sequential_block = '''```execute-sequential
        {
            "thought": "I will run web_search with query \"AI agents\"",
            "thought_number": 1,
            "total_thoughts": 3,
            "next_thought_needed": true
        }
        ```'''
        
        mock_llm_response = f"Let me think about this.{sequential_block}"
        
        # Mock LLM to return the same response multiple times
        with patch('OpenManus.app.api.conversational_chat.LLM') as MockLLM:
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ask_stream = AsyncMock(return_value=iter([mock_llm_response]))
            MockLLM.return_value = mock_llm_instance
            
            # Mock embedding service to return consistent embeddings
            with patch('OpenManus.app.api.conversational_chat._get_embedding') as mock_embedding:
                mock_embedding.return_value = [0.1, 0.2, 0.3, 0.4, 0.5]
                
                # Mock sequential thinking API call
                with patch('OpenManus.app.api.conversational_chat.httpx.AsyncClient') as mock_client:
                    mock_response = AsyncMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "session_id": "test_session",
                        "thought_recorded": {
                            "thought": "I will run web_search with query \"AI agents\"",
                            "thought_number": 1
                        }
                    }
                    mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
                    
                    # First execution - should succeed
                    events1 = []
                    async for event in conversational_stream(
                        message="Research AI agents",
                        history=[],
                        session_id="test_session_1",
                        trace_id="test_trace_1"
                    ):
                        events1.append(json.loads(event))
                    
                    # Second execution with same thought - should be rejected as duplicate
                    events2 = []
                    async for event in conversational_stream(
                        message="Research AI agents",  # Same message to trigger same thought
                        history=[],
                        session_id="test_session_1",  # Same session
                        trace_id="test_trace_2"
                    ):
                        events2.append(json.loads(event))
                    
                    # Check that first execution had successful sequential thinking
                    seq_thinking_events1 = [e for e in events1 if e.get('type') == 'sequential_thinking']
                    assert len(seq_thinking_events1) > 0
                    
                    # Check that second execution had thought rejection
                    rejection_events2 = [e for e in events2 if e.get('type') == 'thought_rejected']
                    assert len(rejection_events2) > 0
                    assert any(e.get('reason') == 'duplicate' for e in rejection_events2)
    
    @pytest.mark.asyncio
    async def test_semantic_similarity_rejection(self):
        """Test that semantically similar thoughts are rejected."""
        # Mock LLM to return slightly different but semantically similar thoughts
        thought_variations = [
            '''```execute-sequential
            {
                "thought": "I will search for information about artificial intelligence agents",
                "thought_number": 1,
                "total_thoughts": 3,
                "next_thought_needed": true
            }
            ```''',
            '''```execute-sequential
            {
                "thought": "I will look up details on AI-based agent systems",
                "thought_number": 1,
                "total_thoughts": 3,
                "next_thought_needed": true
            }
            ```'''
        ]
        
        mock_responses = [f"Thinking...{thought}" for thought in thought_variations]
        
        with patch('OpenManus.app.api.conversational_chat.LLM') as MockLLM:
            mock_llm_instance = AsyncMock()
            # Return different responses for each call
            mock_llm_instance.ask_stream.side_effect = [
                AsyncMock(return_value=iter([mock_responses[0]])),
                AsyncMock(return_value=iter([mock_responses[1]]))
            ]
            MockLLM.return_value = mock_llm_instance
            
            # Mock embedding service to return very similar embeddings
            with patch('OpenManus.app.api.conversational_chat._get_embedding') as mock_embedding:
                # Return embeddings that are very similar (cosine similarity > 0.8)
                mock_embedding.side_effect = [
                    [0.9, 0.8, 0.7, 0.6, 0.5],  # First thought
                    [0.89, 0.79, 0.69, 0.59, 0.49]  # Second thought - very similar
                ]
                
                # Mock sequential thinking API
                with patch('OpenManus.app.api.conversational_chat.httpx.AsyncClient') as mock_client:
                    mock_response = AsyncMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "session_id": "test_session",
                        "thought_recorded": {"thought": "test thought", "thought_number": 1}
                    }
                    mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
                    
                    # First execution - should succeed
                    events1 = []
                    async for event in conversational_stream(
                        message="Research AI",
                        history=[],
                        session_id="test_session_2",
                        trace_id="test_trace_3"
                    ):
                        events1.append(json.loads(event))
                    
                    # Second execution - should be rejected due to semantic similarity
                    events2 = []
                    async for event in conversational_stream(
                        message="Look up artificial intelligence",
                        history=[],
                        session_id="test_session_2",  # Same session
                        trace_id="test_trace_4"
                    ):
                        events2.append(json.loads(event))
                    
                    # Check for semantic duplicate rejection
                    rejection_events = [e for e in events2 if e.get('type') == 'thought_rejected']
                    semantic_rejections = [e for e in rejection_events if e.get('reason') == 'semantic_duplicate']
                    
                    assert len(semantic_rejections) > 0
                    assert semantic_rejections[0].get('similarity_score', 0) >= 0.80
    
    @pytest.mark.asyncio
    async def test_consecutive_non_actionable_rejection(self):
        """Test enforcement after consecutive non-actionable thoughts."""
        non_actionable_thoughts = [
            '''```execute-sequential
            {
                "thought": "I should look into this topic more",
                "thought_number": 1,
                "total_thoughts": 3,
                "next_thought_needed": true
            }
            ```''',
            '''```execute-sequential
            {
                "thought": "Let me think about what to search for",
                "thought_number": 2,
                "total_thoughts": 3,
                "next_thought_needed": true
            }
            ```'''
        ]
        
        mock_responses = [f"Planning...{thought}" for thought in non_actionable_thoughts]
        
        with patch('OpenManus.app.api.conversational_chat.LLM') as MockLLM:
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ask_stream.side_effect = [
                AsyncMock(return_value=iter([mock_responses[0]])),
                AsyncMock(return_value=iter([mock_responses[1]]))
            ]
            MockLLM.return_value = mock_llm_instance
            
            # Mock embedding service
            with patch('OpenManus.app.api.conversational_chat._get_embedding') as mock_embedding:
                mock_embedding.return_value = [0.1, 0.2, 0.3]
                
                # Mock sequential thinking API
                with patch('OpenManus.app.api.conversational_chat.httpx.AsyncClient') as mock_client:
                    mock_response = AsyncMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "session_id": "test_session",
                        "thought_recorded": {"thought": "test thought", "thought_number": 1}
                    }
                    mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
                    
                    # First non-actionable thought
                    events1 = []
                    async for event in conversational_stream(
                        message="Start research",
                        history=[],
                        session_id="test_session_3",
                        trace_id="test_trace_5"
                    ):
                        events1.append(json.loads(event))
                    
                    # Second non-actionable thought - should trigger enforcement
                    events2 = []
                    async for event in conversational_stream(
                        message="Continue research",
                        history=[],
                        session_id="test_session_3",  # Same session
                        trace_id="test_trace_6"
                    ):
                        events2.append(json.loads(event))
                    
                    # Check for enforcement message in system responses
                    system_events = [e for e in events2 if 'system' in str(e)]
                    enforcement_found = any(
                        'EXECUTION ENFORCEMENT' in str(e) or 'ACTIONABILITY WARNING' in str(e)
                        for e in system_events
                    )
                    
                    assert enforcement_found, "No enforcement message found after consecutive non-actionable thoughts"
    
    @pytest.mark.asyncio
    async def test_browser_action_ratio_enforcement(self):
        """Test browser-action ratio enforcement for planning loops."""
        # Create a session with many non-actionable thoughts (low action ratio)
        session_id = "test_low_action_ratio"
        
        # Simulate multiple non-actionable thoughts
        for i in range(4):
            _session_tool_tracking[session_id] = {
                'consecutive_non_actions': 2,
                'last_tool_action': datetime.now() - timedelta(minutes=5),
                'total_thoughts': i + 4,  # High total
                'actionable_thoughts': 1   # Low actionable (ratio < 0.3)
            }
        
        # Test that enforcement is triggered
        from OpenManus.app.api.conversational_chat import _update_tool_tracking
        enforcement_message = _update_tool_tracking(session_id, thought_actionable=False)
        
        assert enforcement_message is not None
        assert "EXECUTION ENFORCEMENT" in enforcement_message
        assert "immediately execute a browser tool" in enforcement_message
    
    @pytest.mark.asyncio
    async def test_embedding_cache_growth_and_performance(self):
        """Test embedding cache growth and performance metrics."""
        actionable_thoughts = [
            'I will run web_search with query "machine learning"',
            'I will execute click on "search results"',
            'I will perform navigate to "https://example.com"',
            'I will run youtube_search with query "AI tutorials"'
        ]
        
        embedding_events = []
        
        with patch('OpenManus.app.api.conversational_chat.LLM') as MockLLM:
            mock_llm_instance = AsyncMock()
            
            # Create responses for each actionable thought
            mock_responses = []
            for thought in actionable_thoughts:
                seq_block = f'''```execute-sequential
                {{
                    "thought": "{thought}",
                    "thought_number": 1,
                    "total_thoughts": 3,
                    "next_thought_needed": true
                }}
                ```'''
                mock_responses.append(f"Action: {seq_block}")
            
            mock_llm_instance.ask_stream.side_effect = [
                AsyncMock(return_value=iter([response])) for response in mock_responses
            ]
            MockLLM.return_value = mock_llm_instance
            
            # Mock embedding service to return unique embeddings
            with patch('OpenManus.app.api.conversational_chat._get_embedding') as mock_embedding:
                # Return different embeddings for each thought
                embeddings = [
                    [0.1 * i, 0.2 * i, 0.3 * i, 0.4 * i, 0.5 * i] 
                    for i in range(1, len(actionable_thoughts) + 1)
                ]
                mock_embedding.side_effect = embeddings
                
                # Mock sequential thinking API
                with patch('OpenManus.app.api.conversational_chat.httpx.AsyncClient') as mock_client:
                    mock_response = AsyncMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "session_id": "test_session",
                        "thought_recorded": {"thought": "test thought", "thought_number": 1}
                    }
                    mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
                    
                    # Execute multiple thoughts in the same session
                    session_id = "test_embedding_cache"
                    all_events = []
                    
                    for i, thought in enumerate(actionable_thoughts):
                        events = []
                        async for event in conversational_stream(
                            message=f"Research topic {i}",
                            history=[],
                            session_id=session_id,
                            trace_id=f"test_trace_{i+7}"
                        ):
                            event_data = json.loads(event)
                            events.append(event_data)
                            
                            # Collect embedding metrics events
                            if event_data.get('type') == 'embedding_metrics':
                                embedding_events.append(event_data)
                        
                        all_events.extend(events)
                    
                    # Verify embedding cache growth
                    cache_size_events = [e for e in embedding_events if e.get('action') == 'embedding_added']
                    assert len(cache_size_events) == len(actionable_thoughts)
                    
                    # Check that cache size increases with each addition
                    cache_sizes = [e.get('cache_size', 0) for e in cache_size_events]
                    assert all(cache_sizes[i] <= cache_sizes[i+1] for i in range(len(cache_sizes)-1))
                    
                    # Verify embedding dimensions are consistent
                    dimensions = [e.get('embedding_dimensions', 0) for e in cache_size_events]
                    assert all(d == 5 for d in dimensions)  # Mock embeddings are 5-dimensional
    
    @pytest.mark.asyncio
    async def test_ui_feedback_for_rejected_thoughts(self):
        """Test that UI receives proper feedback for rejected thoughts."""
        # Test all rejection types
        rejection_test_cases = [
            {
                'thought': 'I should search for something',
                'expected_reason': 'not_actionable',
                'expected_message_contains': 'planning language'
            },
            {
                'thought': 'I will run web_search',  # No parameters
                'expected_reason': 'not_actionable', 
                'expected_message_contains': 'concrete parameters'
            },
            {
                'thought': 'In summary, I have completed the research',
                'expected_reason': 'not_actionable',
                'expected_message_contains': 'summarize'
            }
        ]
        
        for test_case in rejection_test_cases:
            with patch('OpenManus.app.api.conversational_chat.LLM') as MockLLM:
                mock_llm_instance = AsyncMock()
                seq_block = f'''```execute-sequential
                {{
                    "thought": "{test_case['thought']}",
                    "thought_number": 1,
                    "total_thoughts": 3,
                    "next_thought_needed": true
                }}
                ```'''
                mock_response = f"Thinking...{seq_block}"
                mock_llm_instance.ask_stream = AsyncMock(return_value=iter([mock_response]))
                MockLLM.return_value = mock_llm_instance
                
                # Mock embedding service
                with patch('OpenManus.app.api.conversational_chat._get_embedding') as mock_embedding:
                    mock_embedding.return_value = [0.1, 0.2, 0.3]
                    
                    # Mock sequential thinking API (won't be called for rejected thoughts)
                    with patch('OpenManus.app.api.conversational_chat.httpx.AsyncClient') as mock_client:
                        # Execute and collect events
                        events = []
                        async for event in conversational_stream(
                            message="Test message",
                            history=[],
                            session_id=f"test_rejection_{test_case['expected_reason']}",
                            trace_id="test_trace_rejection"
                        ):
                            events.append(json.loads(event))
                        
                        # Check for rejection event
                        rejection_events = [e for e in events if e.get('type') == 'thought_rejected']
                        assert len(rejection_events) > 0, f"No rejection event for: {test_case['thought']}"
                        
                        rejection_event = rejection_events[0]
                        assert rejection_event.get('reason') == test_case['expected_reason']
                        assert test_case['expected_message_contains'] in rejection_event.get('message', '').lower()
                        
                        # Verify thought preview is included
                        assert 'thought_preview' in rejection_event
                        assert len(rejection_event['thought_preview']) > 0


class TestToolExecutionPatterns:
    """Test tool execution patterns and metrics tracking."""
    
    @pytest.mark.asyncio
    async def test_tool_execution_metrics(self):
        """Test tracking of tool execution patterns and action ratios."""
        session_id = "test_metrics_session"
        
        # Simulate mixed pattern of actionable and non-actionable thoughts
        thought_pattern = [True, False, True, False, False]  # True = actionable, False = non-actionable
        
        from OpenManus.app.api.conversational_chat import _update_tool_tracking
        
        for i, is_actionable in enumerate(thought_pattern):
            enforcement_message = _update_tool_tracking(session_id, thought_actionable=is_actionable)
            
            # Check tracking state
            tracking = _session_tool_tracking[session_id]
            assert tracking['total_thoughts'] == i + 1
            assert tracking['actionable_thoughts'] == sum(thought_pattern[:i+1])
            
            # Check consecutive non-actions tracking
            if not is_actionable:
                expected_consecutive = sum(1 for j in range(i, -1, -1) if not thought_pattern[j])
                assert tracking['consecutive_non_actions'] == expected_consecutive
            else:
                assert tracking['consecutive_non_actions'] == 0
            
            # Check enforcement triggers
            if tracking['consecutive_non_actions'] >= 2:
                assert enforcement_message is not None
                action_ratio = tracking['actionable_thoughts'] / tracking['total_thoughts']
                if action_ratio < 0.3:
                    assert "EXECUTION ENFORCEMENT" in enforcement_message
                else:
                    assert "ACTIONABILITY WARNING" in enforcement_message
            else:
                assert enforcement_message is None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])