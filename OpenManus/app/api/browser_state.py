"""
Browser State API - High-fidelity page visibility without screenshots.

Endpoints exposed (prefix applied by api_server):
- GET /api/browser/state/full       → Single comprehensive snapshot
- GET /api/browser/state/stream     → Continuous NDJSON stream
- GET /api/browser/state/metadata   → Page metadata only
- GET /api/browser/state/elements   → Interactive elements only
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import Optional, AsyncGenerator
import json
import asyncio
from datetime import datetime

from app.logger import logger

router = APIRouter()


class BrowserStateStream:
    """Stream browser state updates via CDP."""
    
    def __init__(self):
        self.cdp_ws_url = "ws://localhost:19222"  # CDP in Docker container
    
    async def get_accessibility_tree(self, page) -> dict:
        """Get semantic page structure (best for LLMs)."""
        try:
            cdp = await page.context.new_cdp_session(page)
            
            # Enable Accessibility domain
            await cdp.send('Accessibility.enable')
            
            # Get full accessibility tree
            result = await cdp.send('Accessibility.getFullAXTree')
            
            await cdp.detach()
            
            return {
                'type': 'accessibility_tree',
                'timestamp': datetime.now().isoformat(),
                'data': result.get('nodes', []),
                'description': 'Semantic structure with roles, names, and values'
            }
        except Exception as e:
            logger.error(f"Failed to get accessibility tree: {e}")
            return {'type': 'error', 'error': str(e)}
    
    async def get_interactive_elements(self, page) -> dict:
        """Get all clickable/fillable elements."""
        try:
            result = await page.evaluate('''
                () => {
                    const elements = [];
                    const selectors = [
                        'input', 'button', 'textarea', 'select',
                        'a[href]', '[role="button"]', '[onclick]',
                        '[contenteditable="true"]'
                    ];
                    
                    selectors.forEach(selector => {
                        document.querySelectorAll(selector).forEach((el) => {
                            const rect = el.getBoundingClientRect();
                            const isVisible = rect.width > 0 && rect.height > 0 &&
                                            window.getComputedStyle(el).visibility !== 'hidden';
                            
                            if (isVisible) {
                                elements.push({
                                    tag: el.tagName.toLowerCase(),
                                    type: el.type || null,
                                    id: el.id || null,
                                    name: el.name || null,
                                    placeholder: el.placeholder || null,
                                    value: el.value || null,
                                    text: el.textContent?.trim().substring(0, 100) || null,
                                    href: el.href || null,
                                    ariaLabel: el.getAttribute('aria-label') || null,
                                    role: el.getAttribute('role') || null,
                                    className: el.className || null,
                                    position: {
                                        x: Math.round(rect.x),
                                        y: Math.round(rect.y),
                                        width: Math.round(rect.width),
                                        height: Math.round(rect.height)
                                    }
                                });
                            }
                        });
                    });
                    
                    return elements;
                }
            ''')
            
            return {
                'type': 'interactive_elements',
                'timestamp': datetime.now().isoformat(),
                'data': result,
                'count': len(result),
                'description': 'All visible interactive elements'
            }
        except Exception as e:
            logger.error(f"Failed to get interactive elements: {e}")
            return {'type': 'error', 'error': str(e)}
    
    async def get_page_metadata(self, page) -> dict:
        """Get page URL, title, and metadata."""
        try:
            result = await page.evaluate('''
                () => ({
                    url: window.location.href,
                    title: document.title,
                    readyState: document.readyState,
                    referrer: document.referrer,
                    viewport: {
                        width: window.innerWidth,
                        height: window.innerHeight,
                        scrollX: window.scrollX,
                        scrollY: window.scrollY
                    },
                    meta: Array.from(document.querySelectorAll('meta')).map(m => ({
                        name: m.name || m.getAttribute('property'),
                        content: m.content
                    }))
                })
            ''')
            
            return {
                'type': 'page_metadata',
                'timestamp': datetime.now().isoformat(),
                'data': result
            }
        except Exception as e:
            logger.error(f"Failed to get page metadata: {e}")
            return {'type': 'error', 'error': str(e)}
    
    async def get_console_logs(self, page) -> dict:
        """Get recent console messages."""
        # Note: This would require setting up console message listeners
        # For now, we can evaluate to get any errors
        try:
            result = await page.evaluate('''
                () => {
                    // Get any JavaScript errors from window.onerror
                    return {
                        errors: window.__errors || [],
                        warnings: window.__warnings || []
                    }
                }
            ''')
            
            return {
                'type': 'console_logs',
                'timestamp': datetime.now().isoformat(),
                'data': result
            }
        except Exception as e:
            logger.error(f"Failed to get console logs: {e}")
            return {'type': 'error', 'error': str(e)}
    
    async def stream_browser_state(self, interval: float = 2.0) -> AsyncGenerator[str, None]:
        """
        Stream comprehensive browser state without screenshots.
        
        Args:
            interval: Seconds between updates
        """
        try:
            # Import here to avoid circular dependencies
            from app.tool.browser_use_tool import BrowserUseTool
            
            # Get the browser instance
            browser_tool = BrowserUseTool()
            context = await browser_tool.get_browser_context()
            page = await context.get_current_page()
            
            if not page:
                yield json.dumps({'type': 'error', 'error': 'No active page'}) + '\n'
                return
            
            logger.info("Starting browser state stream")
            
            while True:
                try:
                    # Gather all state information
                    state_data = {
                        'timestamp': datetime.now().isoformat(),
                        'components': []
                    }
                    
                    # Get page metadata first (fast)
                    metadata = await self.get_page_metadata(page)
                    state_data['components'].append(metadata)
                    
                    # Get interactive elements (crucial for agent actions)
                    elements = await self.get_interactive_elements(page)
                    state_data['components'].append(elements)
                    
                    # Get accessibility tree (best semantic representation)
                    ax_tree = await self.get_accessibility_tree(page)
                    state_data['components'].append(ax_tree)
                    
                    # Get console logs
                    console = await self.get_console_logs(page)
                    state_data['components'].append(console)
                    
                    # Stream the data
                    yield json.dumps(state_data) + '\n'
                    
                    # Wait before next update
                    await asyncio.sleep(interval)
                    
                except Exception as e:
                    logger.error(f"Error in stream loop: {e}")
                    yield json.dumps({'type': 'error', 'error': str(e)}) + '\n'
                    await asyncio.sleep(interval)
                    
        except Exception as e:
            logger.error(f"Failed to start browser state stream: {e}")
            yield json.dumps({'type': 'error', 'error': str(e)}) + '\n'


@router.get("/browser/state/stream")
async def stream_browser_state(interval: float = 2.0):
    """Stream continuous browser state updates as NDJSON."""
    try:
        state_stream = BrowserStateStream()
        return StreamingResponse(
            state_stream.stream_browser_state(interval),
            media_type="application/x-ndjson",
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no'
            }
        )
    except Exception as e:
        logger.error(f"Failed to stream browser state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/browser/state/full")
async def get_browser_state_full():
    """Get single comprehensive browser state snapshot."""
    try:
        state_stream = BrowserStateStream()
        from app.tool.browser_use_tool import BrowserUseTool
        
        browser_tool = BrowserUseTool()
        context = await browser_tool.get_browser_context()
        page = await context.get_current_page()
        
        if not page:
            raise HTTPException(status_code=404, detail="No active page")
        
        metadata = await state_stream.get_page_metadata(page)
        elements = await state_stream.get_interactive_elements(page)
        ax_tree = await state_stream.get_accessibility_tree(page)
        console = await state_stream.get_console_logs(page)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'components': [metadata, elements, ax_tree, console]
        }
        
    except Exception as e:
        logger.error(f"Failed to get browser state snapshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/browser/state/metadata")
async def get_metadata_only():
    """Get just page metadata (fast endpoint)."""
    try:
        from app.tool.browser_use_tool import BrowserUseTool
        
        browser_tool = BrowserUseTool()
        context = await browser_tool.get_browser_context()
        page = await context.get_current_page()
        
        if not page:
            raise HTTPException(status_code=404, detail="No active page")
        
        state_stream = BrowserStateStream()
        return await state_stream.get_page_metadata(page)
        
    except Exception as e:
        logger.error(f"Failed to get metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/browser/state/elements")
async def get_elements_only():
    """Get just interactive elements (useful for agent decision-making)."""
    try:
        from app.tool.browser_use_tool import BrowserUseTool
        
        browser_tool = BrowserUseTool()
        context = await browser_tool.get_browser_context()
        page = await context.get_current_page()
        
        if not page:
            raise HTTPException(status_code=404, detail="No active page")
        
        state_stream = BrowserStateStream()
        return await state_stream.get_interactive_elements(page)
        
    except Exception as e:
        logger.error(f"Failed to get elements: {e}")
        raise HTTPException(status_code=500, detail=str(e))
