# Research Flow Enforcement Implementation Plan

## Current State Analysis

### ✅ **Implemented Components**

1. **Browser-use Integration** - Complete
   - [`app/browser_service.py`](OpenManus/app/browser_service.py:252) with 17 browser actions
   - Vision analysis pipeline with qwen3-vl
   - Rango overlay system for element indexing
   - Navigation, interaction, and content extraction capabilities

2. **Sequential Thinking Enforcement** - Complete  
   - [`app/api/conversational_chat.py`](OpenManus/app/api/conversational_chat.py:152) enforces sequential thinking before browser actions
   - Search query tracking and exploration prompting
   - Multi-source research encouragement

3. **Research Flow Foundation** - Partial
   - Search result tracking in conversation state
   - Basic exploration prompts for opening multiple results
   - Vision analysis integration with browser actions

### 🚧 **Missing Research Flow Components**

1. **SERP Parser Helper** - Automatic result extraction after `web_search`
2. **DOM Capture Manager** - Automatic content extraction with 500KB cap
3. **Exploration Tracker** - Session state for quota enforcement
4. **Synthesis Trigger** - Structured comparison prompts
5. **Enhanced Error Handling** - Retry logic and failure escalation

---

## Implementation Architecture

### System Components

```mermaid
graph TD
    A[User Research Request] --> B[Sequential Thinking Plan]
    B --> C[Browser Service]
    
    C --> D[web_search]
    D --> E[SERP Parser Helper]
    E --> F[Extract Top 5 Results]
    F --> G[Store in Session State]
    
    C --> H[navigate/click_element]
    H --> I[DOM Capture Manager]
    I --> J[Extract & Truncate Content]
    J --> K[Update Exploration Tracker]
    
    K --> L{Exploration Quota Met?}
    L -->|No| M[Prompt Next Result]
    L -->|Yes| N[Synthesis Trigger]
    
    N --> O[Compare Sources]
    O --> P[Generate Final Response]
    
    E --> Q[SSE Progress Events]
    I --> Q
    K --> Q
    N --> Q
```

### Data Flow

```
Sequential Thinking → Browser Action → 
├─ If web_search: SERP Parser → Store Results → SSE Update
├─ If navigate/click: DOM Capture → Update Tracker → SSE Update
└─ Check Quota → Synthesis → Final Response
```

---

## Implementation Details

### 1. SERP Parser Helper (`app/serp_parser.py`)

**Purpose**: Automatically extract top 5 organic results after `web_search` action

```python
class SERPParser:
    async def parse_google_results(self, page) -> List[Dict]:
        """Extract top 5 organic results from Google SERP"""
        results = await page.evaluate("""
            () => {
                const results = [];
                // Select organic results (skip ads, featured snippets)
                const organicResults = document.querySelectorAll('div.g');
                for (let i = 0; i < Math.min(5, organicResults.length); i++) {
                    const result = organicResults[i];
                    const titleEl = result.querySelector('h3');
                    const linkEl = result.querySelector('a');
                    const snippetEl = result.querySelector('.VwiC3b');
                    
                    if (titleEl && linkEl) {
                        results.push({
                            title: titleEl.innerText,
                            url: linkEl.href,
                            snippet: snippetEl ? snippetEl.innerText : '',
                            relevance_score: 0.9 - (i * 0.1)  // Simple scoring
                        });
                    }
                }
                return results;
            }
        """)
        return results

    async def extract_after_search(self, browser_service) -> Dict:
        """Auto-invoke after successful web_search"""
        if not browser_service.page:
            return {"success": False, "error": "No active page"}
            
        results = await self.parse_google_results(browser_service.page)
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "parsed_at": datetime.now().isoformat()
        }
```

**Integration Points**:
- Modify [`web_search`](OpenManus/app/browser_service.py:960) to call parser
- Store results in conversation session state
- Emit SSE event with parsed results

### 2. DOM Capture Manager (`app/dom_capture_manager.py`)

**Purpose**: Automatic content extraction with 500KB cap and intelligent truncation

