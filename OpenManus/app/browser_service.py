"""
Browser Service - Manages browser-use connection to Docker browser
Handles browser lifecycle, actions, and DevTools integration
"""

import asyncio
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
# from browser_use.browser.profile import BrowserProfile
from browser_use.browser.context import BrowserSession, BrowserContextConfig
from browser_use.browser.browser import Browser, BrowserConfig
from playwright.async_api import Page, Locator
import aiohttp

from app.utils.logger import logger
from app.screenshot_manager import get_screenshot_manager
from app.config import config
from app.serp_parser import get_serp_parser
from app.dom_capture_manager import get_dom_capture_manager
from app.exploration_tracker import get_exploration_tracker
from app.youtube_transcript_fetcher import get_youtube_transcript_fetcher
from app.youtube_search_helper import get_youtube_search_helper
from app.evidence_collector import get_evidence_collector
from app.extraction_helper import get_extraction_helper


# Scroll throttling to prevent rapid loops
class ScrollThrottler:
    def __init__(self, min_interval: float = 0.5):
        self.min_interval = min_interval
        self.last_scroll_time = 0
        
    def should_scroll(self) -> bool:
        current_time = time.time()
        if current_time - self.last_scroll_time >= self.min_interval:
            self.last_scroll_time = current_time
            return True
        return False


# Configuration defaults (overridden by config if provided)
import docker
try:
    client = docker.from_env()
    container = client.containers.get("manus-sandbox")
    container_ip = None
    networks = container.attrs['NetworkSettings']['Networks']
    for net_name, net_info in networks.items():
        if net_info.get('IPAddress'):
            container_ip = net_info['IPAddress']
            break
    
    if container_ip:
        # Use port 19222 which is proxied by socat to 0.0.0.0 inside the container
        # Direct 9222 is bound to 127.0.0.1 inside container and not accessible from host
        DOCKER_CDP_URL = f"http://{container_ip}:19222"
        logger.info(f"🔍 Resolved CDP host from container: {DOCKER_CDP_URL}")
    else:
        logger.warning("⚠️ Could not find IP address in container networks, falling back to localhost")
        DOCKER_CDP_URL = "http://localhost:9222"
        
except Exception as e:
    logger.warning(f"⚠️ Failed to resolve container IP for CDP, falling back to localhost: {e}")
    DOCKER_CDP_URL = "http://localhost:9222"

VNC_WEBSOCKET_URL = "ws://localhost:8002/api/browser/vnc-ws"
DEVTOOLS_URL = DOCKER_CDP_URL  # Chrome DevTools Protocol endpoint

# 🧪 DIAGNOSTIC MODE: Disable Rango overlays to test pure Playwright clicking
DISABLE_RANGO_OVERLAYS = True  # Set to False to re-enable overlays (True = use native browser-use highlights)

# Enhanced overlay script - loaded from external file
ENHANCED_OVERLAY_SCRIPT = None

# 🧪 DIAGNOSTIC MODE: Legacy overlay script disabled
# Legacy overlay script for backward compatibility (DISABLED IN DIAGNOSTIC MODE)
RANGO_OVERLAY_SCRIPT = """
// Legacy Rango overlay DISABLED for diagnostic testing
(() => {
    console.log('⚠️ Legacy Rango overlay disabled in diagnostic mode');
    window.__manusRangoInjected = false;
})();
"""

