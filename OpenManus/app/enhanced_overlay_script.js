// Enhanced Rango Overlay Script for OpenManus
// Comprehensive visual guidance system with bounding boxes, state indicators, and rich metadata

(() => {
    if (window.__manusRangoEnhancedInjected) {
        return;
    }

    // Configuration constants
    const CONFIG = {
        legend: {
            opacity: 0.7,
            backgroundColor: 'rgba(255, 255, 255, 0.7)',
            borderColor: 'rgba(0, 0, 0, 0.15)',
            borderRadius: '8px',
            backdropFilter: 'blur(8px)',
            position: { top: '10px', right: '10px' },
            autoHideDelay: 5000,
            toggleHotkey: 'Alt+L'
        },
        boundingBox: {
            opacity: 0.3,
            borderWidth: '2px',
            borderRadius: '4px'
        },
        idBadge: {
            fontSize: '10px',
            padding: '2px 6px',
            borderRadius: '3px'
        },
        stateIndicators: {
            position: 'top-right',
            spacing: '2px',
            fontSize: '8px'
        },
        tooltip: {
            backgroundColor: 'rgba(0, 0, 0, 0.9)',
            color: 'white',
            fontSize: '12px',
            maxWidth: '300px',
            delay: 300
        },
        modalHighlight: {
            borderWidth: '3px',
            borderColor: 'rgba(255, 193, 7, 0.8)',
            backgroundColor: 'rgba(255, 193, 7, 0.1)'
        },
        scrollCues: {
            size: '20px',
            color: 'rgba(0, 0, 0, 0.3)',
            position: 'edge'
        }
    };

    // Class names and attributes
    const HINT_CONTAINER_CLASS = 'manus-rango-hint-container';
    const BOUNDING_BOX_CLASS = 'manus-rango-bounding-box';
    const ID_BADGE_CLASS = 'manus-rango-id-badge';
    const STATE_INDICATORS_CLASS = 'manus-rango-state-indicators';
    const TOOLTIP_CLASS = 'manus-rango-tooltip';
    const LEGEND_CLASS = 'manus-rango-legend-enhanced';
    const MODAL_HIGHLIGHT_CLASS = 'manus-rango-modal-highlight';
    const SCROLL_CUE_CLASS = 'manus-rango-scroll-cue';
    
    const TARGET_ATTR = 'data-rango-index';
    const CATEGORY_ATTR = 'data-manus-action-category';
    const ELEMENT_FLAG = 'data-rango-element';

    // Action categories
    const ACTION_CATEGORIES = {
        CLICK: 'click',
        INPUT: 'input',
        SELECT: 'select',
        NAVIGATION: 'navigation',
        MEDIA: 'media',
        CUSTOM: 'custom'
    };

    // Category styles
    const CATEGORY_STYLES = {
        [ACTION_CATEGORIES.CLICK]: {
            background: 'rgba(34, 197, 94, 0.3)',
            border: 'rgba(34, 197,  94, 0.8)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.INPUT]: {
            background: 'rgba(59, 130, 246, 0.3)',
            border: 'rgba(59, 130, 246, 0.8)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.SELECT]: {
            background: 'rgba(168, 85, 247, 0.3)',
            border: 'rgba(168, 85, 247, 0.8)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.NAVIGATION]: {
            background: 'rgba(251, 146, 60, 0.3)',
            border: 'rgba(251, 146, 60, 0.8)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.MEDIA]: {
            background: 'rgba(239, 68, 68, 0.3)',
            border: 'rgba(239, 68, 68, 0.8)',
            color: '#fff'
        },
        [ACTION_CATEGORIES.CUSTOM]: {
            background: 'rgba(107, 114, 128, 0.3)',
            border: 'rgba(107, 114, 128, 0.8)',
            color: '#fff'
        }
    };

    // Category icons
    const CATEGORY_ICONS = {
        [ACTION_CATEGORIES.CLICK]: '👆',
        [ACTION_CATEGORIES.INPUT]: '⌨️',
        [ACTION_CATEGORIES.SELECT]: '☑️',
        [ACTION_CATEGORIES.NAVIGATION]: '🧭',
        [ACTION_CATEGORIES.MEDIA]: '🎬',
        [ACTION_CATEGORIES.CUSTOM]: '⚙️'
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

    // Element selectors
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

    // DOM Inspector class for comprehensive element analysis
    class DOMInspector {
        constructor() {
            this.elementCache = new WeakMap();
        }

        analyzeElement(element) {
            if (this.elementCache.has(element)) {
                return this.elementCache.get(element);
            }

            const analysis = {
                // Basic properties
                tag: element.tagName.toLowerCase(),
                type: element.type || null,
                id: element.id || null,
                name: element.name || null,
                classes: Array.from(element.classList),
                
                // Accessibility properties
                role: element.getAttribute('role') || null,
                ariaLabel: element.getAttribute('aria-label') || null,
                ariaDescribedBy: element.getAttribute('aria-describedby') || null,
                ariaHidden: element.getAttribute('aria-hidden') === 'true',
                
                // State properties
                states: this.detectInteractionStates(element),
                
                // Visual properties
                bounds: element.getBoundingClientRect(),
                computedStyle: {
                    display: window.getComputedStyle(element).display,
                    visibility: window.getComputedStyle(element).visibility,
                    opacity: parseFloat(window.getComputedStyle(element).opacity)
                },
                
                // Content properties
                text: (element.innerText || element.value || '').slice(0, 200),
                placeholder: element.placeholder || null,
                title: element.title || null,
                alt: element.alt || null,
                
                // Interaction properties
                tabIndex: element.tabIndex,
                isFocusable: this.isFocusable(element),
                isClickable: this.isClickable(element),
                
                // Form context (if applicable)
                form: element.form ? {
                    id: element.form.id,
                    name: element.form.name,
                    action: element.form.action
                } : null,
                
                // Parent context
                parent: {
                    tag: element.parentElement?.tagName.toLowerCase() || null,
                    role: element.parentElement?.getAttribute('role') || null
                }
            };

            this.elementCache.set(element, analysis);
            return analysis;
        }

        detectInteractionStates(element) {
            const states = {
                disabled: false,
                required: false,
                checked: false,
                selected: false,
                readonly: false,
                invalid: false
            };

            // Check disabled state
            states.disabled = element.disabled || 
                            element.getAttribute('aria-disabled') === 'true' ||
                            element.classList.contains('disabled');

            // Check required state
            states.required = element.required || 
                            element.getAttribute('aria-required') === 'true' ||
                            element.classList.contains('required');

            // Check checked/selected states
            states.checked = element.checked || 
                            element.getAttribute('aria-checked') === 'true' ||
                            element.classList.contains('checked') ||
                            element.classList.contains('selected');

            // Check readonly state
            states.readonly = element.readOnly || 
                            element.getAttribute('aria-readonly') === 'true';

            // Check invalid state
            states.invalid = element.getAttribute('aria-invalid') === 'true' ||
                            element.classList.contains('error') ||
                            element.classList.contains('invalid');

            return states;
        }

        isFocusable(element) {
            if (element.tabIndex < 0) return false;
            if (element.disabled) return false;
            if (element.getAttribute('aria-hidden') === 'true') return false;

            const tag = element.tagName.toLowerCase();
            const focusableTags = ['a', 'button', 'input', 'textarea', 'select'];

            return focusableTags.includes(tag) || 
                   element.getAttribute('role') === 'button' ||
                   element.getAttribute('role') === 'link' ||
                   element.getAttribute('contenteditable') === 'true';
        }

        isClickable(element) {
            const tag = element.tagName.toLowerCase();
            const clickableTags = ['a', 'button', 'input', 'select', 'textarea'];

            return clickableTags.includes(tag) ||
                   element.onclick !== null ||
                   element.getAttribute('onclick') !== null ||
                   element.getAttribute('role') === 'button' ||
                   element.getAttribute('role') === 'link';
        }
    }

    // Overlay Renderer class for performance-optimized rendering
    class OverlayRenderer {
        constructor() {
            this.renderQueue = [];
            this.isRendering = false;
            this.mutationObserver = null;
            this.resizeObserver = null;
            this.lastRenderTime = 0;
            this.renderThrottle = 16; // ~60fps
            this.domInspector = new DOMInspector();
            this.rerenderTimeout = null;
        }

        requestRender() {
            const now = performance.now();
            if (now - this.lastRenderTime < this.renderThrottle) {
                return;
            }

            if (!this.isRendering) {
                this.isRendering = true;
                requestAnimationFrame(() => this.processRenderQueue());
            }
        }

        processRenderQueue() {
            const fragment = document.createDocumentFragment();

            this.renderQueue.forEach(item => {
                const elements = this.createHintElements(item);
                elements.forEach(el => fragment.appendChild(el));
            });

            document.body.appendChild(fragment);

            this.renderQueue = [];
            this.isRendering = false;
            this.lastRenderTime = performance.now();
        }

        createHintElements(item) {
            const { element, label, category, analysis } = item;
            const elements = [];

            // Main bounding box
            const box = document.createElement('div');
            box.className = BOUNDING_BOX_CLASS;
            box.dataset.rangoIndex = label;
            
            const categoryStyle = CATEGORY_STYLES[category];
            const boxStyle = {
                position: 'absolute',
                left: `${window.scrollX + analysis.bounds.left}px`,
                top: `${window.scrollY + analysis.bounds.top}px`,
                width: `${analysis.bounds.width}px`,
                height: `${analysis.bounds.height}px`,
                backgroundColor: categoryStyle.background,
                border: `${CONFIG.boundingBox.borderWidth} solid ${categoryStyle.border}`,
                borderRadius: CONFIG.boundingBox.borderRadius,
                pointerEvents: 'none',
                zIndex: '2147483646',
                opacity: CONFIG.boundingBox.opacity,
                boxSizing: 'border-box'
            };

            Object.assign(box.style, boxStyle);
            elements.push(box);

            // ID badge (top-left)
            const badge = document.createElement('div');
            badge.className = ID_BADGE_CLASS;
            badge.textContent = label;
            
            const badgeStyle = {
                position: 'absolute',
                left: `${window.scrollX + analysis.bounds.left + 4}px`,
                top: `${window.scrollY + analysis.bounds.top + 4}px`,
                backgroundColor: categoryStyle.background,
                color: categoryStyle.color,
                padding: CONFIG.idBadge.padding,
                borderRadius: CONFIG.idBadge.borderRadius,
                fontSize: CONFIG.idBadge.fontSize,
                fontWeight: '600',
                zIndex: '2147483647',
                pointerEvents: 'none',
                fontFamily: 'ui-monospace, SFMono-Regular, monospace',
                border: `1px solid ${categoryStyle.border}`
            };

            Object.assign(badge.style, badgeStyle);
            elements.push(badge);

            // State indicators (top-right)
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
                
                const stateStyle = {
                    position: 'absolute',
                    right: `${window.scrollX + analysis.bounds.right - 4}px`,
                    top: `${window.scrollY + analysis.bounds.top + 4}px`,
                    zIndex: '2147483647',
                    pointerEvents: 'none',
                    fontSize: CONFIG.stateIndicators.fontSize,
                    backgroundColor: 'rgba(0, 0, 0, 0.7)',
                    color: 'white',
                    padding: '1px 3px',
                    borderRadius: '2px'
                };

                Object.assign(stateContainer.style, stateStyle);
                elements.push(stateContainer);
            }

            return elements;
        }

        setupMutationObserver() {
            this.mutationObserver = new MutationObserver((mutations) => {
                const shouldRerender = mutations.some(mutation => {
                    return mutation.addedNodes.length > 0 || 
                           mutation.removedNodes.length > 0 ||
                           (mutation.type === 'attributes' && 
                            ['style', 'class', 'disabled', 'aria-'].some(attr => 
                              mutation.attributeName && mutation.attributeName.includes(attr)));
                });

                if (shouldRerender) {
                    this.debouncedRerender();
                }
            });

            this.mutationObserver.observe(document.body, {
                childList: true,
                subtree: true,
                attributes: true,
                attributeFilter: ['style', 'class', 'disabled', 'aria-disabled', 'aria-hidden']
            });
        }

        debouncedRerender() {
            clearTimeout(this.rerenderTimeout);
            this.rerenderTimeout = setTimeout(() => {
                this.requestRender();
            }, 100);
        }

        setupResizeObserver() {
            this.resizeObserver = new ResizeObserver(() => {
                this.debouncedRerender();
            });
            this.resizeObserver.observe(document.body);
        }
    }

    // Main overlay controller
    class EnhancedRangoOverlay {
        constructor() {
            this.renderer = new OverlayRenderer();
            this.hints = [];
            this.legendVisible = true;
            this.overlayContainer = null;
            this.setupEventListeners();
        }

        setupEventListeners() {
            // Legend toggle hotkey
            document.addEventListener('keydown', (e) => {
                if (e.altKey && e.key === 'l') {
                    e.preventDefault();
                    this.toggleLegend();
                }
            });

            // Auto-hide legend after inactivity
            let hideTimeout;
            const resetHideTimeout = () => {
                clearTimeout(hideTimeout);
                if (this.legendVisible) {
                    hideTimeout = setTimeout(() => {
                        this.hideLegend();
                    }, CONFIG.legend.autoHideDelay);
                }
            };

            document.addEventListener('mousemove', resetHideTimeout);
            document.addEventListener('keydown', resetHideTimeout);
        }

        collectElements(root) {
            let nodes = Array.from(root.querySelectorAll(SELECTOR));
            root.querySelectorAll('*').forEach(el => {
                if (el.shadowRoot) {
                    nodes = nodes.concat(this.collectElements(el.shadowRoot));
                }
            });
            return nodes;
        }

        getActionCategory(element) {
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

        isVisible(element) {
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

        removeHints() {
            // Remove all overlay elements
            document.querySelectorAll(`.${HINT_CONTAINER_CLASS}`).forEach(node => node.remove());
            document.querySelectorAll(`.${BOUNDING_BOX_CLASS}`).forEach(node => node.remove());
            document.querySelectorAll(`.${ID_BADGE_CLASS}`).forEach(node => node.remove());
            document.querySelectorAll(`.${STATE_INDICATORS_CLASS}`).forEach(node => node.remove());
            document.querySelectorAll(`.${MODAL_HIGHLIGHT_CLASS}`).forEach(node => node.remove());
            document.querySelectorAll(`.${SCROLL_CUE_CLASS}`).forEach(node => node.remove());
            
            // Clean up element attributes
            document.querySelectorAll(`[${ELEMENT_FLAG}]`).forEach(el => {
                el.removeAttribute(TARGET_ATTR);
                el.removeAttribute(CATEGORY_ATTR);
                el.removeAttribute(ELEMENT_FLAG);
                el.classList.remove('manus-rango-target');
            });
        }

        createLegend() {
            // Remove existing legend
            const existingLegend = document.getElementById(LEGEND_CLASS);
            if (existingLegend) {
                existingLegend.remove();
            }

            if (!this.legendVisible) return;

            const legend = document.createElement('div');
            legend.id = LEGEND_CLASS;

            const legendStyle = {
                position: 'fixed',
                top: CONFIG.legend.position.top,
                right: CONFIG.legend.position.right,
                backgroundColor: CONFIG.legend.backgroundColor,
                border: `1px solid ${CONFIG.legend.borderColor}`,
                borderRadius: CONFIG.legend.borderRadius,
                padding: '12px',
                fontSize: '11px',
                fontFamily: 'ui-sans-serif, system-ui, -apple-system, sans-serif',
                zIndex: '2147483648',
                boxShadow: '0 4px 20px rgba(0, 0, 0, 0.1)',
                maxWidth: '220px',
                backdropFilter: CONFIG.legend.backdropFilter,
                transition: 'opacity 0.3s ease, transform 0.3s ease',
                opacity: CONFIG.legend.opacity
            };

            Object.assign(legend.style, legendStyle);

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
                                     font-weight: 600; font-size: 10px; border: 1px solid ${style.border}">
                            ${cat.icon}
                        </span>
                        <span style="color: #333;">${cat.name}</span>
                    </div>
                `;
            });

            legendHTML += '<div style="margin-top: 8px; font-size: 9px; color: #666; line-height: 1.3;">';
            legendHTML += 'Press Alt+L to toggle legend. Colors indicate action type.</div>';

            legend.innerHTML = legendHTML;
            document.body.appendChild(legend);
        }

        toggleLegend() {
            this.legendVisible = !this.legendVisible;
            if (this.legendVisible) {
                this.createLegend();
            } else {
                const legend = document.getElementById(LEGEND_CLASS);
                if (legend) legend.remove();
            }
        }

        hideLegend() {
            if (this.legendVisible) {
                const legend = document.getElementById(LEGEND_CLASS);
                if (legend) {
                    legend.style.opacity = '0';
                    setTimeout(() => {
                        if (legend.parentNode) legend.remove();
                    }, 300);
                }
            }
        }

        showLegend() {
            if (!this.legendVisible) {
                this.legendVisible = true;
                this.createLegend();
            }
        }

        assignHints() {
            this.removeHints();

            const elements = this.collectElements(document);
            let counter = 1;
            const categoryCounts = {};

            // Initialize category counts
            Object.values(ACTION_CATEGORIES).forEach(cat => {
                categoryCounts[cat] = 0;
            });

            // Create overlay container for tooltips
            this.overlayContainer = document.createElement('div');
            this.overlayContainer.className = HINT_CONTAINER_CLASS;
            this.overlayContainer.style.pointerEvents = 'auto';
            this.overlayContainer.style.position = 'absolute';
            this.overlayContainer.style.top = '0';
            this.overlayContainer.style.left = '0';
            this.overlayContainer.style.width = '100%';
            this.overlayContainer.style.height = '100%';
            this.overlayContainer.style.zIndex = '2147483645';
            document.body.appendChild(this.overlayContainer);

            elements.forEach(element => {
                if (!this.isVisible(element)) {
                    return;
                }

                // Skip accessibility overlays and skip links
                const elementText = (element.innerText || element.textContent || '').trim().toLowerCase();
                const shouldSkip = (
                    elementText.includes('skip to main content') ||
                    elementText.includes('skip to content') ||
                    elementText.includes('skip navigation') ||
                    (element.getAttribute('role') === 'link' && element.getAttribute('href')?.startsWith('#')) ||
                    element.classList.contains('gb_Pd') ||
                    element.classList.contains('gb_Qd') ||
                    element.classList.contains('gyPpGe') ||
                    (element.getAttribute('aria-label') && element.getAttribute('aria-label').toLowerCase().includes('skip')) ||
                    (element.id && element.id.toLowerCase().includes('skip')) ||
                    (element.className && element.className.toLowerCase().includes('skip')) ||
                    element.getAttribute('jsname') === 'BKxS1e' ||
                    element.getAttribute('jsaction') === 'i3viod' ||
                    (element.getAttribute('data-ved') && element.getAttribute('data-ved').includes('0ahUKEw'))
                );

                if (shouldSkip) {
                    console.log('Skipping element:', elementText, element.className, element.getAttribute('jsname'));
                    return;
                }

                const label = String(counter++);
                const category = this.getActionCategory(element);
                categoryCounts[category]++;

                // Store metadata on element
                element.setAttribute(TARGET_ATTR, label);
                element.setAttribute(CATEGORY_ATTR, category);
                element.setAttribute(ELEMENT_FLAG, 'true');
                element.classList.add('manus-rango-target');

                // Analyze element and create hint
                const analysis = this.domInspector.analyzeElement(element);
                
                // Add to render queue
                this.renderer.renderQueue.push({
                    element,
                    label,
                    category,
                    analysis
                });

                // Store hint data
                this.hints.push({
                    element,
                    label,
                    category,
                    analysis
                });
            });

            // Process render queue
            this.renderer.requestRender();

            // Create legend
            this.createLegend();

            // Setup observers
            this.renderer.setupMutationObserver();
            this.renderer.setupResizeObserver();

            // Store category counts
            window.__manusRangoCategoryCounts = categoryCounts;
            console.log('Rango hint category counts:', categoryCounts);
        }

        detectActiveModals() {
            const modals = [];

            // Detect by ARIA role
            const ariaModals = document.querySelectorAll('[role="dialog"], [role="alertdialog"]');
            ariaModals.forEach(modal => {
                if (this.isVisible(modal)) {
                    modals.push({
                        element: modal,
                        type: 'aria-modal',
                        zIndex: parseInt(window.getComputedStyle(modal).zIndex) || 0
                    });
                }
            });

            // Detect by high z-index
            const highZElements = document.querySelectorAll('*');
            highZElements.forEach(el => {
                const zIndex = parseInt(window.getComputedStyle(el).zIndex);
                if (zIndex > 1000 && this.isVisible(el)) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 100 && rect.height > 100) {
                        modals.push({
                            element: el,
                            type: 'high-zindex',
                            zIndex: zIndex
                        });
                    }
                }
            });

            return modals.sort((a, b) => b.zIndex - a.zIndex);
        }

        analyzeViewportState() {
            const scrollY = window.scrollY || window.pageYOffset || 0;
            const scrollX = window.scrollX || window.pageXOffset || 0;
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

            const canScrollVertical = scrollHeight > innerHeight;
            const canScrollHorizontal = scrollWidth > innerWidth;
            const viewportBottom = scrollY + innerHeight;
            const viewportRight = scrollX + innerWidth;

            return {
                scrollY,
                scrollX,
                innerHeight,
                innerWidth,
                scrollHeight,
                scrollWidth,
                canScrollVertical,
                canScrollHorizontal,
                hasMoreContentBelow: viewportBottom + 4 < scrollHeight,
                hasMoreContentAbove: scrollY > 4,
                hasMoreContentRight: viewportRight + 4 < scrollWidth,
                hasMoreContentLeft: scrollX > 4,
                scrollProgressVertical: canScrollVertical ? scrollY / (scrollHeight - innerHeight) : 0,
                scrollProgressHorizontal: canScrollHorizontal ? scrollX / (scrollWidth - innerWidth) : 0,
                viewportBottom,
                viewportRight
            };
        }

        exportEnhancedState() {
            const viewportState = this.analyzeViewportState();
            const modals = this.detectActiveModals();

            const hints = this.hints.map(hint => ({
                // Identification
                index: parseInt(hint.label),
                id: hint.element.id || null,
                name: hint.element.name || null,
                
                // Categorization
                category: hint.category,
                categoryName: this.getCategoryName(hint.category),
                categoryIcon: CATEGORY_ICONS[hint.category],
                
                // Element properties
                tag: hint.analysis.tag,
                type: hint.analysis.type,
                role: hint.analysis.role,
                
                // Content
                text: hint.analysis.text,
                placeholder: hint.analysis.placeholder,
                ariaLabel: hint.analysis.ariaLabel,
                alt: hint.analysis.alt,
                title: hint.analysis.title,
                
                // States
                states: hint.analysis.states,
                stateIcons: this.getStateIcons(hint.analysis.states),
                
                // Visual properties
                bounds: {
                    x: hint.analysis.bounds.x,
                    y: hint.analysis.bounds.y,
                    width: hint.analysis.bounds.width,
                    height: hint.analysis.bounds.height
                },
                visible: this.isElementInViewport(hint.element),
                needsScroll: !this.isElementInViewport(hint.element),
                
                // Interaction
                isFocusable: hint.analysis.isFocusable,
                isClickable: hint.analysis.isClickable,
                tabIndex: hint.analysis.tabIndex,
                
                // Form context
                form: hint.analysis.form,
                
                // Accessibility
                accessibility: {
                    role: hint.analysis.role,
                    ariaLabel: hint.analysis.ariaLabel,
                    ariaDescribedBy: hint.analysis.ariaDescribedBy,
                    ariaHidden: hint.analysis.ariaHidden
                }
            }));

            return {
                hints: hints,
                metrics: viewportState,
                categories: this.getCategoryMetadata(),
                modals: modals,
                legendState: {
                    visible: this.legendVisible,
                    opacity: CONFIG.legend.opacity
                },
                timestamp: Date.now(),
                url: window.location.href,
                title: document.title
            };
        }

        getCategoryName(category) {
            const categoryMap = {
                [ACTION_CATEGORIES.CLICK]: 'Click/Link',
                [ACTION_CATEGORIES.INPUT]: 'Text Input',
                [ACTION_CATEGORIES.SELECT]: 'Selection',
                [ACTION_CATEGORIES.NAVIGATION]: 'Navigation',
                [ACTION_CATEGORIES.MEDIA]: 'Media',
                [ACTION_CATEGORIES.CUSTOM]: 'Other'
            };
            return categoryMap[category] || 'Unknown';
        }

        getStateIcons(states) {
            let icons = '';
            if (states.disabled) icons += STATE_ICONS.disabled;
            if (states.required) icons += STATE_ICONS.required;
            if (states.checked) icons += STATE_ICONS.checked;
            if (states.selected) icons += STATE_ICONS.selected;
            if (states.readonly) icons += STATE_ICONS.readonly;
            if (states.invalid) icons += STATE_ICONS.invalid;
            return icons;
        }

        getCategoryMetadata() {
            return Object.entries(ACTION_CATEGORIES).map(([key, value]) => ({
                key: key,
                value: value,
                name: this.getCategoryName(value),
                icon: CATEGORY_ICONS[value],
                style: CATEGORY_STYLES[value]
            }));
        }

        isElementInViewport(element) {
            const rect = element.getBoundingClientRect();
            const viewportHeight = window.innerHeight || document.documentElement.clientHeight;
            const viewportWidth = window.innerWidth || document.documentElement.clientWidth;
            
            return rect.bottom > 0 && 
                   rect.top < viewportHeight && 
                   rect.right > 0 && 
                   rect.left < viewportWidth;
        }

        configureStyles(config) {
            Object.assign(CONFIG, config);
            return CONFIG;
        }

        resetStyles() {
            // Reset to defaults would require reloading the script
            console.log('Style reset requires script reload');
            return CONFIG;
        }
    }

    // Initialize enhanced overlay
    const overlay = new EnhancedRangoOverlay();

    // Export API
    window.__manusRangoEnhanced = {
        assignHints: () => overlay.assignHints(),
        removeHints: () => overlay.removeHints(),
        toggleLegend: () => overlay.toggleLegend(),
        showLegend: () => overlay.showLegend(),
        hideLegend: () => overlay.hideLegend(),
        exportEnhancedState: () => overlay.exportEnhancedState(),
        configureStyles: (config) => overlay.configureStyles(config),
        resetStyles: () => overlay.resetStyles(),
        getCategoryMetadata: () => overlay.getCategoryMetadata(),
        analyzeViewportState: () => overlay.analyzeViewportState(),
        detectActiveModals: () => overlay.detectActiveModals()
    };

    // Auto-initialize
    window.__manusRangoEnhancedInjected = true;
    console.log('Enhanced Rango overlay injected successfully');

})();