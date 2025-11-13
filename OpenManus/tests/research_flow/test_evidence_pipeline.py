"""
Tests for Evidence Pipeline - Collector, Normalizer, Store, Synthesis Guard
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from dataclasses import asdict

from app.evidence_collector import EvidenceCollector, get_evidence_collector
from app.evidence_normalizer import EvidenceNormalizer, get_evidence_normalizer
from app.evidence_store import EvidenceStore, get_evidence_store
from app.synthesis_guard import SynthesisGuard, get_synthesis_guard
from app.citation_engine import CitationEngine, get_citation_engine


class TestEvidenceCollector:
    """Test Evidence Collector functionality"""
    
    @pytest.fixture
    def evidence_collector(self):
        return EvidenceCollector()
    
    @pytest.fixture
    def sample_session_id(self):
        return "test_session_123"
    
    @pytest.fixture
    def sample_dom_capture(self):
        return {
            "success": True,
            "html": "<html>Sample content</html>",
            "text_excerpt": "This is a sample text excerpt from DOM capture",
            "truncated": False,
            "size_bytes": 1024,
            "url": "https://example.com/page1",
            "captured_at": datetime.now().isoformat()
        }
    
    @pytest.fixture
    def sample_vision_analysis(self):
        return {
            "success": True,
            "analysis": "This page contains navigation elements and main content",
            "screenshot_path": "/tmp/screenshot.png",
            "captured_at": datetime.now().isoformat()
        }
    
    @pytest.mark.asyncio
    async def test_collect_dom_capture(self, evidence_collector, sample_session_id, sample_dom_capture):
        """Test DOM capture evidence collection"""
        evidence = await evidence_collector.collect_dom_capture(
            sample_session_id,
            "https://example.com/page1",
            sample_dom_capture,
            "/tmp/screenshot.png"
        )
        
        assert evidence.evidence_type == "dom_capture"
        assert evidence.url == "https://example.com/page1"
        assert evidence.domain == "example.com"
        assert evidence.content == sample_dom_capture["text_excerpt"]
        assert evidence.metadata["size_bytes"] == 1024
        assert evidence.metadata["truncated"] is False
        assert evidence.session_id == sample_session_id
    
    @pytest.mark.asyncio
    async def test_collect_vision_analysis(self, evidence_collector, sample_session_id, sample_vision_analysis):
        """Test vision analysis evidence collection"""
        evidence = await evidence_collector.collect_vision_analysis(
            sample_session_id,
            "https://example.com/page1",
            sample_vision_analysis,
            "/tmp/screenshot.png"
        )
        
        assert evidence.evidence_type == "vision_analysis"
        assert evidence.url == "https://example.com/page1"
        assert evidence.domain == "example.com"
        assert evidence.content == sample_vision_analysis["analysis"]
        assert evidence.metadata["screenshot_path"] == "/tmp/screenshot.png"
        assert evidence.session_id == sample_session_id
    
    @pytest.mark.asyncio
    async def test_collect_serp_metadata(self, evidence_collector, sample_session_id):
        """Test SERP metadata evidence collection"""
        serp_results = {
            "success": True,
            "results": [
                {
                    "title": "Test Result 1",
                    "url": "https://example1.com",
                    "snippet": "Test snippet 1",
                    "relevance_score": 0.9,
                    "position": 1
                },
                {
                    "title": "Test Result 2",
                    "url": "https://example2.com",
                    "snippet": "Test snippet 2",
                    "relevance_score": 0.8,
                    "position": 2
                }
            ],
            "query": "test query",
            "engine": "google"
        }
        
        evidence_items = await evidence_collector.collect_serp_metadata(
            sample_session_id,
            "test query",
            serp_results
        )
        
        assert len(evidence_items) == 2
        assert evidence_items[0].evidence_type == "serp_metadata"
        assert evidence_items[0].domain == "example1.com"
        assert evidence_items[0].content == "Test Result 1: Test snippet 1"
        assert evidence_items[0].metadata["position"] == 1
        assert evidence_items[0].metadata["relevance_score"] == 0.9
    
    @pytest.mark.asyncio
    async def test_collect_youtube_transcript(self, evidence_collector, sample_session_id):
        """Test YouTube transcript evidence collection"""
        transcript_result = {
            "video_id": "abc123",
            "transcript": "This is a full transcript of the video content",
            "summary": "Summary of video content",
            "title": "Test Video Title",
            "duration_seconds": 300,
            "language": "en",
            "segment_count": 10,
            "captured_at": datetime.now().isoformat()
        }
        
        evidence = await evidence_collector.collect_youtube_transcript(
            sample_session_id,
            "https://youtube.com/watch?v=abc123",
            transcript_result
        )
        
        assert evidence.evidence_type == "youtube_transcript"
        assert evidence.domain == "youtube.com"
        assert evidence.content == "Summary of video content"
        assert evidence.metadata["video_id"] == "abc123"
        assert evidence.metadata["duration_seconds"] == 300
        assert evidence.metadata["segment_count"] == 10
    
    @pytest.mark.asyncio
    async def test_collect_browser_action(self, evidence_collector, sample_session_id):
        """Test browser action evidence collection"""
        browser_result = {
            "success": True,
            "url": "https://example.com",
            "title": "Example Page",
            "vision_analysis": "Page analysis",
            "action": "navigate"
        }
        
        evidence = await evidence_collector.collect_browser_action(
            sample_session_id,
            "navigate",
            "https://example.com",
            browser_result
        )
        
        assert evidence.evidence_type == "browser_action"
        assert evidence.domain == "example.com"
        assert evidence.content == "Browser action: navigate to https://example.com"
        assert evidence.metadata["action"] == "navigate"
        assert evidence.metadata["success"] is True


class TestEvidenceNormalizer:
    """Test Evidence Normalizer functionality"""
    
    @pytest.fixture
    def evidence_normalizer(self):
        return EvidenceNormalizer()
    
    @pytest.fixture
    def sample_evidence_dict(self):
        return {
            "evidence_type": "dom_capture",
            "url": "https://example.com/page1",
            "domain": "example.com",
            "content": "This is sample content from a webpage",
            "metadata": {
                "size_bytes": 2048,
                "truncated": False,
                "captured_at": datetime.now().isoformat()
            },
            "session_id": "test_session_123",
            "captured_at": datetime.now().isoformat()
        }
    
    @pytest.mark.asyncio
    async def test_normalize_evidence(self, evidence_normalizer, sample_evidence_dict):
        """Test evidence normalization"""
        normalized = await evidence_normalizer.normalize_evidence(sample_evidence_dict)
        
        assert normalized.evidence_type == "dom_capture"
        assert normalized.url == "https://example.com/page1"
        assert normalized.domain == "example.com"
        assert normalized.content_score > 0  # Should compute a score
        assert normalized.normalized_content is not None
        assert len(normalized.normalized_content) <= len(sample_evidence_dict["content"])
        assert normalized.metadata["original_size_bytes"] == 2048
    
    @pytest.mark.asyncio
    async def test_normalize_evidence_empty_content(self, evidence_normalizer):
        """Test normalization of evidence with empty content"""
        evidence_dict = {
            "evidence_type": "dom_capture",
            "url": "https://example.com",
            "domain": "example.com",
            "content": "",  # Empty content
            "metadata": {},
            "session_id": "test_session",
            "captured_at": datetime.now().isoformat()
        }
        
        normalized = await evidence_normalizer.normalize_evidence(evidence_dict)
        
        assert normalized.content_score == 0.0  # Should be low score for empty content
        assert normalized.normalized_content == ""
    
    @pytest.mark.asyncio
    async def test_compute_content_score(self, evidence_normalizer):
        """Test content score computation"""
        # Test with substantial content
        substantial_content = "This is a substantial piece of content with multiple sentences and meaningful information that should score highly."
        score1 = await evidence_normalizer._compute_content_score(substantial_content)
        
        # Test with minimal content
        minimal_content = "Short"
        score2 = await evidence_normalizer._compute_content_score(minimal_content)
        
        # Test with empty content
        empty_content = ""
        score3 = await evidence_normalizer._compute_content_score(empty_content)
        
        assert score1 > score2  # Substantial content should score higher
        assert score2 > score3  # Minimal content should score higher than empty
        assert score3 == 0.0    # Empty content should score 0


class TestSynthesisGuard:
    """Test Synthesis Guard functionality"""
    
    @pytest.fixture
    def synthesis_guard(self):
        return SynthesisGuard()
    
    @pytest.fixture
    def sample_session_id(self):
        return "test_session_123"
    
    @pytest.mark.asyncio
    async def test_check_synthesis_readiness_insufficient(self, synthesis_guard, sample_session_id):
        """Test synthesis guard with insufficient evidence"""
        # Mock evidence store to return minimal evidence
        with patch('app.synthesis_guard.get_evidence_store') as mock_store:
            mock_store_instance = Mock()
            mock_store_instance.get_session_evidence_count = AsyncMock(return_value=1)  # Only 1 source
            mock_store.return_value = mock_store_instance
            
            result = await synthesis_guard.check_synthesis_readiness(sample_session_id)
            
            assert result.status.value == "insufficient_evidence"
            assert "insufficient sources" in result.message.lower()
            assert len(result.missing_requirements) > 0
    
    @pytest.mark.asyncio
    async def test_check_synthesis_readiness_sufficient(self, synthesis_guard, sample_session_id):
        """Test synthesis guard with sufficient evidence"""
        # Mock evidence store to return sufficient evidence
        with patch('app.synthesis_guard.get_evidence_store') as mock_store:
            mock_store_instance = Mock()
            mock_store_instance.get_session_evidence_count = AsyncMock(return_value=3)  # 3 sources
            mock_store_instance.get_session_evidence = AsyncMock(return_value=[
                Mock(domain="example1.com", content_score=0.8),
                Mock(domain="example2.com", content_score=0.9),
                Mock(domain="example3.com", content_score=0.7)
            ])
            mock_store.return_value = mock_store_instance
            
            result = await synthesis_guard.check_synthesis_readiness(sample_session_id)
            
            assert result.status.value == "ready"
            assert "ready for synthesis" in result.message.lower()
            assert result.current_state["source_count"] == 3
            assert result.current_state["unique_domains"] == 3
    
    @pytest.mark.asyncio
    async def test_check_synthesis_readiness_low_quality(self, synthesis_guard, sample_session_id):
        """Test synthesis guard with low-quality evidence"""
        # Mock evidence store to return low-quality evidence
        with patch('app.synthesis_guard.get_evidence_store') as mock_store:
            mock_store_instance = Mock()
            mock_store_instance.get_session_evidence_count = AsyncMock(return_value=2)  # 2 sources
            mock_store_instance.get_session_evidence = AsyncMock(return_value=[
                Mock(domain="example1.com", content_score=0.1),  # Low quality
                Mock(domain="example2.com", content_score=0.2)   # Low quality
            ])
            mock_store.return_value = mock_store_instance
            
            result = await synthesis_guard.check_synthesis_readiness(sample_session_id)
            
            assert result.status.value == "low_quality_evidence"
            assert "low quality" in result.message.lower()
            assert "improve evidence quality" in result.recommendations[0].lower()
    
    @pytest.mark.asyncio
    async def test_get_synthesis_prompt(self, synthesis_guard, sample_session_id):
        """Test synthesis prompt generation"""
        # Mock evidence store to return evidence for prompt generation
        with patch('app.synthesis_guard.get_evidence_store') as mock_store:
            mock_store_instance = Mock()
            mock_store_instance.get_session_evidence = AsyncMock(return_value=[
                Mock(
                    evidence_type="dom_capture",
                    domain="example1.com",
                    content="Content from example1",
                    content_score=0.8,
                    captured_at=datetime.now().isoformat()
                ),
                Mock(
                    evidence_type="dom_capture", 
                    domain="example2.com",
                    content="Content from example2",
                    content_score=0.9,
                    captured_at=datetime.now().isoformat()
                )
            ])
            mock_store.return_value = mock_store_instance
            
            prompt = await synthesis_guard.get_synthesis_prompt(sample_session_id)
            
            assert "RESEARCH SYNTHESIS PHASE" in prompt
            assert "example1.com" in prompt
            assert "example2.com" in prompt
            assert "compare and contrast" in prompt.lower()
            assert "cite specific sources" in prompt.lower()


class TestCitationEngine:
    """Test Citation Engine functionality"""
    
    @pytest.fixture
    def citation_engine(self):
        return CitationEngine()
    
    @pytest.fixture
    def sample_evidence(self):
        return Mock(
            evidence_id="evid_123",
            evidence_type="dom_capture",
            domain="example.com",
            url="https://example.com/page1",
            content="Sample content",
            captured_at=datetime.now().isoformat()
        )
    
    @pytest.mark.asyncio
    async def test_register_evidence(self, citation_engine, sample_evidence):
        """Test evidence registration in citation engine"""
        session_id = "test_session_123"
        
        citation_key = await citation_engine.register_evidence(session_id, sample_evidence)
        
        assert citation_key is not None
        assert citation_key.startswith("cite_")
        # Should be able to retrieve the evidence by citation key
        retrieved = citation_engine.get_evidence_by_citation(session_id, citation_key)
        assert retrieved.evidence_id == sample_evidence.evidence_id
    
    @pytest.mark.asyncio
    async def test_generate_citation(self, citation_engine, sample_evidence):
        """Test citation generation"""
        citation_key = "cite_123"
        
        citation_text = citation_engine.generate_citation(citation_key, sample_evidence)
        
        assert citation_key in citation_text
        assert sample_evidence.domain in citation_text
        assert sample_evidence.url in citation_text
    
    @pytest.mark.asyncio
    async def test_cleanup_session(self, citation_engine):
        """Test session cleanup in citation engine"""
        session_id = "test_session_123"
        
        # Register some evidence first
        evidence = Mock(evidence_id="evid_123")
        await citation_engine.register_evidence(session_id, evidence)
        
        # Verify evidence exists
        assert citation_engine.get_session_citations(session_id) is not None
        
        # Cleanup session
        await citation_engine.cleanup_session(session_id)
        
        # Verify session data is cleared
        assert citation_engine.get_session_citations(session_id) is None


class TestEvidenceStore:
    """Test Evidence Store functionality"""
    
    @pytest.fixture
    def evidence_store(self):
        return EvidenceStore()
    
    @pytest.fixture
    def sample_normalized_evidence(self):
        return Mock(
            evidence_id="evid_123",
            evidence_type="dom_capture",
            url="https://example.com/page1",
            domain="example.com",
            content="Normalized content",
            normalized_content="Normalized content",
            content_score=0.8,
            metadata={},
            session_id="test_session_123",
            captured_at=datetime.now().isoformat()
        )
    
    @pytest.mark.asyncio
    async def test_store_evidence(self, evidence_store, sample_normalized_evidence):
        """Test evidence storage"""
        # Mock the actual storage operations
        with patch.object(evidence_store, '_store_in_postgres', AsyncMock()) as mock_postgres, \
             patch.object(evidence_store, '_store_in_neo4j', AsyncMock()) as mock_neo4j:
            
            await evidence_store.store_evidence("test_session_123", sample_normalized_evidence)
            
            # Verify both storage backends were called
            mock_postgres.assert_called_once()
            mock_neo4j.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_session_evidence(self, evidence_store):
        """Test retrieving session evidence"""
        session_id = "test_session_123"
        
        # Mock the retrieval from Postgres
        with patch.object(evidence_store, '_get_from_postgres', AsyncMock(return_value=[
            Mock(evidence_id="evid_1", domain="example1.com"),
            Mock(evidence_id="evid_2", domain="example2.com")
        ])):
            
            evidence = await evidence_store.get_session_evidence(session_id)
            
            assert len(evidence) == 2
            assert evidence[0].domain == "example1.com"
            assert evidence[1].domain == "example2.com"
    
    @pytest.mark.asyncio
    async def test_get_session_evidence_count(self, evidence_store):
        """Test counting session evidence"""
        session_id = "test_session_123"
        
        # Mock the count operation
        with patch.object(evidence_store, '_count_from_postgres', AsyncMock(return_value=5)):
            
            count = await evidence_store.get_session_evidence_count(session_id)
            
            assert count == 5
    
    @pytest.mark.asyncio
    async def test_cleanup_session(self, evidence_store):
        """Test session cleanup"""
        session_id = "test_session_123"
        
        # Mock the cleanup operations
        with patch.object(evidence_store, '_cleanup_postgres_session', AsyncMock()) as mock_postgres, \
             patch.object(evidence_store, '_cleanup_neo4j_session', AsyncMock()) as mock_neo4j:
            
            await evidence_store.cleanup_session(session_id)
            
            # Verify both cleanup operations were called
            mock_postgres.assert_called_once_with(session_id)
            mock_neo4j.assert_called_once_with(session_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])