```python
class DOMCaptureManager:
    MAX_SIZE_BYTES = 500 * 1024  # 500KB
    
    async def capture_dom_content(self, browser_service, url: str) -> Dict:
        """Extract and process DOM content with size limits"""
        try:
            # Extract full content
            html = await browser_service.page.content()
            text = await browser_service.page.inner_text("body")
            
            # Calculate size and apply truncation
            total_size = len(html.encode('utf-8')) + len(text.encode('utf-8'))
            truncated = False
            
            if total_size > self.MAX_SIZE_BYTES:
                truncated = True
                # Content-aware truncation - prioritize main content
                html = await self._truncate_html_intelligently(html)
                text = await self._truncate_text_intelligently(text)
            
            return {
                "success": True,
                "html": html,
                "text_excerpt": text[:2000],  # Keep excerpt for context
                "truncated": truncated,
                "size_bytes": total_size,
                "url": url,
                "captured_at": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "url": url
            }
    
    async def _truncate_html_intelligently(self, html: str) -> str:
        """Smart HTML truncation prioritizing main content"""
        # Remove scripts, styles, comments
        cleaned = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
        cleaned = re.sub(r'<style[^>]*>.*?</style>', '', cleaned, flags=re.DOTALL)
        cleaned = re.sub(r'<!--.*?-->', '', cleaned, flags=re.DOTALL)
        
        # Prioritize main content areas
        main_selectors = ['main', 'article', '.content', '#content', '.main-content']
        for selector in main_selectors:
            try:
                main_content = await self.page.query_selector(selector)
                if main_content:
                    main_html = await main_content.inner_html()
                    if len(main_html.encode('utf-8')) < self.MAX_SIZE_BYTES:
                        return main_html
            except:
                continue
        
        # Fallback: truncate while preserving structure
        if len(cleaned.encode('utf-8')) > self.MAX_SIZE_BYTES:
            return cleaned[:self.MAX_SIZE_BYTES]
        return cleaned
```

**Integration Points**:
- Modify [`navigate`](OpenManus/app/browser_service.py:473) to auto-capture DOM
- Modify [`click_element`](OpenManus/app/browser_service.py:721) to auto-capture DOM  
- Merge DOM data with existing screenshot/vision payload

### 3. Exploration Tracker (`app/exploration_tracker.py`)

**Purpose**: Session state management for research quota enforcement

```python
class ExplorationTracker:
    def __init__(self):
        self.sessions: Dict[str, ResearchSession] = {}
    
    def get_session(self, session_id: str) -> ResearchSession:
        if session_id not in self.sessions:
            self.sessions[session_id] = ResearchSession(session_id)
        return self.sessions[session_id]
    
    def record_dom_capture(self, session_id: str, url: str, success: bool):
        session = self.get_session(session_id)
        session.record_capture(url, success)
    
    def should_continue_exploration(self, session_id: str) -> bool:
        session = self.get_session(session_id)
        return session.successful_captures < session.min_required_sources
    
    def get_exploration_summary(self, session_id: str) -> Dict:
        session = self.get_session(session_id)
        return session.get_summary()

class ResearchSession:
    def __init__(self, session_id: str, min_sources: int = 2):
        self.session_id = session_id
        self.min_required_sources = min_sources
        self.successful_captures: Set[str] = set()
        self.failed_attempts: Dict[str, int] = {}
        self.serp_results: List[Dict] = []
        self.override_used = False
    
    def record_capture(self, url: str, success: bool):
        domain = self._extract_domain(url)
        if success:
            self.successful_captures.add(domain)
            self.failed_attempts.pop(domain, None)
        else:
            self.failed_attempts[domain] = self.failed_attempts.get(domain, 0) + 1
    
    def should_skip_domain(self, domain: str) -> bool:
        """Skip domains with repeated failures"""
        return self.failed_attempts.get(domain, 0) >= 3
    
    def get_summary(self) -> Dict:
        return {
            "session_id": self.session_id,
            "successful_sources": len(self.successful_captures),
            "required_sources": self.min_required_sources,
            "failed_domains": list(self.failed_attempts.keys()),
            "serp_results_count": len(self.serp_results),
            "quota_met": len(self.successful_captures) >= self.min_required_sources,
            "override_used": self.override_used
        }
```

### 4. Enhanced Conversational Stream Orchestrator

**Modifications to [`conversational_chat.py`](OpenManus/app/api/conversational_chat.py)**

