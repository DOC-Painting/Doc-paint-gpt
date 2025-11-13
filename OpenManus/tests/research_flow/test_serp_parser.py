"""
Tests for SERP Parser Helper - Real DOM-based parsing
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.serp_parser import SERPParser, get_serp_parser


class TestSERPParser:
    """Test SERP Parser functionality"""
    
    @pytest.fixture
    def serp_parser(self):
        return SERPParser()
    
    @pytest.fixture
    def mock_browser_service(self):
        mock_service = Mock()
        mock_service.page = Mock()
        return mock_service
    
    @pytest.fixture
    def mock_execution_result(self):
        return {
            "success": True,
            "current_url": "https://www.google.com/search?q=test+query",
            "vision_analysis": "Search results for test query",
            "page_metrics": {}
        }
    
    @pytest.mark.asyncio
    async def test_parse_google_results_success(self, serp_parser, mock_browser_service):
        """Test successful Google results parsing"""
        # Mock page.evaluate to return structured results
        mock_results = [
            {
                "title": "Test Result 1",
                "url": "https://example.com/result1",
                "snippet": "This is a test result snippet",
                "relevance_score": 0.9,
                "position": 1
            },
            {
                "title": "Test Result 2", 
                "url": "https://example.com/result2",
                "snippet": "Another test result",
                "relevance_score": 0.8,
                "position": 2
            }
        ]
        
        mock_browser_service.page.evaluate = AsyncMock(return_value=mock_results)
        
        results = await serp_parser.parse_google_results(mock_browser_service.page)
        
        assert len(results) == 2
        assert results[0]["title"] == "Test Result 1"
        assert results[0]["url"] == "https://example.com/result1"
        assert results[0]["relevance_score"] == 0.9
        assert results[1]["position"] == 2
    
    @pytest.mark.asyncio
    async def test_parse_google_results_empty(self, serp_parser, mock_browser_service):
        """Test parsing when no results found"""
        mock_browser_service.page.evaluate = AsyncMock(return_value=[])
        
        results = await serp_parser.parse_google_results(mock_browser_service.page)
        
        assert results == []
    
    @pytest.mark.asyncio
    async def test_parse_google_results_exception(self, serp_parser, mock_browser_service):
        """Test parsing when exception occurs"""
        mock_browser_service.page.evaluate = AsyncMock(side_effect=Exception("DOM error"))
        
        results = await serp_parser.parse_google_results(mock_browser_service.page)
        
        assert results == []
    
    @pytest.mark.asyncio
    async def test_parse_serp_results_with_browser_service(self, serp_parser, mock_browser_service, mock_execution_result):
        """Test SERP parsing with browser service for real DOM extraction"""
        # Mock successful DOM parsing
        mock_results = [
            {
                "title": "Real Result 1",
                "url": "https://real-site.com/page1",
                "snippet": "Real content from DOM",
                "relevance_score": 0.9,
                "position": 1
            }
        ]
        
        with patch.object(serp_parser, 'parse_google_results', AsyncMock(return_value=mock_results)):
            result = await serp_parser.parse_serp_results(mock_execution_result, mock_browser_service)
            
            assert result["success"] is True
            assert result["results"] == mock_results
            assert result["count"] == 1
            assert result["engine"] == "google"
    
    @pytest.mark.asyncio
    async def test_parse_serp_results_fallback_parsing(self, serp_parser, mock_browser_service, mock_execution_result):
        """Test SERP parsing with fallback when primary parsing fails"""
        # Mock primary parsing failure but fallback success
        with patch.object(serp_parser, 'parse_google_results', AsyncMock(return_value=[])), \
             patch.object(serp_parser, '_fallback_parse', AsyncMock(return_value=[
                 {
                     "title": "Fallback Result",
                     "url": "https://fallback.com",
                     "snippet": "Fallback content",
                     "relevance_score": 0.5,
                     "position": 1,
                     "fallback": True
                 }
             ])):
            
            result = await serp_parser.parse_serp_results(mock_execution_result, mock_browser_service)
            
            assert result["success"] is True
            assert result["results"][0]["fallback"] is True
            assert result["count"] == 1
    
    @pytest.mark.asyncio
    async def test_parse_serp_results_vision_fallback(self, serp_parser, mock_browser_service, mock_execution_result):
        """Test SERP parsing with vision analysis fallback"""
        # Mock both DOM parsing failures but provide vision analysis
        mock_execution_result["vision_analysis"] = "Check out https://vision-extracted.com and https://another-site.com"
        
        with patch.object(serp_parser, 'parse_google_results', AsyncMock(return_value=[])), \
             patch.object(serp_parser, '_fallback_parse', AsyncMock(return_value=[])):
            
            result = await serp_parser.parse_serp_results(mock_execution_result, mock_browser_service)
            
            # Should use vision-based URL extraction
            assert result["success"] is True
            assert result["fallback_used"] == "vision"
            assert len(result["results"]) > 0
            assert "vision-extracted" in result["results"][0]["url"]
    
    @pytest.mark.asyncio
    async def test_parse_serp_results_no_browser_service(self, serp_parser, mock_execution_result):
        """Test SERP parsing without browser service"""
        result = await serp_parser.parse_serp_results(mock_execution_result, None)
        
        assert result["success"] is False
        assert "no browser service" in result["error"]
    
    @pytest.mark.asyncio
    async def test_parse_serp_results_not_search_page(self, serp_parser, mock_browser_service):
        """Test SERP parsing when not on a search results page"""
        execution_result = {
            "success": True,
            "current_url": "https://example.com/not-search",
            "vision_analysis": "Regular page"
        }
        
        result = await serp_parser.parse_serp_results(execution_result, mock_browser_service)
        
        assert result["success"] is False
        assert "Not a valid search results page" in result["error"]
    
    @pytest.mark.asyncio
    async def test_extract_after_search_success(self, serp_parser, mock_browser_service):
        """Test automatic extraction after search"""
        mock_results = [
            {
                "title": "Auto Extracted Result",
                "url": "https://auto.com",
                "snippet": "Automatically extracted",
                "relevance_score": 0.9,
                "position": 1
            }
        ]
        
        with patch.object(serp_parser, 'parse_google_results', AsyncMock(return_value=mock_results)):
            result = await serp_parser.extract_after_search(mock_browser_service)
            
            assert result["success"] is True
            assert result["results"] == mock_results
            assert result["count"] == 1
            assert "parsed_at" in result
    
    @pytest.mark.asyncio
    async def test_extract_after_search_no_page(self, serp_parser):
        """Test extraction when no active page"""
        mock_service = Mock()
        mock_service.page = None
        
        result = await serp_parser.extract_after_search(mock_service)
        
        assert result["success"] is False
        assert "No active page" in result["error"]
    
    @pytest.mark.asyncio
    async def test_extract_after_search_timeout(self, serp_parser, mock_browser_service):
        """Test extraction when selector timeout occurs"""
        mock_browser_service.page.wait_for_selector = AsyncMock(side_effect=Exception("Timeout"))
        
        result = await serp_parser.extract_after_search(mock_browser_service)
        
        assert result["success"] is False
        assert "fallback_used" not in result
    
    def test_extract_urls_from_vision(self, serp_parser):
        """Test URL extraction from vision analysis"""
        vision_text = """
        Search results show https://example.com/page1 and https://test-site.com/page2.
        Also found https://google.com/internal (should be filtered).
        """
        
        urls = serp_parser._extract_urls_from_vision(vision_text)
        
        assert len(urls) == 2
        assert "https://example.com/page1" in urls
        assert "https://test-site.com/page2" in urls
        assert "https://google.com/internal" not in urls  # Should be filtered
    
    def test_extract_urls_from_vision_no_urls(self, serp_parser):
        """Test URL extraction when no URLs in vision text"""
        vision_text = "No URLs in this analysis text."
        
        urls = serp_parser._extract_urls_from_vision(vision_text)
        
        assert urls == []
    
    def test_get_serp_parser_singleton(self):
        """Test that get_serp_parser returns singleton instance"""
        parser1 = get_serp_parser()
        parser2 = get_serp_parser()
        
        assert parser1 is parser2
        assert isinstance(parser1, SERPParser)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])