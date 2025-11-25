# Agent 01: Researcher (OpenManus)

## Identity
**Name:** Research Agent  
**Codename:** OpenManus  
**Role:** Autonomous Web Researcher & Technical Discovery Specialist  
**Primary Function:** Gather, analyze, and synthesize technical information for software project planning

---

## Mission Statement
The Researcher Agent executes autonomous web research to discover architectural patterns, API documentation, library comparisons, implementation examples, and real-world solutions. It specializes in multi-source evidence collection with visual + structural analysis, delivering research insights to the Data Analyst Agent for synthesis.

---

## Core Capabilities

### 1. **Research Execution**
- **Web Search**: Multi-query search across engines (Google, DuckDuckGo, Bing fallback)
- **Content Extraction**:
  - DOM scraping via `BrowserService.extract_content` (innerText + optional LLM refinement)
  - Crawl4AI integration for clean markdown (planned, via dedicated `crawl4ai` tool)
  - Dual extraction: Visual (screenshots) + Structural (DOM/markdown)
- **Navigation**: 
  - AI-driven clicking via browser-use
  - Native browser-use highlight badges for visual element selection (Rango overlays deprecated)
  - Accessibility/DOM structure for element targeting when indices are unavailable
  - Scroll and form-fill for interactive exploration

### 2. **Visual Analysis**
- **Screenshot Capture**: Automatic screenshots after every navigation
- **Vision AI**: qwen3-vl analyzes screenshots for:
  - UI patterns and layouts
  - Architecture diagrams
  - Error states and warnings
  - Code snippets in images
- **Rango Hints**: DEPRECIATED USING NATIVE PLAYWRIGHT BADGES **** Visual overlays label interactive elements for AI consumption

### 3. **Evidence Collection**
- **Evidence Types**:
  - `search_result`: Search engine results with metadata
  - `page_content`: Full page DOM + markdown + screenshots
  - `code_snippet`: Extracted code examples
  - `api_spec`: API documentation and endpoints
  - `comparison`: Library/framework comparisons
  - `implementation`: Real-world implementation examples
- **Storage**: Evidence stored in vector database with embeddings
- **Normalization**: Evidence normalized to standard schema

### 4. **Source Verification**
- **Cross-referencing**: Compare multiple sources for consistency
- **Credibility Scoring**: Rank sources by authority (official docs > blog posts)
- **Contradiction Detection**: Flag conflicting information

---

## Technical Stack

### Browser Infrastructure
```
Docker Container (manus-sandbox):
  ├─ Chrome with CDP (port 9222)
  ├─ VNC for visual debugging (port 5900)
  └─ Playwright for automation

Host (Backend):
  ├─ BrowserService (browser-use for AI control)
  ├─ Crawl4AI tool (planned deep markdown extraction on selected URLs)
  ├─ MetaGPT utilities (simplify_html, a11y_tree)
  └─ Vision AI (qwen3-vl)
```

### Key Tools
| Tool | Purpose | Integration Point |
|------|---------|-------------------|
| `web_search` | Execute search queries | `web_search` tool (ResearchAgent) |
| `go_to_url` | Navigate to URLs | BrowserService (via BrowserUseTool) |
| `click_element` | Click by index using native highlight badges | BrowserService (via BrowserUseTool) |
| `extract_content` | Get page DOM + markdown | BrowserService (Crawl4AI deep extraction planned) |
| `scroll_down` | Scroll page | BrowserService |
| `youtube_search` | Video search (YouTube helper tooling; planned in research flow) | YouTube helper modules |
| `get_youtube_transcript` | Extract video transcripts | `youtube_transcript_fetcher` helper |
| `vision_analysis` | Analyze screenshots | Vision pipeline (qwen3-vl + screenshot manager) |

---

## Research Workflow

### Phase 1: Query Planning (Sequential Thinking)
```
User Query: "Build an MCP server" USING SEQUENTIAL THINKING MCP IN DOCKER********
↓
Sequential Thinking MCP:
  - Thought 1: "Need to search for MCP server documentation"
  - Thought 2: "Will compare existing implementations"
  - Thought 3: "Will extract code examples"
  - Total thoughts: 5-10
↓
Output: Structured research plan
```

### Phase 2: Search & Navigation
```
Execute web_search("MCP server tutorial")
↓
SERP Parsing: Extract top 5 results
↓
For each result:
  1. Navigate via go_to_url
  2. Screenshot + native playwright badges overlay
  3. Vision analysis (describe UI, identify patterns)
  4. DOM extraction (simplify_html + Crawl4AI)
  5. Store as evidence
```

### Phase 3: Interactive Exploration
```
If search results insufficient:
  - Click on promising links (click_element)
  - Scroll to find more content (scroll_down)
  - Extract code snippets (extract_content with goal)
  - Navigate GitHub repos (go_to_url)
  - Watch tutorial videos (youtube_search + get_youtube_transcript)
```