```python
# Add to imports
from app.serp_parser import SERPParser
from app.dom_capture_manager import DOMCaptureManager  
from app.exploration_tracker import ExplorationTracker

# Add to conversational_stream function after browser action execution
if action_name == "web_search" and execution_result.get("success"):
    # Auto-parse SERP results
    serp_parser = SERPParser()
    serp_results = await serp_parser.extract_after_search(browser_service)
    
    # Store in session and emit SSE
    exploration_tracker = ExplorationTracker()
    session = exploration_tracker.get_session(session_id)
    session.serp_results = serp_results.get("results", [])
    
    yield json.dumps({
        "type": "research_progress",
        "stage": "serp_parsed", 
        "results_count": len(session.serp_results),
        "results": session.serp_results[:3]  # Send top 3 for display
    })
    
    # Update system prompt with SERP context
    messages.append({
        "role": "system",
        "content": f"Observation: Search completed with {len(session.serp_results)} results. Open at least 2 promising results to gather comprehensive information before synthesizing findings."
    })

elif action_name in {"go_to_url", "navigate", "goto"} and execution_result.get("success"):
    # Auto-capture DOM content
    dom_manager = DOMCaptureManager()
    dom_result = await dom_manager.capture_dom_content(browser_service, execution_result.get("url"))
    
    # Update exploration tracker
    exploration_tracker = ExplorationTracker()
    exploration_tracker.record_dom_capture(session_id, execution_result.get("url"), dom_result["success"])
    
    # Merge DOM data with browser result
    execution_result["dom_capture"] = dom_result
    
    # Check exploration quota
    session_summary = exploration_tracker.get_exploration_summary(session_id)
    if not session_summary["quota_met"]:
        messages.append({
            "role": "system", 
            "content": f"Observation: Currently have {session_summary['successful_sources']} sources. Need at least {session_summary['required_sources']} for comprehensive research. Open another relevant result."
        })
    else:
        messages.append({
            "role": "system",
            "content": "Observation: Sufficient sources gathered. Compare findings and synthesize a comprehensive response with citations."
        })
```

### 5. Enhanced Error Handling & Resilience

```python
class ResearchFlowErrorHandler:
    async def handle_serp_parse_failure(self, browser_service, fallback_strategy="vision"):
        """Handle SERP parsing failures with fallback strategies"""
        if fallback_strategy == "vision":
            # Use vision analysis to identify results
            screenshot_result = await browser_service.get_screenshot()
            if screenshot_result.get("success"):
                vision_analysis = screenshot_result.get("vision_analysis", "")
                # Extract URLs from vision analysis text
                urls = self._extract_urls_from_vision(vision_analysis)
                return {
                    "success": True,
                    "results": [{"title": "Vision-extracted", "url": url} for url in urls],
                    "fallback_used": "vision",
                    "warning": "SERP parsing failed, using vision fallback"
                }
        
        return {"success": False, "error": "SERP parsing failed"}
    
    async def handle_dom_capture_failure(self, browser_service, url: str, retry_count: int = 0):
        """Handle DOM capture failures with retry logic"""
        if retry_count < 2:
            # Retry with page.evaluate for heavy client-side rendering
            try:
                dom_content = await browser_service.page.evaluate("""
                    () => {
                        return {
                            html: document.documentElement.outerHTML,
                            text: document.body.innerText
                        };
                    }
                """)
                return {"success": True, "html": dom_content["html"], "text": dom_content["text"]}
            except Exception:
                retry_count += 1
                return await self.handle_dom_capture_failure(browser_service, url, retry_count)
        
        # Final fallback: vision-only analysis
        screenshot_result = await browser_service.get_screenshot()
        return {
            "success": False,
            "error": "DOM capture failed after retries",
            "vision_fallback": screenshot_result.get("vision_analysis"),
            "recommendation": "Try a different website or source"
        }
```

---

## Integration Sequence

### Phase 1: Core Components (Week 1)
1. Implement `SERPParser` class and integrate with `web_search`
2. Implement `DOMCaptureManager` with truncation logic
3. Create `ExplorationTracker` session management
4. Add basic SSE events for research progress

### Phase 2: Flow Enforcement (Week 2)  
1. Enhance `conversational_chat.py` with auto-capture integration
2. Implement quota checking and synthesis triggering
3. Add error handling and retry logic
4. Create structured comparison prompts

### Phase 3: Polish & Testing (Week 3)
1. Add comprehensive logging and metrics
2. Create integration tests for research scenarios
3. Optimize performance and memory usage
4. Update documentation and user guides

---

## Success Metrics

- **Research Quality**: ≥2 independent sources cited in final responses
- **Success Rate**: ≥90% SERP parsing and DOM capture success
- **Performance**: ≤5 seconds additional latency per research action
- **User Experience**: Clear progress indicators and source transparency

## Configuration

```yaml
# config2.yaml additions
research_flow:
  min_exploration_sources: 2
  dom_capture_size_limit: 524288  # 500KB in bytes
  serp_parse_engines: ["google"]
  enable_auto_capture: true
  exploration_override_command: "/skip_quota"
```

This implementation plan builds directly on the existing browser-use and sequential thinking infrastructure to enforce the "plan → SERP triage → multi-source deep dive → synthesis" research loop while maintaining the current screenshot and vision pipeline.