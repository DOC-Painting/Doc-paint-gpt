"""
Browser Service - Manages browser-use connection to Docker browser
Handles browser lifecycle, actions, and DevTools integration
"""

import asyncio
from typing import Optional, Dict, Any
from browser_use import Browser, BrowserConfig
from browser_use.browser.context import BrowserContext, BrowserContextConfig
from playwright.async_api import Page

from app.utils.logger import logger
from app.screenshot_manager import get_screenshot_manager


# Configuration
DOCKER_CDP_URL = "http://localhost:9222"
VNC_WEBSOCKET_URL = "ws://localhost:6080"
DEVTOOLS_URL = "http://localhost:9222"


class BrowserService:
    """
    Manages browser-use connection to Docker browser container.
    Provides high-level browser automation methods.
    """
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._lock = asyncio.Lock()
        self._initialized = False
    
    async def initialize(self) -> bool:
        """
        Initialize browser-use connection to Docker browser via CDP.
        
        Returns:
            bool: True if successful, False otherwise
        """
        if self._initialized:
            logger.info("🌐 Browser service already initialized")
            return True
        
        async with self._lock:
            if self._initialized:
                return True
            
            try:
                logger.info("🌐 Connecting browser-use to Docker browser...")
                
                # Connect to existing Docker browser via CDP
                self.browser = Browser(BrowserConfig(
                    headless=False,  # Browser runs with GUI in Docker
                    cdp_url=DOCKER_CDP_URL,  # Connect to port 9222
                    disable_security=False,
                    new_context_config=BrowserContextConfig(
                        no_viewport=False,
                        save_recording_path=None,
                        trace_path=None,
                        wait_for_network_idle_page_load_time=3
                    )
                ))
                
                logger.info("✅ browser-use connected to Docker browser")
                
                # Get or create browser context
                self.context = await self.browser.new_context()
                logger.info("📖 Browser context created")
                
                # Get the first page from the context (browser already has pages from Docker)
                if self.context.pages:
                    self.page = self.context.pages[0]
                    logger.info("📄 Using existing browser page")
                else:
                    # If no pages exist, create one via Playwright
                    playwright_context = self.context.context
                    self.page = await playwright_context.new_page()
                    logger.info("📄 Created new browser page")
                
                self._initialized = True
                return True
                
            except Exception as e:
                logger.error(f"❌ Failed to initialize browser service: {e}")
                logger.exception(e)
                return False
    
    async def close(self):
        """Close browser connection and cleanup resources."""
        async with self._lock:
            try:
                if self.context:
                    await self.context.close()
                    logger.info("📖 Browser context closed")
                
                if self.browser:
                    await self.browser.close()
                    logger.info("🌐 Browser connection closed")
                
                self._initialized = False
                
            except Exception as e:
                logger.error(f"❌ Error closing browser: {e}")
    
    def get_vnc_url(self) -> str:
        """Get VNC WebSocket URL for frontend display."""
        return VNC_WEBSOCKET_URL
    
    def get_devtools_url(self) -> str:
        """Get Chrome DevTools URL."""
        return DEVTOOLS_URL
    
    def is_ready(self) -> bool:
        """Check if browser service is ready."""
        return self._initialized and self.page is not None
    
    async def navigate(self, url: str) -> Dict[str, Any]:
        """
        Navigate to a URL.
        
        Args:
            url: Target URL
            
        Returns:
            Dict with success, url, title, and vision_analysis
        """
        if not await self.initialize():
            return {"success": False, "error": "Browser not initialized"}
        
        try:
            logger.info(f"🌐 Navigating to: {url}")
            
            # Navigate
            await self.page.goto(url, wait_until="networkidle")
            
            # Get page info
            title = await self.page.title()
            current_url = self.page.url
            
            # Take screenshot
            screenshot_bytes = await self.page.screenshot(full_page=False)
            
            # Auto-analyze with qwen3-vl
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"navigate_{url.replace('://', '_').replace('/', '_')[:50]}",
                analysis_prompt=f"Analyze this webpage screenshot from {url}. Describe the layout, interactive elements (buttons, links, forms), and main content. Identify any numbered elements from the Rango extension."
            )
            
            result = {
                "success": True,
                "url": current_url,
                "title": title,
                "action": "navigate"
            }
            
            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
                logger.info(f"✅ Navigation complete with vision analysis")
            else:
                logger.warning(f"⚠️ Vision analysis failed: {analysis_result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Navigation error: {e}")
            return {"success": False, "error": str(e)}
    
    async def click_element(self, index: int) -> Dict[str, Any]:
        """
        Click element by Rango index.
        
        Args:
            index: Element index from Rango extension
            
        Returns:
            Dict with success and result info
        """
        if not self.is_ready():
            return {"success": False, "error": "Browser not ready"}
        
        try:
            logger.info(f"👆 Clicking element index: {index}")
            
            # Use Rango's keyboard shortcut to click by number
            # Rango listens for number keys when activated
            await self.page.keyboard.press(str(index))
            await asyncio.sleep(0.5)  # Wait for action
            
            # Take screenshot after click
            screenshot_bytes = await self.page.screenshot(full_page=False)
            
            # Analyze result
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"click_{index}",
                analysis_prompt=f"What happened after clicking element {index}? Describe any page changes, new content, or navigation."
            )
            
            result = {
                "success": True,
                "action": "click",
                "element_index": index,
                "url": self.page.url
            }
            
            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Click error: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_screenshot(self) -> Dict[str, Any]:
        """
        Capture current page screenshot with vision analysis.
        
        Returns:
            Dict with screenshot_path and vision_analysis
        """
        if not self.is_ready():
            return {"success": False, "error": "Browser not ready"}
        
        try:
            screenshot_bytes = await self.page.screenshot(full_page=False)
            
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"screenshot_{self.page.url.replace('://', '_').replace('/', '_')[:50]}",
                analysis_prompt="Analyze this webpage. Describe visible elements, their labels/numbers from Rango extension, and interactive components."
            )
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"❌ Screenshot error: {e}")
            return {"success": False, "error": str(e)}


# Global browser service instance
_browser_service: Optional[BrowserService] = None


def get_browser_service() -> BrowserService:
    """Get or create the global browser service instance."""
    global _browser_service
    if _browser_service is None:
        _browser_service = BrowserService()
    return _browser_service
