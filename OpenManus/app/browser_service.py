"""
Browser Service - Manages browser-use connection to Docker browser
Handles browser lifecycle, actions, and DevTools integration
"""

import asyncio
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from browser_use import Browser, BrowserConfig
from browser_use.browser.context import BrowserContext, BrowserContextConfig
from playwright.async_api import Page, Locator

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
DOCKER_CDP_URL = "http://localhost:9222"
VNC_WEBSOCKET_URL = "ws://localhost:6080"
DEVTOOLS_URL = "http://localhost:9222"


# Enhanced overlay script - loaded from external file
ENHANCED_OVERLAY_SCRIPT = None

# Legacy overlay script for backward compatibility
RANGO_OVERLAY_SCRIPT = """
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

    async def _ensure_initialized(self) -> bool:
        if not self._initialized:
            return await self.initialize()
        return True

    async def _resolve_locator(
        self,
        *,
        selector: Optional[str] = None,
        index: Optional[int] = None,
        role: Optional[str] = None,
    ) -> Optional[Locator]:
        if not await self._ensure_initialized():
            return None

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

    async def _get_pages(self) -> List[Page]:
        if not await self._ensure_initialized() or self.context is None:
            return []

        session = await self.context.get_session()
        playwright_context = session.context
        return list(playwright_context.pages)

    async def _inject_overlay_script(self) -> bool:
        if not self.page:
            return False

        try:
            session = await self.context.get_session()
            playwright_context = session.context

            if not self._overlay_initialized:
                await playwright_context.add_init_script(RANGO_OVERLAY_SCRIPT)
                self._overlay_initialized = True

            await self.page.evaluate(RANGO_OVERLAY_SCRIPT)
            return True
        except Exception as exc:
            logger.warning(f"⚠️ Failed to inject overlay script: {exc}")
            return False

    async def _inject_enhanced_overlay_script(self) -> bool:
        """Inject enhanced overlay script with bounding boxes and state indicators"""
        if not self.page:
            return False

        try:
            # Load enhanced overlay script from file
            import os
            script_path = os.path.join(os.path.dirname(__file__), 'enhanced_overlay_script.js')
            with open(script_path, 'r') as f:
                enhanced_script = f.read()

            session = await self.context.get_session()
            playwright_context = session.context

            if not self._overlay_initialized:
                await playwright_context.add_init_script(enhanced_script)
                self._overlay_initialized = True

            await self.page.evaluate(enhanced_script)
            logger.info("✅ Enhanced Rango overlay injected successfully")
            return True
        except Exception as exc:
            logger.warning(f"⚠️ Failed to inject enhanced overlay script: {exc}")
            # Fallback to legacy overlay
            return await self._inject_overlay_script()

    async def _refresh_overlays(self):
        if not await self._ensure_initialized():
            return
        if not await self._inject_overlay_script():
            return
        try:
            await self.page.evaluate("window.__manusRangoAssignHints && window.__manusRangoAssignHints();")
        except Exception as exc:
            logger.warning(f"⚠️ Failed to assign Rango overlays: {exc}")

    async def _refresh_enhanced_overlays(self):
        """Refresh enhanced overlays with performance optimization"""
        if not await self._ensure_initialized():
            return
        if not await self._inject_enhanced_overlay_script():
            return
        try:
            await self.page.evaluate("window.__manusRangoEnhanced && window.__manusRangoEnhanced.assignHints();")
            logger.info("✅ Enhanced overlays refreshed")
        except Exception as exc:
            logger.warning(f"⚠️ Failed to assign enhanced overlays: {exc}")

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
                
                return {
                    "hints": hints,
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
        """Capture a screenshot using the current viewport dimensions."""
        if not await self._ensure_initialized():
            raise RuntimeError("Browser not initialized")

        viewport: Dict[str, Any] = {}
        try:
            viewport = await self.page.evaluate(
                """
                () => ({
                    width: Math.round(window.innerWidth || document.documentElement.clientWidth || 1280),
                    height: Math.round(window.innerHeight || document.documentElement.clientHeight || 720)
                })
                """
            )
        except Exception as viewport_error:
            logger.debug(f"⚠️ Unable to read viewport dimensions, using defaults: {viewport_error}")

        width = max(1, int(viewport.get("width", 1280)))
        height = max(1, int(viewport.get("height", 720)))

        try:
            await self.page.set_viewport_size({"width": width, "height": height})
        except Exception as resize_error:
            logger.debug(f"⚠️ Failed to set viewport size ({width}x{height}): {resize_error}")

        return await self.page.screenshot(full_page=full_page, scale="device")

    async def _export_browser_state(self) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"hints": [], "metrics": {}, "category_counts": {}}
        if not await self._inject_overlay_script():
            return {"hints": [], "metrics": {}, "category_counts": {}}
        try:
            state = await self.page.evaluate(
                "window.__manusRangoExportState ? window.__manusRangoExportState() : ({hints: [], metrics: {}, category_counts: {}})"
            )
            if isinstance(state, dict):
                hints = state.get("hints")
                metrics = state.get("metrics")
                category_counts = state.get("category_counts", {})
                
                if not isinstance(hints, list):
                    hints = []
                if not isinstance(metrics, dict):
                    metrics = {}
                if not isinstance(category_counts, dict):
                    category_counts = {}
                
                # Log category counts for telemetry
                if category_counts:
                    logger.info(f"📊 Rango hint categories: {category_counts}")
                
                return {"hints": hints, "metrics": metrics, "category_counts": category_counts}
        except Exception as exc:
            logger.warning(f"⚠️ Failed to export Rango hints: {exc}")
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
                disable_security = False
                headless = self._default_headless

                if self._browser_config and self._browser_config.cdp_url:
                    cdp_url = self._browser_config.cdp_url
                if self._browser_config and self._browser_config.headless is not None:
                    headless = self._browser_config.headless
                if self._browser_config and self._browser_config.disable_security is not None:
                    disable_security = self._browser_config.disable_security

                browser_kwargs: Dict[str, Any] = {
                    "headless": headless,
                    "disable_security": disable_security,
                    "new_context_config": BrowserContextConfig(
                        no_viewport=False,
                        save_recording_path=None,
                        trace_path=None,
                        wait_for_network_idle_page_load_time=3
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

                self.browser = Browser(BrowserConfig(**browser_kwargs))
                
                logger.info("✅ browser-use connected to Docker browser")
                
                # Get or create browser context
                self.context = await self.browser.new_context()
                logger.info("📖 Browser context created")

                # Resolve the active playwright context/page from browser-use wrapper
                session = await self.context.get_session()
                playwright_context = session.context
                self.page = await self.context.get_current_page()

                if self.page is None:
                    self.page = await playwright_context.new_page()
                    logger.info("📄 Created new browser page")

                await self.page.bring_to_front()
                logger.info("📄 Active browser page ready", extra={"url": self.page.url})
                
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
            await self._refresh_overlays()
            
            # CRITICAL: Wait for Rango overlays to render before screenshot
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
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            html = await self.page.content()
            text = await self.page.inner_text("body")
            return {
                "success": True,
                "action": "extract_content",
                "goal": goal,
                "url": self.page.url,
                "html": html,
                "text": text,
            }
        except Exception as e:
            logger.error(f"❌ Extract content error: {e}")
            return {"success": False, "error": str(e)}
    
    async def click_element(
        self,
        index: int,
        session_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Click element by Rango index with automatic DOM capture and evidence collection for research flow.
        
        Args:
            index: Element index from Rango extension
            session_id: Optional session ID for evidence collection
            
        Returns:
            Dict with success, result info, and DOM capture
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        # Pre-click cleanup: Disable pointer events on Google's sticky headers, body, and intercepting elements
        overlay_cleanup_script = """
        (() => {
            const selectors = [
                '#searchform', '.LoygGf', '[role="banner"]', '.gb_Pd', '.gb_Qd',
                'body', '#gsr', '.srp', '[jscontroller="Eox39d"]', '[jsname="BKxS1e"]',
                '.gyPpGe', '[data-ved]', '[jsaction]'
            ];
            const originalStyles = {};
            selectors.forEach(selector => {
                const elements = document.querySelectorAll(selector);
                elements.forEach((el, i) => {
                    const key = `${selector}_${i}`;
                    originalStyles[key] = el.style.pointerEvents;
                    el.style.pointerEvents = 'none';
                });
            });
            return originalStyles;
        })();
        """
        
        # Restore pointer events script
        overlay_restore_script = """
        (() => {
            const selectors = [
                '#searchform', '.LoygGf', '[role="banner"]', '.gb_Pd', '.gb_Qd',
                'body', '#gsr', '.srp', '[jscontroller="Eox39d"]', '[jsname="BKxS1e"]',
                '.gyPpGe', '[data-ved]', '[jsaction]'
            ];
            selectors.forEach(selector => {
                const elements = document.querySelectorAll(selector);
                elements.forEach((el, i) => {
                    const key = `${selector}_${i}`;
                    if (window.__manusOriginalPointerEvents && window.__manusOriginalPointerEvents[key] !== undefined) {
                        el.style.pointerEvents = window.__manusOriginalPointerEvents[key];
                    } else {
                        el.style.pointerEvents = '';
                    }
                });
            });
            delete window.__manusOriginalPointerEvents;
        })();
        """

        try:
            log_extra = {"trace_id": trace_id} if trace_id else {}
            logger.bind(**log_extra).info("👆 Clicking element: index={index}", extra=log_extra)

            # Refresh overlays BEFORE resolving locator to ensure Rango hints are present
            await self._refresh_enhanced_overlays()
            
            # Export browser state for diagnostics before click attempt
            browser_state_before = await self._export_enhanced_browser_state()
            available_hints = len(browser_state_before.get("hints", []))
            logger.info(f"🔍 Available Rango hints before click: {available_hints}")
            
            locator = await self._resolve_locator(index=index, selector=None)
            if locator is None:
                logger.warning(f"⚠️ Unable to resolve element {index}, available hints: {available_hints}")
                return {"success": False, "error": f"Unable to resolve element {index} for click (available hints: {available_hints})"}

            # Track fallback usage
            fallback_used = None
            
            # Pre-click cleanup: disable pointer events on sticky headers
            original_styles = await self.page.evaluate(overlay_cleanup_script)
            await self.page.evaluate(f"window.__manusOriginalPointerEvents = {json.dumps(original_styles)};")
            logger.info("🔧 Disabled pointer events on Google sticky headers")

            try:
                # Try normal click first with pre-click cleanup
                try:
                    await locator.click()
                    logger.info(f"✅ Normal click successful for element {index}")
                    fallback_used = False
                except Exception as click_error:
                    logger.warning(f"⚠️ Normal click failed, trying fallback: {click_error}")
                    # Fallback: use JavaScript click for elements under sticky overlays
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
            finally:
                # Restore pointer events regardless of click outcome
                await self.page.evaluate(overlay_restore_script)
                logger.info("🔧 Restored pointer events on Google sticky headers")
            
            await asyncio.sleep(0.2)
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render after click
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements

            # Take screenshot after click
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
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
    ) -> Dict[str, Any]:
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            locator = await self._resolve_locator(selector=selector, index=index)
            if locator is None:
                return {"success": False, "error": "Unable to resolve element for input"}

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
            
            # Refresh overlays and export browser state AGAIN after scrolling
            await self._refresh_overlays()
            
            # CRITICAL: Wait for Rango overlays to render after scroll
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            browser_state = await self._export_browser_state()
            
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
            
            element = await self.page.locator(f"text={text}").first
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
            
            # Refresh overlays and export browser state AGAIN after scrolling
            await self._refresh_overlays()
            
            # CRITICAL: Wait for Rango overlays to render after scroll
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            browser_state = await self._export_browser_state()
            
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

    async def get_screenshot(self) -> Dict[str, Any]:
        """
        Capture current page screenshot with vision analysis.
        
        Returns:
            Dict with screenshot_path and vision_analysis
        """
        if not await self._ensure_initialized():
            return {"success": False, "error": "Browser not initialized"}

        try:
            await self._refresh_enhanced_overlays()
            
            # CRITICAL: Wait for enhanced overlays to render before screenshot
            await asyncio.sleep(0.3)  # Give browser time to render overlay elements
            
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
            screenshot_manager = get_screenshot_manager()
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description=f"screenshot_{self.page.url.replace('://', '_').replace('/', '_')[:50]}",
                analysis_prompt="Analyze this webpage. Describe visible elements, their labels/numbers from Rango extension, and interactive components."
            )
            
            if analysis_result.get("success"):
                browser_state = await self._export_enhanced_browser_state()
                analysis_result["rango_hints"] = browser_state.get("hints", [])
                analysis_result["page_metrics"] = browser_state.get("metrics", {})
                analysis_result["enhanced_overlay"] = browser_state.get("enhanced", False)
            return analysis_result
            
        except Exception as e:
            logger.error(f"❌ Screenshot error: {e}")
            return {"success": False, "error": str(e)}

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
            title = await self.page.title()
            current_url = self.page.url
            
            # Take screenshot
            screenshot_bytes = await self._capture_viewport_screenshot(full_page=True)
            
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
