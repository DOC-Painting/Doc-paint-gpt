# Browser Automation Pipeline Mapping

## Conversational → Browser Tool Pipeline

### 1. Frontend Submission Flow
**File**: `manus_ui_frontend/src/App.jsx`
- **Prompt submission**: `handleSendPrompt()` posts to `/api/chat/conversational/stream`
- **SSE Response Handling**: Listens for stream events including:
  - `tool_execution`: Detects browser tool calls and switches to browser view
  - `browser_action`: Shows real-time browser activity updates
  - `tool_result`: Shows execution results
- **View Management**: `conversationView` state controls right-hand panel (terminal/browser)

### 2. Backend Processing Flow
**File**: `OpenManus/app/api/conversational_chat.py`
- **Tool Extraction**: Parses `execute-browser` blocks from LLM response
- **Fallback Parsing**: Also handles JavaScript `fetch('/api/browser/execute')` calls via regex
- **Browser Execution**: Calls `_execute_browser_action()` for actual browser automation
- **Event Streaming**: Emits `browser_action` events back to frontend

### 3. Browser Service Execution
**File**: `OpenManus/app/api/browser_service.py`
- **BrowserUse Integration**: Uses BrowserUse library with 17+ supported actions
- **VNC Integration**: Real-time browser visualization through VNC
- **Action Types**:
  - `web_search`: Google searches
  - `go_to_url`: Navigation
  - `click_element`: UI interaction
  - `input_text`: Form filling
  - `scroll`: Page navigation
  - `screenshot`: Visual capture
  - `extract_text`: Content extraction

## Available Browser Actions

### Navigation Actions
- `web_search`: Search Google with query parameter
- `go_to_url`: Navigate to specific URL
- `go_back`: Browser back navigation
- `go_forward`: Browser forward navigation
- `refresh`: Refresh current page

### Interaction Actions
- `click_element`: Click on elements by selector/text
- `input_text`: Type text into input fields
- `press_key`: Simulate keyboard presses
- `hover`: Mouse hover over elements
- `scroll`: Scroll page up/down

### Content Actions
- `extract_text`: Get text content from page
- `screenshot`: Capture visual screenshot
- `wait_for_element`: Wait for elements to appear
- `wait_for_navigation`: Wait for page loads

### Tab Management
- `new_tab`: Open new browser tab
- `switch_tab`: Change active tab
- `close_tab`: Close current tab

## System Prompt Integration
**File**: `OpenManus/app/api/system_prompt.py`
- **Tool Documentation**: Lists all available browser actions and parameters
- **Format Enforcement**: Requires `execute-browser` block format
- **JavaScript Prevention**: Explicitly prohibits fetch() calls in favor of tool blocks

## Frontend Visibility Flow

### View Switching Logic
1. **Initial State**: `conversationView = 'terminal'`
2. **Tool Detection**: SSE stream detects `tool_execution` with `tool: 'browser'`
3. **View Switch**: Sets `conversationView = 'browser'`
4. **Panel Update**: ComputerView switches to BrowserTab using existing VNC URL
5. **Real-time Updates**: `browser_action` events show progress in chat

### VNC Integration
- **URL Management**: `useAgentStream` already fetches VNC URL on startup
- **WebSocket Bridge**: Backend provides VNC WebSocket proxy at `/api/browser/vnc-ws`
- **Live Display**: BrowserTab component renders real-time browser activity

## Build Plan Integration

### Conversation → Build Gating
- **Prompt Storage**: `lastConversationPrompt` stores research context
- **Manual Trigger**: "Explore build plan options" button calls `handleRequestBuildPlan`
- **Workflow Transition**: Sets `pendingBuildPrompt` to start agent workflow
- **View Handoff**: Agent workflow takes over view management via `currentView`

### Tool Catalog Availability
All browser actions are available immediately upon system startup:
- ✅ **Navigation**: web_search, go_to_url, go_back, go_forward, refresh
- ✅ **Interaction**: click_element, input_text, press_key, hover, scroll  
- ✅ **Content**: extract_text, screenshot, wait_for_element, wait_for_navigation
- ✅ **Tabs**: new_tab, switch_tab, close_tab

## Testing Validation

### Expected Behavior
1. **Research Request**: User asks "research framer-motion animations"
2. **Tool Generation**: LLM outputs `execute-browser` block with `web_search` action
3. **Backend Execution**: Browser performs Google search for "framer motion website intro animations"
4. **Frontend Visibility**: Right panel switches to browser view showing live search
5. **Chat Updates**: System messages show "Tool requested: browser" and "Browser: web_search → Google"
6. **Real-time Display**: VNC feed shows actual browser navigation and search results

### Debugging Checklist
- [ ] Backend logs show "🎯 Executing browser action"
- [ ] `/api/browser/execute` returns 200 OK
- [ ] SSE stream sends `browser_action` events
- [ ] Frontend `conversationView` switches to 'browser'
- [ ] ComputerView displays BrowserTab with VNC feed
- [ ] Chat shows browser activity messages