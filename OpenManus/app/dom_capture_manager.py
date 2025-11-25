"""
DOM Capture Manager - Automatic DOM snapshot with size limits.

Captures HTML directly from the live page via Playwright, then applies a ~500KB
cap, optional compression, and metadata tagging for evidence and telemetry.

This is a lightweight DOM snapshot mechanism used alongside screenshots and
metrics. It does **not** use the deprecated `browser_use` `extract_content`
action, and it is not a replacement for the primary text-extraction path,
which is handled by the dedicated `crawl4ai` tool (and `fetch` as fallback).
"""

import asyncio
import html
import re
import zlib
import time
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

from app.utils.logger import logger
from app.telemetry.research_metrics import (
    log_research_metric, ErrorCategory
)


class DOMCaptureManager:
    """Manage DOM capture with size limits and compression"""
    
    MAX_SIZE_BYTES = 500 * 1024  # 500KB limit
    TRUNCATION_INDICATOR = "<!-- CONTENT TRUNCATED -->"
    
    def __init__(self):
        self.compression_enabled = True
    
    async def capture_dom_content(self, browser_service, url: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Capture DOM content with size limits and compression"""
        start_time = time.time()
        if not browser_service.page:
            error_result = self._create_error_result("No active page", url)
            log_research_metric(
                action="dom_capture",
                status="error",
                duration_ms=int((time.time() - start_time) * 1000),
                error_category=ErrorCategory.DOM_CAPTURE,
                session_id=session_id,
                url=url,
                component="dom_capture_manager",
                metadata={"error": "No active page"}
            )
            return error_result
            
        try:
            # Extract raw DOM content
            raw_html = await self._extract_dom_content(browser_service.page)
            if not raw_html:
                error_result = self._create_error_result("Failed to extract DOM", url)
                log_research_metric(
                    action="dom_capture",
                    status="error",
                    duration_ms=int((time.time() - start_time) * 1000),
                    error_category=ErrorCategory.DOM_CAPTURE,
                    session_id=session_id,
                    url=url,
                    component="dom_capture_manager",
                    metadata={"error": "Failed to extract DOM"}
                )
                return error_result
            
            # Process and truncate if necessary
            processed_html, truncated = self._process_html_content(raw_html)
            
            # Extract text excerpt (post-truncation)
            text_excerpt = self._extract_text_excerpt(processed_html)
            
            # Calculate size
            size_bytes = len(processed_html.encode('utf-8'))
            
            # Compress if enabled and beneficial
            compressed_data = None
            if self.compression_enabled and size_bytes > 1024:  # Only compress if >1KB
                compressed_data = self._compress_html(processed_html)
            
            result = {
                "html": processed_html,
                "text_excerpt": text_excerpt,
                "truncated": truncated,
                "size_bytes": size_bytes,
                "compressed_size": len(compressed_data) if compressed_data else None,
                "url": url,
                "captured_at": datetime.now().isoformat(),
                "success": True
            }
            
            if compressed_data:
                result["compressed_data"] = compressed_data.hex()
            
            duration_ms = int((time.time() - start_time) * 1000)
            log_research_metric(
                action="dom_capture",
                status="success",
                duration_ms=duration_ms,
                payload_size=size_bytes,
                session_id=session_id,
                url=url,
                component="dom_capture_manager",
                metadata={
                    "truncated": truncated,
                    "compressed": bool(compressed_data),
                    "compression_ratio": len(compressed_data) / size_bytes if compressed_data else None
                }
            )
            
            logger.info(f"📄 DOM capture successful: {size_bytes} bytes, truncated: {truncated}")
            return result
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            log_research_metric(
                action="dom_capture",
                status="error",
                duration_ms=duration_ms,
                error_category=ErrorCategory.DOM_CAPTURE,
                session_id=session_id,
                url=url,
                component="dom_capture_manager",
                metadata={"error": str(e)}
            )
            logger.error(f"❌ DOM capture failed for {url}: {e}")
            return self._create_error_result(str(e), url)
    
    async def _extract_dom_content(self, page) -> Optional[str]:
        """Extract DOM content using page.evaluate"""
        try:
            # First try: get entire document HTML without mutating live page
            html_content = await page.evaluate("""
                () => {
                    const clone = document.documentElement.cloneNode(true);
                    clone.querySelectorAll('script, style, link[rel="stylesheet"]').forEach(el => el.remove());
                    return clone.outerHTML;
                }
            """)
            
            if html_content and len(html_content) > 1000:  # Reasonable minimum
                return html_content
            
            # Fallback: try body content only
            html_content = await page.evaluate("() => document.body.outerHTML")
            return html_content
            
        except Exception as e:
            logger.error(f"❌ DOM extraction failed: {e}")
            return None
    
    def _process_html_content(self, html_content: str) -> Tuple[str, bool]:
        """Process HTML content with truncation if needed"""
        original_size = len(html_content.encode('utf-8'))
        truncated = False
        
        if original_size <= self.MAX_SIZE_BYTES:
            return html_content, False

        # Estimate characters to keep (roughly 2 bytes per char for UTF-8)
        target_chars = int((self.MAX_SIZE_BYTES * 0.9) / 2)  # 90% of limit for safety
        
        # Smart truncation: try to keep structure intact
        truncated_html = self._smart_truncate_html(html_content, target_chars)
        final_size = len(truncated_html.encode('utf-8'))
        truncated = True

        if final_size > self.MAX_SIZE_BYTES:
            # Fallback: simple character truncation
            truncated_html = html_content[:target_chars] + self.TRUNCATION_INDICATOR
        
        logger.warning(f"⚠️ DOM truncated: {original_size} → {final_size} bytes")
        return truncated_html, truncated
    
    def _smart_truncate_html(self, html_content: str, target_chars: int) -> str:
        """Smart HTML truncation that tries to maintain structure"""
        if len(html_content) <= target_chars:
            return html_content
        
        # Find a reasonable break point (end of tag or sentence)
        break_point = target_chars
        
        # Look for tag boundaries first
        for i in range(target_chars, min(target_chars + 500, len(html_content))):
            if html_content[i] == '>':
                break_point = i + 1
                break
        
        # If no tag boundary found, look for sentence end
        if break_point == target_chars:
            for i in range(target_chars - 50, min(target_chars + 100, len(html_content))):
                if html_content[i] in ['.', '!', '?'] and (i + 1 >= len(html_content) or html_content[i+1] in [' ', '<', '\n']):
                    break_point = i + 1
                    break
        
        truncated = html_content[:break_point] + self.TRUNCATION_INDICATOR
        
        # Ensure HTML is well-formed (close any open tags)
        return self._ensure_html_integrity(truncated)
    
    def _ensure_html_integrity(self, html_content: str) -> str:
        """Ensure truncated HTML has balanced tags"""
        # Simple tag balancing - close common tags that might be left open
        common_tags = ['div', 'p', 'span', 'section', 'article', 'main', 'header', 'footer']
        
        for tag in common_tags:
            open_count = html_content.count(f'<{tag}')
            close_count = html_content.count(f'</{tag}')
            
            if open_count > close_count:
                html_content += f'</{tag}>' * (open_count - close_count)
        
        return html_content
    
    def _extract_text_excerpt(self, html_content: str, max_length: int = 500) -> str:
        """Extract clean text excerpt from HTML"""
        try:
            # Simple HTML stripping for excerpt
            text = html.unescape(html_content)
            
            # Remove HTML tags (basic approach)
            text = re.sub(r'<[^>]+>', ' ', text)
            
            # Clean up whitespace
            text = re.sub(r'\s+', ' ', text).strip()
            
            # Truncate to max_length
            if len(text) > max_length:
                text = text[:max_length].rsplit(' ', 1)[0] + '...'
            
            return text
            
        except Exception as e:
            logger.warning(f"⚠️ Text excerpt extraction failed: {e}")
            return "Text content unavailable"
    

    def _compress_html(self, html_content: str) -> bytes:
        """Compress HTML content using zlib"""
        try:
            compressed = zlib.compress(html_content.encode('utf-8'), level=6)
            
            # Only return if compression is beneficial
            if len(compressed) < len(html_content.encode('utf-8')) * 0.8:
                return compressed
            else:
                return b''  # Compression not beneficial
                
        except Exception as e:
            logger.warning(f"⚠️ HTML compression failed: {e}")
            return b''
    
    def _create_error_result(self, error: str, url: str) -> Dict[str, Any]:
        """Create standardized error result"""
        return {
            "html": "",
            "text_excerpt": f"DOM capture failed: {error}",
            "truncated": False,
            "size_bytes": 0,
            "url": url,
            "captured_at": datetime.now().isoformat(),
            "success": False,
            "error": error
        }
    
    async def capture_with_fallback(self, browser_service, url: str, max_retries: int = 2) -> Dict[str, Any]:
        """Capture DOM with retry logic"""
        for attempt in range(max_retries):
            try:
                result = await self.capture_dom_content(browser_service, url)
                if result["success"]:
                    return result
                
                logger.warning(f"⚠️ DOM capture attempt {attempt + 1} failed, retrying...")
                await asyncio.sleep(1)  # Brief delay before retry
                
            except Exception as e:
                logger.error(f"❌ DOM capture attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    return self._create_error_result(f"All retries failed: {e}", url)
        
        return self._create_error_result("Max retries exceeded", url)


# Global manager instance
_dom_capture_manager: Optional[DOMCaptureManager] = None

def get_dom_capture_manager() -> DOMCaptureManager:
    """Get or create the global DOM capture manager instance"""
    global _dom_capture_manager
    if _dom_capture_manager is None:
        _dom_capture_manager = DOMCaptureManager()
    return _dom_capture_manager