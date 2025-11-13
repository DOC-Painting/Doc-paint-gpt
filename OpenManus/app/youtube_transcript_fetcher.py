"""
YouTube Transcript Fetcher - Utility for extracting transcripts from YouTube videos
Integrates with research flow to provide transcript evidence alongside DOM captures
"""

import asyncio
import json
import re
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import httpx

from app.utils.logger import logger


class YouTubeTranscriptFetcher:
    """Fetch YouTube video transcripts using public endpoints"""
    
    def __init__(self):
        self.base_url = "https://www.youtube.com"
        self.timeout = 30.0
        self.max_retries = 2
        
    def extract_video_id(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from URL"""
        try:
            # Handle various YouTube URL formats
            parsed = urlparse(url)
            
            # Standard watch URL: youtube.com/watch?v=VIDEO_ID
            if parsed.netloc in ['youtube.com', 'www.youtube.com'] and parsed.path == '/watch':
                query_params = parse_qs(parsed.query)
                return query_params.get('v', [None])[0]
            
            # Short URL: youtu.be/VIDEO_ID
            elif parsed.netloc == 'youtu.be':
                return parsed.path.lstrip('/')
            
            # Embedded URL: youtube.com/embed/VIDEO_ID
            elif parsed.path.startswith('/embed/'):
                return parsed.path.split('/')[2]
            
            # Mobile URL: m.youtube.com/watch?v=VIDEO_ID
            elif parsed.netloc == 'm.youtube.com' and parsed.path == '/watch':
                query_params = parse_qs(parsed.query)
                return query_params.get('v', [None])[0]
                
        except Exception as e:
            logger.error(f"❌ Failed to extract video ID from {url}: {e}")
            
        return None
    
    async def fetch_transcript(self, video_id: str, language: str = 'en') -> Dict[str, Any]:
        """Fetch transcript for a YouTube video using public endpoints"""
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    # Try multiple transcript endpoints
                    endpoints = [
                        f"https://www.youtube.com/watch?v={video_id}",
                        f"https://www.youtube.com/api/timedtext?v={video_id}&lang={language}",
                    ]
                    
                    for endpoint in endpoints:
                        try:
                            logger.info(f"📹 Fetching YouTube transcript: {endpoint}")
                            response = await client.get(endpoint)
                            
                            if response.status_code == 200:
                                # Parse transcript from response
                                transcript_data = self._parse_transcript_response(response.text, video_id)
                                if transcript_data:
                                    return {
                                        "success": True,
                                        "video_id": video_id,
                                        "language": language,
                                        "transcript": transcript_data,
                                        "segment_count": len(transcript_data),
                                        "total_duration": self._calculate_total_duration(transcript_data),
                                        "endpoint_used": endpoint
                                    }
                                    
                        except Exception as endpoint_error:
                            logger.warning(f"⚠️ Transcript endpoint failed {endpoint}: {endpoint_error}")
                            continue
                    
                    # If all endpoints fail, try fallback method
                    return await self._fallback_transcript_fetch(video_id, language)
                    
            except Exception as e:
                logger.error(f"❌ Transcript fetch attempt {attempt + 1} failed: {e}")
                if attempt == self.max_retries - 1:
                    return {
                        "success": False,
                        "error": f"All transcript fetch attempts failed: {e}",
                        "video_id": video_id
                    }
                
                await asyncio.sleep(1)  # Brief delay before retry
        
        return {
            "success": False,
            "error": "Max retries exceeded",
            "video_id": video_id
        }
    
    def _parse_transcript_response(self, response_text: str, video_id: str) -> List[Dict[str, Any]]:
        """Parse transcript from YouTube response"""
        try:
            # Look for transcript data in the page HTML
            patterns = [
                r'"captions":\s*({[^}]+})',
                r'"playerCaptionsTracklistRenderer":\s*({[^}]+})',
                r'"timedtext":\s*\[([^\]]+)\]',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, response_text)
                if match:
                    try:
                        # Try to parse as JSON
                        data = json.loads(match.group(1))
                        return self._extract_transcript_segments(data)
                    except json.JSONDecodeError:
                        # Fallback: extract simple text content
                        return self._extract_simple_transcript(response_text)
            
            # If no structured data found, try to extract from XML if present
            if '<transcript>' in response_text or '<text' in response_text:
                return self._parse_xml_transcript(response_text)
                
        except Exception as e:
            logger.error(f"❌ Failed to parse transcript response: {e}")
            
        return []
    
    def _extract_transcript_segments(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract transcript segments from structured data"""
        segments = []
        
        try:
            # Navigate through common transcript data structures
            captions = data.get('playerCaptionsTracklistRenderer', {})
            tracks = captions.get('captionTracks', [])
            
            for track in tracks:
                if 'baseUrl' in track:
                    # This would require another HTTP request to get actual transcript
                    # For now, we'll use the available data structure
                    pass
            
            # Alternative: look for inline transcript data
            if 'events' in data:
                for event in data['events']:
                    if 'segs' in event:
                        text = ' '.join(seg.get('utf8', '') for seg in event.get('segs', []))
                        if text.strip():
                            segments.append({
                                "start": event.get('tStartMs', 0),
                                "duration": event.get('dDurationMs', 0),
                                "text": text.strip()
                            })
                            
        except Exception as e:
            logger.error(f"❌ Failed to extract transcript segments: {e}")
            
        return segments
    
    def _extract_simple_transcript(self, html_content: str) -> List[Dict[str, Any]]:
        """Extract simple transcript from HTML content"""
        segments = []
        
        try:
            # Look for transcript text in common patterns
            transcript_patterns = [
                r'"simpleText":"([^"]+)"',
                r'caption":"([^"]+)"',
                r'"text":"([^"]+)"',
            ]
            
            for pattern in transcript_patterns:
                matches = re.findall(pattern, html_content)
                for i, text in enumerate(matches):
                    if len(text) > 10:  # Only include substantial text
                        segments.append({
                            "start": i * 10000,  # Approximate timing
                            "duration": 5000,
                            "text": text
                        })
                        
        except Exception as e:
            logger.error(f"❌ Failed to extract simple transcript: {e}")
            
        return segments[:50]  # Limit to first 50 segments
    
    def _parse_xml_transcript(self, xml_content: str) -> List[Dict[str, Any]]:
        """Parse transcript from XML format"""
        segments = []
        
        try:
            # Simple XML parsing for transcript data
            text_pattern = r'<text[^>]*start="([^"]*)"[^>]*dur="([^"]*)"[^>]*>([^<]*)</text>'
            matches = re.findall(text_pattern, xml_content)
            
            for start, duration, text in matches:
                if text.strip():
                    segments.append({
                        "start": float(start) * 1000,  # Convert to milliseconds
                        "duration": float(duration) * 1000,
                        "text": text.strip()
                    })
                    
        except Exception as e:
            logger.error(f"❌ Failed to parse XML transcript: {e}")
            
        return segments
    
    def _calculate_total_duration(self, segments: List[Dict[str, Any]]) -> float:
        """Calculate total duration of transcript segments"""
        if not segments:
            return 0.0
            
        last_segment = max(segments, key=lambda x: x.get('start', 0))
        return (last_segment.get('start', 0) + last_segment.get('duration', 0)) / 1000.0  # Convert to seconds
    
    async def _fallback_transcript_fetch(self, video_id: str, language: str) -> Dict[str, Any]:
        """Fallback method for transcript fetching"""
        try:
            # Use alternative transcript services or libraries
            # For now, return a structured failure with guidance
            return {
                "success": False,
                "error": "Transcript not available via public endpoints. Consider using YouTube Data API with authentication.",
                "video_id": video_id,
                "suggested_action": "Use official YouTube Data API with API key for reliable transcript access"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Fallback transcript fetch failed: {e}",
                "video_id": video_id
            }
    
    def format_transcript_summary(self, transcript_data: Dict[str, Any], max_segments: int = 10) -> str:
        """Format transcript data for injection into conversation history"""
        if not transcript_data.get("success"):
            return f"YouTube transcript unavailable: {transcript_data.get('error', 'Unknown error')}"
        
        segments = transcript_data.get("transcript", [])
        if not segments:
            return "YouTube transcript available but no segments extracted"
        
        summary = f"YouTube Transcript (Video: {transcript_data.get('video_id')}):\n"
        summary += f"Segments: {len(segments)}, Duration: {transcript_data.get('total_duration', 0):.1f}s\n\n"
        
        # Add top segments by duration or content length
        significant_segments = sorted(
            segments, 
            key=lambda x: len(x.get('text', '')), 
            reverse=True
        )[:max_segments]
        
        for i, segment in enumerate(significant_segments, 1):
            start_time = segment.get('start', 0) / 1000.0  # Convert to seconds
            text = segment.get('text', '')[:200]  # Truncate long text
            summary += f"{i}. [{start_time:.1f}s] {text}\n"
        
        return summary


# Global fetcher instance
_youtube_fetcher: Optional[YouTubeTranscriptFetcher] = None

def get_youtube_transcript_fetcher() -> YouTubeTranscriptFetcher:
    """Get or create the global YouTube transcript fetcher instance"""
    global _youtube_fetcher
    if _youtube_fetcher is None:
        _youtube_fetcher = YouTubeTranscriptFetcher()
    return _youtube_fetcher