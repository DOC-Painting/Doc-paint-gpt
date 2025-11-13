"""
Chrome DevTools Protocol (CDP) Tools - 27 low-level browser tools
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/api/web_chromedev_tools")
async def list_cdp_tools():
    """
    Lists all Chrome DevTools Protocol tools with explanations
    """
    return {
        "name": "Chrome DevTools Protocol (CDP)",
        "description": "27 low-level browser tools for fine-grained control",
        "endpoint": "/api/browser/execute",
        "curl_command": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"Page.navigate\", \"params\": {\"url\": \"https://example.com\"}}'",
        "tools": [
            {
                "name": "take_snapshot",
                "description": "Take a screenshot of the current page",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"take_snapshot\"}'"
            },
            {
                "name": "click",
                "description": "Click on an element using coordinates or selector",
                "parameters": {"x": "number", "y": "number", "selector": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"click\", \"parameters\": {\"x\": 100, \"y\": 200}}'"
            },
            {
                "name": "type_text",
                "description": "Type text into an element",
                "parameters": {"text": "string", "selector": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"type_text\", \"parameters\": {\"text\": \"hello world\"}}'"
            },
            {
                "name": "scroll",
                "description": "Scroll the page",
                "parameters": {"direction": "up|down", "amount": "number (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"scroll\", \"parameters\": {\"direction\": \"down\", \"amount\": 500}}'"
            },
            {
                "name": "navigate_to",
                "description": "Navigate to a specific URL",
                "parameters": {"url": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"navigate_to\", \"parameters\": {\"url\": \"https://example.com\"}}'"
            },
            {
                "name": "get_elements",
                "description": "Get all interactive elements on the page",
                "parameters": {"selector": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_elements\"}'"
            },
            {
                "name": "get_page_content",
                "description": "Get the text content of the current page",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_page_content\"}'"
            },
            {
                "name": "wait_for_element",
                "description": "Wait for an element to appear",
                "parameters": {"selector": "string", "timeout": "number (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"wait_for_element\", \"parameters\": {\"selector\": \"#submit-btn\"}}'"
            },
            {
                "name": "execute_javascript",
                "description": "Execute JavaScript code in the page context",
                "parameters": {"code": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"execute_javascript\", \"parameters\": {\"code\": \"document.title\"}}'"
            },
            {
                "name": "get_cookies",
                "description": "Get all cookies for the current domain",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_cookies\"}'"
            },
            {
                "name": "set_cookie",
                "description": "Set a cookie for the current domain",
                "parameters": {"name": "string", "value": "string", "domain": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"set_cookie\", \"parameters\": {\"name\": \"session\", \"value\": \"abc123\"}}'"
            },
            {
                "name": "get_network_logs",
                "description": "Get network request logs",
                "parameters": {"filter": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_network_logs\"}'"
            },
            {
                "name": "set_viewport",
                "description": "Set the browser viewport size",
                "parameters": {"width": "number", "height": "number"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"set_viewport\", \"parameters\": {\"width\": 1920, \"height\": 1080}}'"
            },
            {
                "name": "get_performance_metrics",
                "description": "Get page performance metrics",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_performance_metrics\"}'"
            },
            {
                "name": "hover",
                "description": "Hover over an element",
                "parameters": {"x": "number", "y": "number", "selector": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"hover\", \"parameters\": {\"x\": 100, \"y\": 200}}'"
            },
            {
                "name": "drag_and_drop",
                "description": "Drag and drop from one location to another",
                "parameters": {"fromX": "number", "fromY": "number", "toX": "number", "toY": "number"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"drag_and_drop\", \"parameters\": {\"fromX\": 100, \"fromY\": 100, \"toX\": 200, \"toY\": 200}}'"
            },
            {
                "name": "get_element_attributes",
                "description": "Get attributes of a specific element",
                "parameters": {"selector": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_element_attributes\", \"parameters\": {\"selector\": \"#main-button\"}}'"
            },
            {
                "name": "wait_for_navigation",
                "description": "Wait for page navigation to complete",
                "parameters": {"timeout": "number (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"wait_for_navigation\"}'"
            },
            {
                "name": "go_back",
                "description": "Navigate back in browser history",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"go_back\"}'"
            },
            {
                "name": "go_forward",
                "description": "Navigate forward in browser history",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"go_forward\"}'"
            },
            {
                "name": "refresh",
                "description": "Refresh the current page",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"refresh\"}'"
            },
            {
                "name": "select_option",
                "description": "Select an option from a dropdown",
                "parameters": {"selector": "string", "value": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"select_option\", \"parameters\": {\"selector\": \"#country\", \"value\": \"US\"}}'"
            },
            {
                "name": "upload_file",
                "description": "Upload a file to a file input",
                "parameters": {"selector": "string", "filePath": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"upload_file\", \"parameters\": {\"selector\": \"input[type=file]\", \"filePath\": \"/workspace/file.txt\"}}'"
            },
            {
                "name": "get_local_storage",
                "description": "Get local storage data",
                "parameters": {"key": "string (optional)"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_local_storage\"}'"
            },
            {
                "name": "set_local_storage",
                "description": "Set local storage data",
                "parameters": {"key": "string", "value": "string"},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"set_local_storage\", \"parameters\": {\"key\": \"user\", \"value\": \"john\"}}'"
            },
            {
                "name": "clear_cookies",
                "description": "Clear all cookies for the current domain",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"clear_cookies\"}'"
            },
            {
                "name": "get_current_url",
                "description": "Get the current page URL",
                "parameters": {},
                "curl_example": "curl -X POST http://localhost:8002/api/browser/execute -H 'Content-Type: application/json' -d '{\"tool\": \"get_current_url\"}'"
            }
        ],
        "use_cases": [
            "Fine-grained browser control",
            "Network request inspection",
            "Performance monitoring",
            "JavaScript debugging",
            "Accessibility testing"
        ],
        "documentation": {
            "overview": {
                "chrome_devtools_protocol": "https://chromedevtools.github.io/devtools-protocol/",
                "description": "Complete CDP specification and all domains"
            },
            "domains": {
                "Page": "https://chromedevtools.github.io/devtools-protocol/tot/Page/",
                "Runtime": "https://chromedevtools.github.io/devtools-protocol/tot/Runtime/",
                "DOM": "https://chromedevtools.github.io/devtools-protocol/tot/DOM/",
                "Input": "https://chromedevtools.github.io/devtools-protocol/tot/Input/",
                "Network": "https://chromedevtools.github.io/devtools-protocol/tot/Network/",
                "Performance": "https://chromedevtools.github.io/devtools-protocol/tot/Performance/",
                "Console": "https://chromedevtools.github.io/devtools-protocol/tot/Console/",
                "Debugger": "https://chromedevtools.github.io/devtools-protocol/tot/Debugger/",
                "DOMStorage": "https://chromedevtools.github.io/devtools-protocol/tot/DOMStorage/",
                "Emulation": "https://chromedevtools.github.io/devtools-protocol/tot/Emulation/",
                "Target": "https://chromedevtools.github.io/devtools-protocol/tot/Target/",
                "Fetch": "https://chromedevtools.github.io/devtools-protocol/tot/Fetch/",
                "Security": "https://chromedevtools.github.io/devtools-protocol/tot/Security/",
                "ServiceWorker": "https://chromedevtools.github.io/devtools-protocol/tot/ServiceWorker/",
                "CSS": "https://chromedevtools.github.io/devtools-protocol/tot/CSS/",
                "Accessibility": "https://chromedevtools.github.io/devtools-protocol/tot/Accessibility/",
                "LayerTree": "https://chromedevtools.github.io/devtools-protocol/tot/LayerTree/",
                "Log": "https://chromedevtools.github.io/devtools-protocol/tot/Log/",
                "Database": "https://chromedevtools.github.io/devtools-protocol/tot/Database/",
                "IndexedDB": "https://chromedevtools.github.io/devtools-protocol/tot/IndexedDB/"
            },
            "implementation_guides": {
                "playwright_cdp": "https://playwright.dev/python/docs/api/class-cdpsession",
                "puppeteer_api": "https://pptr.dev/",
                "selenium_cdp": "https://www.selenium.dev/documentation/webdriver/bidirectional/chrome_devtools/"
            },
            "tutorials": {
                "getting_started": "https://chromedevtools.github.io/devtools-protocol/#getting-started",
                "protocol_viewer": "https://chromedevtools.github.io/devtools-protocol/tot/",
                "debugging": "https://developer.chrome.com/docs/devtools/",
                "automation": "https://developer.chrome.com/blog/headless-chrome/"
            },
            "tool_specific_docs": {
                "screenshots": "https://chromedevtools.github.io/devtools-protocol/tot/Page/#method-captureScreenshot",
                "navigation": "https://chromedevtools.github.io/devtools-protocol/tot/Page/#method-navigate",
                "javascript_execution": "https://chromedevtools.github.io/devtools-protocol/tot/Runtime/#method-evaluate",
                "element_interaction": "https://chromedevtools.github.io/devtools-protocol/tot/Input/",
                "network_monitoring": "https://chromedevtools.github.io/devtools-protocol/tot/Network/",
                "performance_analysis": "https://chromedevtools.github.io/devtools-protocol/tot/Performance/",
                "cookies_storage": "https://chromedevtools.github.io/devtools-protocol/tot/Network/#method-getCookies",
                "emulation": "https://chromedevtools.github.io/devtools-protocol/tot/Emulation/"
            }
        }
    }