# Original legacy script (commented out for diagnostics)
_RANGO_OVERLAY_SCRIPT_ORIGINAL = """
(() => {
    if (window.__manusRangoInjected) {
        return;
    }

    const HINT_CLASS = 'manus-rango-hint';
    const TARGET_ATTR = 'data-rango-index';
    const HINT_ATTR = 'data-rango-hint';
    const ELEMENT_FLAG = 'data-rango-element';
    const CATEGORY_ATTR = 'data-manus-action-category';
    
    // Action categories for better LLM guidance
    const ACTION_CATEGORIES = {
        CLICK: 'click',
        INPUT: 'input',
        SELECT: 'select',
        NAVIGATION: 'navigation',
        MEDIA: 'media',
        CUSTOM: 'custom'
    };
    
    // Category colors (background, border, text)
    const CATEGORY_STYLES = {
        [ACTION_CATEGORIES.CLICK]: {
            background: 'rgba(34, 197, 94, 0.95)',  // Green
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.INPUT]: {
            background: 'rgba(59, 130, 246, 0.95)',  // Blue
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.SELECT]: {
            background: 'rgba(168, 85, 247, 0.95)',  // Purple
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.NAVIGATION]: {
            background: 'rgba(251, 146, 60, 0.95)',  // Orange
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.MEDIA]: {
            background: 'rgba(239, 68, 68, 0.95)',   // Red
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.CUSTOM]: {
            background: 'rgba(107, 114, 128, 0.95)', // Gray
            border: '1px solid rgba(0, 0, 0, 0.35)',
            color: '#fff'
        }
    };
    
    // Icons for each category
    const CATEGORY_ICONS = {
        [ACTION_CATEGORIES.CLICK]: '👆',
        [ACTION_CATEGORIES.INPUT]: '⌨️',
        [ACTION_CATEGORIES.SELECT]: '☑️',
        [ACTION_CATEGORIES.NAVIGATION]: '🧭',
        [ACTION_CATEGORIES.MEDIA]: '🎬',
        [ACTION_CATEGORIES.CUSTOM]: '⚙️'
    };

    const SELECTOR = [
        'a[href]',
        'button',
        '[role="button"]',
        '[onclick]',
        'input',
        'textarea',
        'select',
        '[tabindex]:not([tabindex="-1"])',
        'form',
        'label',
        '[contenteditable]',
        '[role="checkbox"]',
        '[role="radio"]',
        '[role="combobox"]',
        '[role="textbox"]',
        '[role="searchbox"]',
        '[role="slider"]',
        '[role="spinbutton"]',
        '[role="switch"]',
        '[role="tab"]',
        '[role="menuitem"]',
        '[role="treeitem"]',
        '[draggable="true"]',
        'video',
        'audio',
        'canvas',
        '[role="dialog"]',
        '[role="alert"]',
        '[role="progressbar"]',
        '[role="tooltip"]',
        '[aria-haspopup]',
        '[aria-expanded]'
    ].join(',');

    const hintBaseStyle = {
        position: 'absolute',
        fontSize: '11px',
        fontWeight: '600',
        padding: '1px 4px',
        borderRadius: '4px',
        border: '1px solid rgba(0,0,0,0.35)',
        boxShadow: '0 0 4px rgba(0,0,0,0.25)',
        pointerEvents: 'none',
        zIndex: '2147483647',
        fontFamily: 'ui-monospace, SFMono-Regular, SFMono, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace'
    };

    function applyStyles(node, styles) {
        Object.keys(styles).forEach(key => {
            node.style[key] = styles[key];
        });
    }

    function isVisible(element) {
        if (!element || !element.isConnected) {
            return false;
        }
        const rect = element.getBoundingClientRect();
        if (!rect || (rect.width === 0 && rect.height === 0)) {
            return false;
        }
        const style = window.getComputedStyle(element);
        if (style.visibility === 'hidden' || style.display === 'none' || parseFloat(style.opacity || '1') === 0) {
            return false;
        }
        return true;
    }

    function removeHints() {
        document.querySelectorAll('.' + HINT_CLASS).forEach(node => node.remove());
        document.querySelectorAll('[' + ELEMENT_FLAG + ']').forEach(el => {
            el.removeAttribute(TARGET_ATTR);
            el.removeAttribute(HINT_ATTR);
            el.removeAttribute(ELEMENT_FLAG);
            el.classList.remove('manus-rango-target');
            delete el.dataset.__manusRangoOriginalOutline;
        });
    }

    function getActionCategory(element) {
        const tag = element.tagName.toLowerCase();
        const type = element.type?.toLowerCase() || '';
        const role = element.getAttribute('role')?.toLowerCase() || '';
        
        // Media elements
        if (tag === 'video' || tag === 'audio' || tag === 'canvas') {
            return ACTION_CATEGORIES.MEDIA;
        }
        
        // Input elements
        if (tag === 'input' || tag === 'textarea' || tag === 'select' ||
            role.includes('textbox') || role.includes('searchbox') || role.includes('combobox')) {
            if (tag === 'select' || role.includes('combobox') || role.includes('listbox')) {
                return ACTION_CATEGORIES.SELECT;
            }
            return ACTION_CATEGORIES.INPUT;
        }
        
        // Navigation elements
        if (tag === 'a' || tag === 'form' || role.includes('link') || role.includes('navigation')) {
            return ACTION_CATEGORIES.NAVIGATION;
        }
        
        // Clickable elements
        if (tag === 'button' || role.includes('button') || role.includes('checkbox') ||
            role.includes('radio') || role.includes('switch') || role.includes('tab') ||
            role.includes('menuitem') || role.includes('treeitem') || element.onclick ||
            element.getAttribute('onclick')) {
            return ACTION_CATEGORIES.CLICK;
        }
        
        // Default to custom for unknown interactive elements
        return ACTION_CATEGORIES.CUSTOM;
    }

    function createHint(element, label, category) {
        const rect = element.getBoundingClientRect();
        const hint = document.createElement('div');
        hint.className = HINT_CLASS;
        
        // Get category-specific styling
        const categoryStyle = CATEGORY_STYLES[category] || CATEGORY_STYLES[ACTION_CATEGORIES.CUSTOM];
        const icon = CATEGORY_ICONS[category] || CATEGORY_ICONS[ACTION_CATEGORIES.CUSTOM];
        
        // Set hint text with icon
        hint.textContent = `${icon} ${label}`;
        
        // Apply category-specific styles
        const hintStyle = {
            ...hintBaseStyle,
            ...categoryStyle
        };
        applyStyles(hint, hintStyle);
        
        hint.style.left = `${window.scrollX + rect.left + 4}px`;
        hint.style.top = `${window.scrollY + rect.top + 4}px`;
        document.body.appendChild(hint);
        hint.dataset.hintFor = label;
        
        // Store category on element for export
        element.setAttribute(CATEGORY_ATTR, category);
        
        return hint;
    }

    function collectElements(root) {
        let nodes = Array.from(root.querySelectorAll(SELECTOR));
        root.querySelectorAll('*').forEach(el => {
            if (el.shadowRoot) {
                nodes = nodes.concat(collectElements(el.shadowRoot));
            }
        });
        return nodes;
    }

    function computeMetrics() {
        const scrollY = window.scrollY || window.pageYOffset || 0;
        const innerHeight = window.innerHeight || document.documentElement.clientHeight || 0;
        const innerWidth = window.innerWidth || document.documentElement.clientWidth || 0;
        const scrollHeight = Math.max(
            document.body.scrollHeight,
            document.documentElement.scrollHeight,
            document.body.offsetHeight,
            document.documentElement.offsetHeight,
            document.body.clientHeight,
            document.documentElement.clientHeight
        );
        const scrollWidth = Math.max(
            document.body.scrollWidth,
            document.documentElement.scrollWidth,
            document.body.offsetWidth,
            document.documentElement.offsetWidth,
            document.body.clientWidth,
            document.documentElement.clientWidth
        );

        const viewportBottom = scrollY + innerHeight;
        return {
            scrollY,
            scrollX: window.scrollX || window.pageXOffset || 0,
            innerHeight,
            innerWidth,
            scrollHeight,
            scrollWidth,
            hasMoreContentBelow: viewportBottom + 4 < scrollHeight,
            hasMoreContentAbove: scrollY > 4
        };
    }

    function createLegend() {
        // Remove existing legend
        const existingLegend = document.getElementById('manus-rango-legend');
        if (existingLegend) {
            existingLegend.remove();
        }

        const legend = document.createElement('div');
        legend.id = 'manus-rango-legend';
        
        const legendStyle = {
            position: 'fixed',
            top: '10px',
            right: '10px',
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            border: '1px solid rgba(0, 0, 0, 0.2)',
            borderRadius: '8px',
            padding: '12px',
            fontSize: '11px',
            fontFamily: 'ui-sans-serif, system-ui, -apple-system, sans-serif',
            zIndex: '2147483648',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
            maxWidth: '220px',
            backdropFilter: 'blur(4px)'
        };
        
        applyStyles(legend, legendStyle);

        let legendHTML = '<div style="font-weight: 600; margin-bottom: 8px; color: #111;">Action Legend</div>';
        
        // Add category items
        const categories = [
            { name: 'Click/Link', category: ACTION_CATEGORIES.CLICK, icon: CATEGORY_ICONS[ACTION_CATEGORIES.CLICK] },
            { name: 'Text Input', category: ACTION_CATEGORIES.INPUT, icon: CATEGORY_ICONS[ACTION_CATEGORIES.INPUT] },
            { name: 'Selection', category: ACTION_CATEGORIES.SELECT, icon: CATEGORY_ICONS[ACTION_CATEGORIES.SELECT] },
            { name: 'Navigation', category: ACTION_CATEGORIES.NAVIGATION, icon: CATEGORY_ICONS[ACTION_CATEGORIES.NAVIGATION] },
            { name: 'Media', category: ACTION_CATEGORIES.MEDIA, icon: CATEGORY_ICONS[ACTION_CATEGORIES.MEDIA] },
            { name: 'Other', category: ACTION_CATEGORIES.CUSTOM, icon: CATEGORY_ICONS[ACTION_CATEGORIES.CUSTOM] }
        ];
        
        categories.forEach(cat => {
            const style = CATEGORY_STYLES[cat.category];
            legendHTML += `
                <div style="display: flex; align-items: center; margin-bottom: 4px;">
                    <span style="background-color: ${style.background}; color: ${style.color};
                                 padding: 1px 4px; border-radius: 3px; margin-right: 6px;
                                 font-weight: 600; font-size: 10px;">
                        ${cat.icon}
                    </span>
                    <span style="color: #333;">${cat.name}</span>
                </div>
            `;
        });
        
        legendHTML += '<div style="margin-top: 8px; font-size: 9px; color: #666; line-height: 1.3;">';
        legendHTML += 'Hint numbers change with page content. Colors indicate action type.</div>';
        
        legend.innerHTML = legendHTML;
        document.body.appendChild(legend);
        
        return legend;
    }

    function assignHints() {
        removeHints();

        const elements = collectElements(document);
        let counter = 1;
        const categoryCounts = {};
        
        // Initialize category counts
        Object.values(ACTION_CATEGORIES).forEach(cat => {
            categoryCounts[cat] = 0;
        });
        
        elements.forEach(element => {
            if (!isVisible(element)) {
                return;
            }

            // Skip Google's "Skip to main content" and other accessibility overlays - enhanced filtering
            const elementText = (element.innerText || element.textContent || '').trim().toLowerCase();
            const elementRole = element.getAttribute('role');
            const elementHref = element.getAttribute('href');
            const elementId = element.getAttribute('id');
            const elementClass = element.getAttribute('class');
            const elementAriaLabel = element.getAttribute('aria-label');
            const elementJsName = element.getAttribute('jsname');
            const elementJsAction = element.getAttribute('jsaction');
            const elementDataVed = element.getAttribute('data-ved');
            
            // Skip accessibility overlays and skip links - ultra-comprehensive filtering
            const shouldSkip = (
                elementText.includes('skip to main content') ||
                elementText.includes('skip to content') ||
                elementText.includes('skip navigation') ||
                (elementRole === 'link' && elementHref && elementHref.startsWith('#')) ||
                element.classList.contains('gb_Pd') || // Google header buttons
                element.classList.contains('gb_Qd') || // Google header buttons
                element.classList.contains('gyPpGe') || // Skip link class from logs
                (elementAriaLabel && elementAriaLabel.toLowerCase().includes('skip')) ||
                (elementId && elementId.toLowerCase().includes('skip')) ||
                (elementClass && elementClass.toLowerCase().includes('skip')) ||
                elementJsName === 'BKxS1e' || // Skip link jsname from logs
                elementJsAction === 'i3viod' || // Skip link jsaction from logs
                (elementDataVed && elementDataVed.includes('0ahUKEw')) // Skip link data-ved pattern
            );
            
            if (shouldSkip) {
                console.log('Skipping element:', elementText, elementClass, elementJsName, elementJsAction);
                return;
            }

            // Prioritize organic search results (links with h3 headings or specific Google result patterns)
            const isOrganicResult = element.tagName === 'A' &&
                (element.querySelector('h3') ||
                 element.getAttribute('href') &&
                 !element.getAttribute('href').includes('google.com') &&
                 !element.getAttribute('href').startsWith('#'));
            
            if (isOrganicResult) {
                // Give organic results priority with lower numbers
                const organicLabel = String(counter);
                const category = getActionCategory(element);
                categoryCounts[category]++;
                
                element.setAttribute(TARGET_ATTR, organicLabel);
                element.setAttribute(HINT_ATTR, organicLabel);
                element.setAttribute(ELEMENT_FLAG, 'true');
                element.classList.add('manus-rango-target');
                createHint(element, organicLabel, category);
                counter++;
                return;
            }

            const label = String(counter++);
            const category = getActionCategory(element);
            categoryCounts[category]++;
            
            element.setAttribute(TARGET_ATTR, label);
            element.setAttribute(HINT_ATTR, label);
            element.setAttribute(ELEMENT_FLAG, 'true');
            element.classList.add('manus-rango-target');
            createHint(element, label, category);
        });
        
        // Create/update legend
        createLegend();
        
        // Log category counts for telemetry
        console.log('Rango hint category counts:', categoryCounts);
        window.__manusRangoCategoryCounts = categoryCounts;
    }

    if (!window.__manusRangoHoverBound) {
        window.__manusRangoHoverBound = true;
        document.addEventListener('mouseover', event => {
            const target = event.target;
            if (target && target.hasAttribute && target.hasAttribute(TARGET_ATTR)) {
                target.dataset.__manusRangoOriginalOutline = target.style.outline;
                target.style.outline = '2px solid rgba(0, 122, 204, 0.9)';
            }
        }, true);

        document.addEventListener('mouseout', event => {
            const target = event.target;
            if (target && target.hasAttribute && target.hasAttribute(TARGET_ATTR)) {
                target.style.outline = target.dataset.__manusRangoOriginalOutline || '';
            }
        }, true);
    }

    function exportHints() {
        const results = [];
        const viewportTop = window.scrollY || window.pageYOffset || 0;
        const viewportBottom = viewportTop + (window.innerHeight || 0);
        document.querySelectorAll('[' + ELEMENT_FLAG + '="true"]').forEach(el => {
            const rect = el.getBoundingClientRect();
            results.push({
                tag: el.tagName,
                type: el.type || null,
                id: el.id || null,
                name: el.name || null,
                classes: el.className || null,
                role: el.getAttribute('role') || null,
                hint: el.getAttribute(HINT_ATTR),
                index: el.getAttribute(TARGET_ATTR),
                category: el.getAttribute(CATEGORY_ATTR) || 'custom',
                text: (el.innerText || el.value || '').slice(0, 200),
                bounds: {
                    x: rect.x,
                    y: rect.y,
                    width: rect.width,
                    height: rect.height
                },
                visible: rect.bottom > viewportTop && rect.top < viewportBottom,
                needs_scroll: !(rect.bottom > viewportTop && rect.top < viewportBottom)
            });
        });
        return results;
    }

    window.__manusRangoRemoveHints = removeHints;
    window.__manusRangoAssignHints = assignHints;
    window.__manusRangoGetMetrics = computeMetrics;
    window.__manusRangoExportHints = exportHints;
    window.__manusRangoExportState = () => ({
        hints: exportHints(),
        metrics: computeMetrics(),
        categoryCounts: window.__manusRangoCategoryCounts || {}
    });
    window.__manusRangoInjected = true;
})();
"""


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
        self._settings = config.browser_use
        self._browser_config = config.browser_config
        self._default_headless = False
        self._overlay_initialized = False
        self._scroll_throttler = ScrollThrottler(min_interval=0.5)
        
        # Console message collection for debugging
        self._console_errors: List[Dict[str, Any]] = []
        self._console_warnings: List[Dict[str, Any]] = []
        self._console_logs: List[Dict[str, Any]] = []
        self._max_console_messages = 100  # Limit storage to prevent memory issues
        
        # Network request blocking configuration
        self._blocked_resource_types: List[str] = []
        self._route_handler_attached = False
        
        # Lock for synchronizing tool usage (BrowserUse vs Crawl4AI)
        self._usage_lock = asyncio.Lock()

    @property
    def lock(self) -> asyncio.Lock:
        """Get the browser service initialization lock."""
        return self._lock

    @property
    def usage_lock(self) -> asyncio.Lock:
        """Get the browser service usage lock for tools."""
        return self._usage_lock

    async def _ensure_initialized(self) -> bool:
        if not self._initialized:
            return await self.initialize()
            
        # Check if browser is actually connected
        if self.browser:
            try:
                is_connected = self.browser.is_connected()
            except AttributeError:
                # Older Playwright versions don't have is_connected()
                # Assume connected if browser object exists
                is_connected = True
            
            if not is_connected:
                logger.warning("⚠️ Browser disconnected! Re-initializing...")
                await self.close() # Reset state
                return await self.initialize()
            
        return True

    async def _resolve_locator(
        self,
        *,
        selector: Optional[str] = None,
        index: Optional[int] = None,
        role: Optional[str] = None,
        iframe_selector: Optional[str] = None,
    ) -> Optional[Locator]:
        """
        Resolve a Playwright locator for an element.
        
        Args:
            selector: CSS selector
            index: Rango hint index or nth element (or browser-use highlight index if Rango disabled)
            role: ARIA role
            iframe_selector: Optional CSS selector for iframe containing the target element
            
        Returns:
            Playwright Locator or None if not found
        """
        if not await self._ensure_initialized():
            return None
        
        # 🧪 DIAGNOSTIC MODE: Use browser-use's native highlight indices
        if DISABLE_RANGO_OVERLAYS and index is not None:
            logger.info(f"🧪 DIAGNOSTIC MODE: Using browser-use highlight index {index}")
            try:
                # browser-use marks elements with data-pw-highlight="<index>"
                locator = self.page.locator(f'[data-pw-highlight="{index}"]')
                if await locator.count() > 0:
                    logger.info(f"✅ Found element with browser-use index {index}")
                    return locator.first
                else:
                    logger.warning(f"⚠️ No element found with browser-use index {index}, trying CSS selector fallback")
                    # Fallback: Use browser-use's internal xpath
                    session = await self.context.get_session()
                    state = await session.get_state()
                    if state and state.element_tree:
                        clickable_elements = list(state.element_tree.clickable_elements_to_string())
                        if 0 <= index < len(clickable_elements):
                            element_node = clickable_elements[index]
                            xpath = element_node.xpath
                            locator = self.page.locator(f'xpath={xpath}')
                            if await locator.count() > 0:
                                logger.info(f"✅ Found element via browser-use xpath for index {index}")
                                return locator.first
                    logger.error(f"❌ Could not resolve browser-use index {index}")
                    return None
            except Exception as e:
                logger.error(f"❌ Error resolving browser-use index {index}: {e}")
                return None

        # If element is inside an iframe, use frameLocator to search within it
        if iframe_selector:
            try:
                frame_locator = self.page.frame_locator(iframe_selector)
                logger.info(f"🖼️ Searching within iframe: {iframe_selector}")
                
                if selector:
                    locator = frame_locator.locator(selector)
                    if await locator.count() > 0:
                        return locator.first
                
                if index is not None:
                    # Search for Rango hints within iframe
                    rango_selectors = [
                        f"[data-rango-index='{index}']",
                        f"[data-rango-id='{index}']",
                        f"[data-rango='{index}']",
                    ]
                    for css in rango_selectors:
                        locator = frame_locator.locator(css)
                        if await locator.count() > 0:
                            return locator.first
                    
                    # Fallback: nth clickable element within iframe
                    clickable = frame_locator.locator("button, a, input, textarea, select, [role='button']")
                    if index >= 0 and await clickable.count() > index:
                        return clickable.nth(index)
                
                if role:
                    locator = frame_locator.get_by_role(role)
                    if await locator.count() > 0:
                        return locator.first
                        
            except Exception as e:
                logger.error(f"❌ Error resolving locator in iframe '{iframe_selector}': {e}")
                return None
        
        # Standard main page search (no iframe)
        if selector:
            locator = self.page.locator(selector)
            if await locator.count() > 0:
                return locator.first

        if index is not None:
            # First try: Rango hints with the given index (but skip skip links)
            rango_selectors = [
                f"[data-rango-index='{index}']",
                f"[data-rango-id='{index}']",
                f"[data-rango='{index}']",
            ]
            for css in rango_selectors:
                locator = self.page.locator(css)
                if await locator.count() > 0:
                    # Check if this is a skip link before returning
                    element_handle = await locator.first.element_handle()
                    if element_handle:
                        text = await element_handle.inner_text()
                        class_name = await element_handle.get_attribute('class') or ''
                        jsname = await element_handle.get_attribute('jsname')
                        if ('skip to main content' in text.lower() or
                            'gyPpGe' in class_name or
                            jsname == 'BKxS1e'):
                            logger.warning(f"⚠️ Skipping skip link element in Rango hint resolution: {text}")
                            continue  # Skip this element and try the next selector
                    return locator.first

            # Second try: Prioritize organic search results (links with h3 headings, excluding Google internal links)
            if index >= 0:
                # Try organic results first (external links with h3 headings)
                organic_results = self.page.locator("a:has(h3):not([href*='google.com'])")
                if await organic_results.count() > index:
                    return organic_results.nth(index)
                
                # Fallback: any link with h3 heading
                h3_links = self.page.locator("a:has(h3)")
                if await h3_links.count() > index:
                    return h3_links.nth(index)

            # Third try: fallback to nth focusable element
            clickable = self.page.locator("button, a, input, textarea, select, [role='button']")
            if index >= 0 and await clickable.count() > index:
                return clickable.nth(index)

        if role:
            locator = self.page.get_by_role(role)
            if await locator.count() > 0:
                return locator.first

        return None

    async def get_cdp_endpoint(self) -> str:
        """
        Discover the main WebSocket Debugger URL for the running browser.
        This allows other tools (like crawl4ai) to attach to the same browser instance
        without conflicts.
        """
        try:
            # The Docker container exposes port 9222 (Chrome DevTools Protocol)
            # Use the resolved DOCKER_CDP_URL which points to the correct container IP and port
            cdp_url = f"{DOCKER_CDP_URL}/json/version"
            async with aiohttp.ClientSession() as session:
                async with session.get(cdp_url, timeout=2.0) as response:
                    if response.status == 200:
                        data = await response.json()
                        # This returns the high-level Browser WebSocket URL
                        return data.get("webSocketDebuggerUrl")
        except Exception as e:
            logger.warning(f"⚠️ Could not fetch CDP endpoint: {e}")
        
        # Fallback: If we manage the browser object locally, try to get it from there
        if self.browser and hasattr(self.browser, 'ws_endpoint'):
             return self.browser.ws_endpoint
             
        return ""

    async def _get_pages(self) -> List[Page]:
        if not await self._ensure_initialized() or self.context is None:
            return []

        session = await self.context.get_session()
        playwright_context = session.context
        return list(playwright_context.pages)

    async def _inject_overlay_script(self) -> bool:
        """DEPRECATED: Legacy overlay - use _inject_enhanced_overlay_script instead"""
        if DISABLE_RANGO_OVERLAYS:
            logger.info("🧪 DIAGNOSTIC MODE: Legacy overlay disabled, skipping")
            return True
        logger.warning("⚠️ Legacy overlay injection called - should use enhanced overlay")
        return False

    async def _inject_enhanced_overlay_script(self) -> bool:
        """Inject enhanced overlay script with bounding boxes and state indicators"""
        if DISABLE_RANGO_OVERLAYS:
            logger.info("🧪 DIAGNOSTIC MODE: Rango overlays disabled, skipping injection")
            return True  # Return True to not block initialization
        
        if not self.page:
            logger.error("❌ Cannot inject enhanced overlay: No browser page available")
            return False

        try:
            # Load enhanced overlay script from file
            import os
            script_path = os.path.join(os.path.dirname(__file__), 'enhanced_overlay_script.js')
            logger.info(f"📁 Loading enhanced overlay script from: {script_path}")
            
            # Verify file exists and is readable
            if not os.path.exists(script_path):
                logger.error(f"❌ Enhanced overlay script file not found: {script_path}")
                return False
                
            with open(script_path, 'r') as f:
                enhanced_script = f.read()
                
            if not enhanced_script or len(enhanced_script.strip()) == 0:
                logger.error("❌ Enhanced overlay script is empty")
                return False
                
            logger.info(f"📄 Enhanced overlay script loaded: {len(enhanced_script)} characters")

            session = await self.context.get_session()
            playwright_context = session.context

            # Check if overlay is already injected in current page
            overlay_check = await self.page.evaluate("""
                () => {
                    return {
                        enhancedInjected: !!window.__manusRangoEnhancedInjected,
                        enhancedAvailable: !!window.__manusRangoEnhanced,
                        legacyInjected: !!window.__manusRangoInjected
                    }
                }
            """)
            
            if not self._overlay_initialized:
                logger.info("🔧 Adding enhanced overlay as init script to browser context")
                await playwright_context.add_init_script(enhanced_script)
                self._overlay_initialized = True
                logger.info("✅ Enhanced overlay set as init script - will auto-inject on future page loads")
                
                # If current page doesn't have it yet, inject once manually
                if not overlay_check.get('enhancedInjected'):
                    logger.info("🚀 Injecting enhanced overlay into current page (first time)")
                    await self.page.evaluate(enhanced_script)
                else:
                    logger.debug("ℹ️ Overlay already present in current page")
            else:
                # Init script already set, check if current page needs injection
                if not overlay_check.get('enhancedInjected'):
                    logger.info("🔄 Re-injecting enhanced overlay (page navigation detected)")
                    await self.page.evaluate(enhanced_script)
                else:
                    logger.debug("ℹ️ Enhanced overlay already present in page")
            
            # Re-check after potential injection
            overlay_check = await self.page.evaluate("""
                () => {
                    return {
                        enhancedInjected: !!window.__manusRangoEnhancedInjected,
                        enhancedAvailable: !!window.__manusRangoEnhanced,
                        legacyInjected: !!window.__manusRangoInjected
                    }
                }
            """)
            
            logger.info(f"🔍 Overlay injection check: {overlay_check}")
            
            if overlay_check.get('enhancedInjected'):
                logger.info("✅ Enhanced Rango overlay injected and verified successfully")
                return True
            else:
                logger.error("❌ Enhanced overlay injection failed verification")
                return False
                
        except Exception as exc:
            logger.error(f"❌ Failed to inject enhanced overlay script: {exc}")
            logger.exception(exc)
            return False

    async def _refresh_overlays(self):
        """DEPRECATED: Use _refresh_enhanced_overlays instead"""
        if DISABLE_RANGO_OVERLAYS:
            logger.debug("🧪 DIAGNOSTIC MODE: Legacy overlay refresh disabled")
            return
        logger.warning("⚠️ Legacy _refresh_overlays called - use _refresh_enhanced_overlays")
        return

    async def _refresh_enhanced_overlays(self):
        """Refresh enhanced overlays synced with browser-use DOM indices"""
        if DISABLE_RANGO_OVERLAYS:
            logger.debug("🧪 DIAGNOSTIC MODE: Skipping overlay refresh")
            return
        
        if not await self._ensure_initialized():
            return
        if not await self._inject_enhanced_overlay_script():
            return
        try:
            # CRITICAL: Clear any existing overlays first to prevent stacking
            await self.page.evaluate("""
                () => {
                    const container = document.getElementById('manus-overlay-root');
                    if (container) container.remove();
                }
            """)
            
            # Small delay to ensure cleanup completes
            await asyncio.sleep(0.05)
            
            # Get browser-use DOM state to sync Rango numbering
            browser_use_elements = await self._get_browser_use_dom_elements()
            
            if browser_use_elements:
                # Pass browser-use elements to Rango for mirrored numbering
                await self.page.evaluate("""
                    (elements) => {
                        if (window.__manusRangoEnhanced) {
                            window.__manusRangoEnhanced.assignHints(elements);
                        }
                    }
                """, browser_use_elements)
                logger.info(f"✅ Rango overlays synced with {len(browser_use_elements)} browser-use indices")
            else:
                # Fallback to sequential numbering
                await self.page.evaluate("window.__manusRangoEnhanced && window.__manusRangoEnhanced.assignHints();")
                logger.info("✅ Enhanced overlays refreshed (fallback mode)")
        except Exception as exc:
            logger.warning(f"⚠️ Failed to assign enhanced overlays: {exc}")
    
    async def _get_browser_use_dom_elements(self) -> List[Dict[str, Any]]:
        """Extract browser-use DOM element data with highlightIndex for Rango sync"""
        try:
            if not self.context or not self.page:
                logger.debug("⚠️ Browser context or page not available for DOM extraction")
                return []
            
            # CRITICAL: Wait for page to be fully loaded before extracting DOM
            await self.page.wait_for_load_state('domcontentloaded', timeout=5000)
            await asyncio.sleep(0.2)  # Give browser-use time to build DOM tree
            
            # Get browser-use state which contains element_tree
            state = await self.context.get_state()
            
            if not state:
                logger.warning("⚠️ browser-use state is None - context may not be initialized")
                return []
            
            logger.debug(f"🔍 browser-use state type: {type(state)}, has element_tree: {hasattr(state, 'element_tree')}")
            
            if not hasattr(state, 'element_tree') or not state.element_tree:
                logger.warning(f"⚠️ browser-use element_tree is None or missing. State attributes: {dir(state)}")
                return []
            
            logger.debug(f"🔍 element_tree type: {type(state.element_tree)}, attributes: {[attr for attr in dir(state.element_tree) if not attr.startswith('_')]}")
            
            # Extract clickable elements by traversing the DOM tree recursively
            clickable_elements = []
            
            def traverse_dom_tree(node):
                """Recursively traverse DOM tree to find interactive elements with highlight_index"""
                if node is None:
                    return
                
                # Check if this node is interactive and has a highlight_index
                if hasattr(node, 'is_interactive') and node.is_interactive and hasattr(node, 'highlight_index') and node.highlight_index is not None:
                    clickable_elements.append(node)
                
                # Traverse children
                if hasattr(node, 'children') and node.children:
                    for child in node.children:
                        traverse_dom_tree(child)
            
            # Start traversal from root
            traverse_dom_tree(state.element_tree)
            
            logger.info(f"📊 browser-use element_tree has {len(clickable_elements)} clickable elements")
            
            browser_use_data = []
            for elem in clickable_elements:
                if hasattr(elem, 'highlight_index') and elem.highlight_index is not None:
                    browser_use_data.append({
                        'highlightIndex': elem.highlight_index,
                        'xpath': elem.xpath,
                        'tagName': elem.tag_name if hasattr(elem, 'tag_name') else 'unknown',
                        'isVisible': elem.is_visible if hasattr(elem, 'is_visible') else True,
                        'isInteractive': elem.is_interactive if hasattr(elem, 'is_interactive') else True,
                        'isInViewport': getattr(elem, 'is_in_viewport', True),
                        'attributes': elem.attributes if hasattr(elem, 'attributes') else {}
                    })
            
            logger.info(f"✅ Extracted {len(browser_use_data)} browser-use elements with highlightIndex")
            return browser_use_data
            
        except asyncio.TimeoutError:
            logger.warning("⚠️ Timeout waiting for page load before DOM extraction")
            return []
        except Exception as e:
            logger.warning(f"⚠️ Could not extract browser-use DOM elements: {e}", exc_info=True)
            return []

    async def _export_enhanced_browser_state(self) -> Dict[str, Any]:
        """Export enhanced browser state with metadata, bounding boxes, and state indicators"""
        if not await self._ensure_initialized():
            return {"hints": [], "metrics": {}, "category_counts": {}, "error": "Browser not initialized"}
        if not await self._inject_enhanced_overlay_script():
            return {"hints": [], "metrics": {}, "category_counts": {}, "error": "Overlay injection failed"}
        try:
            state = await self.page.evaluate(
                "window.__manusRangoEnhanced && window.__manusRangoEnhanced.exportEnhancedState ? " +
                "window.__manusRangoEnhanced.exportEnhancedState() : ({hints: [], metrics: {}, categories: []})"
            )
            if isinstance(state, dict):
                hints = state.get("hints", [])
                metrics = state.get("metrics", {})
                categories = state.get("categories", [])
                modals = state.get("modals", [])
                legend_state = state.get("legendState", {})
                
                # Log enhanced telemetry
                if hints:
                    logger.info(f"📊 Enhanced overlay: {len(hints)} hints, {len(modals)} modals detected")
                    visible_hints = [h for h in hints if h.get('visible', False)]
                    logger.info(f"👁️ Visible hints: {len(visible_hints)}/{len(hints)}")
                
                # CRITICAL: Extract browser-use DOM metadata (NOT visible in screenshots)
                # This provides DeepSeek-Reasoner with element attributes, xpaths, visibility flags
                browser_use_elements = await self._get_browser_use_dom_elements()
                
                return {
                    "hints": hints,  # From Rango overlay (visual)
                    "browser_use_elements": browser_use_elements,  # From browser-use library (DOM metadata)
                    "metrics": metrics,
                    "categories": categories,
                    "modals": modals,
                    "legend_state": legend_state,
                    "timestamp": state.get("timestamp"),
                    "url": state.get("url"),
                    "title": state.get("title"),
                    "enhanced": True
                }
        except Exception as exc:
            logger.warning(f"⚠️ Failed to export enhanced browser state: {exc}")
            # Fallback to legacy export
            return await self._export_browser_state()

    async def _capture_viewport_screenshot(self, *, full_page: bool = True) -> bytes:
        """Capture a screenshot using the current viewport dimensions with overlay diagnostics."""
        if not await self._ensure_initialized():
            raise RuntimeError("Browser not initialized")

        # First, verify overlay state before screenshot
        overlay_state = await self.page.evaluate("""
            () => {
                return {
                    enhancedInjected: !!window.__manusRangoEnhancedInjected,
                    enhancedAvailable: !!window.__manusRangoEnhanced,
                    legacyInjected: !!window.__manusRangoInjected,
                    overlayElements: document.querySelectorAll('.manus-rango-bounding-box, .manus-rango-id-badge, .manus-rango-state-indicators').length,
                    viewport: {
                        width: Math.round(window.innerWidth || document.documentElement.clientWidth || 1280),
                        height: Math.round(window.innerHeight || document.documentElement.clientHeight || 720)
                    }
                }
            }
        """)
        
        logger.info(f"📊 Overlay state before screenshot: {overlay_state}")

        viewport = overlay_state.get('viewport', {})
        width = max(1, int(viewport.get("width", 1280)))
        height = max(1, int(viewport.get("height", 720)))

        try:
            await self.page.set_viewport_size({"width": width, "height": height})
        except Exception as resize_error:
            logger.debug(f"⚠️ Failed to set viewport size ({width}x{height}): {resize_error}")

        # Capture screenshot with JPEG compression to reduce payload size for vision model
        # PNG was causing 800KB+ base64 payloads that timeout qwen3-vl
        screenshot_bytes = await self.page.screenshot(
            full_page=full_page,
            type="jpeg",      # JPEG is 80% smaller than PNG
            quality=40,       # Aggressive compression for 3x faster vision (~150KB)
            scale="css"       # Avoid retina/high-dpi bloat
        )
        
        # Log screenshot details for vision model processing
        logger.info(f"📸 Screenshot captured: {len(screenshot_bytes)} bytes (JPEG 40%), viewport: {width}x{height}, overlay elements: {overlay_state.get('overlayElements', 0)}")
        
        return screenshot_bytes

    async def _export_browser_state(self) -> Dict[str, Any]:
        """DEPRECATED: Use _export_enhanced_browser_state instead"""
        logger.warning("⚠️ Legacy _export_browser_state called - use _export_enhanced_browser_state")
        return {"hints": [], "metrics": {}, "category_counts": {}}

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
                logger.info("🌐 Connecting browser-use to browser instance...")

                cdp_url = DOCKER_CDP_URL
                disable_security = True  # Enable to allow overlay injection on CSP-protected sites
                headless = self._default_headless

                if self._browser_config and self._browser_config.cdp_url:
                    cdp_url = self._browser_config.cdp_url
                if self._browser_config and self._browser_config.headless is not None:
                    headless = self._browser_config.headless
                if self._browser_config and self._browser_config.disable_security is not None:
                    disable_security = self._browser_config.disable_security

                # Enable browser-use native highlights when Rango is disabled
                use_native_highlights = DISABLE_RANGO_OVERLAYS
                if use_native_highlights:
                    logger.info("🧪 DIAGNOSTIC MODE: Enabling browser-use native highlights")
                
                browser_kwargs: Dict[str, Any] = {
                    "headless": headless,
                    "disable_security": disable_security,
                    "new_context_config": BrowserContextConfig(
                        no_viewport=False,
                        save_recording_path=None,
                        trace_path=None,
                        wait_for_network_idle_page_load_time=3,
                        highlight_elements=use_native_highlights  # Use browser-use highlights if Rango disabled
                    )
                }

                # Note: api_key and api_base_url are not supported in BrowserConfig
                # These settings are for cloud browser services, but we're using local Docker
                # Remove these parameters to avoid BrowserConfig errors

                if self._browser_config and self._browser_config.wss_url:
                    browser_kwargs["use_cloud"] = True
                    browser_kwargs["cdp_url"] = self._browser_config.wss_url
                else:
                    browser_kwargs["cdp_url"] = cdp_url

                # Use connect_over_cdp instead of launching a new browser
                # This allows sharing the browser instance with other tools like Crawl4AI
                if "cdp_url" in browser_kwargs:
                    logger.info(f"🔌 Connecting to existing browser at {browser_kwargs['cdp_url']}")
                    # We need to modify how Browser is initialized to use connect_over_cdp
                    # browser-use Browser class wraps Playwright, but by default it launches
                    # We'll use the cdp_url to connect
                    
                    # NOTE: browser-use v0.1.4+ supports cdp_url in BrowserConfig which triggers connect_over_cdp
                    # internally if use_cloud is False but cdp_url is provided.
                    # However, to be safe and ensure we're connecting not launching, we'll verify the config.
                    
                    self.browser = Browser(BrowserConfig(**browser_kwargs))
                else:
                    self.browser = Browser(BrowserConfig(**browser_kwargs))
                
                logger.info("✅ browser-use connected to Docker browser")
                
                # Get or create browser context with explicit config
                # CRITICAL: Must pass config explicitly, default from browser_kwargs isn't always used
                context_config = BrowserContextConfig(
                    no_viewport=False,
                    save_recording_path=None,
                    trace_path=None,
                    wait_for_network_idle_page_load_time=3,
                    highlight_elements=use_native_highlights  # Use browser-use highlights if Rango disabled
                )
                
                # When connecting to an existing browser, we should try to use an existing context if available
                # or create a new one if needed.
                # But browser-use's new_context() always creates a new context.
                self.context = await self.browser.new_context(context_config)
                # CRITICAL: Reset overlay flag for new context (init scripts don't persist across contexts)
                self._overlay_initialized = False
                logger.info(f"📖 Browser context created with highlight_elements={use_native_highlights}")

                # Resolve the active playwright context/page from browser-use wrapper
                session = await self.context.get_session()
                playwright_context = session.context
                self.page = await self.context.get_current_page()

                if self.page is None:
                    self.page = await playwright_context.new_page()
                    logger.info("📄 Created new browser page")

                await self.page.bring_to_front()
                logger.info("📄 Active browser page ready", extra={"url": self.page.url})
                
                # Attach console message listeners for debugging
                await self._attach_console_listeners()
                logger.info("🔊 Console listeners attached for error tracking")
                
                self._initialized = True
                return True
                
            except Exception as e:
                logger.error(f"❌ Failed to initialize browser service: {e}")
                # logger.exception(e) # This was causing TypeError: can only concatenate str (not "list") to str
                return False
    
    async def reinitialize(self) -> bool:
        """Force complete browser reinitialization to clear cached init scripts."""
        logger.info("🔄 Forcing browser reinitialization...")
        await self.close()
        self._initialized = False
        self._overlay_initialized = False
        return await self.initialize()
    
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
    
    async def _attach_console_listeners(self):
        """Attach console message listeners for debugging and error tracking."""
        if not self.page:
            return
        
        def handle_console_message(msg):
            """Handler for console messages from the browser."""
            try:
                timestamp = datetime.now().isoformat()
                message_data = {
                    "type": msg.type,
                    "text": msg.text,
                    "location": msg.location if hasattr(msg, 'location') else None,
                    "timestamp": timestamp
                }
                
                # Categorize and store messages with size limits
                if msg.type == "error":
                    self._console_errors.append(message_data)
                    if len(self._console_errors) > self._max_console_messages:
                        self._console_errors.pop(0)  # Remove oldest
                    logger.warning(f"🔴 Browser console error: {msg.text}")
                elif msg.type == "warning":
                    self._console_warnings.append(message_data)
                    if len(self._console_warnings) > self._max_console_messages:
                        self._console_warnings.pop(0)
                    logger.debug(f"🟡 Browser console warning: {msg.text}")
                else:
                    self._console_logs.append(message_data)
                    if len(self._console_logs) > self._max_console_messages:
                        self._console_logs.pop(0)
                    logger.debug(f"ℹ️ Browser console log: {msg.text}")
            except Exception as e:
                logger.error(f"Error handling console message: {e}")
        
        self.page.on("console", handle_console_message)
    
    async def get_console_errors(self, include_warnings: bool = False, include_logs: bool = False) -> Dict[str, Any]:
        """
        Get collected JavaScript console errors from the page.
        Critical for debugging failed JS execution in the Coding Agent.
        
        Args:
            include_warnings: Include warning-level messages
            include_logs: Include all console.log messages
        
        Returns:
            Dict with success status and categorized console messages
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        
        result = {
            "success": True,
            "action": "get_console_errors",
            "errors": self._console_errors.copy(),
            "error_count": len(self._console_errors)
        }
        
        if include_warnings:
            result["warnings"] = self._console_warnings.copy()
            result["warning_count"] = len(self._console_warnings)
        
        if include_logs:
            result["logs"] = self._console_logs.copy()
            result["log_count"] = len(self._console_logs)
        
        return result
    
    async def clear_console_messages(self) -> Dict[str, Any]:
        """Clear all stored console messages."""
        self._console_errors.clear()
        self._console_warnings.clear()
        self._console_logs.clear()
        
        return {
            "success": True,
            "action": "clear_console_messages",
            "message": "All console messages cleared"
        }
    
    async def block_resource_types(self, resource_types: List[str]) -> Dict[str, Any]:
        """
        Block specific resource types to speed up research and reduce bandwidth.
        Makes scraping 2-5x faster by blocking ads, images, CSS, etc.
        
        Args:
            resource_types: List of types to block. Valid types:
                - "image": Block all images
                - "stylesheet": Block CSS files
                - "font": Block web fonts
                - "media": Block audio/video
                - "script": Block JavaScript (use carefully!)
                - "xhr": Block AJAX requests
                - "fetch": Block fetch API calls
                - "other": Block misc resources
        
        Returns:
            Dict with success status and blocked types
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        
        try:
            # Validate resource types
            valid_types = {"image", "stylesheet", "font", "media", "script", "xhr", "fetch", "other", "document", "texttrack", "eventsource", "websocket", "manifest"}
            invalid_types = [t for t in resource_types if t not in valid_types]
            if invalid_types:
                return {
                    "success": False,
                    "error": f"Invalid resource types: {invalid_types}. Valid types: {sorted(valid_types)}"
                }
            
            # Store blocked types
            self._blocked_resource_types = resource_types
            
            # Define route handler
            async def route_handler(route):
                """Block specified resource types, allow everything else."""
                try:
                    if route.request.resource_type in self._blocked_resource_types:
                        await route.abort()
                        logger.debug(f"🚫 Blocked {route.request.resource_type}: {route.request.url[:100]}")
                    else:
                        await route.continue_()
                except Exception as e:
                    logger.error(f"Route handler error: {e}")
                    await route.continue_()
            
            # Attach route handler if not already attached
            if not self._route_handler_attached:
                await self.page.route("**/*", route_handler)
                self._route_handler_attached = True
                logger.info(f"🛡️ Resource blocking enabled for types: {resource_types}")
            
            return {
                "success": True,
                "action": "block_resource_types",
                "blocked_types": resource_types,
                "message": f"Blocking {len(resource_types)} resource type(s) to improve performance"
            }
            
        except Exception as e:
            logger.error(f"❌ Resource blocking error: {e}")
            return {"success": False, "error": str(e)}
    
    async def unblock_resources(self) -> Dict[str, Any]:
        """Remove all resource blocking and restore normal behavior."""
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        
        try:
            if self._route_handler_attached:
                # Playwright doesn't have a direct "unroute" for all routes, so we need to:
                # 1. Close and reinitialize the page, OR
                # 2. Use a flag in the route handler to bypass blocking
                # For now, we'll just clear the blocked types list
                self._blocked_resource_types.clear()
                logger.info("✅ Resource blocking disabled")
                
                return {
                    "success": True,
                    "action": "unblock_resources",
                    "message": "All resource blocking removed"
                }
            else:
                return {
                    "success": True,
                    "action": "unblock_resources",
                    "message": "No resource blocking was active"
                }
        except Exception as e:
            logger.error(f"❌ Unblock resources error: {e}")
            return {"success": False, "error": str(e)}
    
    async def navigate(
        self,
        url: str,
        session_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Navigate to a URL with automatic DOM capture and evidence collection for research flow.
        
        Args:
            url: Target URL
            session_id: Optional session ID for evidence collection
            
        Returns:
            Dict with success, url, title, vision_analysis, and DOM capture
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            log_extra = {"trace_id": trace_id} if trace_id else {}
            logger.bind(**log_extra).info("🌐 Navigating to: {url}", extra=log_extra)
            
            # Navigate with relaxed wait conditions
            try:
                # Use domcontentloaded instead of networkidle to avoid timeouts
                await self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            except Exception as nav_error:
                logger.warning(f"⚠️ Navigation timeout, trying with shorter wait: {nav_error}")
                # Fallback: try with no wait condition
                try:
                    await self.page.goto(url, wait_until="commit", timeout=30000)
                except Exception as fallback_error:
                    logger.error(f"❌ All navigation attempts failed: {fallback_error}")
                    return {
                        "success": False,
                        "error": f"Navigation failed: {fallback_error}",
                        "structured_failure": True,
                        "retry_suggested": True
                    }
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render before screenshot
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            # Get page info
            title = await self.page.title()
            current_url = self.page.url
            
            # Capture screenshot sized to the active viewport
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            # Auto-analyze with qwen3-vl
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"navigate_{url.replace('://', '_').replace('/', '_')[:50]}",
                analysis_prompt=f"Analyze this webpage screenshot from {url}. Describe the layout, interactive elements (buttons, links, forms), and main content. Identify any numbered elements from the Rango extension."
            )
            
            # Automatic DOM capture for research flow
            dom_capture_manager = get_dom_capture_manager()
            dom_result = await dom_capture_manager.capture_dom_content(self, current_url)
            
            # Update exploration tracker if this is a research session
            exploration_tracker = get_exploration_tracker()
            session = exploration_tracker.get_current_session()
            if session and session.current_phase == 'exploring':
                domain = self._extract_domain(current_url)
                if dom_result["success"]:
                    quota_met = exploration_tracker.record_successful_capture(current_url, domain)
                    if quota_met:
                        logger.info(f"🎯 Research quota met: {len(session.successful_domains)} sources")
                else:
                    domain_blocked = exploration_tracker.record_failed_capture(current_url, domain, dom_result.get("error", "Unknown"))
                    if domain_blocked:
                        logger.warning(f"🚫 Domain blocked due to repeated failures: {domain}")
            
            # Collect evidence if session_id provided
            if session_id:
                evidence_collector = get_evidence_collector()
                try:
                    # Collect DOM capture evidence
                    if dom_result["success"]:
                        await evidence_collector.collect_dom_capture(
                            session_id=session_id,
                            url=current_url,
                            dom_result=dom_result,
                            screenshot_path=analysis_result.get('screenshot_path') if analysis_result['success'] else None
                        )
                    
                    # Collect vision analysis evidence
                    if analysis_result['success']:
                        await evidence_collector.collect_vision_analysis(
                            session_id=session_id,
                            url=current_url,
                            vision_result=analysis_result,
                            screenshot_path=analysis_result['screenshot_path']
                        )
                    
                    # Collect browser action evidence
                    await evidence_collector.collect_browser_action(
                        session_id=session_id,
                        action="navigate",
                        url=current_url,
                        result={
                            "success": True,
                            "title": title,
                            "vision_analysis": analysis_result.get('analysis'),
                            "dom_capture": dom_result,
                            "screenshot_path": analysis_result.get('screenshot_path')
                        }
                    )
                    logger.info(f"📚 Collected evidence for navigation to {current_url}")
                except Exception as evidence_error:
                    logger.warning(f"⚠️ Evidence collection failed for navigation: {evidence_error}")
            
            browser_state = await self._export_enhanced_browser_state()
            result = {
                "success": True,
                "url": current_url,
                "title": title,
                "action": "navigate",
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {}),
                "dom_capture": dom_result,
                "session_id": session_id,
            }
            if trace_id:
                result["trace_id"] = trace_id

            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
                logger.info(f"✅ Navigation complete with vision analysis, DOM capture, and evidence collection")
            else:
                logger.warning(f"⚠️ Vision analysis failed: {analysis_result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Navigation error: {e}")
            return {"success": False, "error": str(e)}

    async def get_dropdown_options(
        self,
        *,
        selector: Optional[str] = None,
        index: Optional[int] = None,
    ) -> Dict[str, Any]:
        locator = await self._resolve_locator(selector=selector, index=index)
        if locator is None:
            return {"success": False, "error": "Unable to resolve dropdown"}

        try:
            options_locator = locator.locator("option")
            option_count = await options_locator.count()
            options: List[str] = []
            for idx in range(option_count):
                options.append(await options_locator.nth(idx).inner_text())

            return {
                "success": True,
                "action": "get_dropdown_options",
                "options": options,
                "selector": selector,
                "index": index,
            }
        except Exception as e:
            logger.error(f"❌ Dropdown options error: {e}")
            return {"success": False, "error": str(e)}

    async def select_dropdown_option(
        self,
        *,
        selector: Optional[str] = None,
        index: Optional[int] = None,
        text: Optional[str] = None,
        value: Optional[str] = None,
    ) -> Dict[str, Any]:
        locator = await self._resolve_locator(selector=selector, index=index)
        if locator is None:
            return {"success": False, "error": "Unable to resolve dropdown"}

        try:
            kwargs = {}
            if value:
                kwargs["value"] = value
            elif text:
                kwargs["label"] = text
            else:
                return {"success": False, "error": "Dropdown selection requires text or value"}

            await locator.select_option(**kwargs)
            await asyncio.sleep(0.2)
            return {
                "success": True,
                "action": "select_dropdown_option",
                "selector": selector,
                "index": index,
                "text": text,
                "value": value,
                "url": self.page.url,
            }
        except Exception as e:
            logger.error(f"❌ Dropdown selection error: {e}")
            return {"success": False, "error": str(e)}

    async def execute_javascript(self, js_code: str, return_result: bool = True) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            logger.info("🧠 Executing JavaScript snippet")
            result = await self.page.evaluate(js_code)
            payload = {
                "success": True,
                "action": "execute_js",
                "url": self.page.url,
            }
            if return_result:
                payload["result"] = result
            return payload
        except Exception as e:
            logger.error(f"❌ JavaScript execution error: {e}")
            return {"success": False, "error": str(e)}

    async def get_page_state(self) -> Dict[str, Any]:
        screenshot = await self.get_screenshot()
        if not screenshot.get("success"):
            return screenshot
        screenshot.update({
            "url": self.page.url,
            "title": await self.page.title(),
            "action": "get_state",
        })
        return screenshot

    async def open_tab(self, url: Optional[str] = None) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            session = await self.context.get_session()
            playwright_context = session.context
            new_page = await playwright_context.new_page()
            if url:
                await new_page.goto(url, wait_until="networkidle")
            self.page = new_page
            pages = await self._get_pages()
            return {
                "success": True,
                "action": "open_tab",
                "url": new_page.url,
                "tab_count": len(pages),
                "active_index": pages.index(new_page),
            }
        except Exception as e:
            logger.error(f"❌ Open tab error: {e}")
            return {"success": False, "error": str(e)}

    async def close_tab(self, index: Optional[int] = None) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            pages = await self._get_pages()
            if not pages:
                return {"success": False, "error": "No open tabs"}

            target_page = None
            if index is not None:
                if index < 0 or index >= len(pages):
                    return {"success": False, "error": "Tab index out of range"}
                target_page = pages[index]
            else:
                target_page = self.page or pages[0]

            await target_page.close()

            remaining_pages = await self._get_pages()
            self.page = remaining_pages[0] if remaining_pages else None

            return {
                "success": True,
                "action": "close_tab",
                "tab_count": len(remaining_pages),
                "active_index": remaining_pages.index(self.page) if self.page in remaining_pages else None,
            }
        except Exception as e:
            logger.error(f"❌ Close tab error: {e}")
            return {"success": False, "error": str(e)}

    async def switch_tab(self, index: int) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            pages = await self._get_pages()
            if index < 0 or index >= len(pages):
                return {"success": False, "error": "Tab index out of range"}

            self.page = pages[index]
            await self.page.bring_to_front()

            return {
                "success": True,
                "action": "switch_tab",
                "active_index": index,
                "url": self.page.url,
            }
        except Exception as e:
            logger.error(f"❌ Switch tab error: {e}")
            return {"success": False, "error": str(e)}

    async def extract_content(self, goal: Optional[str] = None) -> Dict[str, Any]:
        """
        Extract content from current page using browser-use's intelligent extraction.
        Filters noise, converts to markdown, and uses LLM to extract based on goal.
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            # Use Crawl4ai for content extraction
            from app.tool.crawl4ai import Crawl4aiTool
            from app.llm import LLM
            
            current_url = self.page.url
            
            # Extract clean markdown using Crawl4ai
            crawl_tool = Crawl4aiTool()
            crawl_result = await crawl_tool.execute(
                urls=current_url,
                timeout=30,
                bypass_cache=False,
                word_count_threshold=10
            )
            
            if crawl_result.error:
                return {"success": False, "error": f"Crawl4ai extraction failed: {crawl_result.error}"}
            
            # Parse the crawl result to get markdown content
            # Crawl4ai returns markdown in the output, we need to extract it
            content = ""
            content_stats = {"links_extracted": 0, "words": 0}
            
            # The crawl_result.output contains a formatted summary, but we need raw markdown
            # Since Crawl4aiTool doesn't expose raw results, we'll call it directly
            from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
            
            # Use shared browser if available
            cdp_url = await self.get_cdp_endpoint()
            if cdp_url:
                logger.info(f"Using shared browser session for extraction at {cdp_url}")
                browser_config = BrowserConfig(
                    browser_type="chromium",
                    cdp_url=cdp_url,
                    headless=False,  # Match running browser
                    verbose=False,
                    ignore_https_errors=True,
                    java_script_enabled=True,
                )
            else:
                browser_config = BrowserConfig(
                    headless=True,
                    verbose=False,
                    browser_type="chromium",
                    ignore_https_errors=True,
                    java_script_enabled=True,
                )
            
            run_config = CrawlerRunConfig(
                cache_mode=CacheMode.ENABLED,
                word_count_threshold=10,
                process_iframes=True,
                remove_overlay_elements=True,
                excluded_tags=["script", "style"],
                page_timeout=30000,
                verbose=False,
                wait_until="domcontentloaded",
            )
            
            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=current_url, config=run_config)
                if result.success and result.markdown:
                    content = result.markdown
                    content_stats = {
                        "links_extracted": len(result.links.get("internal", [])) + len(result.links.get("external", [])) if hasattr(result, "links") and result.links else 0,
                        "words": len(content.split())
                    }
                else:
                    return {"success": False, "error": "Failed to extract markdown content"}
            
            # Sanitize content (simple version without browser_use.utils)
            def sanitize_surrogates(text):
                """Remove surrogate characters that can cause UTF-8 errors"""
                return text.encode('utf-8', 'ignore').decode('utf-8')
            
            # Truncate if too long (30K char limit)
            MAX_CHAR_LIMIT = 30000
            truncated = False
            if len(content) > MAX_CHAR_LIMIT:
                # Truncate at paragraph break if possible
                paragraph_break = content.rfind('\n\n', MAX_CHAR_LIMIT - 500, MAX_CHAR_LIMIT)
                if paragraph_break > 0:
                    content = content[:paragraph_break]
                else:
                    content = content[:MAX_CHAR_LIMIT]
                truncated = True
            
            # Sanitize content to prevent UTF-8 errors
            content = sanitize_surrogates(content)
            if goal:
                goal = sanitize_surrogates(goal)
            
            # If no goal specified, return the markdown directly
            if not goal:
                return {
                    "success": True,
                    "action": "extract_content",
                    "url": current_url,
                    "content": content,
                    "stats": content_stats,
                    "truncated": truncated
                }
            
            # Use LLM to extract based on goal
            system_prompt = """You are an expert at extracting data from webpage markdown.