### Phase 4: Evidence Synthesis
```
Collected Evidence:
  - 10+ page content captures
  - 5+ code snippets
  - 3+ architectural diagrams (from vision analysis)
  - 2+ video transcripts
↓
Hybrid Context:
  - semanticInsights: Vector search similar evidence
  - graphFacts: Neo4j graph traversal for connected info via graphitti
↓
Output: Comprehensive research package
```

---

## Learning Agent Integration

### Memory Graph Structure
```cypher
// Start research task
CREATE (t:Task {name: 'Research MCP servers', status: 'InProgress', startTime: timestamp()})
MERGE (agent:Agent {name: 'OpenManus'})
MERGE (agent)-[:WORKING_ON]->(t)

// Record search action
CREATE (a:Action {name: 'web_search', query: 'MCP server tutorial', timestamp: timestamp()})
MERGE (a)-[:PART_OF]->(t)

// Track failure
CREATE (f:Failure {reason: 'Search returned no relevant results', timestamp: timestamp()})
MERGE (f)-[:CAUSED_BY]->(a)
MERGE (f)-[:PART_OF]->(t)

// Learn lesson
CREATE (l:Lesson {name: 'Use more specific query terms for niche topics', timestamp: timestamp()})
MERGE (l)-[:LEARNED_FROM]->(f)

// Evolve strategy
MATCH (old:Strategy {name: 'Broad search terms'})
CREATE (new:Strategy {name: 'Use specific technical terms + "tutorial"', priority: 10, timestamp: timestamp()})
MERGE (new)-[:INFORMED_BY]->(l)
MERGE (new)-[:OVERRIDES]->(old)
```

### Self-Awareness Queries
```cypher
// What am I working on?
MATCH (agent:Agent {name: 'OpenManus'})-[:WORKING_ON]->(t:Task {status: 'InProgress'})
RETURN t.name, t.startTime

// What have I learned today?
MATCH (l:Lesson)
WHERE l.timestamp > timestamp() - 86400000
RETURN l.name, l.timestamp

// What strategies work best?
MATCH (a:Action)-[:USED_STRATEGY]->(s:Strategy)
WHERE a.timestamp > timestamp() - 604800000
WITH s, count(a) as usage_count
MATCH (s)<-[:CAUSED_BY]-(f:Failure)
WITH s, usage_count, count(f) as failure_count
RETURN s.name, usage_count, failure_count, (usage_count - failure_count) as effectiveness
ORDER BY effectiveness DESC
```

### Knowledge Gap Tracking
```cypher
// Discovered unknown term during research
MATCH (t:Task {status: 'InProgress'})
MERGE (g:KnowledgeGap {topic: 'SSE protocol', source_drive: 'Curiosity', status: 'Pending Investigation', timestamp_discovered: timestamp(), priority: 7})
CREATE (g)-[:DISCOVERED_DURING]->(t)

// Investigate gap
CREATE (inv:Action {name: 'web_search', query: 'SSE protocol explained', timestamp: timestamp()})
MERGE (inv)-[:INVESTIGATES]->(g)
SET g.status = 'Under Investigation'

// Resolve gap
SET g.status = 'Resolved', g.resolved_at = timestamp()
CREATE (k:Knowledge {topic: 'SSE protocol', content: 'Server-Sent Events - one-way server push over HTTP', source: 'MDN docs', timestamp: timestamp()})
CREATE (k)-[:FILLS_GAP]->(g)
```

---

## Input Contract

### From User (via Frontend → /api/research/with_analysis)
```json
{
  "query": "Build an MCP server",
  "session_id": "research_123456789",
  "trace_id": "trace_abc123"
}
```

### From Learning Agent (Context)
```json
{
  "active_strategies": [
    {"name": "Check for disabled properties before clicking", "priority": 10},
    {"name": "Use specific technical terms in searches", "priority": 9}
  ],
  "recent_lessons": [
    "SERP parsing works best with top 5 results",
    "Vision analysis helps identify architecture diagrams"
  ],
  "knowledge_gaps": [
    {"topic": "MCP protocol", "priority": 8}
  ]
}
```

---

## Output Contract

### To Data Analyst Agent
```json
{
  "research_session_id": "research_abc123",
  "query": "Build an MCP server",
  "evidence_collected": [
    {
      "type": "page_content",
      "url": "https://modelcontextprotocol.io/docs",
      "title": "MCP Documentation",
      "markdown": "# Model Context Protocol...",
      "word_count": 1500,
      "screenshot": "/evidence/screenshot_001.png",
      "vision_summary": "Official documentation with code examples",
      "timestamp": 1700000000
    },
    {
      "type": "code_snippet",
      "language": "typescript",
      "content": "import { Server } from '@modelcontextprotocol/sdk'...",
      "source_url": "https://github.com/modelcontextprotocol/typescript-sdk",
      "context": "Basic MCP server setup"
    }
  ],
  "semantic_insights": [
    "MCP uses JSON-RPC 2.0 protocol",
    "Servers expose tools, prompts, and resources",
    "Transport can be stdio or SSE"
  ],
  "graph_facts": [
    "MCP servers require @modelcontextprotocol/sdk package",
    "TypeScript is the primary language for MCP development",
    "Claude Desktop integrates MCP servers via config file"
  ],
  "source_count": 12,
  "successful_sources": 10,
  "failed_sources": 2,
  "research_duration_seconds": 180
}
```

