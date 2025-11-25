// Enhanced Rango Overlay Script for OpenManus - VISION OPTIMIZED v7.3 (Stability Fix)
// Optimizations:
// - "Floating Shoulder" Badges: Numbers float OUTSIDE the element boundary
// - Zero Text Occlusion: The element content is 100% visible
// - Smart Clamping: Badges snap back inside if they would go off-screen
// - Full State Export: Restored data pipeline for Python backend
// - Crash Protection: Added safety guards for document.body during navigation


(() => {
    if (window.__manusRangoEnhancedInjected) {
        return;
    }


    // Configuration constants
    const CONFIG = {
        legend: {
            opacity: 0.9, 
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e2e8f0',
            borderRadius: '6px',
            backdropFilter: 'none',
            position: { top: '12px', right: '12px' },
            autoHideDelay: 5000,
            toggleHotkey: 'Alt+L',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
        },
        boundingBox: {
            opacity: 0.0,           // Transparent center
            borderOpacity: 0.5,     // Subtle border
            borderWidth: '1px',     // Thinner border - less intrusive
            borderRadius: '2px',
            boxShadow: 'none'       // Clean flat look
        },
        idBadge: {
            fontSize: '12px',       // Readable size for visibility (LLM + human)
            fontWeight: '700',      
            padding: '3px 6px',     // Balanced padding
            borderRadius: '3px',
            color: 'white',         // White text on colored badge
            shadow: '0 2px 4px rgba(0,0,0,0.3)', 
            border: '1px solid rgba(255,255,255,0.6)'
        }
    };


    // Class names
    const HINT_CONTAINER_CLASS = 'manus-rango-hint-container';
    const BOUNDING_BOX_CLASS = 'manus-rango-bounding-box';
    const ID_BADGE_CLASS = 'manus-rango-id-badge';
    const STATE_INDICATORS_CLASS = 'manus-rango-state-indicators';
    
    const TARGET_ATTR = 'data-rango-index';
    const CATEGORY_ATTR = 'data-manus-action-category';
    const ELEMENT_FLAG = 'data-rango-element';


    // Categories
    const ACTION_CATEGORIES = {
        CLICK: 'click', INPUT: 'input', SELECT: 'select', 
        NAVIGATION: 'navigation', MEDIA: 'media', CUSTOM: 'custom'
    };


    // Styles - High Contrast Vision Palette
    const CATEGORY_STYLES = {
        [ACTION_CATEGORIES.CLICK]: { baseColor: '#10b981' },      // Emerald-500
        [ACTION_CATEGORIES.INPUT]: { baseColor: '#3b82f6' },      // Blue-500
        [ACTION_CATEGORIES.SELECT]: { baseColor: '#a855f7' },     // Purple-500
        [ACTION_CATEGORIES.NAVIGATION]: { baseColor: '#f97316' }, // Orange-500
        [ACTION_CATEGORIES.MEDIA]: { baseColor: '#ef4444' },      // Red-500
        [ACTION_CATEGORIES.CUSTOM]: { baseColor: '#64748b' }      // Slate-500
    };


    // State indicator icons
    const STATE_ICONS = {
        disabled: '🔒',
        required: '*',
        checked: '✅',
        selected: '✓',
        readonly: '📖',
        invalid: '⚠️'
    };


    const SELECTOR = [
        'a[href]', 'button', '[role="button"]', '[onclick]',
        'input', 'textarea', 'select', '[tabindex]:not([tabindex="-1"])',
        '[contenteditable]', '[role="checkbox"]', '[role="radio"]', 
        '[role="combobox"]', '[role="listbox"]', '[role="menuitem"]'
    ].join(',');


    class DOMInspector {
        constructor() { this.elementCache = new WeakMap(); }
        
        analyzeElement(element) {
            return {
                tag: element.tagName.toLowerCase(),
                bounds: element.getBoundingClientRect(),
                states: this.detectInteractionStates(element)
            };
        }


        detectInteractionStates(element) {
            return {
                disabled: element.disabled || element.getAttribute('aria-disabled') === 'true',
                required: element.required || element.getAttribute('aria-required') === 'true',
                checked: element.checked || element.getAttribute('aria-checked') === 'true',
                selected: element.classList.contains('selected') || element.getAttribute('aria-selected') === 'true',
                readonly: element.readOnly || element.getAttribute('aria-readonly') === 'true',
                invalid: element.getAttribute('aria-invalid') === 'true'
            };
        }
    }


    class OverlayRenderer {
        constructor() {
            this.renderQueue = [];
            this.isRendering = false;
        }


        requestRender() {
            if (!this.isRendering) {
                this.isRendering = true;
                // Render immediately to ensure overlays are present for screenshots
                this.processRenderQueue();
            }
        }


        processRenderQueue() {
            // CRITICAL FIX: Abort if body is missing (happens during navigation)
            if (!document.body) {
                this.isRendering = false;
                return;
            }


            const fragment = document.createDocumentFragment();
            this.renderQueue.forEach(item => {
                const elements = this.createHintElements(item);
                elements.forEach(el => fragment.appendChild(el));
            });
            
            let container = document.getElementById('manus-overlay-root');
            if (!container) {
                container = document.createElement('div');
                container.id = 'manus-overlay-root';
                Object.assign(container.style, {
                    position: 'absolute', top: '0', left: '0',
                    width: '100%', height: '100%',
                    pointerEvents: 'none', zIndex: '2147483647'
                });
                document.body.appendChild(container);
            }
            container.innerHTML = ''; 
            container.appendChild(fragment);
            
            this.renderQueue = [];
            this.isRendering = false;
        }


        createHintElements(item) {
            const { element, label, category, analysis } = item;
            const elements = [];
            const baseColor = CATEGORY_STYLES[category]?.baseColor || '#64748b';


            // 1. Bounding Box (Outline Only)
            const box = document.createElement('div');
            box.className = BOUNDING_BOX_CLASS;
            Object.assign(box.style, {
                position: 'absolute',
                left: `${window.scrollX + analysis.bounds.left}px`,
                top: `${window.scrollY + analysis.bounds.top}px`,
                width: `${analysis.bounds.width}px`,
                height: `${analysis.bounds.height}px`,
                backgroundColor: 'transparent',
                border: `${CONFIG.boundingBox.borderWidth} solid ${baseColor}`,
                borderRadius: CONFIG.boundingBox.borderRadius,
                pointerEvents: 'none',
                boxSizing: 'border-box'
            });
            elements.push(box);


            // 2. Floating Shoulder Badge
            const badge = document.createElement('div');
            badge.textContent = label;
            
            // Initial Position: "Shoulder" (Top-Right, Outside)
            // Shifts UP by 12px and RIGHT by -2px (overlapping border slightly)
            let badgeLeft = window.scrollX + analysis.bounds.right - 2; 
            let badgeTop = window.scrollY + analysis.bounds.top - 12;


            // Smart Clamping: Keep it on screen
            const viewportWidth = window.innerWidth;
            
            // If badge goes off right edge -> Move to inside-right
            if (badgeLeft + 20 > window.scrollX + viewportWidth) {
                badgeLeft = window.scrollX + analysis.bounds.right - 25;
            }
            
            // If badge goes off top edge -> Move to inside-top
            if (badgeTop < window.scrollY) {
                badgeTop = window.scrollY + analysis.bounds.top;
            }


            Object.assign(badge.style, {
                position: 'absolute',
                left: `${badgeLeft}px`,
                top: `${badgeTop}px`,
                backgroundColor: baseColor,
                color: CONFIG.idBadge.color,
                padding: CONFIG.idBadge.padding,
                borderRadius: CONFIG.idBadge.borderRadius,
                fontSize: CONFIG.idBadge.fontSize,
                fontWeight: CONFIG.idBadge.fontWeight,
                boxShadow: CONFIG.idBadge.shadow,
                border: CONFIG.idBadge.border,
                pointerEvents: 'none',
                whiteSpace: 'nowrap',
                zIndex: '2147483647' // Max Z-Index to float over everything
            });
            elements.push(badge);


            // 3. State Indicators (Top-Right Inside)
            if (analysis.states && Object.values(analysis.states).some(state => state)) {
                const stateContainer = document.createElement('div');
                stateContainer.className = STATE_INDICATORS_CLASS;
                
                let indicatorHtml = '';
                if (analysis.states.disabled) indicatorHtml += STATE_ICONS.disabled;
                if (analysis.states.required) indicatorHtml += STATE_ICONS.required;
                if (analysis.states.checked) indicatorHtml += STATE_ICONS.checked;
                if (analysis.states.selected) indicatorHtml += STATE_ICONS.selected;
                if (analysis.states.readonly) indicatorHtml += STATE_ICONS.readonly;
                if (analysis.states.invalid) indicatorHtml += STATE_ICONS.invalid;
                
                stateContainer.innerHTML = indicatorHtml;
                
                Object.assign(stateContainer.style, {
                    position: 'absolute',
                    // FIX: Use left + transform to position correctly relative to absolute document coordinates
                    left: `${window.scrollX + analysis.bounds.right}px`,
                    top: `${window.scrollY + analysis.bounds.top + 4}px`,
                    transform: 'translateX(-100%) translateX(-4px)', // Align right edge inside element
                    zIndex: '2147483647',
                    pointerEvents: 'none',
                    fontSize: '10px',
                    backgroundColor: 'rgba(255, 255, 255, 0.9)',
                    color: 'black',
                    padding: '0 2px',
                    borderRadius: '2px',
                    boxShadow: '0 1px 2px rgba(0,0,0,0.1)'
                });
                elements.push(stateContainer);
            }


            return elements;
        }
    }


    class EnhancedRangoOverlay {
        constructor() {
            this.renderer = new OverlayRenderer();
            this.domInspector = new DOMInspector();
            this.hints = []; // Store hints for export
        }


        collectElements(root) {
            return Array.from(root.querySelectorAll(SELECTOR));
        }


        isVisible(element) {
            const rect = element.getBoundingClientRect();
            if (rect.width < 10 || rect.height < 10) return false;
            const style = window.getComputedStyle(element);
            return style.display !== 'none' && style.visibility !== 'hidden' && parseFloat(style.opacity) > 0;
        }


        getActionCategory(element) {
            const tag = element.tagName.toLowerCase();
            if (tag === 'input' || tag === 'textarea') return ACTION_CATEGORIES.INPUT;
            if (tag === 'select') return ACTION_CATEGORIES.SELECT;
            if (tag === 'a') return ACTION_CATEGORIES.NAVIGATION;
            return ACTION_CATEGORIES.CLICK;
        }


        assignHints(browserUseElements = null) {
            // Safety check
            if (!document.body) return { count: 0 };

            const container = document.getElementById('manus-overlay-root');
            if (container) container.innerHTML = '';

            this.hints = []; // Reset hints array
            
            // MIRROR MODE: Use browser-use DOM indices if provided
            if (browserUseElements && Array.isArray(browserUseElements)) {
                browserUseElements.forEach(nodeData => {
                    // Resolve element from xpath
                    const element = this.resolveElementByXPath(nodeData.xpath);
                    if (!element) return;
                    
                    // Skip if not visible or not in viewport (browser-use already filtered)
                    if (!nodeData.isVisible || !nodeData.isInViewport) return;
                    
                    // Use browser-use's highlightIndex directly
                    const label = String(nodeData.highlightIndex);
                    const category = this.getActionCategory(element);
                    
                    element.setAttribute(TARGET_ATTR, label);
                    element.classList.add('manus-rango-target');

                    const analysis = this.domInspector.analyzeElement(element);
                    
                    // Store hint data for export
                    this.hints.push({ element, label, category, analysis });
                    
                    // Queue for rendering
                    this.renderer.renderQueue.push({ element, label, category, analysis });
                });
                
                console.log(`✅ Rango mirrored ${browserUseElements.length} browser-use indices`);
            } else {
                // FALLBACK MODE: Sequential numbering (original behavior)
                const elements = this.collectElements(document);
                let counter = 1;
                
                elements.forEach(element => {
                    if (!this.isVisible(element)) return;

                    if (element.tagName.toLowerCase() === 'form' || element.id === 'tsf' || element.getAttribute('role') === 'search') return;
                    if (element.textContent && element.textContent.toLowerCase().includes('skip to')) return;

                    const label = String(counter++);
                    const category = this.getActionCategory(element);
                    
                    element.setAttribute(TARGET_ATTR, label);
                    element.classList.add('manus-rango-target');

                    const analysis = this.domInspector.analyzeElement(element);
                    
                    // Store hint data for export
                    this.hints.push({ element, label, category, analysis });
                    
                    // Queue for rendering
                    this.renderer.renderQueue.push({ element, label, category, analysis });
                });
            }

            this.renderer.requestRender();
            return { count: this.hints.length };
        }
        
        resolveElementByXPath(xpath) {
            try {
                const result = document.evaluate(
                    xpath,
                    document,
                    null,
                    XPathResult.FIRST_ORDERED_NODE_TYPE,
                    null
                );
                return result.singleNodeValue;
            } catch (e) {
                console.warn('Failed to resolve xpath:', xpath, e);
                return null;
            }
        }
        
        isElementInViewport(element) {
            const rect = element.getBoundingClientRect();
            return (
                rect.top >= 0 &&
                rect.left >= 0 &&
                rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
                rect.right <= (window.innerWidth || document.documentElement.clientWidth)
            );
        }
        
        // DATA EXPORT FUNCTIONALITY (Critical for Python Backend)
        exportEnhancedState() {
            // Create serializable hints array
            const hintsData = this.hints.map(hint => ({
                index: parseInt(hint.label),
                category: hint.category,
                tag: hint.analysis.tag,
                text: (hint.element.innerText || hint.element.value || '').slice(0, 100), // Truncate for performance
                bounds: {
                    x: hint.analysis.bounds.x,
                    y: hint.analysis.bounds.y,
                    width: hint.analysis.bounds.width,
                    height: hint.analysis.bounds.height
                },
                visible: this.isElementInViewport(hint.element),
                states: hint.analysis.states
            }));


            return {
                hints: hintsData,
                metrics: {
                    width: window.innerWidth,
                    height: window.innerHeight,
                    scrollX: window.scrollX,
                    scrollY: window.scrollY
                },
                categories: [], // Simplified
                modals: [],
                timestamp: Date.now(),
                url: window.location.href,
                title: document.title,
                enhanced: true
            };
        }
    }


    // Create and display legend
    function createLegend() {
        // Remove existing legend if present
        const existing = document.getElementById('manus-rango-legend');
        if (existing) existing.remove();

        const legend = document.createElement('div');
        legend.id = 'manus-rango-legend';
        
        Object.assign(legend.style, {
            position: 'fixed',
            top: CONFIG.legend.position.top,
            right: CONFIG.legend.position.right,
            backgroundColor: 'rgba(255, 255, 255, 0.75)',  // More transparent
            backdropFilter: 'blur(8px)',  // Blur background for readability
            border: '1px solid rgba(226, 232, 240, 0.6)',
            borderRadius: CONFIG.legend.borderRadius,
            padding: '8px 12px',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)',
            zIndex: '2147483646',
            fontFamily: 'system-ui, -apple-system, sans-serif',
            fontSize: '11px',
            pointerEvents: 'none'
        });

        const title = document.createElement('div');
        title.textContent = 'Element Types';
        title.style.fontWeight = '600';
        title.style.marginBottom = '6px';
        title.style.color = '#1f2937';
        legend.appendChild(title);

        const categories = [
            { key: ACTION_CATEGORIES.CLICK, label: 'Click' },
            { key: ACTION_CATEGORIES.INPUT, label: 'Input' },
            { key: ACTION_CATEGORIES.SELECT, label: 'Select' },
            { key: ACTION_CATEGORIES.NAVIGATION, label: 'Link' },
            { key: ACTION_CATEGORIES.MEDIA, label: 'Media' },
            { key: ACTION_CATEGORIES.CUSTOM, label: 'Custom' }
        ];

        categories.forEach(cat => {
            const row = document.createElement('div');
            row.style.display = 'flex';
            row.style.alignItems = 'center';
            row.style.marginBottom = '4px';

            const colorBox = document.createElement('span');
            colorBox.style.display = 'inline-block';
            colorBox.style.width = '14px';
            colorBox.style.height = '14px';
            colorBox.style.backgroundColor = CATEGORY_STYLES[cat.key].baseColor;
            colorBox.style.borderRadius = '2px';
            colorBox.style.marginRight = '6px';

            const label = document.createElement('span');
            label.textContent = cat.label;
            label.style.color = '#4b5563';

            row.appendChild(colorBox);
            row.appendChild(label);
            legend.appendChild(row);
        });

        document.body.appendChild(legend);

        // Auto-hide after delay
        if (CONFIG.legend.autoHideDelay > 0) {
            setTimeout(() => {
                if (legend.parentNode) {
                    legend.style.transition = 'opacity 0.5s';
                    legend.style.opacity = '0';
                    setTimeout(() => legend.remove(), 500);
                }
            }, CONFIG.legend.autoHideDelay);
        }
    }

    const overlay = new EnhancedRangoOverlay();
    
    // Show legend on initialization
    createLegend();
    
    window.__manusRangoEnhanced = {
        assignHints: (elements) => overlay.assignHints(elements),
        exportEnhancedState: () => overlay.exportEnhancedState(),
        showLegend: createLegend
    };
    
    window.__manusRangoEnhancedInjected = true;
    console.log('✅ Enhanced Overlay v7.3 (Stable) Injected');


})();