Extract information relevant to the goal. Only use information from the page.
If information is unavailable, state that clearly.
Be comprehensive - include ALL relevant details."""

            prompt = f"""<query>
{goal}
</query>

<webpage_content>
{content}
</webpage_content>

<url>{current_url}</url>"""

            # Get LLM instance
            llm = LLM(config_name="browser")
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]

            # Extract with LLM
            response = await llm.ask(messages)
            if isinstance(response, dict):
                extracted_text = response.get("content", "No content extracted")
            else:
                extracted_text = str(response)
            
            # Format output
            output = f"""📄 Extracted from {current_url}

Goal: {goal}

{extracted_text}

---
Content stats: {content_stats.get('final_filtered_chars', 0):,} chars after filtering noise"""
            
            return {
                "success": True,
                "action": "extract_content",
                "goal": goal,
                "url": current_url,
                "extracted": extracted_text,
                "raw_markdown": content,
                "stats": content_stats,
                "output": output
            }
            
        except Exception as e:
            logger.error(f"❌ Extract content error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _hide_overlays(self):
        """Temporarily hide Rango overlays to prevent click interference"""
        if DISABLE_RANGO_OVERLAYS:
            return
        try:
            await self.page.evaluate("""
                () => {
                    const hints = document.querySelectorAll('.manus-rango-hint');
                    hints.forEach(hint => {
                        hint.style.display = 'none';
                        hint.style.pointerEvents = 'none';
                    });
                }
            """)
            logger.debug("👻 Overlays hidden for click")
        except Exception as e:
            logger.warning(f"⚠️ Failed to hide overlays: {e}")
    
    async def _show_overlays(self):
        """Re-show Rango overlays after click"""
        if DISABLE_RANGO_OVERLAYS:
            return
        try:
            await self.page.evaluate("""
                () => {
                    const hints = document.querySelectorAll('.manus-rango-hint');
                    hints.forEach(hint => {
                        hint.style.display = '';
                        hint.style.pointerEvents = '';
                    });
                }
            """)
            logger.debug("👁️ Overlays restored")
        except Exception as e:
            logger.warning(f"⚠️ Failed to show overlays: {e}")
    
    async def click_element(
        self,
        index: int,
        session_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        iframe_selector: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Click element by Rango index with automatic DOM capture and evidence collection for research flow.
        
        Args:
            index: Element index from Rango extension
            session_id: Optional session ID for evidence collection
            trace_id: Optional trace ID for logging
            iframe_selector: Optional CSS selector for iframe containing the element (e.g., "#my-iframe", "iframe[name='content']")
            
        Returns:
            Dict with success, result info, and DOM capture
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            log_extra = {"trace_id": trace_id} if trace_id else {}
            logger.bind(**log_extra).info("👆 Clicking element: index={index}", extra=log_extra)

            # Refresh overlays BEFORE resolving locator to ensure Rango hints are present
            await self._refresh_enhanced_overlays()
            
            # Export browser state for diagnostics before click attempt
            browser_state_before = await self._export_enhanced_browser_state()
            available_hints = len(browser_state_before.get("hints", []))
            logger.info(f"🔍 Available Rango hints before click: {available_hints}")
            
            # Resolve locator (supports iframes via iframe_selector parameter)
            locator = await self._resolve_locator(index=index, selector=None, iframe_selector=iframe_selector)
            if locator is None:
                iframe_msg = f" in iframe '{iframe_selector}'" if iframe_selector else ""
                logger.warning(f"⚠️ Unable to resolve element {index}{iframe_msg}, available hints: {available_hints}")
                return {"success": False, "error": f"Unable to resolve element {index}{iframe_msg} for click (available hints: {available_hints})"}

            # Track fallback usage
            fallback_used = None

            # Try normal click first, with JS/force fallbacks if needed
            try:
                await locator.click()
                logger.info(f"✅ Normal click successful for element {index}")
                fallback_used = False
            except Exception as click_error:
                logger.warning(f"⚠️ Normal click failed, trying fallback: {click_error}")
                # Fallback: use JavaScript click
                try:
                    await locator.evaluate("el => el.click()")
                    logger.info(f"✅ Used JavaScript fallback click for element {index}")
                    fallback_used = "javascript"
                except Exception as js_error:
                    logger.warning(f"⚠️ JavaScript click failed, trying force click: {js_error}")
                    # Final fallback: force click
                    await locator.click(force=True)
                    logger.info(f"✅ Used force click for element {index}")
                    fallback_used = "force"
            
            # Wait for page to settle after click
            await asyncio.sleep(0.3)
            
            # Refresh overlays for new page state
            await self._refresh_enhanced_overlays()
            
            # Show overlays for screenshot
            await self._show_overlays()
            await asyncio.sleep(0.1)

            # Take screenshot with overlays visible
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            # Hide overlays immediately after screenshot
            await self._hide_overlays()
            
            # Analyze result
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"click_{index}",
                analysis_prompt=f"What happened after clicking element {index}? Describe any page changes, new content, or navigation."
            )
            
            # Automatic DOM capture for research flow
            dom_capture_manager = get_dom_capture_manager()
            dom_result = await dom_capture_manager.capture_dom_content(self, self.page.url)
            
            # Update exploration tracker if this is a research session
            exploration_tracker = get_exploration_tracker()
            session = exploration_tracker.get_current_session()
            if session and session.current_phase == 'exploring':
                domain = self._extract_domain(self.page.url)
                if dom_result["success"]:
                    quota_met = exploration_tracker.record_successful_capture(self.page.url, domain)
                    if quota_met:
                        logger.info(f"🎯 Research quota met: {len(session.successful_domains)} sources")
                else:
                    domain_blocked = exploration_tracker.record_failed_capture(self.page.url, domain, dom_result.get("error", "Unknown"))
                    if domain_blocked:
                        logger.warning(f"🚫 Domain blocked due to repeated failures: {domain}")
            
            # Collect evidence if session_id provided
            if session_id:
                evidence_collector = get_evidence_collector()
                try:
                    # Collect DOM capture evidence
                    if dom_result["success"]:
                        await evidence_collector.collect_dom_capture(
                            session_id=session_id,
                            url=self.page.url,
                            dom_result=dom_result,
                            screenshot_path=analysis_result.get('screenshot_path') if analysis_result['success'] else None
                        )
                    
                    # Collect vision analysis evidence
                    if analysis_result['success']:
                        await evidence_collector.collect_vision_analysis(
                            session_id=session_id,
                            url=self.page.url,
                            vision_result=analysis_result,
                            screenshot_path=analysis_result['screenshot_path']
                        )
                    
                    # Collect browser action evidence
                    await evidence_collector.collect_browser_action(
                        session_id=session_id,
                        action="click_element",
                        url=self.page.url,
                        result={
                            "success": True,
                            "element_index": index,
                            "vision_analysis": analysis_result.get('analysis'),
                            "dom_capture": dom_result,
                            "screenshot_path": analysis_result.get('screenshot_path'),
                            "rango_hints_before": available_hints
                        }
                    )
                    logger.info(f"📚 Collected evidence for click on element {index} at {self.page.url}")
                except Exception as evidence_error:
                    logger.warning(f"⚠️ Evidence collection failed for click: {evidence_error}")
            
            browser_state = await self._export_enhanced_browser_state()
            result = {
                "success": True,
                "action": "click",
                "element_index": index,
                "url": self.page.url,
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {}),
                "dom_capture": dom_result,
                "session_id": session_id,
                "fallback_used": fallback_used,
            }
            if trace_id:
                result["trace_id"] = trace_id
            
            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
            
            # Log fallback usage for telemetry
            if fallback_used:
                logger.warning(f"⚠️ Click element {index} required fallback: {fallback_used}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Click error: {e}")
            return {"success": False, "error": str(e)}
    
    async def input_text(
        self,
        *,
        selector: Optional[str] = None,
        index: Optional[int] = None,
        text: str,
        iframe_selector: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Input text into a field.
        
        Args:
            selector: CSS selector for the input field
            index: Rango hint index for the input field
            text: Text to input
            iframe_selector: Optional CSS selector for iframe containing the input field
            
        Returns:
            Dict with success status and action details
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            locator = await self._resolve_locator(selector=selector, index=index, iframe_selector=iframe_selector)
            if locator is None:
                iframe_msg = f" in iframe '{iframe_selector}'" if iframe_selector else ""
                return {"success": False, "error": f"Unable to resolve element{iframe_msg} for input"}

            logger.info(f"⌨️ Typing into field: text={text}")
            await locator.fill(text)
            await asyncio.sleep(0.2)
            await self._refresh_enhanced_overlays()
            browser_state = await self._export_enhanced_browser_state()
            return {
                "success": True,
                "action": "input_text",
                "selector": selector,
                "index": index,
                "text": text,
                "url": self.page.url,
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
        except Exception as e:
            logger.error(f"❌ Input error: {e}")
            return {"success": False, "error": str(e)}

    async def send_keys(self, keys: str) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            logger.info(f"⌨️ Sending keys: {keys}")
            await self.page.keyboard.type(keys)
            await asyncio.sleep(0.2)
            await self._refresh_enhanced_overlays()
            browser_state = await self._export_enhanced_browser_state()
            return {
                "success": True,
                "action": "send_keys",
                "keys": keys,
                "url": self.page.url,
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
        except Exception as e:
            logger.error(f"❌ Send keys error: {e}")
            return {"success": False, "error": str(e)}

    async def press_key(self, key: str) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            logger.info(f"⌨️ Pressing key: {key}")
            await self.page.keyboard.press(key)
            await asyncio.sleep(0.1)
            await self._refresh_enhanced_overlays()
            browser_state = await self._export_enhanced_browser_state()
            return {
                "success": True,
                "action": "press_key",
                "key": key,
                "url": self.page.url,
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
        except Exception as e:
            logger.error(f"❌ Press key error: {e}")
            return {"success": False, "error": str(e)}

    async def scroll(self, amount: int, direction: str = "down") -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            # Check scroll throttling to prevent rapid loops
            if not self._scroll_throttler.should_scroll():
                logger.info(f"🖱️ Scroll throttled (too frequent), skipping scroll {direction} by {amount}px")
                return {
                    "success": True,
                    "action": "scroll",
                    "direction": direction,
                    "amount": amount,
                    "url": self.page.url,
                    "throttled": True,
                    "message": "Scroll throttled to prevent rapid scroll loops"
                }
            
            # Refresh overlays and export browser state BEFORE scrolling
            await self._refresh_enhanced_overlays()
            browser_state = await self._export_enhanced_browser_state()
            
            # Get scroll position before scrolling
            before_scroll = await self.page.evaluate("""
                () => ({
                    scrollY: window.scrollY || window.pageYOffset || 0,
                    scrollX: window.scrollX || window.pageXOffset || 0,
                    innerHeight: window.innerHeight || document.documentElement.clientHeight || 0,
                    innerWidth: window.innerWidth || document.documentElement.clientWidth || 0
                })
            """)
            
            logger.info(f"🖱️ Scrolling {direction} by {amount}px from position {before_scroll.get('scrollY', 0)}")
            
            delta = amount if direction == "down" else -amount
            await self.page.mouse.wheel(0, delta)
            await asyncio.sleep(0.2)
            
            # Get scroll position after scrolling
            after_scroll = await self.page.evaluate("""
                () => ({
                    scrollY: window.scrollY || window.pageYOffset || 0,
                    scrollX: window.scrollX || window.pageXOffset || 0,
                    innerHeight: window.innerHeight || document.documentElement.clientHeight || 0,
                    innerWidth: window.innerWidth || document.documentElement.clientWidth || 0
                })
            """)
            
            logger.debug(f"🖱️ Scroll completed: before={before_scroll.get('scrollY', 0)}, after={after_scroll.get('scrollY', 0)}, delta={after_scroll.get('scrollY', 0) - before_scroll.get('scrollY', 0)}")
            
            # Refresh enhanced overlays and export browser state AGAIN after scrolling
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render after scroll
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            browser_state = await self._export_enhanced_browser_state()
            
            return {
                "success": True,
                "action": "scroll",
                "direction": direction,
                "amount": amount,
                "url": self.page.url,
                "scroll_position": after_scroll,
                "scroll_delta": after_scroll.get('scrollY', 0) - before_scroll.get('scrollY', 0),
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
        except Exception as e:
            logger.error(f"❌ Scroll error: {e}")
            return {"success": False, "error": str(e)}

    async def scroll_to_text(self, text: str) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            # Check scroll throttling to prevent rapid loops
            if not self._scroll_throttler.should_scroll():
                logger.info(f"🖱️ Scroll to text throttled (too frequent), skipping scroll to '{text}'")
                return {
                    "success": True,
                    "action": "scroll_to_text",
                    "text": text,
                    "url": self.page.url,
                    "throttled": True,
                    "message": "Scroll throttled to prevent rapid scroll loops"
                }
            
            # Refresh overlays and export browser state BEFORE scrolling
            await self._refresh_enhanced_overlays()
            browser_state = await self._export_enhanced_browser_state()
            
            # Get scroll position before scrolling
            before_scroll = await self.page.evaluate("""
                () => ({
                    scrollY: window.scrollY || window.pageYOffset || 0,
                    scrollX: window.scrollX || window.pageXOffset || 0,
                    innerHeight: window.innerHeight || document.documentElement.clientHeight || 0,
                    innerWidth: window.innerWidth || document.documentElement.clientWidth || 0
                })
            """)
            
            logger.info(f"🖱️ Scrolling to text: {text} from position {before_scroll.get('scrollY', 0)}")
            
            locator = self.page.locator(f"text={text}")
            if await locator.count() == 0:
                logger.warning(f"⚠️ No elements found containing text: {text}")
                return {
                    "success": False,
                    "error": f"No elements found containing text: {text}",
                    "action": "scroll_to_text",
                    "url": self.page.url,
                }

            element = locator.first
            await element.scroll_into_view_if_needed()
            await asyncio.sleep(0.2)
            
            # Get scroll position after scrolling
            after_scroll = await self.page.evaluate("""
                () => ({
                    scrollY: window.scrollY || window.pageYOffset || 0,
                    scrollX: window.scrollX || window.pageXOffset || 0,
                    innerHeight: window.innerHeight || document.documentElement.clientHeight || 0,
                    innerWidth: window.innerWidth || document.documentElement.clientWidth || 0
                })
            """)
            
            logger.debug(f"🖱️ Scroll to text completed: before={before_scroll.get('scrollY', 0)}, after={after_scroll.get('scrollY', 0)}, delta={after_scroll.get('scrollY', 0) - before_scroll.get('scrollY', 0)}")
            
            # Refresh enhanced overlays and export browser state AGAIN after scrolling
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render after scroll
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            browser_state = await self._export_enhanced_browser_state()
            
            return {
                "success": True,
                "action": "scroll_to_text",
                "text": text,
                "url": self.page.url,
                "scroll_position": after_scroll,
                "scroll_delta": after_scroll.get('scrollY', 0) - before_scroll.get('scrollY', 0),
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
        except Exception as e:
            logger.error(f"❌ Scroll to text error: {e}")
            return {"success": False, "error": str(e)}

    async def get_dom_structure(self) -> Dict[str, Any]:
        """Get simplified DOM structure for analysis"""
        if not await self._ensure_initialized() or not self.page:
            return {"error": "Browser not initialized"}
            
        try:
            # Simple DOM extraction script
            dom_data = await self.page.evaluate("""
                () => {
                    const getStructure = (node, depth=0) => {
                        if (depth > 5) return null; // Limit depth
                        
                        const el = node instanceof Element ? node : node.parentElement;
                        if (!el) return null;
                        
                        const rect = el.getBoundingClientRect();
                        if (rect.width === 0 || rect.height === 0) return null;
                        
                        return {
                            tag: el.tagName.toLowerCase(),
                            id: el.id,
                            classes: el.className,
                            text: (el.innerText || '').slice(0, 50),
                            children: Array.from(el.children).map(c => getStructure(c, depth + 1)).filter(Boolean)
                        };
                    };
                    
                    return {
                        url: window.location.href,
                        title: document.title,
                        structure: getStructure(document.body),
                        interactive_elements: document.querySelectorAll('button, a, input').length,
                        node_count: document.querySelectorAll('*').length,
                        has_aria_labels: document.querySelectorAll('[aria-label]').length > 0,
                        has_semantic_html: document.querySelectorAll('article, section, nav, main').length > 0
                    };
                }
            """)
            return dom_data
        except Exception as e:
            logger.error(f"Failed to get DOM structure: {e}")
            return {"error": str(e)}

    async def export_state(self) -> Dict[str, Any]:
        """Export current browser state including screenshot and badges"""
        if not await self._ensure_initialized() or not self.page:
            return {}
            
        try:
            # Take screenshot
            screenshot_result = await self.get_screenshot()
            screenshot_path = screenshot_result.get("screenshot_path")
            
            # Get badges/hints if available (using our enhanced overlay)
            element_badges = []
            try:
                element_badges = await self.page.evaluate("window.__manusRangoExportHints ? window.__manusRangoExportHints() : []")
            except:
                pass
                
            return {
                "screenshot": screenshot_path,
                "element_badges": element_badges,
                "rango_hints": element_badges, # Backward compatibility
                "url": self.page.url,
                "title": await self.page.title()
            }
        except Exception as e:
            logger.error(f"Failed to export state: {e}")
            return {}

    async def get_recent_screenshots(self) -> List[str]:
        """Get list of recently captured screenshots"""
        # For now, just return the current one
        try:
            result = await self.get_screenshot()
            path = result.get("screenshot_path")
            return [path] if path else []
        except:
            return []

    async def get_screenshot(self) -> Dict[str, Any]:
        """
        Capture current page screenshot with vision analysis and visual-only element detection.
        
        Returns:
            Dict with screenshot_path, vision_analysis, rango_hints, and visual_only_elements
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render before screenshot
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            screenshot_manager = get_screenshot_manager()
            
            # Get browser state for cross-referencing
            browser_state = await self._export_enhanced_browser_state()
            rango_hints = browser_state.get("hints", [])
            
            # Enhanced vision prompt to detect ALL interactive elements
            vision_prompt = f"""Analyze this webpage screenshot carefully.

PART 1 - Rango Elements (Green badges with numbers):
List all visible green Rango badges and their numbers [0], [1], [2], etc.

PART 2 - Visual-Only Elements (NOT in Rango):
Identify ALL interactive elements that DO NOT have Rango badges:
- Buttons without numbers
- Links without numbers  
- Input fields without numbers
- Canvas-rendered UI elements
- Dropdown menus without numbers
- Any clickable area without a Rango badge

For each visual-only element, provide:
1. Description (e.g., "Blue 'Play' button")
2. Approximate pixel coordinates (x, y from top-left)
3. Element type (button, link, input, etc.)

Current Rango badges detected: {len(rango_hints)} elements
Your task: Find interactive elements BEYOND these {len(rango_hints)} numbered ones."""

            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"screenshot_{self.page.url.replace('://', '_').replace('/', '_')[:50]}",
                analysis_prompt=vision_prompt
            )
            
            if analysis_result.get("success"):
                # Parse vision analysis for visual-only elements
                visual_only_elements = await self._extract_visual_only_elements(
                    analysis_result.get('analysis', ''),
                    rango_hints
                )
                
                # Annotate screenshot with red bounding boxes for visual-only elements
                if visual_only_elements:
                    annotated_screenshot = await self._annotate_visual_only_elements(
                        screenshot_bytes,
                        visual_only_elements
                    )
                    # Save annotated version
                    if annotated_screenshot:
                        analysis_result["annotated_screenshot"] = annotated_screenshot
                
                analysis_result["rango_hints"] = rango_hints
                analysis_result["browser_use_elements"] = browser_state.get("browser_use_elements", [])
                analysis_result["visual_only_elements"] = visual_only_elements
                analysis_result["page_metrics"] = browser_state.get("metrics", {})
                analysis_result["enhanced_overlay"] = browser_state.get("enhanced", False)
                
                logger.info(f"📊 Screenshot analysis: {len(rango_hints)} DOM elements, {len(visual_only_elements)} visual-only elements")
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"❌ Screenshot error: {e}")
            return {"success": False, "error": str(e)}

    async def _extract_visual_only_elements(
        self, 
        vision_analysis: str, 
        rango_hints: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Parse vision model output to extract visual-only elements.
        Returns list of elements with V1, V2, V3... indexing.
        """
        import re
        
        visual_elements = []
        counter = 1
        
        # Simple regex patterns to extract coordinates and descriptions
        # Looking for patterns like: "button at (450, 300)" or "coordinates: x=450, y=300"
        coord_patterns = [
            r'(?:at|coordinates?:?)\s*\(?(\d+)\s*,\s*(\d+)\)?',
            r'x\s*[:=]\s*(\d+).*?y\s*[:=]\s*(\d+)',
            r'\((\d+)\s*,\s*(\d+)\)',
        ]
        
        # Split analysis by lines
        lines = vision_analysis.split('\n')
        
        for line in lines:
            # Skip lines mentioning Rango badges
            if any(marker in line.lower() for marker in ['rango', '[0]', '[1]', '[2]', '[3]', '[4]', '[5]']):
                continue
            
            # Look for interactive element mentions
            if any(keyword in line.lower() for keyword in ['button', 'link', 'input', 'menu', 'click', 'interactive']):
                # Try to extract coordinates
                coords = None
                for pattern in coord_patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        try:
                            x, y = int(match.group(1)), int(match.group(2))
                            coords = {'x': x, 'y': y}
                            break
                        except (ValueError, IndexError):
                            continue
                
                if coords:
                    visual_elements.append({
                        'index': f'V{counter}',
                        'description': line.strip()[:100],  # Truncate description
                        'coordinates': coords,
                        'type': 'visual_only',
                        'clickable_via': 'computer_use_tool'
                    })
                    counter += 1
        
        return visual_elements
    
    async def _annotate_visual_only_elements(
        self,
        screenshot_bytes: bytes,
        visual_elements: List[Dict[str, Any]]
    ) -> Optional[str]:
        """
        Draw red bounding boxes on screenshot for visual-only elements.
        Returns path to annotated screenshot.
        """
        try:
            from PIL import Image, ImageDraw, ImageFont
            import io
            
            # Load screenshot
            image = Image.open(io.BytesIO(screenshot_bytes))
            draw = ImageDraw.Draw(image)
            
            # Try to load a font, fallback to default
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Draw red boxes and labels for each visual-only element
            for elem in visual_elements:
                coords = elem.get('coordinates', {})
                x, y = coords.get('x', 0), coords.get('y', 0)
                label = elem.get('index', '?')
                
                # Draw red bounding box (approximate 50x50 box around coordinates)
                box_size = 50
                left = x - box_size // 2
                top = y - box_size // 2
                right = x + box_size // 2
                bottom = y + box_size // 2
                
                # Red box
                draw.rectangle([left, top, right, bottom], outline='red', width=3)
                
                # Red label background
                label_text = f"[{label}]"
                # Get text bounding box for label background
                try:
                    bbox = draw.textbbox((left, top - 30), label_text, font=font)
                    draw.rectangle(bbox, fill='red')
                    draw.text((left, top - 30), label_text, fill='white', font=font)
                except:
                    # Fallback for older PIL versions
                    draw.text((left, top - 30), label_text, fill='red', font=font)
            
            # Save annotated screenshot
            screenshot_manager = get_screenshot_manager()
            output_path = screenshot_manager.screenshot_dir / f"annotated_{int(time.time())}.png"
            image.save(output_path, 'PNG')
            
            logger.info(f"✅ Annotated screenshot saved: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"❌ Screenshot annotation failed: {e}")
            return None

    async def wait(self, seconds: int) -> Dict[str, Any]:
        if seconds < 0:
            return {"success": False, "error": "Wait time must be non-negative"}
        logger.info(f"⏱️ Waiting for {seconds} seconds")
        await asyncio.sleep(seconds)
        return {"success": True, "action": "wait", "seconds": seconds}

    async def go_back(self) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        try:
            await self.page.go_back()
            return {"success": True, "action": "go_back", "url": self.page.url}
        except Exception as e:
            logger.error(f"❌ Go back error: {e}")
            return {"success": False, "error": str(e)}

    async def go_forward(self) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        try:
            await self.page.go_forward()
            return {"success": True, "action": "go_forward", "url": self.page.url}
        except Exception as e:
            logger.error(f"❌ Go forward error: {e}")
            return {"success": False, "error": str(e)}

    async def refresh(self) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
        try:
            await self.page.reload(wait_until="networkidle")
            return {"success": True, "action": "refresh", "url": self.page.url}
        except Exception as e:
            logger.error(f"❌ Refresh error: {e}")
            return {"success": False, "error": str(e)}

    async def get_performance_metrics(self) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            captured_at = datetime.now().isoformat()
            metrics = await self.page.evaluate(
                """
                () => {
                    const navEntry = performance.getEntriesByType('navigation')[0] || null;
                    const paintEntries = performance.getEntriesByType('paint') || [];
                    const resourceEntries = performance.getEntriesByType('resource') || [];
                    const measureEntries = performance.getEntriesByType('measure') || [];

                    const toPlainObject = (entry) => {
                        if (!entry) {
                            return null;
                        }
                        const plain = {};
                        if (entry.toJSON) {
                            try {
                                Object.assign(plain, entry.toJSON());
                            } catch (err) {
                                // Fallback to manual copy if toJSON fails
                            }
                        }
                        for (const key of Object.keys(entry)) {
                            const value = entry[key];
                            if (typeof value !== 'function' && value !== undefined) {
                                plain[key] = value;
                            }
                        }
                        return plain;
                    };

                    const resourceSummary = resourceEntries.reduce((acc, entry) => {
                        const type = entry.initiatorType || 'other';
                        acc.counts[type] = (acc.counts[type] || 0) + 1;
                        acc.totalTransferSize += entry.transferSize || 0;
                        acc.totalEncodedBodySize += entry.encodedBodySize || 0;
                        acc.totalDuration += entry.duration || 0;
                        return acc;
                    }, {
                        counts: {},
                        totalTransferSize: 0,
                        totalEncodedBodySize: 0,
                        totalDuration: 0
                    });

                    const topResources = resourceEntries
                        .filter((entry) => (entry.transferSize || entry.encodedBodySize || entry.duration))
                        .sort((a, b) => (b.transferSize || b.encodedBodySize || b.duration || 0) - (a.transferSize || a.encodedBodySize || a.duration || 0))
                        .slice(0, 10)
                        .map((entry) => ({
                            name: entry.name,
                            initiatorType: entry.initiatorType,
                            transferSize: entry.transferSize,
                            encodedBodySize: entry.encodedBodySize,
                            decodedBodySize: entry.decodedBodySize,
                            duration: entry.duration,
                            startTime: entry.startTime,
                            responseEnd: entry.responseEnd,
                            responseStart: entry.responseStart
                        }));

                    const paintTimings = paintEntries.map((entry) => ({
                        name: entry.name,
                        startTime: entry.startTime
                    }));

                    const measureTimings = measureEntries.map((entry) => ({
                        name: entry.name,
                        duration: entry.duration,
                        startTime: entry.startTime
                    }));

                    const memory = performance.memory ? {
                        jsHeapSizeLimit: performance.memory.jsHeapSizeLimit,
                        totalJSHeapSize: performance.memory.totalJSHeapSize,
                        usedJSHeapSize: performance.memory.usedJSHeapSize
                    } : null;

                    const timing = performance.timing && performance.timing.toJSON ? performance.timing.toJSON() : null;

                    return {
                        url: window.location.href,
                        title: document.title,
                        timestamp: new Date().toISOString(),
                        navigation: toPlainObject(navEntry),
                        paints: paintTimings,
                        measures: measureTimings,
                        resourceSummary,
                        topResources,
                        timing,
                        memory
                    };
                }
                """
            )

            return {
                "success": True,
                "action": "get_performance_metrics",
                "metrics": metrics or {},
                "page_url": self.page.url if self.page else None,
                "captured_at": captured_at,
            }

        except Exception as e:
            logger.error(f"❌ Performance metrics error: {e}")
            return {
                "success": False,
                "error": str(e),
                "action": "get_performance_metrics",
            }

    async def web_search(self, query: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Perform web search using Google with automatic SERP parsing and evidence collection.
        
        Args:
            query: Search query
            session_id: Optional session ID for evidence collection
            
        Returns:
            Dict with search results, SERP data, and navigation info
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            logger.info(f"🔍 Performing web search: {query}")
            
            # Navigate to Google search with relaxed wait conditions
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            try:
                # Use domcontentloaded instead of networkidle to avoid timeouts
                await self.page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
            except Exception as nav_error:
                logger.warning(f"⚠️ Navigation timeout, trying with shorter wait: {nav_error}")
                # Fallback: try with no wait condition
                try:
                    await self.page.goto(search_url, wait_until="commit", timeout=30000)
                except Exception as fallback_error:
                    logger.error(f"❌ All navigation attempts failed: {fallback_error}")
                    return {
                        "success": False,
                        "error": f"Search navigation failed: {fallback_error}",
                        "structured_failure": True,
                        "retry_suggested": True
                    }
            
            # Get page info
            current_url = self.page.url
            title = await self.page.title()
            
            # Wait for page to settle after navigation
            await asyncio.sleep(0.3)
            
            # Refresh overlays for new page state
            await self._refresh_enhanced_overlays()
            
            # Show overlays for screenshot
            await self._show_overlays()
            await asyncio.sleep(0.1)

            # Take screenshot with overlays visible
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            # Hide overlays immediately after screenshot
            await self._hide_overlays()
            
            # Auto-analyze with qwen3-vl
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"search_{query.replace(' ', '_')[:50]}",
                analysis_prompt=f"Analyze this Google search results page for '{query}'. Describe the search results, any featured snippets, and identify the top result that should be clicked."
            )
            
            # Automatic SERP parsing for research flow
            serp_parser = get_serp_parser()
            serp_results = await serp_parser.extract_after_search(self)
            
            # Update exploration tracker to transition to exploration phase
            exploration_tracker = get_exploration_tracker()
            session = exploration_tracker.get_current_session()
            if session and session.current_phase == 'searching':
                exploration_tracker.update_phase('exploring')
                logger.info(f"🔍 Transitioned to exploration phase with {len(serp_results.get('results', []))} results")
            
            # Collect evidence if session_id provided
            if session_id:
                evidence_collector = get_evidence_collector()
                try:
                    # Collect SERP metadata evidence
                    if serp_results.get("success", False) and serp_results.get("results"):
                        await evidence_collector.collect_serp_metadata(
                            session_id=session_id,
                            query=query,
                            serp_results=serp_results
                        )
                    
                    # Collect vision analysis evidence
                    if analysis_result['success']:
                        await evidence_collector.collect_vision_analysis(
                            session_id=session_id,
                            url=current_url,
                            vision_result=analysis_result,
                            screenshot_path=analysis_result['screenshot_path']
                        )
                    
                    # Collect browser action evidence
                    await evidence_collector.collect_browser_action(
                        session_id=session_id,
                        action="web_search",
                        url=current_url,
                        result={
                            "success": True,
                            "query": query,
                            "title": title,
                            "vision_analysis": analysis_result.get('analysis'),
                            "serp_results": serp_results,
                            "screenshot_path": analysis_result.get('screenshot_path')
                        }
                    )
                    logger.info(f"📚 Collected evidence for web search: '{query}'")
                except Exception as evidence_error:
                    logger.warning(f"⚠️ Evidence collection failed for web search: {evidence_error}")
            
            result = {
                "success": True,
                "action": "web_search",
                "query": query,
                "url": current_url,
                "current_url": current_url,  # CRITICAL: SERP parser expects this key
                "title": title,
                "message": f"Search for '{query}' completed. Top results are displayed.",
                "serp_results": serp_results,
                "session_id": session_id
            }
            
            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
                logger.info(f"✅ Web search complete with vision analysis, SERP parsing, and evidence collection")
            else:
                logger.warning(f"⚠️ Vision analysis failed: {analysis_result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Web search error: {e}")
            return {"success": False, "error": str(e)}

    async def youtube_search(self, query: str) -> Dict[str, Any]:
        """
        Perform YouTube search using YouTubeSearchHelper.
        
        Args:
            query: Search query
            
        Returns:
            Dict with search results, video metadata, and navigation info
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}
            
        try:
            logger.info(f"🎬 Performing YouTube search: {query}")
            
            youtube_helper = get_youtube_search_helper()
            search_result = await youtube_helper.search_youtube(query)
            
            if not search_result.success:
                return {
                    "success": False,
                    "error": search_result.error or "YouTube search failed",
                    "error_type": "search_failed",
                    "structured_failure": search_result.structured_failure
                }
            
            # Navigate to YouTube search results page for visual parity with web_search
            search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            try:
                await self.page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
            except Exception as nav_error:
                logger.warning(f"⚠️ YouTube navigation timeout: {nav_error}")
                try:
                    await self.page.goto(search_url, wait_until="commit", timeout=30000)
                except Exception as fallback_error:
                    logger.error(f"❌ YouTube navigation failed: {fallback_error}")
                    # Continue with API results even if navigation fails
            
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render before screenshot
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            # Take screenshot for vision analysis
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            # Auto-analyze with qwen3-vl
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"youtube_search_{query.replace(' ', '_')[:50]}",
                analysis_prompt=f"Analyze this YouTube search results page for '{query}'. Describe the video results, thumbnails, and identify any interactive elements from the Rango extension."
            )
            
            # Update exploration tracker to transition to exploration phase if this is part of research
            exploration_tracker = get_exploration_tracker()
            session = exploration_tracker.get_current_session()
            if session and session.current_phase == 'searching':
                exploration_tracker.update_phase('exploring')
                logger.info(f"🎬 Transitioned to exploration phase with {len(search_result.results)} YouTube results")
            
            browser_state = await self._export_enhanced_browser_state()
            result = {
                "success": True,
                "action": "youtube_search",
                "query": query,
                "results": search_result.results,
                "total_results": len(search_result.results),
                "search_type": search_result.mode,
                "url": self.page.url,
                "message": f"YouTube search for '{query}' found {len(search_result.results)} videos",
                "rango_hints": browser_state.get("hints", []),
                "page_metrics": browser_state.get("metrics", {})
            }
            
            if analysis_result['success']:
                result["vision_analysis"] = analysis_result['analysis']
                result["screenshot_path"] = analysis_result['screenshot_path']
                logger.info(f"✅ YouTube search complete with vision analysis and {len(search_result.results)} results")
            else:
                logger.warning(f"⚠️ Vision analysis failed: {analysis_result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ YouTube search error: {e}")
            return {
                "success": False,
                "error": str(e),
                "error_type": "youtube_search_exception"
            }

    async def get_youtube_transcript(self, url: str) -> Dict[str, Any]:
        """
        Fetch YouTube transcript for a given video URL.
        
        Args:
            url: YouTube video URL
            
        Returns:
            Dict with transcript data, summary, and metadata
        """
        try:
            logger.info(f"🎬 Fetching YouTube transcript for: {url}")
            
            youtube_fetcher = get_youtube_transcript_fetcher()
            video_id = youtube_fetcher.extract_video_id(url)
            
            if not video_id:
                return {
                    "status": "error",
                    "message": f"Could not extract video ID from URL: {url}",
                    "error_type": "invalid_youtube_url"
                }
            
            transcript_result = await youtube_fetcher.fetch_transcript(video_id)
            
            if transcript_result["success"]:
                # Build summary using the format_transcript_summary method
                summary = youtube_fetcher.format_transcript_summary(transcript_result["transcript"])
                
                # Update exploration tracker to count this as a successful source
                exploration_tracker = get_exploration_tracker()
                session = exploration_tracker.get_current_session()
                if session and session.current_phase == 'exploring':
                    quota_met = exploration_tracker.record_successful_capture(url, "youtube.com")
                    if quota_met:
                        logger.info(f"🎯 Research quota met with YouTube transcript: {len(session.successful_domains)} sources")
                
                return {
                    "status": "success",
                    "action": "get_youtube_transcript",
                    "transcript": transcript_result["transcript"],
                    "summary": summary,
                    "video_id": video_id,
                    "language": transcript_result.get("language", "en"),
                    "duration_seconds": transcript_result.get("duration_seconds", 0),
                    "captured_at": transcript_result.get("captured_at", datetime.now().isoformat()),
                    "segment_count": transcript_result.get("segment_count", 0),
                    "message": f"YouTube transcript captured for video {video_id}"
                }
            else:
                return {
                    "status": "error",
                    "message": transcript_result.get("message", "Transcript fetch failed"),
                    "error_type": transcript_result.get("error_type", "transcript_fetch_failed")
                }
                
        except Exception as e:
            logger.error(f"❌ Error fetching YouTube transcript for {url}: {str(e)}")
            return {
                "status": "error",
                "message": f"Failed to fetch YouTube transcript: {str(e)}",
                "error_type": "transcript_fetch_exception"
            }

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL for exploration tracking"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            # Remove www. prefix if present
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            # Fallback: simple extraction
            if '://' in url:
                domain = url.split('://')[1].split('/')[0]
                if domain.startswith('www.'):
                    domain = domain[4:]
                return domain
            return url.split('/')[0] if '/' in url else url


# Global browser service instance
_browser_service: Optional[BrowserService] = None


def get_browser_service() -> BrowserService:
    """Get or create the global browser service instance."""
    global _browser_service
    if _browser_service is None:
        _browser_service = BrowserService()
    return _browser_service