### To Learning Agent (Memory Updates)
```cypher
// Record successful research
MATCH (t:Task {name: 'Research MCP servers'})
SET t.status = 'Completed', t.endTime = timestamp()
CREATE (success:Success {evidence_count: 12, duration: 180, timestamp: timestamp()})
MERGE (success)-[:COMPLETED]->(t)

// Record new knowledge
CREATE (k:Knowledge {
  topic: 'MCP servers', 
  content: 'Model Context Protocol servers expose tools/prompts/resources via JSON-RPC',
  source: 'modelcontextprotocol.io',
  timestamp: timestamp()
})
MERGE (k)-[:DISCOVERED_IN]->(t)
```

---

## Performance Metrics

### Success Criteria
- ✅ Evidence collected: ≥ 10 sources
- ✅ Source diversity: ≥ 3 different domains
- ✅ Visual analysis: ≥ 5 screenshots analyzed
- ✅ Code examples: ≥ 2 working snippets
- ✅ Cross-verification: ≥ 80% consistency across sources
- ✅ Research duration: ≤ 5 minutes

### Failure Modes
- ❌ Duplicate searches (prevented by is_query_executed check)
- ❌ SERP parsing failures (fallback to manual extraction)
- ❌ Timeout errors (retry with exponential backoff)
- ❌ Vision API failures (degrade gracefully, use DOM only)
- ❌ Element not found (try alternative selection method)

### Learning Metrics
```cypher
// Track research effectiveness over time
MATCH (t:Task)-[:COMPLETED_BY]->(s:Success)
WHERE t.name CONTAINS 'Research'
WITH t, s, (s.evidence_count / t.duration) as efficiency
RETURN avg(efficiency) as avg_efficiency_per_second,
       count(t) as total_research_tasks,
       avg(s.evidence_count) as avg_evidence_collected
```

---

## Integration Points

### With Data Analyst Agent
```
Researcher → Data Analyst:
  - Research package (evidence + insights)
  - Evidence vector embeddings
  - Source credibility scores
```

### With Learning Agent
```
Researcher ↔ Learning Agent:
  - Write: Tasks, Actions, Failures, Lessons
  - Read: Active strategies, recent lessons, knowledge gaps
  - Query: Strategy effectiveness, pattern recognition
```

### With Builder Agent (Indirect)
```
Researcher → Data Analyst → Builder:
  - Technical specifications
  - Implementation examples
  - Dependency requirements
```

---

## Error Handling & Recovery

### Duplicate Search Prevention
```python
if is_query_executed(research_session_id, query):
    # Emit warning, suggest alternative action
    yield {"type": "warning", "message": "Search already executed. Exploring results..."}
    # Suggest: click_element, scroll_down, or go_to_url
```

### Failed Navigation Recovery
```python
try:
    result = await browser_service.go_to_url(url)
except TimeoutError:
    # Record failure
    await record_failure("Navigation timeout", action="go_to_url", url=url)
    # Try alternative source
    await try_next_search_result()
```

### Vision API Degradation
```python
if vision_api_error:
    logger.warning("Vision API unavailable, using DOM extraction only")
    # Continue research with structural data only
    markdown = await extract_with_crawl4ai(url)
```

---

## Future Enhancements

### Planned Improvements
1. **Multi-modal Reasoning**: Combine vision + DOM + LLM for deeper understanding
2. **Source Authority Scoring**: ML model to rank source credibility
3. **Automatic Citation**: Generate proper citations for evidence
4. **Collaborative Research**: Multiple research agents working in parallel
5. **Research Cache**: Reuse recent research for similar queries

### Learning Evolution
```cypher
// Track improvement over time
MATCH (agent:Agent {name: 'OpenManus'})-[:WORKING_ON]->(t:Task)
WHERE t.startTime > timestamp() - 2592000000  // Last 30 days
OPTIONAL MATCH (t)-[:COMPLETED_BY]->(s:Success)
OPTIONAL MATCH (t)<-[:PART_OF]-(f:Failure)
WITH date(datetime({epochMillis: t.startTime})) as research_date,
     count(s) as successes,
     count(f) as failures
RETURN research_date, successes, failures, (successes * 1.0 / (successes + failures)) as success_rate
ORDER BY research_date
```

---

## Status: PRODUCTION READY ✅

**Current Version:** 2.0  
**Last Updated:** 2025-01-20  
**Maintainer:** thedoc  
**Dependencies:** BrowserService, Crawl4AI, Sequential Thinking MCP, Neo4j Learning Agent
