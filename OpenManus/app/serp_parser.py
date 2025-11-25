"""
SERP Parser Helper - Automatic result extraction after web_search
Extracts top 5 organic results from Google SERP with relevance scoring
"""

import re
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.utils.logger import logger
from app.telemetry.research_metrics import (
    log_research_metric, Timer, ErrorCategory
)


class SERPParser:
    """Parse Google Search Engine Results Pages for structured data"""
    
    def __init__(self):
        self.organic_selectors = [
            'div[data-snf]',  # Modern Google result container
            'div.g',  # Legacy Google result container
            'div[data-header-feature]',  # Alternative container
            'div[role="heading"]',  # Heading-based container
            'a[data-ved]',  # Links with Google tracking
        ]
        
    async def parse_google_results(self, page, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract top 10 organic results from Google SERP"""
        start_time = time.time()
        try:
            results = await page.evaluate("""
                () => {
                    const results = [];
                    const selectors = ['div[data-snf]', 'div.g', 'div[data-header-feature]', 'div[role="heading"]', 'a[data-ved]'];
                    
                    let organicResults = [];
                    for (const selector of selectors) {
                        const elements = document.querySelectorAll(selector);
                        if (elements.length > 0) {
                            organicResults = Array.from(elements);
                            break;
                        }
                    }
                    
                    // Filter out ads and featured snippets
                    organicResults = organicResults.filter(result => {
                        const text = result.innerText.toLowerCase();
                        return !text.includes('ad') &&
                               !result.closest('.mnr-c') && // Remove ads container
                               !result.closest('.ULSxyf'); // Remove featured snippets
                    });
                    
                    for (let i = 0; i < Math.min(10, organicResults.length); i++) {
                        const result = organicResults[i];
                        const titleEl = result.querySelector('h3') ||
                                       result.querySelector('[role="heading"]') ||
                                       result.querySelector('.DKV0Md') ||
                                       result.querySelector('.LC20lb') ||
                                       result.querySelector('.cHaqb');
                        
                        // Find link - prioritize links with data-ved (Google tracking) or href to external sites
                        const linkEl = result.querySelector('a[data-ved]') ||
                                      result.querySelector('a[href*="http"]:not([href*="google.com"])') ||
                                      result.querySelector('a');
                        
                        const snippetEl = result.querySelector('.VwiC3b') ||
                                         result.querySelector('.s3v9rd') ||
                                         result.querySelector('.st') ||
                                         result.querySelector('.aCOpRe') ||
                                         result.querySelector('.MUxGbd');
                        
                        if (titleEl && linkEl && linkEl.href) {
                            // Skip internal Google URLs and ads
                            if (linkEl.href.includes('google.com/') ||
                                linkEl.href.includes('/aclk?')) {
                                continue;
                            }
                            
                            const title = titleEl.innerText.trim();
                            const url = linkEl.href;
                            const snippet = snippetEl ? snippetEl.innerText.trim() : '';
                            
                            // Calculate simple relevance score (higher for top results)
                            const relevance_score = 0.9 - (i * 0.1);
                            
                            results.push({
                                title: title,
                                url: url,
                                snippet: snippet,
                                relevance_score: Math.max(0.1, relevance_score),
                                position: i + 1
                            });
                        }
                    }
                    return results;
                }
            """)
            
            duration_ms = int((time.time() - start_time) * 1000)
            log_research_metric(
                action="serp_parsing",
                status="success",
                duration_ms=duration_ms,
                payload_size=len(str(results)),
                session_id=session_id,
                domain="google.com",
                component="serp_parser",
                metadata={"result_count": len(results)}
            )
            
            logger.info(f"🔍 SERP Parser extracted {len(results)} organic results")
            return results
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            log_research_metric(
                action="serp_parsing",
                status="error",
                duration_ms=duration_ms,
                error_category=ErrorCategory.SERP_PARSING,
                session_id=session_id,
                domain="google.com",
                component="serp_parser",
                metadata={"error": str(e)}
            )
            logger.error(f"❌ SERP parsing failed: {e}")
            return []
    
    async def extract_after_search(self, browser_service) -> Dict[str, Any]:
        """Auto-invoke after successful web_search"""
        if not browser_service.page:
            return {"success": False, "error": "No active page"}
            
        try:
            # Wait for search results to load
            # Wait for any search result to load with more resilient selectors
            await browser_service.page.wait_for_selector('div[data-snf], div.g, a[data-ved]', timeout=10000)
            
            results = await self.parse_google_results(browser_service.page)
            
            if not results:
                logger.warning("⚠️ No organic results found, attempting fallback parsing")
                results = await self._fallback_parse(browser_service.page)
            
            return {
                "success": True,
                "results": results,
                "count": len(results),
                "parsed_at": datetime.now().isoformat(),
                "engine": "google"
            }
            
        except Exception as e:
            logger.error(f"❌ SERP extraction failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "fallback_used": False
            }
    
    async def parse_serp_results(self, execution_result: Dict[str, Any], browser_service=None) -> Dict[str, Any]:
        """Parse SERP results from browser execution result using real DOM extraction"""
        try:
            # Check if we have a successful search result and access to browser service
            if (execution_result.get("success") and
                "google.com/search" in str(execution_result.get("current_url", "")) and
                browser_service and browser_service.page):
                
                # Use real DOM-based extraction
                results = await self.parse_google_results(browser_service.page)
                
                if not results:
                    logger.warning("⚠️ No organic results found with primary parsing, attempting fallback")
                    results = await self._fallback_parse(browser_service.page)
                
                if results:
                    logger.info(f"🔍 SERP Parser extracted {len(results)} real organic results")
                    return {
                        "success": True,
                        "results": results,
                        "count": len(results),
                        "parsed_at": datetime.now().isoformat(),
                        "engine": "google"
                    }
                else:
                    # Fallback to vision-based extraction if DOM parsing fails
                    vision_analysis = execution_result.get("vision_analysis", "")
                    if vision_analysis:
                        logger.warning("⚠️ Falling back to vision-based URL extraction")
                        urls = self._extract_urls_from_vision(vision_analysis)
                        vision_results = [
                            {
                                "title": f"Vision-extracted result {i+1}",
                                "url": url,
                                "snippet": "Extracted from vision analysis",
                                "relevance_score": 0.8 - (i * 0.1),
                                "position": i + 1,
                                "fallback": True
                            }
                            for i, url in enumerate(urls[:3])
                        ]
                        if vision_results:
                            return {
                                "success": True,
                                "results": vision_results,
                                "count": len(vision_results),
                                "parsed_at": datetime.now().isoformat(),
                                "engine": "google",
                                "fallback_used": "vision"
                            }
                
                # If all extraction methods fail
                return {
                    "success": False,
                    "error": "No search results could be extracted from DOM or vision analysis",
                    "results": [],
                    "count": 0,
                    "parsed_at": datetime.now().isoformat(),
                    "engine": "google"
                }
            else:
                error_msg = "Not a valid search results page"
                if not browser_service:
                    error_msg += " (no browser service)"
                elif not browser_service.page:
                    error_msg += " (no active page)"
                return {
                    "success": False,
                    "error": error_msg,
                    "results": [],
                    "count": 0,
                    "parsed_at": datetime.now().isoformat(),
                    "engine": "google"
                }
                
        except Exception as e:
            logger.error(f"❌ SERP parsing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "count": 0
            }
    
    async def _fallback_parse(self, page) -> List[Dict[str, Any]]:
        """Fallback parsing method using different selectors"""
        try:
            # Try alternative selectors for different Google layouts
            fallback_results = await page.evaluate("""
                () => {
                    const results = [];
                    // Try multiple selector patterns
                    const links = document.querySelectorAll('a');
                    
                    for (const link of links) {
                        const href = link.href;
                        // Filter for external links that look like search results
                        if (href && 
                            !href.includes('google.com') &&
                            !href.includes('/search?') &&
                            !href.includes('/aclk?') &&
                            href.startsWith('http')) {
                            
                            const title = link.innerText.trim();
                            const parent = link.closest('div');
                            let snippet = '';
                            
                            if (parent) {
                                const snippetEl = parent.querySelector('.VwiC3b, .s3v9rd, .st, .aCOpRe, .MUxGbd');
                                if (snippetEl) {
                                    snippet = snippetEl.innerText.trim();
                                }
                            }
                            
                            if (title && title.length > 10) {  // Reasonable title length
                                results.push({
                                    title: title,
                                    url: href,
                                    snippet: snippet,
                                    relevance_score: 0.5,  // Default score for fallback
                                    position: results.length + 1,
                                    fallback: true
                                });
                                
                                if (results.length >= 5) break;
                            }
                        }
                    }
                    return results;
                }
            """)
            return fallback_results
        except Exception as e:
            logger.error(f"❌ Fallback SERP parsing failed: {e}")
            return []
    
    def _extract_urls_from_vision(self, vision_analysis: str) -> List[str]:
        """Extract URLs from vision analysis text as fallback"""
        # Simple URL extraction from text
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, vision_analysis)
        # Filter out common non-result URLs
        filtered_urls = [url for url in urls if not any(domain in url for domain in 
                        ['google.com', 'gstatic.com', 'googleusercontent.com'])]
        return filtered_urls[:3]  # Return top 3


# Global parser instance
_serp_parser: Optional[SERPParser] = None

def get_serp_parser() -> SERPParser:
    """Get or create the global SERP parser instance"""
    global _serp_parser
    if _serp_parser is None:
        _serp_parser = SERPParser()
    return _serp_parser