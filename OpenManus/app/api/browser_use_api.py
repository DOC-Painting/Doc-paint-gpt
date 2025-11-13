"""
Browser-Use API - Research tool with all browser actions
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/api/browser-use")
async def list_browser_use_tools():
    """
    Lists all browser-use tools for research and automation
    """
    return {
        "name": "Browser-Use Research Tool",
        "description": "High-level browser automation for research, data extraction, and web interaction",
        "endpoint": "/api/browser/execute",
        "curl_command": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"action\": \"go_to_url\", \"url\": \"https://example.com\"}'",
        "vision_integration": {
            "assistant": "qwen3-vl:4b vision model",
            "automatic": "Every screenshot analyzed automatically",
            "location": "Integrated into browser responses"
        },
        "actions": [
            {
                "action": "go_to_url",
                "description": "Navigate to any URL",
                "parameters": {"url": "string (required)"},
                "dependencies": ["url"],
                "example": {"action": "go_to_url", "url": "https://example.com"}
            },
            {
                "action": "click_element",
                "description": "Click element by index number (from browser state)",
                "parameters": {"index": "integer (required)"},
                "dependencies": ["index"],
                "example": {"action": "click_element", "index": 5}
            },
            {
                "action": "input_text",
                "description": "Fill input fields by index",
                "parameters": {"index": "integer (required)", "text": "string (required)"},
                "dependencies": ["index", "text"],
                "example": {"action": "input_text", "index": 3, "text": "search query"}
            },
            {
                "action": "scroll_down",
                "description": "Scroll down by pixels",
                "parameters": {"scroll_amount": "integer (required)"},
                "dependencies": ["scroll_amount"],
                "example": {"action": "scroll_down", "scroll_amount": 500}
            },
            {
                "action": "scroll_up",
                "description": "Scroll up by pixels",
                "parameters": {"scroll_amount": "integer (required)"},
                "dependencies": ["scroll_amount"],
                "example": {"action": "scroll_up", "scroll_amount": 500}
            },
            {
                "action": "scroll_to_text",
                "description": "Scroll until specific text is visible",
                "parameters": {"text": "string (required)"},
                "dependencies": ["text"],
                "example": {"action": "scroll_to_text", "text": "Contact Us"}
            },
            {
                "action": "send_keys",
                "description": "Send keyboard shortcuts/keys",
                "parameters": {"keys": "string (required)"},
                "dependencies": ["keys"],
                "example": {"action": "send_keys", "keys": "Ctrl+A"}
            },
            {
                "action": "get_dropdown_options",
                "description": "Get available options from dropdown by index",
                "parameters": {"index": "integer (required)"},
                "dependencies": ["index"],
                "example": {"action": "get_dropdown_options", "index": 7}
            },
            {
                "action": "select_dropdown_option",
                "description": "Select option from dropdown",
                "parameters": {"index": "integer (required)", "text": "string (required)"},
                "dependencies": ["index", "text"],
                "example": {"action": "select_dropdown_option", "index": 7, "text": "United States"}
            },
            {
                "action": "go_back",
                "description": "Navigate back in browser history",
                "parameters": {},
                "dependencies": [],
                "example": {"action": "go_back"}
            },
            {
                "action": "web_search",
                "description": "Google search and auto-navigate to first result",
                "parameters": {"query": "string (required)"},
                "dependencies": ["query"],
                "example": {"action": "web_search", "query": "Python frameworks"}
            },
            {
                "action": "wait",
                "description": "Wait for specified seconds",
                "parameters": {"seconds": "integer (required)"},
                "dependencies": ["seconds"],
                "example": {"action": "wait", "seconds": 5}
            },
            {
                "action": "extract_content",
                "description": "AI-powered content extraction with LLM",
                "parameters": {"goal": "string (required)"},
                "dependencies": ["goal"],
                "example": {"action": "extract_content", "goal": "Get product prices"}
            },
            {
                "action": "switch_tab",
                "description": "Switch to different browser tab",
                "parameters": {"tab_id": "integer (required)"},
                "dependencies": ["tab_id"],
                "example": {"action": "switch_tab", "tab_id": 2}
            },
            {
                "action": "open_tab",
                "description": "Open new browser tab with URL",
                "parameters": {"url": "string (required)"},
                "dependencies": ["url"],
                "example": {"action": "open_tab", "url": "https://github.com"}
            },
            {
                "action": "close_tab",
                "description": "Close current browser tab",
                "parameters": {},
                "dependencies": [],
                "example": {"action": "close_tab"}
            },
            {
                "action": "execute_js",
                "description": "Execute ANY JavaScript - unlocks 700+ Playwright capabilities",
                "parameters": {"js_code": "string (required)"},
                "dependencies": ["js_code"],
                "example": {"action": "execute_js", "js_code": "document.querySelectorAll('a').length"}
            }
        ],
        "terminal_integration": {
            "description": "Built-in terminal access for API calls",
            "usage": "Use curl commands directly in terminal",
            "example": "curl -X GET https://api.github.com/users/octocat"
        },
        "use_cases": [
            "Web research and data extraction",
            "Form filling and automation",
            "Content scraping and analysis",
            "API testing via curl",
            "Multi-tab browsing workflows"
        ],
        "extended_capabilities": {
            "description": "Through execute_js action, you have access to 700+ Playwright capabilities",
            "documentation": {
                "playwright_api": "https://playwright.dev/python/docs/api/class-page",
                "playwright_python_docs": "https://playwright.dev/python/docs/intro",
                "browser_use_docs": "https://docs.browser-use.com/",
                "playwright_selectors": "https://playwright.dev/python/docs/selectors",
                "playwright_locators": "https://playwright.dev/python/docs/locators",
                "playwright_actions": "https://playwright.dev/python/docs/input",
                "playwright_assertions": "https://playwright.dev/python/docs/test-assertions"
            },
            "playwright_full_api": {
                "page_methods": [
                    "page.screenshot()", "page.pdf()", "page.content()", "page.title()",
                    "page.goto()", "page.goBack()", "page.goForward()", "page.reload()",
                    "page.click()", "page.dblclick()", "page.fill()", "page.type()",
                    "page.press()", "page.selectOption()", "page.check()", "page.uncheck()",
                    "page.setInputFiles()", "page.focus()", "page.hover()", "page.drag()",
                    "page.evaluate()", "page.evaluateHandle()", "page.exposeFunction()",
                    "page.waitForSelector()", "page.waitForTimeout()", "page.waitForLoadState()",
                    "page.waitForURL()", "page.waitForFunction()", "page.waitForEvent()",
                    "page.locator()", "page.getByRole()", "page.getByText()", "page.getByLabel()",
                    "page.getByPlaceholder()", "page.getByAltText()", "page.getByTitle()",
                    "page.frameLocator()", "page.frames()", "page.workers()",
                    "page.addScriptTag()", "page.addStyleTag()", "page.setExtraHTTPHeaders()",
                    "page.setViewportSize()", "page.setContent()", "page.setDefaultTimeout()",
                    "page.route()", "page.unroute()", "page.keyboard", "page.mouse", "page.touchscreen"
                ],
                "browser_methods": [
                    "browser.newPage()", "browser.contexts()", "browser.version()",
                    "browser.isConnected()", "browser.close()"
                ],
                "context_methods": [
                    "context.cookies()", "context.addCookies()", "context.clearCookies()",
                    "context.storageState()", "context.setGeolocation()", "context.grantPermissions()",
                    "context.clearPermissions()", "context.setOffline()", "context.route()",
                    "context.unroute()", "context.pages()", "context.newPage()"
                ],
                "keyboard_actions": [
                    "keyboard.down()", "keyboard.up()", "keyboard.press()", "keyboard.type()",
                    "keyboard.insertText()"
                ],
                "mouse_actions": [
                    "mouse.click()", "mouse.dblclick()", "mouse.down()", "mouse.up()",
                    "mouse.move()", "mouse.wheel()"
                ],
                "locator_methods": [
                    "locator.click()", "locator.fill()", "locator.type()", "locator.press()",
                    "locator.selectOption()", "locator.check()", "locator.uncheck()",
                    "locator.hover()", "locator.focus()", "locator.blur()", "locator.tap()",
                    "locator.dragTo()", "locator.setInputFiles()", "locator.textContent()",
                    "locator.innerText()", "locator.innerHTML()", "locator.getAttribute()",
                    "locator.isVisible()", "locator.isEnabled()", "locator.isChecked()",
                    "locator.count()", "locator.first()", "locator.last()", "locator.nth()",
                    "locator.filter()", "locator.and()", "locator.or()"
                ],
                "network_interception": [
                    "page.route()", "page.unroute()", "context.route()", "context.unroute()",
                    "route.continue()", "route.fulfill()", "route.abort()",
                    "request.url()", "request.method()", "request.headers()", "request.postData()",
                    "response.status()", "response.headers()", "response.body()", "response.json()"
                ],
                "emulation": [
                    "page.setViewportSize()", "page.emulateMedia()", "context.setGeolocation()",
                    "context.setExtraHTTPHeaders()", "context.setOffline()",
                    "browser.newContext({userAgent, locale, timezoneId, colorScheme})"
                ]
            },
            "javascript_examples": [
                {
                    "description": "Get all links on page",
                    "js_code": "Array.from(document.querySelectorAll('a')).map(a => ({text: a.textContent, href: a.href}))"
                },
                {
                    "description": "Get all form inputs",
                    "js_code": "Array.from(document.querySelectorAll('input, textarea, select')).map(el => ({type: el.type, name: el.name, value: el.value}))"
                },
                {
                    "description": "Check if element exists",
                    "js_code": "!!document.querySelector('#target-element')"
                },
                {
                    "description": "Get page dimensions",
                    "js_code": "({width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight})"
                },
                {
                    "description": "Trigger custom event",
                    "js_code": "document.querySelector('#button').dispatchEvent(new Event('click', {bubbles: true}))"
                },
                {
                    "description": "Get localStorage data",
                    "js_code": "Object.keys(localStorage).reduce((acc, key) => ({...acc, [key]: localStorage.getItem(key)}), {})"
                },
                {
                    "description": "Get computed styles",
                    "js_code": "window.getComputedStyle(document.querySelector('#element')).getPropertyValue('color')"
                },
                {
                    "description": "Check if element is visible",
                    "js_code": "(() => { const el = document.querySelector('#element'); const rect = el.getBoundingClientRect(); return rect.top >= 0 && rect.left >= 0 && rect.bottom <= window.innerHeight && rect.right <= window.innerWidth; })()"
                }
            ],
            "note": "The 17 actions above are high-level helpers. Use execute_js for direct Playwright API access and unlimited browser capabilities."
        }
    }
