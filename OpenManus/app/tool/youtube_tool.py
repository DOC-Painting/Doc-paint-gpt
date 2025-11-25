"""
YouTube Tool - Visual search via browser with transcript extraction
Combines browser_use for interactive search and youtube-transcript-api for transcripts
"""
import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

from app.logger import logger
from app.tool.base import BaseTool, ToolResult


class YouTubeTool(BaseTool):
    """
    YouTube research tool that combines visual browser interaction with transcript extraction.
    
    Workflow:
    1. Agent uses browser_use to search YouTube visually (you see it in VNC)
    2. Agent navigates to a video
    3. This tool extracts the video ID from browser's current URL
    4. Fetches the transcript using youtube-transcript-api (no API key needed)
    """
    
    name: str = "youtube_transcript"
    description: str = """Extract transcripts from YouTube videos.
    
    Usage modes:
    1. Extract from current browser page: Call with no arguments when browser is on a YouTube video
    2. Extract from specific URL: Provide a youtube_url parameter
    3. Extract from video ID: Provide a video_id parameter
    
    Returns the full transcript with timestamps, allowing you to analyze video content without watching."""
    
    parameters: dict = {
        "type": "object",
        "properties": {
            "youtube_url": {
                "type": "string",
                "description": "(Optional) Full YouTube URL (e.g., https://youtube.com/watch?v=dQw4w9WgXcQ). If not provided, will extract from current browser page.",
            },
            "video_id": {
                "type": "string",
                "description": "(Optional) YouTube video ID (e.g., dQw4w9WgXcQ). If not provided, will extract from URL or browser.",
            },
            "language": {
                "type": "string",
                "description": "(Optional) Preferred transcript language code (default: 'en')",
                "default": "en",
            },
            "format": {
                "type": "string",
                "enum": ["full", "summary", "timestamps"],
                "description": "(Optional) Output format: 'full' (all text), 'summary' (first 20 segments), 'timestamps' (with timing). Default: 'summary'",
                "default": "summary",
            },
        },
        "required": [],
    }

    
    async def execute(
        self,
        youtube_url: Optional[str] = None,
        video_id: Optional[str] = None,
        language: str = "en",
        format: str = "summary",
    ) -> ToolResult:
        """
        Extract YouTube transcript.
        
        Args:
            youtube_url: Full YouTube URL (optional if browser is on a video page)
            video_id: YouTube video ID (optional if URL or browser context provided)
            language: Preferred language for transcript (default: 'en')
            format: Output format - 'full', 'summary', or 'timestamps'
        
        Returns:
            ToolResult with transcript text or error
        """
        try:
            # Step 1: Get video ID from provided params or browser
            vid_id = await self._get_video_id(youtube_url, video_id)
            
            if not vid_id:
                return ToolResult(
                    status="error",
                    error="Could not determine video ID. Please provide a youtube_url, video_id, or navigate to a YouTube video in the browser first.",
                )
            
            logger.info(f"📹 Extracting YouTube transcript for video: {vid_id}")
            
            # Step 2: Fetch transcript using youtube-transcript-api
            transcript = await self._fetch_transcript(vid_id, language)
            
            if not transcript:
                return ToolResult(
                    status="error",
                    error=f"No transcript available for video {vid_id}. The video may not have captions enabled.",
                )
            
            # Step 3: Format output
            formatted_output = self._format_transcript(transcript, vid_id, format)
            
            return ToolResult(
                status="success",
                output=formatted_output,
            )
            
        except TranscriptsDisabled:
            return ToolResult(
                status="error",
                error=f"Transcripts are disabled for video {vid_id}",
            )
        except NoTranscriptFound:
            return ToolResult(
                status="error",
                error=f"No transcript found for video {vid_id} in language '{language}'. Try a different language or check if captions exist.",
            )
        except VideoUnavailable:
            return ToolResult(
                status="error",
                error=f"Video {vid_id} is unavailable or private",
            )
        except Exception as e:
            logger.error(f"❌ YouTube transcript error: {e}")
            return ToolResult(
                status="error",
                error=f"Failed to extract transcript: {str(e)}",
            )
    
    async def _get_video_id(
        self, youtube_url: Optional[str], video_id: Optional[str]
    ) -> Optional[str]:
        """Extract video ID from URL, direct ID, or browser context."""
        
        # Priority 1: Explicit video_id
        if video_id:
            return video_id
        
        # Priority 2: Extract from youtube_url
        if youtube_url:
            extracted_id = self._extract_video_id_from_url(youtube_url)
            if extracted_id:
                return extracted_id
        
        # Priority 3: Get from browser's current page
        try:
            from app.browser_service import get_browser_service
            
            browser_service = get_browser_service()
            
            if browser_service.page:
                current_url = browser_service.page.url
                if "youtube.com" in current_url or "youtu.be" in current_url:
                    extracted_id = self._extract_video_id_from_url(current_url)
                    if extracted_id:
                        logger.info(f"📺 Extracted video ID from browser: {extracted_id}")
                        return extracted_id
        except Exception as e:
            logger.warning(f"⚠️ Could not get video ID from browser: {e}")
        
        return None
    
    def _extract_video_id_from_url(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from various URL formats."""
        try:
            parsed = urlparse(url)
            
            # Standard: youtube.com/watch?v=VIDEO_ID
            if parsed.netloc in ["youtube.com", "www.youtube.com", "m.youtube.com"]:
                if parsed.path == "/watch":
                    query_params = parse_qs(parsed.query)
                    return query_params.get("v", [None])[0]
                # Embed: youtube.com/embed/VIDEO_ID
                elif parsed.path.startswith("/embed/"):
                    return parsed.path.split("/")[2]
            
            # Short: youtu.be/VIDEO_ID
            elif parsed.netloc == "youtu.be":
                return parsed.path.lstrip("/").split("?")[0]
            
            # Fallback: regex match
            match = re.search(r"(?:v=|/)([a-zA-Z0-9_-]{11})", url)
            if match:
                return match.group(1)
                
        except Exception as e:
            logger.error(f"❌ Failed to extract video ID from {url}: {e}")
        
        return None
    
    async def _fetch_transcript(
        self, video_id: str, language: str
    ) -> Optional[list]:
        """Fetch transcript using youtube-transcript-api.

        NOTE: youtube-transcript-api v1.x uses an *instance* API. We construct a
        YouTubeTranscriptApi() and call .fetch() / .list() instead of the
        older class methods (get_transcript, list_transcripts).
        """
        try:
            api = YouTubeTranscriptApi()

            # Try to get transcript in preferred language, with fallback to English
            fetched = api.fetch(video_id, languages=[language, "en"])
            # Convert to raw list[dict] so _format_transcript can consume it
            return fetched.to_raw_data()

        except NoTranscriptFound:
            # Try to get any available transcript via the listing API
            try:
                api = YouTubeTranscriptApi()
                transcript_list = api.list(video_id)

                # Prefer requested language, then English
                transcript = transcript_list.find_transcript([language, "en"])
                return transcript.fetch().to_raw_data()
            except Exception:
                # Last resort: get auto-generated if available
                try:
                    api = YouTubeTranscriptApi()
                    transcript_list = api.list(video_id)
                    transcript = transcript_list.find_generated_transcript(
                        [language, "en"]
                    )
                    return transcript.fetch().to_raw_data()
                except Exception:
                    return None
        except Exception as e:
            logger.error(f"❌ Transcript fetch failed: {e}")
            return None
    
    def _format_transcript(
        self, transcript: list, video_id: str, format_type: str
    ) -> str:
        """Format transcript based on requested format."""
        
        if not transcript:
            return "No transcript available"
        
        video_url = f"https://youtube.com/watch?v={video_id}"
        total_duration = (
            transcript[-1]["start"] + transcript[-1]["duration"]
            if transcript
            else 0
        )
        
        header = f"📹 YouTube Transcript\n"
        header += f"Video: {video_url}\n"
        header += f"Duration: {self._format_time(total_duration)}\n"
        header += f"Segments: {len(transcript)}\n"
        header += "=" * 60 + "\n\n"
        
        if format_type == "full":
            # Full text without timestamps
            full_text = " ".join(entry["text"] for entry in transcript)
            return header + full_text
        
        elif format_type == "summary":
            # First 20 segments with timestamps
            summary_segments = transcript[:20]
            lines = []
            for entry in summary_segments:
                timestamp = self._format_time(entry["start"])
                text = entry["text"]
                lines.append(f"[{timestamp}] {text}")
            
            summary = "\n".join(lines)
            if len(transcript) > 20:
                summary += f"\n\n... ({len(transcript) - 20} more segments)"
            
            return header + summary
        
        else:  # timestamps format (default)
            # All segments with timestamps
            lines = []
            for entry in transcript:
                timestamp = self._format_time(entry["start"])
                text = entry["text"]
                lines.append(f"[{timestamp}] {text}")
            
            return header + "\n".join(lines)
    
    def _format_time(self, seconds: float) -> str:
        """Convert seconds to MM:SS or HH:MM:SS format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"
