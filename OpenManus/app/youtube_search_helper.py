"""
YouTube Search Helper - Provides structured YouTube search results via API and fallback scraping.
"""
import os
import asyncio
import json
import re
from typing import Optional, List, Dict, Any, Tuple
from urllib.parse import quote, urlparse, parse_qs
from datetime import datetime, timedelta
import httpx
from dataclasses import dataclass
from app.utils.logger import logger


@dataclass
class YouTubeSearchResult:
    """Structured YouTube search result."""
    success: bool
    results: List[Dict[str, Any]]
    used_api: bool = False
    quota_remaining: Optional[int] = None
    timestamp: str = None
    error: Optional[str] = None
    structured_failure: bool = False
    mode: str = "unknown"  # 'api' | 'scrape'


class YouTubeSearchHelper:
    """Helper for YouTube search with API and fallback scraping."""
    
    def __init__(self):
        self.api_key = os.getenv('YOUTUBE_API_KEY')
        self.timeout = int(os.getenv('YOUTUBE_API_TIMEOUT', '10'))
        self.max_results = int(os.getenv('YOUTUBE_SEARCH_MAX_RESULTS', '8'))
        self.base_url = "https://www.googleapis.com/youtube/v3"
        
    async def search_youtube(self, query: str, max_results: Optional[int] = None) -> YouTubeSearchResult:
        """
        Search YouTube for videos with API fallback to scraping.
        
        Args:
            query: Search query string
            max_results: Maximum number of results (defaults to env var)
            
        Returns:
            YouTubeSearchResult with structured results
        """
        max_results = max_results or self.max_results
        timestamp = datetime.now().isoformat()
        
        # Try API first if key available
        if self.api_key:
            api_result = await self._search_via_api(query, max_results)
            if api_result.success:
                return api_result
            logger.warning(f"YouTube API search failed, falling back to scraping: {api_result.error}")
        
        # Fallback to scraping
        return await self._search_via_scraping(query, max_results, timestamp)
    
    async def _search_via_api(self, query: str, max_results: int) -> YouTubeSearchResult:
        """Search using YouTube Data API v3."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Search for videos
                search_params = {
                    'part': 'snippet',
                    'type': 'video',
                    'maxResults': max_results,
                    'q': query,
                    'key': self.api_key
                }
                
                search_response = await client.get(
                    f"{self.base_url}/search",
                    params=search_params
                )
                
                if search_response.status_code != 200:
                    error_msg = f"API search failed: {search_response.status_code}"
                    if search_response.status_code == 403:
                        error_msg += " - Check API key and quota"
                    elif search_response.status_code == 429:
                        error_msg += " - Quota exceeded"
                    return YouTubeSearchResult(
                        success=False,
                        results=[],
                        used_api=True,
                        error=error_msg,
                        structured_failure=True
                    )
                
                search_data = search_response.json()
                video_ids = [item['id']['videoId'] for item in search_data.get('items', [])]
                
                if not video_ids:
                    return YouTubeSearchResult(
                        success=True,
                        results=[],
                        used_api=True,
                        quota_remaining=search_data.get('quota_remaining')
                    )
                
                # Get detailed video information
                videos_params = {
                    'part': 'snippet,contentDetails,statistics',
                    'id': ','.join(video_ids),
                    'key': self.api_key
                }
                
                videos_response = await client.get(
                    f"{self.base_url}/videos",
                    params=videos_params
                )
                
                if videos_response.status_code != 200:
                    return YouTubeSearchResult(
                        success=False,
                        results=[],
                        used_api=True,
                        error=f"Video details failed: {videos_response.status_code}",
                        structured_failure=True
                    )
                
                videos_data = videos_response.json()
                results = self._parse_api_results(search_data, videos_data)
                
                return YouTubeSearchResult(
                    success=True,
                    results=results,
                    used_api=True,
                    quota_remaining=search_data.get('quota_remaining'),
                    mode='api'
                )
                
        except httpx.TimeoutException:
            return YouTubeSearchResult(
                success=False,
                results=[],
                used_api=True,
                error="API request timeout",
                structured_failure=True
            )
        except Exception as e:
            logger.error(f"YouTube API error: {e}")
            return YouTubeSearchResult(
                success=False,
                results=[],
                used_api=True,
                error=f"API error: {str(e)}",
                structured_failure=True
            )
    
    def _parse_api_results(self, search_data: Dict, videos_data: Dict) -> List[Dict[str, Any]]:
        """Parse API response into structured results."""
        results = []
        video_details = {item['id']: item for item in videos_data.get('items', [])}
        
        for item in search_data.get('items', []):
            video_id = item['id']['videoId']
            snippet = item['snippet']
            details = video_details.get(video_id, {})
            content_details = details.get('contentDetails', {})
            statistics = details.get('statistics', {})
            
            # Parse duration from ISO 8601
            duration_iso = content_details.get('duration', 'PT0S')
            duration_seconds = self._parse_duration_iso8601(duration_iso)
            
            result = {
                'title': snippet.get('title', ''),
                'url': f"https://www.youtube.com/watch?v={video_id}",
                'video_id': video_id,
                'channel': snippet.get('channelTitle', ''),
                'published_at': snippet.get('publishedAt', ''),
                'description': snippet.get('description', ''),
                'duration': duration_iso,
                'duration_seconds': duration_seconds,
                'view_count': int(statistics.get('viewCount', 0)),
                'thumbnail_url': snippet.get('thumbnails', {}).get('high', {}).get('url', ''),
                'relevance_score': 1.0  # API results are already relevance-ordered
            }
            results.append(result)
        
        return results
    
    def _parse_duration_iso8601(self, duration: str) -> int:
        """Parse ISO 8601 duration to seconds."""
        try:
            # Parse PT1H2M3S format
            match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
            if not match:
                return 0
                
            hours = int(match.group(1) or 0)
            minutes = int(match.group(2) or 0)
            seconds = int(match.group(3) or 0)
            
            return hours * 3600 + minutes * 60 + seconds
        except:
            return 0
    
    async def _search_via_scraping(self, query: str, max_results: int, timestamp: str) -> YouTubeSearchResult:
        """Fallback to scraping YouTube search results."""
        from playwright.async_api import async_playwright
        
        try:
            async with async_playwright() as p:
                # Use dedicated context for YouTube to avoid cookie interference
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                )
                page = await context.new_page()
                
                search_url = f"https://www.youtube.com/results?search_query={quote(query)}"
                await page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
                
                # Check for consent walls or CAPTCHA
                if await self._detect_blocking_page(page):
                    await browser.close()
                    return YouTubeSearchResult(
                        success=False,
                        results=[],
                        error="YouTube blocked request (CAPTCHA/consent wall)",
                        structured_failure=True,
                        mode='scrape'
                    )
                
                # Wait for results to load
                await page.wait_for_selector('ytd-video-renderer, #contents ytd-video-renderer', timeout=30000)
                
                # Extract video results
                results = await page.evaluate("""
                    () => {
                        const videos = [];
                        const selectors = [
                            'ytd-video-renderer',
                            '#contents ytd-video-renderer'
                        ];
                        
                        let elements = [];
                        for (const selector of selectors) {
                            const found = document.querySelectorAll(selector);
                            if (found.length > 0) {
                                elements = Array.from(found);
                                break;
                            }
                        }
                        
                        for (const element of elements.slice(0, 8)) {
                            try {
                                const titleElem = element.querySelector('#video-title');
                                const channelElem = element.querySelector('.ytd-channel-name a');
                                const metaElem = element.querySelector('#metadata-line');
                                const thumbElem = element.querySelector('#thumbnail img');
                                
                                if (!titleElem) continue;
                                
                                const title = titleElem.textContent?.trim() || '';
                                const url = titleElem.href || '';
                                const channel = channelElem?.textContent?.trim() || '';
                                const metadata = metaElem?.textContent?.trim() || '';
                                const thumbnail = thumbElem?.src || '';
                                
                                // Extract video ID from URL
                                const urlMatch = url.match(/[?&]v=([^&]+)/);
                                const videoId = urlMatch ? urlMatch[1] : '';
                                
                                // Parse metadata (views, age, duration)
                                const metaParts = metadata.split('•');
                                const views = metaParts[0]?.trim() || '';
                                const age = metaParts[1]?.trim() || '';
                                const duration = metaParts[2]?.trim() || '';
                                
                                videos.push({
                                    title,
                                    url: videoId ? `https://www.youtube.com/watch?v=${videoId}` : url,
                                    video_id: videoId,
                                    channel,
                                    views,
                                    age,
                                    duration,
                                    duration_seconds: 0, // Will parse below
                                    thumbnail_url: thumbnail,
                                    relevance_score: 0.9 - (videos.length * 0.1) // Position-based scoring
                                });
                            } catch (e) {
                                console.warn('Failed to parse video element:', e);
                            }
                        }
                        return videos;
                    }
                """)
                
                await browser.close()
                
                # Parse durations and enhance results
                enhanced_results = []
                for result in results[:max_results]:
                    result['duration_seconds'] = self._parse_duration_scraped(result.get('duration', ''))
                    enhanced_results.append(result)
                
                return YouTubeSearchResult(
                    success=True,
                    results=enhanced_results,
                    mode='scrape'
                )
                
        except Exception as e:
            logger.error(f"YouTube scraping error: {e}")
            return YouTubeSearchResult(
                success=False,
                results=[],
                error=f"Scraping error: {str(e)}",
                structured_failure=True,
                mode='scrape'
            )
    
    async def _detect_blocking_page(self, page) -> bool:
        """Detect CAPTCHA or consent walls."""
        blocking_indicators = [
            'captcha',
            'consent',
            'before-you-continue',
            'verify-you-are-human'
        ]
        
        page_content = await page.content()
        page_url = page.url
        
        # Check for common blocking patterns
        if any(indicator in page_content.lower() for indicator in blocking_indicators):
            return True
            
        # Check if we're still on search results page
        if 'youtube.com/results' not in page_url:
            return True
            
        return False
    
    def _parse_duration_scraped(self, duration: str) -> int:
        """Parse scraped duration string (e.g., '12:30') to seconds."""
        try:
            if not duration:
                return 0
                
            # Handle various formats: "12:30", "1:23:45", "12 minutes"
            if ':' in duration:
                parts = duration.split(':')
                if len(parts) == 2:  # MM:SS
                    return int(parts[0]) * 60 + int(parts[1])
                elif len(parts) == 3:  # HH:MM:SS
                    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            elif 'hour' in duration.lower() or 'minute' in duration.lower():
                # Simple heuristic for text durations
                return 300  # Default 5 minutes
            else:
                return 0
        except:
            return 0


# Singleton instance
_youtube_helper = None

async def search_youtube(query: str, max_results: Optional[int] = None) -> YouTubeSearchResult:
    """Public interface for YouTube search."""
    global _youtube_helper
    if _youtube_helper is None:
        _youtube_helper = YouTubeSearchHelper()
    return await _youtube_helper.search_youtube(query, max_results)


def get_youtube_search_helper() -> YouTubeSearchHelper:
    """Get the singleton YouTubeSearchHelper instance."""
    global _youtube_helper
    if _youtube_helper is None:
        _youtube_helper = YouTubeSearchHelper()
    return _youtube_helper