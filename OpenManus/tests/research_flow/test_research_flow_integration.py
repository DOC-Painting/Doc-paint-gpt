"""
Integration Tests for Full Research Flow Enforcement
Tests the complete "plan → SERP triage → multi-source deep dive → synthesis" loop
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

from app.api.conversational_chat import conversational_stream
from app.exploration_tracker import get_exploration_tracker
from app.evidence_collector import get_evidence_collector
from app.evidence_store import get_evidence_store
from app.synthesis_guard import get_synthesis_guard
from app.citation_engine import get_citation_engine


class TestResearchFlowIntegration:
    """Integration tests for the complete research flow enforcement"""
    
    @pytest.fixture
    def research_session_id(self):
        return f"integration_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    @pytest.fixture
    def mock_llm_responses(self):
        """Mock LLM responses for a complete research session"""
        return {
            "planning": """```execute-sequential-thinking
{
    "thought": "I need to research the latest developments in artificial intelligence. I'll start with a web search, then explore multiple authoritative sources to gather comprehensive information.",
    "thought_number": 1,
    "total_thoughts": 3,
    "next_thought_needed": true
}
```""",
            "search": """```execute-browser
{
    "action": "web_search",
    "query": "latest developments in artificial intelligence 2024"
}
```""",
            "explore_source1": """```execute-browser
{
    "action": "go_to_url",
    "url": "https://example-ai-news.com/latest-ai-developments"
}
```""",
            "explore_source2": """```execute-browser
{
    "action": "go_to_url", 
    "url": "https://ai-research.org/2024-trends"
}
```""",
            "synthesis": """Based on my research from multiple sources, here's a comprehensive summary of the latest AI developments in 2024..."""
        }
    
    @pytest.fixture
    def mock_browser_responses(self):
        """Mock browser service responses for research flow"""
        return {
            "web_search": {
                "success": True,
                "action": "web_search",
                "query": "latest developments in artificial intelligence 2024",
                "url": "https://www.google.com/search?q=latest+developments+in+artificial+intelligence+2024",
                "title": "latest developments in artificial intelligence 2024 - Google Search",
                "serp_results": {
                    "success": True,
                    "results": [
                        {
                            "title": "AI News: Latest Developments in Artificial Intelligence",
                            "url": "https://example-ai-news.com/latest-ai-developments",
                            "snippet": "Comprehensive coverage of the latest AI breakthroughs and research in 2024",
                            "relevance_score": 0.9,
                            "position": 1
                        },
                        {
                            "title": "AI Research Institute - 2024 Trends Report",
                            "url": "https://ai-research.org/2024-trends",
                            "snippet": "Annual report on AI research trends and developments",
                            "relevance_score": 0.8,
                            "position": 2
                        }
                    ],
                    "count": 2,
                    "engine": "google"
                },
                "vision_analysis": "Google search results page showing multiple AI-related results",
                "screenshot_path": "/tmp/search_screenshot.png"
            },
            "navigate_source1": {
                "success": True,
                "action": "go_to_url",
                "url": "https://example-ai-news.com/latest-ai-developments",
                "title": "Latest AI Developments 2024 - AI News",
                "dom_capture": {
                    "success": True,
                    "html": "<html>AI News Content</html>",
                    "text_excerpt": "This article covers the latest developments in artificial intelligence for 2024, including breakthroughs in language models, computer vision, and autonomous systems.",
                    "truncated": False,
                    "size_bytes": 2048,
                    "url": "https://example-ai-news.com/latest-ai-developments",
                    "captured_at": datetime.now().isoformat()
                },
                "vision_analysis": "News article page with AI development content",
                "screenshot_path": "/tmp/source1_screenshot.png"
            },
            "navigate_source2": {
                "success": True,
                "action": "go_to_url",
                "url": "https://ai-research.org/2024-trends",
                "title": "2024 AI Research Trends - AI Research Institute",
                "dom_capture": {
                    "success": True,
                    "html": "<html>Research Report Content</html>",
                    "text_excerpt": "The 2024 AI research trends report highlights significant advances in multimodal AI, ethical AI frameworks, and industry applications across healthcare, finance, and transportation sectors.",
                    "truncated": False,
                    "size_bytes": 3072,
                    "url": "https://ai-research.org/2024-trends",
                    "captured_at": datetime.now().isoformat()
                },
                "vision_analysis": "Research report page with detailed AI trends",
                "screenshot_path": "/tmp/source2_screenshot.png"
            }
        }
    
    @pytest.mark.asyncio
    async def test_complete_research_flow(self, research_session_id, mock_llm_responses, mock_browser_responses):
        """Test the complete research flow from planning to synthesis"""
        # Mock LLM to return predetermined responses in sequence
        llm_responses = iter([
            mock_llm_responses["planning"],
            mock_llm_responses["search"],
            mock_llm_responses["explore_source1"],
            mock_llm_responses["explore_source2"],
            mock_llm_responses["synthesis"]
        ])
        
        # Mock the browser execution
        async def mock_execute_browser_action(action_payload):
            action = action_payload.get("action")
            if action == "web_search":
                return mock_browser_responses["web_search"]
            elif action == "go_to_url":
                url = action_payload.get("params", {}).get("url")
                if "example-ai-news.com" in url:
                    return mock_browser_responses["navigate_source1"]
                elif "ai-research.org" in url:
                    return mock_browser_responses["navigate_source2"]
            return {"success": False, "error": "Unknown action"}
        
        # Mock sequential thinking
        async def mock_sequential_thinking(payload):
            return {
                "success": True,
                "thought_recorded": {
                    "thought": payload.get("thought"),
                    "thought_number": payload.get("thought_number", 1),
                    "session_id": "seq_test_123"
                }
            }
        
        # Mock the LLM ask_stream method
        async def mock_llm_ask_stream(messages, **kwargs):
            response = next(llm_responses)
            for char in response:
                yield char
        
        # Apply all mocks
        with patch('app.api.conversational_chat._execute_browser_action', side_effect=mock_execute_browser_action), \
             patch('app.api.conversational_chat.httpx.AsyncClient') as mock_client, \
             patch('app.api.conversational_chat.LLM') as mock_llm_class, \
             patch('app.api.conversational_chat.get_evidence_collector') as mock_evidence_collector, \
             patch('app.api.conversational_chat.get_evidence_normalizer') as mock_evidence_normalizer, \
             patch('app.api.conversational_chat.get_evidence_store') as mock_evidence_store, \
             patch('app.api.conversational_chat.get_citation_engine') as mock_citation_engine:
            
            # Setup LLM mock
            mock_llm_instance = Mock()
            mock_llm_instance.ask_stream = mock_llm_ask_stream
            mock_llm_class.return_value = mock_llm_instance
            
            # Setup evidence pipeline mocks
            mock_collector = Mock()
            mock_collector.collect_dom_capture = AsyncMock(return_value=Mock(
                evidence_id="evid_123",
                evidence_type="dom_capture",
                domain="example.com",
                content="Sample content"
            ))
            mock_collector.collect_vision_analysis = AsyncMock(return_value=Mock(
                evidence_id="evid_124", 
                evidence_type="vision_analysis",
                domain="example.com",
                content="Vision analysis"
            ))
            mock_collector.collect_serp_metadata = AsyncMock(return_value=[
                Mock(evidence_id="evid_125", domain="example1.com"),
                Mock(evidence_id="evid_126", domain="example2.com")
            ])
            mock_collector.collect_browser_action = AsyncMock(return_value=Mock(
                evidence_id="evid_127",
                evidence_type="browser_action",
                domain="example.com",
                content="Browser action"
            ))
            mock_evidence_collector.return_value = mock_collector
            
            mock_normalizer = Mock()
            mock_normalizer.normalize_evidence = AsyncMock(return_value=Mock(
                evidence_id="evid_123",
                content_score=0.8,
                normalized_content="Normalized content"
            ))
            mock_evidence_normalizer.return_value = mock_normalizer
            
            mock_store = Mock()
            mock_store.store_evidence = AsyncMock()
            mock_store.get_session_evidence_count = AsyncMock(return_value=0)
            mock_store.cleanup_session = AsyncMock()
            mock_evidence_store.return_value = mock_store
            
            mock_citation = Mock()
            mock_citation.register_evidence = AsyncMock(return_value="cite_123")
            mock_citation.cleanup_session = AsyncMock()
            mock_citation_engine.return_value = mock_citation
            
            # Mock sequential thinking HTTP call
            mock_client_instance = Mock()
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client_instance.post = AsyncMock(return_value=Mock(
                status_code=200,
                json=AsyncMock(return_value={
                    "success": True,
                    "thought_recorded": {
                        "thought": "Test thought",
                        "thought_number": 1,
                        "session_id": "seq_test_123"
                    }
                })
            ))
            mock_client.return_value = mock_client_instance
            
            # Reset exploration tracker for clean test
            exploration_tracker = get_exploration_tracker()
            if exploration_tracker.get_current_session():
                exploration_tracker.end_session()
            
            # Start the research session
            exploration_tracker.create_session(research_session_id)
            
            # Run the conversational stream
            message = "Research the latest developments in artificial intelligence for 2024"
            history = []
            
            events = []
            async for event in conversational_stream(message, history, research_session_id):
                events.append(json.loads(event))
            
            # Verify the research flow was enforced
            # 1. Sequential thinking should be required first
            sequential_thinking_events = [e for e in events if e.get("tool") == "sequential-thinking"]
            assert len(sequential_thinking_events) > 0, "Sequential thinking should be enforced"
            
            # 2. Web search should be performed
            browser_events = [e for e in events if e.get("tool") == "browser"]
            web_search_events = [e for e in browser_events if e.get("details", {}).get("payload", {}).get("action") == "web_search"]
            assert len(web_search_events) > 0, "Web search should be performed"
            
            # 3. Multiple sources should be explored
            navigate_events = [e for e in browser_events if e.get("details", {}).get("payload", {}).get("action") in ["go_to_url", "navigate"]]
            assert len(navigate_events) >= 2, "At least 2 sources should be explored"
            
            # 4. Evidence should be collected
            evidence_events = [e for e in events if e.get("type") == "evidence_collected"]
            assert len(evidence_events) > 0, "Evidence should be collected"
            
            # 5. Research progress events should be emitted
            progress_events = [e for e in events if e.get("type") == "research_progress"]
            assert len(progress_events) > 0, "Research progress should be tracked"
            
            # 6. Synthesis should eventually be triggered
            synthesis_events = [e for e in progress_events if e.get("phase") == "synthesis"]
            assert len(synthesis_events) > 0, "Synthesis phase should be triggered"
            
            # 7. Final answer should be produced
            complete_events = [e for e in events if e.get("type") == "message_complete"]
            assert len(complete_events) > 0, "Final answer should be produced"
            
            # Verify exploration tracker state
            session = exploration_tracker.get_current_session()
            assert session is not None, "Research session should be active"
            assert len(session.successful_domains) >= 2, "Should have at least 2 successful domains"
            assert session.current_phase == "synthesizing", "Should be in synthesis phase"
    
    @pytest.mark.asyncio
    async def test_research_flow_blocking_insufficient_evidence(self, research_session_id):
        """Test that research flow blocks final answers with insufficient evidence"""
        # Mock LLM to try to give final answer immediately
        async def mock_llm_ask_stream(messages, **kwargs):
            yield "Here's my final answer without doing proper research."
        
        with patch('app.api.conversational_chat.LLM') as mock_llm_class, \
             patch('app.api.conversational_chat.get_synthesis_guard') as mock_synthesis_guard:
            
            mock_llm_instance = Mock()
            mock_llm_instance.ask_stream = mock_llm_ask_stream
            mock_llm_class.return_value = mock_llm_instance
            
            # Mock synthesis guard to block (insufficient evidence)
            mock_guard = Mock()
            mock_guard.check_synthesis_readiness = AsyncMock(return_value=Mock(
                status=Mock(value="insufficient_evidence"),
                message="Insufficient evidence collected",
                current_state={"source_count": 1, "unique_domains": 1},
                missing_requirements=["Need at least 2 distinct sources"],
                recommendations=["Explore more search results"]
            ))
            mock_synthesis_guard.return_value = mock_guard
            
            # Reset exploration tracker
            exploration_tracker = get_exploration_tracker()
            if exploration_tracker.get_current_session():
                exploration_tracker.end_session()
            exploration_tracker.create_session(research_session_id)
            
            # Run conversational stream
            message = "Tell me about AI developments"
            history = []
            
            events = []
            async for event in conversational_stream(message, history, research_session_id):
                events.append(json.loads(event))
            
            # Verify blocking occurred
            blocking_events = [e for e in events if "RESEARCH INCOMPLETE" in e.get("content", "")]
            assert len(blocking_events) > 0, "Research flow should block insufficient answers"
            
            # Should not have final answer
            complete_events = [e for e in events if e.get("type") == "message_complete"]
            assert len(complete_events) == 0, "Should not produce final answer with insufficient evidence"
    
    @pytest.mark.asyncio
    async def test_mixed_evidence_sources(self, research_session_id):
        """Test research flow with mixed evidence sources (DOM + YouTube)"""
        # Mock a research session that uses both web pages and YouTube transcripts
        async def mock_execute_browser_action(action_payload):
            action = action_payload.get("action")
            if action == "web_search":
                return {
                    "success": True,
                    "serp_results": {
                        "success": True,
                        "results": [
                            {"title": "Web Source", "url": "https://example.com", "relevance_score": 0.9},
                            {"title": "YouTube Video", "url": "https://youtube.com/watch?v=test123", "relevance_score": 0.8}
                        ]
                    }
                }
            elif action == "go_to_url":
                return {
                    "success": True,
                    "dom_capture": {
                        "success": True,
                        "text_excerpt": "Web page content about AI",
                        "size_bytes": 2048
                    }
                }
            elif action == "get_youtube_transcript":
                return {
                    "status": "success",
                    "transcript": "YouTube video transcript content",
                    "summary": "Summary of YouTube video about AI",
                    "video_id": "test123"
                }
            return {"success": False}
        
        # Mock LLM to use mixed sources
        llm_responses = [
            "```execute-sequential-thinking\n{\"thought\": \"Plan\", \"thought_number\": 1, \"total_thoughts\": 3, \"next_thought_needed\": true}\n```",
            "```execute-browser\n{\"action\": \"web_search\", \"query\": \"AI developments\"}\n```",
            "```execute-browser\n{\"action\": \"go_to_url\", \"url\": \"https://example.com\"}\n```",
            "```execute-browser\n{\"action\": \"get_youtube_transcript\", \"url\": \"https://youtube.com/watch?v=test123\"}\n```",
            "Final synthesis with mixed sources"
        ]
        response_iter = iter(llm_responses)
        
        async def mock_llm_ask_stream(messages, **kwargs):
            response = next(response_iter)
            for char in response:
                yield char
        
        with patch('app.api.conversational_chat._execute_browser_action', side_effect=mock_execute_browser_action), \
             patch('app.api.conversational_chat.LLM') as mock_llm_class, \
             patch('app.api.conversational_chat.httpx.AsyncClient'), \
             patch('app.api.conversational_chat.get_evidence_collector') as mock_evidence_collector, \
             patch('app.api.conversational_chat.get_evidence_normalizer') as mock_normalizer, \
             patch('app.api.conversational_chat.get_evidence_store') as mock_store, \
             patch('app.api.conversational_chat.get_citation_engine') as mock_citation:
            
            mock_llm_instance = Mock()
            mock_llm_instance.ask_stream = mock_llm_ask_stream
            mock_llm_class.return_value = mock_llm_instance
            
            # Setup evidence mocks
            mock_collector = Mock()
            mock_collector.collect_dom_capture = AsyncMock(return_value=Mock(domain="example.com"))
            mock_collector.collect_youtube_transcript = AsyncMock(return_value=Mock(domain="youtube.com"))
            mock_collector.collect_serp_metadata = AsyncMock(return_value=[Mock(domain="example.com")])
            mock_collector.collect_browser_action = AsyncMock(return_value=Mock(domain="example.com"))
            mock_evidence_collector.return_value = mock_collector
            
            mock_normalizer.return_value.normalize_evidence = AsyncMock(return_value=Mock(content_score=0.8))
            mock_store.return_value.store_evidence = AsyncMock()
            mock_store.return_value.get_session_evidence_count = AsyncMock(return_value=2)
            mock_citation.return_value.register_evidence = AsyncMock(return_value="cite_123")
            
            # Reset and start session
            exploration_tracker = get_exploration_tracker()
            if exploration_tracker.get_current_session():
                exploration_tracker.end_session()
            exploration_tracker.create_session(research_session_id)
            
            # Run research session
            message = "Research AI with mixed sources"
            history = []
            
            events = []
            async for event in conversational_stream(message, history, research_session_id):
                events.append(json.loads(event))
            
            # Verify mixed sources were used
            dom_evidence_events = [e for e in events if e.get("evidence_type") == "dom_capture"]
            youtube_evidence_events = [e for e in events if e.get("evidence_type") == "youtube_transcript"]
            
            assert len(dom_evidence_events) > 0, "DOM capture evidence should be collected"
            assert len(youtube_evidence_events) > 0, "YouTube transcript evidence should be collected"
            
            # Verify synthesis was allowed with mixed sources
            session = exploration_tracker.get_current_session()
            assert len(session.successful_domains) >= 2, "Should count both web and YouTube as sources"
    
    @pytest.mark.asyncio
    async def test_research_session_cleanup(self, research_session_id):
        """Test that research sessions are properly cleaned up"""
        # Mock a complete research session
        async def mock_llm_ask_stream(messages, **kwargs):
            yield "Final research answer after sufficient exploration."
        
        with patch('app.api.conversational_chat.LLM') as mock_llm_class, \
             patch('app.api.conversational_chat.get_synthesis_guard') as mock_synthesis_guard, \
             patch('app.api.conversational_chat.get_evidence_store') as mock_evidence_store, \
             patch('app.api.conversational_chat.get_citation_engine') as mock_citation_engine:
            
            mock_llm_instance = Mock()
            mock_llm_instance.ask_stream = mock_llm_ask_stream
            mock_llm_class.return_value = mock_llm_instance
            
            # Mock synthesis guard to allow completion
            mock_guard = Mock()
            mock_guard.check_synthesis_readiness = AsyncMock(return_value=Mock(
                status=Mock(value="ready"),
                message="Ready for synthesis",
                current_state={"source_count": 3, "unique_domains": 3}
            ))
            mock_synthesis_guard.return_value = mock_guard
            
            # Mock evidence store cleanup
            mock_store = Mock()
            mock_store.cleanup_session = AsyncMock()
            mock_evidence_store.return_value = mock_store
            
            # Mock citation engine cleanup
            mock_citation = Mock()
            mock_citation.cleanup_session = AsyncMock()
            mock_citation_engine.return_value = mock_citation
            
            # Setup exploration tracker with completed session
            exploration_tracker = get_exploration_tracker()
            if exploration_tracker.get_current_session():
                exploration_tracker.end_session()
            
            exploration_tracker.create_session(research_session_id)
            # Simulate completed exploration
            exploration_tracker.record_successful_capture("https://source1.com", "source1.com")
            exploration_tracker.record_successful_capture("https://source2.com", "source2.com")
            exploration_tracker.update_phase('synthesizing')
            
            # Run to trigger cleanup
            message = "Final answer"
            history = []
            
            events = []
            async for event in conversational_stream(message, history, research_session_id):
                events.append(json.loads(event))
            
            # Verify cleanup was called
            mock_store.cleanup_session.assert_called_once_with(research_session_id)
            mock_citation.cleanup_session.assert_called_once_with(research_session_id)
            
            # Verify session is marked as complete
            assert exploration_tracker.get_current_session() is None, "Session should be cleaned up"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])