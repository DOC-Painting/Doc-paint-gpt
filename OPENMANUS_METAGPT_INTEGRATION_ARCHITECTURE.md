# OpenManus + MetaGPT Integration Architecture
**Complete System Documentation**

**Date:** November 17, 2025  
**Status:** Planning Phase - Documentation First  
**Version:** 1.0

---

## 🎯 **Executive Summary**

This document maps the complete integration between OpenManus (research & planning) and MetaGPT (implementation), ensuring optimal use of specialized models and preventing overlapping functionality.

---

## 📊 **Current Model Configuration**

### **OpenManus Models** (`OpenManus/config/config.toml`)

| Purpose | Model | Provider | Location | Use Case |
|---------|-------|----------|----------|----------|
| **General LLM** | `deepseek-chat` | DeepSeek | API | General reasoning, research |
| **Vision** | `qwen3-vl:4b` | Ollama | Local | Browser screenshots, visual analysis |

### **MetaGPT Models** (`config/config2.yaml`)

| Purpose | Model | Provider | Location | Use Case | Notes |
|---------|-------|----------|----------|----------|-------|
| **General LLM** | `deepseek-chat` | DeepSeek | API | Fast reasoning, coordination | With UI toggle to deepseek-reasoner |
| **Reasoning LLM** | `deepseek-reasoner` | DeepSeek | API | **Complex reasoning, research** | Shows `<think>` blocks (keep for research) |
| **Code LLM** | `qwen3-coder:latest` | Ollama | Local (18 GB) | **Code generation, editing** | Specialized for code |
| **Terminal LLM** | `comanderanch/Linux-Buster:latest` | Ollama | Local (4.7 GB) | **Terminal commands** | Runs qwen2 under-hood, strip reasoning |
| **Vision LLM** | `qwen3-vl:4b` | Ollama | Local (3.3 GB) | Visual understanding, screenshots | Used for browser vision |
| **Embedding** | `nomic-embed-text:v1.5` | Ollama | Local (274 MB) | Vector embeddings (768D) | For tool catalog, memory |

### **Available Ollama Models (On-Hand)**

```bash
# Current local models:
qwen3-coder:latest                         18 GB     # Code generation
qwen3-vl:4b                                3.3 GB    # Vision
evox_agent:latest                          18 GB     # Alternative agent model
comanderanch/Linux-Buster:latest           4.7 GB    # Terminal (qwen2-based)
Gertner/SlavkoKernel_v3:latest             2.0 GB    # Alternative option
loading_ctf/ctf_solver_Elona-Pro:latest    3.3 GB    # CTF solver
gemma3:27b                                 17 GB     # Alternative LLM
gemma3:27b-it-qat                          18 GB     # Quantized variant
nomic-embed-text:v1.5                      274 MB    # Embeddings
```

**Model Router Strategy:**
- **Default:** `deepseek-chat` (fast, general tasks)
- **UI Toggle:** User can switch to `deepseek-reasoner` for "thinking mode" on-the-fly
- **Automatic:** Code tasks → `qwen3-coder`, Terminal → `Linux-Buster`, Vision → `qwen3-vl`

---

## 🏗️ **System Architecture**

### **Complete Workflow: Research → Spec → Approval → Build**

```
User Request
    ↓
┌──────────────────────────────────────────────┐
│ LOOP 1: Research & Data Analysis (OpenManus)│
│ Agent: Research Agent + Data Analyst         │
│ Neo4j Context: Loop1_Research                │
└──────────────────────────────────────────────┘
    ↓
Research Agent (deepseek-reasoner)
├─ Browser Research (browser-use + qwen3-vl:4b)
├─ Web Search (SERP + DOM extraction)
├─ Sequential Thinking (shown in UI sidebar)
└─ Screenshot Analysis (Rango hints overlay)
    ↓
Data Analyst Reviews Browser Information
├─ Performance metrics
├─ DOM structure analysis
├─ Visual validation results
├─ Best practices research
└─ Decision: Need more research? → Loop back
    ↓
Generate Spec Files (UI shows progress):
├─→ constitution.md (project context, values, constraints)
├─→ spec.md (detailed requirements, features)
├─→ plan.md (implementation strategy, phases)
├─→ tasks.md (granular task breakdown)
└─→ research.md (findings, recommendations, data)
    ↓
┌──────────────────────────────────────────────┐
│ HITL APPROVAL (Human-in-the-Loop)            │
│ UI: Spec Review Modal                        │
│ User Actions: Approve / Request Changes      │
└──────────────────────────────────────────────┘
    ↓
Approved Spec → MetaGPT

    ↓
┌──────────────────────────────────────────────┐
│ LOOP 2: Implementation (MetaGPT)             │
│ Agent: Engineer2 (Software Engineer + AI Dev)│
│ Neo4j Context: Loop2_Implementation          │
└──────────────────────────────────────────────┘
    ↓
MetaGPT Team (deepseek-chat orchestration)
├─ Product Manager: Reviews spec
├─ Architect: System design
├─ Engineer2: Code generation (qwen3-coder)
├─ Terminal: Commands (Linux-Buster)
└─ QA: Visual testing (qwen3-vl:4b)
    ↓
Research Callback (if needed)
    └─→ Back to Data Analyst for clarification
    ↓
Visual Testing Loop
├─ Screenshot capture
├─ qwen3-vl validates UI
└─ Pass? → Complete | Fail? → Fix & Retest
    ↓
Implementation Complete
```

---

## 🎨 **UI Display Requirements**

### **Research Phase (Loop 1) - UI Components**

#### **1. Spec Generation Progress Panel**

```typescript
// Real-time spec file generation display
interface SpecGenerationUI {
  files: {
    constitution: { status: 'pending' | 'generating' | 'complete', content: string },
    spec: { status: 'pending' | 'generating' | 'complete', content: string },
    plan: { status: 'pending' | 'generating' | 'complete', content: string },
    tasks: { status: 'pending' | 'generating' | 'complete', content: string },
    research: { status: 'pending' | 'generating' | 'complete', content: string }
  },
  currentlyGenerating: string | null
}
```

**UI Layout:**
```
┌─────────────────────────────────────────────┐
│ Spec Generation Progress                    │
├─────────────────────────────────────────────┤
│ ✅ constitution.md - Complete               │
│ ⏳ spec.md - Generating... (45% done)      │
│ ⏸️  plan.md - Pending                       │
│ ⏸️  tasks.md - Pending                      │
│ ⏸️  research.md - Pending                   │
├─────────────────────────────────────────────┤
│ [Preview Files] [Edit Before Approval]      │
└─────────────────────────────────────────────┘
```

#### **2. Data Analyst Insights Panel**

```typescript
interface DataAnalystInsights {
  browserMetrics: {
    performanceScore: number,
    loadTime: number,
    domComplexity: string
  },
  domAnalysis: {
    interactiveElements: number,
    accessibilityIssues: string[],
    structureQuality: string
  },
  visualAnalysis: {
    screenshots: string[],
    rangoHints: any[],
    visionSummary: string
  },
  recommendation: 'proceed' | 'more_research_needed',
  reasoning: string
}
```

**UI Layout:**
```
┌─────────────────────────────────────────────┐
│ 🔍 Data Analyst Insights                   │
├─────────────────────────────────────────────┤
│ Performance: ⭐⭐⭐⭐ (92/100)              │
│ Accessibility: ⚠️ 3 issues found           │
│ Structure: ✅ Well-organized                │
├─────────────────────────────────────────────┤
│ 📊 Browser Metrics:                         │
│   Load Time: 1.2s                           │
│   DOM Nodes: 247                            │
│   Interactive Elements: 12                  │
├─────────────────────────────────────────────┤
│ 💡 Recommendation:                          │
│ [Proceed to Spec] or [More Research]        │
└─────────────────────────────────────────────┘
```

#### **3. HITL Approval Modal**

```typescript
interface HITLApproval {
  specs: {
    constitution: string,
    spec: string,
    plan: string,
    tasks: string,
    research: string
  },
  dataAnalystReport: DataAnalystInsights,
  actions: {
    approve: () => void,
    requestChanges: (feedback: string) => void,
    editSpec: (file: string, newContent: string) => void
  }
}
```

**UI Layout:**
```
┌─────────────────────────────────────────────┐
│ 📋 Spec Review & Approval                   │
├─────────────────────────────────────────────┤
│ Tabs: [Constitution] [Spec] [Plan] [Tasks]  │
│                                             │
│ ╔═══════════════════════════════════════╗   │
│ ║ spec.md                                ║   │
│ ║                                        ║   │
│ ║ # Requirements                         ║   │
│ ║ - Feature 1: User authentication       ║   │
│ ║ - Feature 2: Dashboard UI             ║   │
│ ║ - Feature 3: Data visualization       ║   │
│ ║                                        ║   │
│ ╚═══════════════════════════════════════╝   │
├─────────────────────────────────────────────┤
│ 📊 Data Analyst Report:                     │
│ ✅ All technical requirements validated     │
│ ⚠️  Consider responsive design for mobile  │
├─────────────────────────────────────────────┤
│ [✅ Approve & Send to MetaGPT]              │
│ [✏️ Request Changes] [📝 Edit Inline]       │
└─────────────────────────────────────────────┘
```

### **Implementation Phase (Loop 2) - UI Components**

#### **4. MetaGPT Build Progress**

```typescript
interface MetaGPTProgress {
  phase: 'design' | 'build' | 'test' | 'complete',
  currentAgent: 'ProductManager' | 'Architect' | 'Engineer2' | 'QA',
  filesGenerated: string[],
  commandsExecuted: string[],
  visualTestResults: VisualTestResult[]
}
```

**UI Layout:**
```
┌─────────────────────────────────────────────┐
│ ⚙️ MetaGPT Implementation Progress          │
├─────────────────────────────────────────────┤
│ Phase: Build (Engineer2)                    │
│ Progress: ████████░░ 75%                    │
├─────────────────────────────────────────────┤
│ 📁 Files Created:                           │
│   ✅ src/App.tsx                            │
│   ✅ src/components/Dashboard.tsx           │
│   ⏳ src/api/auth.ts (generating...)        │
├─────────────────────────────────────────────┤
│ 💻 Terminal Output:                         │
│   $ npm install react react-dom             │
│   $ npm run build                           │
│   ✅ Build successful                       │
├─────────────────────────────────────────────┤
│ 🔍 Visual Tests: 2/3 passed                 │
│   ✅ Layout test                            │
│   ✅ Interactive elements                   │
│   ❌ Responsive design (fixing...)          │
└─────────────────────────────────────────────┘
```

---

## 🧠 **Data Analyst Agent (Loop 1)**

### **Purpose & Responsibilities**

**Role:** Analyze browser research results and provide technical validation before spec generation

**Key Functions:**

1. **Performance Analysis**
   - Evaluate page load times, resource usage
   - Identify optimization opportunities
   - Assess scalability concerns

2. **DOM Structure Analysis**
   - Parse HTML structure complexity
   - Validate semantic markup
   - Identify accessibility issues

3. **Visual Quality Assessment**
   - Analyze screenshots with qwen3-vl
   - Validate Rango hint coverage
   - Check responsive design patterns

4. **Research Loop Decision**
   - Determine if enough data collected
   - Identify knowledge gaps
   - Recommend additional research targets

### **Implementation**

```python
# In OpenManus/app/agent/data_analyst_agent.py

class DataAnalystAgent:
    """
    Analyzes browser research data and makes recommendations
    Tracked in Neo4j as Loop1_Research context
    """
    
    def __init__(self, graphiti_client: GraphitiClient):
        self.graphiti = graphiti_client
        self.llm = get_llm("deepseek-chat")  # Fast analysis
    
    async def analyze_research_results(
        self,
        browser_metrics: dict,
        screenshots: list,
        dom_data: dict,
        research_query: str
    ) -> DataAnalystInsights:
        """
        Comprehensive analysis of research phase results
        """
        # Store in Neo4j: Data Analyst activity
        await self.graphiti.run_cypher("""
            MATCH (t:Task {status: 'InProgress'})
            CREATE (da:Agent {
                name: 'DataAnalyst',
                loop: 'Loop1_Research',
                timestamp: timestamp()
            })
            CREATE (analysis:Analysis {
                query: $query,
                timestamp: timestamp()
            })
            MERGE (da)-[:PERFORMING]->(analysis)
            MERGE (analysis)-[:PART_OF]->(t)
        """, {"query": research_query})
        
        # 1. Analyze performance metrics
        perf_analysis = await self._analyze_performance(browser_metrics)
        
        # 2. Analyze DOM structure
        dom_analysis = await self._analyze_dom(dom_data)
        
        # 3. Analyze visual quality with qwen3-vl
        visual_analysis = await self._analyze_visual(screenshots)
        
        # 4. Make recommendation
        recommendation = await self._make_recommendation(
            perf_analysis, dom_analysis, visual_analysis
        )
        
        # Store decision in Neo4j
        await self.graphiti.run_cypher("""
            MATCH (analysis:Analysis {query: $query})
            SET analysis.recommendation = $rec,
                analysis.reasoning = $reasoning,
                analysis.confidence = $confidence
        """, {
            "query": research_query,
            "rec": recommendation["action"],
            "reasoning": recommendation["reasoning"],
            "confidence": recommendation["confidence"]
        })
        
        return {
            "browser_metrics": perf_analysis,
            "dom_analysis": dom_analysis,
            "visual_analysis": visual_analysis,
            "recommendation": recommendation["action"],
            "reasoning": recommendation["reasoning"],
            "confidence": recommendation["confidence"]
        }
    
    async def _make_recommendation(
        self,
        perf: dict,
        dom: dict,
        visual: dict
    ) -> dict:
        """
        Decide: proceed to spec generation or do more research?
        """
        prompt = f"""
        Research Phase Analysis:
        
        Performance: {perf}
        DOM Structure: {dom}
        Visual Quality: {visual}
        
        Should we:
        A) Proceed to spec generation (enough data collected)
        B) Do more research (knowledge gaps exist)
        
        Provide:
        1. Recommendation (A or B)
        2. Reasoning
        3. If B, what specific research is needed?
        4. Confidence score (0-100)
        """
        
        result = await self.llm.ask(prompt)
        
        return {
            "action": "proceed" if "A)" in result else "more_research",
            "reasoning": result,
            "confidence": self._extract_confidence(result)
        }
```

### **UI Integration**

```python
# In OpenManus/app/api/research_endpoints.py

@router.post("/api/research/with_analysis")
async def research_with_data_analyst(request: ResearchRequest):
    """
    Complete research loop with Data Analyst validation
    """
    async def stream_progress():
        # Phase 1: Research
        yield sse_event("phase", {"phase": "research", "status": "starting"})
        
        research_results = await research_agent.execute_research_query(
            request.query
        )
        
        yield sse_event("research_complete", research_results)
        
        # Phase 2: Data Analyst Review
        yield sse_event("phase", {"phase": "analysis", "status": "starting"})
        
        analyst_insights = await data_analyst.analyze_research_results(
            browser_metrics=research_results["metrics"],
            screenshots=research_results["screenshots"],
            dom_data=research_results["dom"],
            research_query=request.query
        )
        
        yield sse_event("analyst_insights", analyst_insights)
        
        # Phase 3: Decision Point
        if analyst_insights["recommendation"] == "more_research":
            yield sse_event("needs_more_research", {
                "reasoning": analyst_insights["reasoning"],
                "suggested_queries": analyst_insights.get("suggested_queries", [])
            })
            return
        
        # Phase 4: Spec Generation
        yield sse_event("phase", {"phase": "spec_generation", "status": "starting"})
        
        # Generate each spec file
        for spec_file in ["constitution", "spec", "plan", "tasks", "research"]:
            yield sse_event("generating_spec", {"file": f"{spec_file}.md"})
            
            content = await generate_spec_file(
                file_type=spec_file,
                research_data=research_results,
                analyst_insights=analyst_insights
            )
            
            yield sse_event("spec_complete", {
                "file": f"{spec_file}.md",
                "content": content
            })
        
        # Phase 5: HITL Approval
        yield sse_event("awaiting_approval", {
            "specs": all_spec_files,
            "analyst_report": analyst_insights
        })
    
    return EventSourceResponse(stream_progress())
```

---

## 📊 **Neo4j + Graphiti: Dual Loop Tracking**

### **Loop 1: Research & Data Analysis**

**Neo4j Context:** `Loop1_Research`

```cypher
# Track Research Agent activities
CREATE (loop1:Loop {
    name: 'Loop1_Research',
    agents: ['ResearchAgent', 'DataAnalyst'],
    startTime: timestamp()
})

# Research Agent actions
CREATE (ra:Agent {name: 'ResearchAgent', loop: 'Loop1_Research'})
CREATE (action:Action {
    type: 'web_search',
    query: 'React best practices',
    timestamp: timestamp()
})
MERGE (ra)-[:EXECUTED]->(action)
MERGE (action)-[:PART_OF]->(loop1)

# Data Analyst decision
CREATE (da:Agent {name: 'DataAnalyst', loop: 'Loop1_Research'})
CREATE (decision:Decision {
    recommendation: 'proceed',
    confidence: 0.92,
    reasoning: 'Sufficient data collected',
    timestamp: timestamp()
})
MERGE (da)-[:MADE]->(decision)
MERGE (decision)-[:PART_OF]->(loop1)
```

### **Loop 2: Implementation (Engineer2)**

**Neo4j Context:** `Loop2_Implementation`

```cypher
# Track MetaGPT Engineer2 activities
CREATE (loop2:Loop {
    name: 'Loop2_Implementation',
    agents: ['Engineer2', 'QA'],
    startTime: timestamp()
})

# Engineer2 code generation
CREATE (eng:Agent {
    name: 'Engineer2',
    role: 'Software Engineer + AI Dev',
    loop: 'Loop2_Implementation'
})
CREATE (codeGen:Action {
    type: 'generate_code',
    file: 'src/App.tsx',
    model: 'qwen3-coder',
    timestamp: timestamp()
})
MERGE (eng)-[:EXECUTED]->(codeGen)
MERGE (codeGen)-[:PART_OF]->(loop2)

# Visual test results
CREATE (qa:Agent {name: 'QA', loop: 'Loop2_Implementation'})
CREATE (test:VisualTest {
    component: 'Dashboard',
    passed: true,
    screenshot: '/workspace/screenshots/test_123.png',
    timestamp: timestamp()
})
MERGE (qa)-[:EXECUTED]->(test)
MERGE (test)-[:PART_OF]->(loop2)
```

### **Cross-Loop Learning**

```cypher
# Link loops for temporal learning
MATCH (loop1:Loop {name: 'Loop1_Research'})
MATCH (loop2:Loop {name: 'Loop2_Implementation'})
CREATE (loop1)-[:INFORMED]->(loop2)

# Learn from failures across loops
MATCH (f:Failure)-[:PART_OF]->(loop2)
CREATE (lesson:Lesson {
    description: 'UI component failed visual test',
    context: 'responsive design',
    timestamp: timestamp()
})
MERGE (f)-[:LEARNED_FROM]->(lesson)

# Apply lesson to future Loop1 research
MATCH (lesson:Lesson {context: 'responsive design'})
MATCH (da:Agent {name: 'DataAnalyst'})
CREATE (strategy:Strategy {
    description: 'Research responsive design patterns before spec',
    informed_by_lesson: true
})
MERGE (lesson)-[:INFORMED]->(strategy)
MERGE (da)-[:HAS_STRATEGY]->(strategy)
```

### **Self-Awareness Queries**

```python
# What did I learn in Loop1 that helped Loop2?
async def query_cross_loop_learnings():
    result = await graphiti.run_cypher("""
        MATCH (loop1:Loop {name: 'Loop1_Research'})-[:INFORMED]->(loop2:Loop)
        MATCH (da:Agent {loop: 'Loop1_Research'})-[:MADE]->(decision:Decision)
        MATCH (eng:Agent {loop: 'Loop2_Implementation'})-[:EXECUTED]->(action:Action)
        RETURN decision.reasoning as research_insight,
               action.type as implementation_action,
               duration.between(loop1.startTime, loop2.startTime) as time_between
    """)
    return result

# What mistakes did Engineer2 make that Data Analyst should catch next time?
async def query_prevention_strategies():
    result = await graphiti.run_cypher("""
        MATCH (f:Failure)-[:PART_OF]->(:Loop {name: 'Loop2_Implementation'})
        MATCH (f)-[:LEARNED_FROM]->(lesson:Lesson)
        MATCH (lesson)-[:INFORMED]->(strategy:Strategy)
        MATCH (da:Agent {name: 'DataAnalyst'})-[:HAS_STRATEGY]->(strategy)
        RETURN f.reason as failure_reason,
               lesson.description as learned_lesson,
               strategy.description as prevention_strategy
    """)
    return result
```

---

## 🔄 **Complete Integration Flow
└─→ DataAnalyst (data tasks)
    ↓
Engineer2 Execution:
├─→ Terminal Commands (comanderanch/Linux-Buster)
│   └─→ Via OpenManus /api/terminal
│       └─→ Persistent bash in Docker /workspace
├─→ Code Writing (qwen3-coder:latest)
│   └─→ Uses MetaGPT's Advanced Editor
│       └─→ Pre-edit linting
│       └─→ Syntax validation
│       └─→ Saves to Docker /workspace
└─→ Research Callback
    └─→ Signals OpenManus when needs info
        └─→ OpenManus does targeted research
        └─→ Returns findings to MetaGPT
    ↓
Streaming Progress to OpenManus UI
```

---

## 🔄 **Existing Integration Points**

### **Already Implemented:**

#### **1. Spec Execution API** (`OpenManus/app/api/spec_execution_api.py`)
```python
POST /api/execute-specs
```
**Status:** ⚠️ Partially Implemented
- ✅ Accepts spec files (constitution, spec, plan, tasks)
- ✅ SSE streaming setup
- ❌ **TODO:** Actual MetaGPT integration (line 98-103)
- ❌ **TODO:** Status tracking
- ❌ **TODO:** Pause/Resume/Cancel

**Current Gaps:**
```python
# Line 98-103: Placeholder agents
agents = {
    'manus': None,  # Would be actual Manus agent
    'coding': None   # Would be actual coding agent
}
```

#### **2. MetaGPT Chat Endpoints** (`OpenManus/app/api/metagpt_chat_endpoints.py`)
```python
GET  /api/metagpt/design-stream  # Design phase only
GET  /api/metagpt/full-stream    # Complete workflow
POST /api/metagpt/design         # Structured design
POST /api/metagpt/full           # Structured full workflow
GET  /api/metagpt/sessions       # List sessions
POST /api/metagpt/approve        # HITL approvals
```
**Status:** ✅ Fully Implemented
- Uses `metagpt_openmanus_wrapper.py`
- However: Uses old terminology (PRD/ARD instead of spec)
- However: Not using specialized models (terminal_llm, code_llm)

---

## ⚙️ **Model Usage Mapping**

### **What Should Use Which Model:**

| Task | Current | Should Use | Why |
|------|---------|------------|-----|
| **Research** | deepseek-chat ✅ | deepseek-chat | Fast, efficient reasoning |
| **Vision Analysis** | qwen3-vl:4b ✅ | qwen3-vl:4b | Browser screenshots |
| **Terminal Commands** | ❌ None | `comanderanch/Linux-Buster` | Specialized for Linux commands |
| **Code Generation** | deepseek-chat ❌ | `qwen3-coder:latest` | Specialized for code |
| **Code Editing** | deepseek-chat ❌ | `qwen3-coder:latest` | Better code understanding |
| **Team Orchestration** | deepseek-chat ✅ | deepseek-chat | Meta-level reasoning |

---

## 🔧 **Integration Components Needed**

### **1. Terminal Bridge** ⭐⭐⭐⭐⭐

**Purpose:** MetaGPT uses OpenManus terminal API with specialized model

**Implementation:**
```python
# In metagpt_tool_bridge.py
async def execute_terminal_command(command: str):
    """
    MetaGPT → OpenManus Terminal
    Uses comanderanch/Linux-Buster model
    """
    async with aiohttp.ClientSession() as session:
        response = await session.post(
            "http://localhost:8002/api/terminal",
            json={
                "command": command,
                "model_override": "comanderanch/Linux-Buster"  # Specialized model
            }
        )
        return await response.json()
```

**OpenManus Terminal API Enhancement:**
```python
# In OpenManus/app/api/terminal_api.py
@router.post("/api/terminal")
async def execute_terminal_command(
    command: str,
    model_override: Optional[str] = None  # Allow model override
):
    """
    Execute command using specialized terminal model
    """
    # Use model_override if provided, else default
    model = model_override or config.terminal_llm.model
    # Execute in persistent bash with specialized model
```

### **2. Code Editor Bridge** ⭐⭐⭐⭐⭐

**Purpose:** MetaGPT uses its advanced editor with code-specialized model

**Implementation:**
```python
# MetaGPT Engineer uses its own editor
from metagpt.tools.libs.editor import Editor
from metagpt.tools.libs.linter import Linter

# Configure editor for /workspace
editor = Editor(root="/workspace")
linter = Linter(root="/workspace")

# Edit with pre-validation
result = editor.edit_file(
    path="/workspace/src/app.py",
    old_str="def hello():\n    pass",
    new_str="def hello():\n    return 'Hello World'",
    llm_model="qwen3-coder:latest"  # Specialized code model
)
```

**Benefits:**
- ✅ Pre-edit syntax validation (prevents broken code)
- ✅ Indentation checking
- ✅ Line number verification
- ✅ Detailed error messages
- ✅ Uses specialized code model

### **3. Research Callback System** ⭐⭐⭐⭐

**Purpose:** MetaGPT signals when it needs more information

**OpenManus Callback Endpoint:**
```python
# In OpenManus/app/api/metagpt_chat_endpoints.py
@router.post("/api/metagpt/request-research")
async def metagpt_research_callback(request: dict):
    """
    MetaGPT requests additional research
    
    Args:
        query: What to research
        context: Why it's needed
        session_id: MetaGPT session
    """
    from app.agent.research_agent import ResearchAgent
    
    research_agent = ResearchAgent()
    result = await research_agent.execute_research_query(
        query=request["query"],
        session_id=request["session_id"]
    )
    
    return {
        "success": True,
        "research_findings": result,
        "timestamp": datetime.now().isoformat()
    }
```

**MetaGPT Action:**
```python
# In metagpt_tool_bridge.py
class RequestResearchAction(Action):
    """MetaGPT action to request research from OpenManus"""
    
    async def run(self, query: str, context: str):
        async with aiohttp.ClientSession() as session:
            response = await session.post(
                "http://localhost:8002/api/metagpt/request-research",
                json={
                    "query": query,
                    "context": context,
                    "session_id": self.session_id
                }
            )
            result = await response.json()
            return result["research_findings"]
```

### **4. Spec Format Standardization** ⭐⭐⭐⭐

**Current Issue:** Mixed terminology (PRD/ARD vs spec)

**Standardized Spec Format:**
```json
{
  "meta": {
    "version": "1.0",
    "created_at": "2025-11-17T20:00:00Z",
    "project_name": "todo_app",
    "session_id": "spec_12345"
  },
  
  "constitution": {
    "project_context": "...",
    "constraints": [...],
    "preferences": {...}
  },
  
  "spec": {
    "description": "Simple todo app...",
    "requirements": [...],
    "success_criteria": [...]
  },
  
  "plan": {
    "phases": [...],
    "milestones": [...],
    "architecture": {...}
  },
  
  "tasks": {
    "task_list": [...],
    "dependencies": {...},
    "estimates": {...}
  },
  
  "research": {
    "findings": [...],
    "tech_stack": [...],
    "best_practices": [...]
  }
}
```

---

## ⚠️ **Overlaps & Conflicts to Fix**

### **Overlap 1: Dual Spec Execution**

**Problem:**
- `spec_execution_api.py` has placeholder MetaGPT integration
- `metagpt_chat_endpoints.py` has working integration
- **Which one to use?**

**Resolution:**
```
spec_execution_api.py → Production execution endpoint
    ↓
Calls metagpt_openmanus_wrapper.py
    ↓
Which uses MetaGPT Team with specialized models
```

**Action:** Update `spec_execution_api.py` line 98-103:
```python
# BEFORE (placeholder):
agents = {
    'manus': None,
    'coding': None
}

# AFTER (use wrapper):
from metagpt_openmanus_wrapper import get_wrapper
wrapper = get_wrapper()
# Wrapper handles all agent orchestration with specialized models
```

### **Overlap 2: Terminal Command Execution**

**Problem:**
- OpenManus has persistent bash terminal (good!)
- MetaGPT has advanced terminal tool
- Need to use OpenManus bash but MetaGPT's command intelligence

**Resolution:**
1. Keep OpenManus persistent bash (already working great!)
2. MetaGPT sends commands via API
3. Use `comanderanch/Linux-Buster` model for command generation
4. Execute in OpenManus persistent bash

### **Overlap 3: Code Editing**

**Problem:**
- OpenManus has basic `StrReplaceEditor`
- MetaGPT has advanced editor with linting
- Which to use?

**Resolution:**
Use **both strategically**:
- OpenManus keeps `StrReplaceEditor` for simple edits
- MetaGPT uses its advanced editor for complex code generation
- Both save to same `/workspace` volume

---

## 🧠 **Self-Awareness & Learning System**

### **Graphiti Integration (Neo4j Knowledge Graph)**

OpenManus has a sophisticated self-awareness system using Graphiti + Neo4j:

**Files:**
- `/home/thedoc/metagpt/OpenManus/app/memory/cypher_training_examples.json` - Cypher query templates for self-awareness
- `/home/thedoc/metagpt/OpenManus/app/memory/graphiti_integration.py` - Neo4j adapter

**Self-Awareness Capabilities:**
- **Task Tracking:** System knows what task it's currently working on
- **Meeting Context:** Tracks interactions with user (thedoc)
- **Core Purpose:** Remembers its obligation to assist
- **Sequential Thinking Plans:** Stores step-by-step reasoning
- **Action History:** Tracks every action taken with context
- **Failure Analysis:** Records what failed and why
- **Learning Loop:** Failures → Lessons → Strategies (closed-loop learning)
- **Knowledge Gaps:** Explicitly models what it doesn't know

**Example Cypher Patterns:**
```cypher
# Current task context
MATCH (t:Task {status: 'InProgress'}) RETURN t

# What have I learned from failures?
MATCH (f:Failure)-[:LEARNED_FROM]->(lesson:Lesson)
RETURN lesson.description

# What strategies do I have for this type of problem?
MATCH (s:Strategy)-[:INFORMED_BY]->(lesson:Lesson)
WHERE lesson.context CONTAINS 'browser automation'
RETURN s
```

**Integration with MetaGPT:**
- MetaGPT actions can query Neo4j for past learnings
- Build phase can check: "Have I solved this before?"
- Failures are automatically stored with full context
- Next iteration learns from previous attempts

---

## 📊 **Tool Catalog & Vector Storage**

### **Current System** (`/home/thedoc/metagpt/OpenManus/app/memory/tool_catalog.py`)

- **20+ tools** defined with full schemas
- **768D embeddings** via `nomic-embed-text:v1.5`
- **In-memory search** (basic text matching)

### **TODO: Performance Speedups** ⚠️

#### **1. Qdrant Vector Database** (High Priority)
```python
# Replace in-memory search with Qdrant
client.recreate_collection(
    collection_name="openmanus_tools",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
    hnsw_config=HnswConfig(m=16, ef_construct=100)
)
```

**Benefits:**
- ⚡ Fast semantic tool search
- 🔍 Better tool discovery
- 📊 Similarity scoring
- 💾 Persistent storage

#### **2. Redis Cache Layer** (Medium Priority)
```python
# Cache frequently used tools and embeddings
redis_client.setex(
    f"tool:{tool_name}",
    3600,  # 1 hour TTL
    json.dumps(tool_schema)
)
```

**Benefits:**
- ⚡ Sub-millisecond tool lookup
- 💰 Reduced embedding API calls
- 🔄 Shared cache across agents

#### **3. Vector-Applied Tool Registry** (Medium Priority)

Store tool catalog in Qdrant with semantic search:
```python
# Query: "I need to click a button on a webpage"
results = qdrant_client.search(
    collection_name="openmanus_tools",
    query_vector=embed("click button webpage"),
    limit=5
)
# Returns: browser_use, click_element, browser automation tools
```

---

## 🧹 **System Maintenance TODOs**

### **Screenshot Cleanup** ⚠️

**Problem:** `/home/thedoc/metagpt/OpenManus/workspace/screenshots` accumulates over time

**TODO:**
```python
# Implement automatic cleanup
async def cleanup_old_screenshots():
    """
    Delete screenshots older than 7 days
    Keep last 100 screenshots per session
    Archive important screenshots to S3/storage
    """
    screenshot_dir = Path("/workspace/screenshots")
    cutoff_time = datetime.now() - timedelta(days=7)
    
    for screenshot in screenshot_dir.glob("*.png"):
        if screenshot.stat().st_mtime < cutoff_time.timestamp():
            screenshot.unlink()
```

**Trigger:** Run daily via cron or after each session

---

## 🧪 **Reasoning Output Handling (TODO: Testing)**

### **Models That Show Reasoning:**

| Model | Reasoning Format | Action |
|-------|-----------------|---------|
| `deepseek-reasoner` | `<think>...</think>` blocks | **KEEP** - Show in sequential thinking sidebar |
| `comanderanch/Linux-Buster` | Verbose thought process | **STRIP** - Extract only command |
| `qwen3-coder` | None | N/A |
| `deepseek-chat` | None | N/A |

### **Implementation:**

```python
def strip_reasoning_tags(text: str) -> str:
    """
    Remove reasoning blocks from model output
    
    Handles:
    - <think>...</think> tags (deepseek-reasoner)
    - Reasoning patterns from Linux-Buster
    - Extract actual commands/code
    """
    import re
    
    # Remove <think> tags
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    
    # Remove reasoning markers
    text = re.sub(r'(?:Let me think|First,|Step \d+:).*?\n', '', text)
    
    # Extract code blocks if present
    if '```' in text:
        match = re.search(r'```(?:bash|sh|python)?\n(.*?)\n```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
    
    return text.strip()
```

**TODO: Test with all models and edge cases**

---

## 📚 **MetaGPT Prompting Strategies (TODO: Inspect)**

### **Research Needed:**

1. **MetaGPT Prompt Engineering:**
   - How does MetaGPT structure prompts for Engineer2?
   - What system prompts does it use for code generation?
   - How does it handle tool calling?

2. **deepseek-reasoner Optimization:**
   - What prompt patterns work best for complex reasoning?
   - How to balance reasoning depth vs. speed?
   - When to use reasoner vs. chat?

3. **Integration Points:**
   - Where to inject OpenManus context into MetaGPT prompts?
   - How to pass research findings to MetaGPT efficiently?
   - Best practices for multi-agent prompt chaining?

**Action:** Review MetaGPT's `metagpt/prompts/` directory for proven patterns

---

## 🔍 **Vision-Based Testing Integration**

### **Leveraging Existing Research Agent Vision Infrastructure**

OpenManus **already has** vision analysis infrastructure from the research agent:
- ✅ Screenshot capture system (`/workspace/screenshots`)
- ✅ `qwen3-vl:4b` integration for visual analysis
- ✅ Rango-style overlay with interactive element hints
- ✅ Vision → DOM correlation pipeline
- ✅ Browser service with vision capabilities

**Key Files (Already Exist):**
- `OpenManus/app/browser_service.py` - Screenshot capture, vision analysis
- `OpenManus/app/api/visual_grounding.py` - Vision API endpoints
- `OpenManus/app/agent/research_agent.py` - Vision-aware research flow

### **MetaGPT Testing Integration Strategy**

#### **1. UI Component Visual Validation**

```python
# MetaGPT Engineer2 builds component → Automatic visual test

class VisualTestAction(Action):
    """
    MetaGPT action for visual testing
    Leverages existing OpenManus vision infrastructure
    """
    
    async def run(self, component_path: str, test_criteria: dict):
        """
        Test UI component visually using qwen3-vl:4b
        
        Uses existing:
        - OpenManus browser service (screenshot capture)
        - Visual grounding API (qwen3-vl analysis)
        - Research agent vision pipeline
        """
        # Start component preview
        preview_url = await self.start_preview(component_path)
        
        # Use OpenManus browser service (already has vision)
        result = await self.call_openmanus_api(
            "/api/browser/analyze_visual",
            {
                "url": preview_url,
                "test_criteria": test_criteria,
                "capture_screenshot": True,
                "use_vision_model": "qwen3-vl:4b"
            }
        )
        
        return {
            "passed": result["meets_criteria"],
            "visual_analysis": result["vision_analysis"],
            "screenshot_path": result["screenshot"],
            "issues_found": result["issues"]
        }
```

**Test Criteria Examples:**
```json
{
  "layout": "Check responsive design, proper spacing, alignment",
  "accessibility": "Verify contrast ratios, text size, ARIA labels",
  "visual_hierarchy": "Confirm proper heading structure, CTA prominence",
  "brand_consistency": "Match color palette, typography, style guide",
  "interactive_elements": "Validate buttons, forms, hover states visible"
}
```

#### **2. Before/After Comparison Testing**

```python
async def compare_spec_vs_generated(spec: dict, generated_url: str):
    """
    Compare mockup from spec with generated implementation
    Uses existing vision pipeline
    """
    # Get mockup from spec (if provided)
    mockup_image = spec.get("ui_mockup_path")
    
    # Capture generated UI
    generated_screenshot = await browser_service.screenshot(generated_url)
    
    # Use OpenManus vision comparison (already exists in research agent)
    comparison = await vision_api.compare_images(
        image1=mockup_image,
        image2=generated_screenshot,
        prompt="""
        Compare these UIs. Assess:
        1. Layout similarity (%)
        2. Component placement accuracy
        3. Visual hierarchy match
        4. Color/styling fidelity
        5. Notable differences
        
        Provide match score and improvement suggestions.
        """,
        model="qwen3-vl:4b"
    )
    
    return {
        "match_score": comparison["match_percentage"],
        "layout_issues": comparison["layout_differences"],
        "styling_issues": comparison["styling_differences"],
        "recommendations": comparison["improvements"]
    }
```

#### **3. Interactive Element Detection (Rango Overlay)**

**Leverage existing Rango-style overlay system:**

```python
async def test_interactive_elements(url: str, expected_interactions: list):
    """
    Use existing Rango overlay to validate interactive elements
    """
    # OpenManus already injects Rango hints on elements
    browser_state = await browser_service.get_state_with_overlay(url)
    
    # Vision model sees numbered hints on screenshot
    vision_result = await qwen3_vl.analyze(
        screenshot=browser_state["screenshot"],
        rango_hints=browser_state["rango_hints"],  # Structured hint metadata
        prompt=f"""
        Expected interactive elements: {expected_interactions}
        
        Verify:
        1. All expected elements are present (check hint numbers)
        2. Elements are visually clickable (buttons, links clearly visible)
        3. Element positions match design
        4. Hint numbering covers all interactions
        
        Use the Rango hint numbers to reference specific elements.
        """
    )
    
    return vision_result
```

**Rango Hints Structure (Already Implemented):**
```json
{
  "hints": [
    {"index": 0, "type": "button", "text": "Submit", "coordinates": [100, 200]},
    {"index": 1, "type": "link", "text": "Learn More", "coordinates": [300, 400]},
    {"index": 2, "type": "input", "placeholder": "Email", "coordinates": [150, 250]}
  ]
}
```

#### **4. E2E Visual Test Suite**

```python
async def run_visual_e2e_tests(app_url: str, test_scenarios: list):
    """
    Full E2E testing with vision validation at each step
    """
    test_results = []
    
    for scenario in test_scenarios:
        # Navigate to page
        await browser_service.navigate(app_url + scenario["route"])
        
        # Perform actions using existing browser tools
        for action in scenario["actions"]:
            await browser_service.execute_action(action)
        
        # Visual checkpoint using research agent's vision pipeline
        checkpoint_result = await research_agent.visual_checkpoint(
            expected_state=scenario["expected_visual_state"],
            screenshot_path=await browser_service.screenshot(),
            validation_prompt=scenario["validation_criteria"]
        )
        
        test_results.append({
            "scenario": scenario["name"],
            "passed": checkpoint_result["passed"],
            "visual_issues": checkpoint_result["issues"],
            "screenshot": checkpoint_result["screenshot_path"]
        })
    
    return test_results
```

### **Integration with MetaGPT Build Phase**

```python
# In metagpt_openmanus_wrapper.py

async def execute_with_visual_testing(spec: dict):
    """
    MetaGPT builds → Automatic visual testing → Report
    """
    # 1. MetaGPT design + build phase
    build_result = await metagpt_team.execute(spec)
    
    # 2. Extract test scenarios from spec
    visual_tests = spec.get("visual_test_scenarios", [])
    
    # 3. Start built application
    app_url = await start_application(build_result["output_path"])
    
    # 4. Run visual tests using existing infrastructure
    test_results = await run_visual_e2e_tests(app_url, visual_tests)
    
    # 5. If tests fail, MetaGPT can fix
    if any(not result["passed"] for result in test_results):
        # Research callback: "How to fix these visual issues?"
        fixes = await request_research_from_openmanus(
            query=f"Visual issues found: {test_results}",
            context="Need UI fixes"
        )
        
        # MetaGPT Engineer2 applies fixes
        await metagpt_engineer.apply_fixes(fixes)
        
        # Retest
        test_results = await run_visual_e2e_tests(app_url, visual_tests)
    
    return {
        "build_result": build_result,
        "visual_test_results": test_results,
        "all_tests_passed": all(r["passed"] for r in test_results)
    }
```

### **Spec Format with Visual Tests**

```json
{
  "project_name": "todo_app",
  "spec": {
    "description": "Simple todo app with drag-and-drop",
    "ui_mockup_path": "/workspace/mockups/todo_app_design.png"
  },
  "visual_test_scenarios": [
    {
      "name": "Homepage Layout",
      "route": "/",
      "expected_visual_state": "Todo list centered, add button prominent, clean design",
      "validation_criteria": "Verify layout matches mockup, proper spacing, responsive"
    },
    {
      "name": "Add Todo Interaction",
      "route": "/",
      "actions": [
        {"type": "click", "target": "add_button"},
        {"type": "input", "target": "todo_input", "text": "Test task"}
      ],
      "expected_visual_state": "Modal appears, input focused, save button visible",
      "validation_criteria": "Modal centered, proper styling, all elements accessible"
    },
    {
      "name": "Drag and Drop",
      "route": "/",
      "actions": [
        {"type": "drag", "from": "todo_1", "to": "completed_section"}
      ],
      "expected_visual_state": "Todo moves smoothly, visual feedback during drag",
      "validation_criteria": "Smooth animation, drop zone highlighted, todo relocated"
    }
  ]
}
```

### **Automatic Screenshot Annotation**

```python
async def annotate_test_failures(test_results: list):
    """
    Use vision model to annotate screenshots with issue markers
    """
    for result in test_results:
        if not result["passed"]:
            # Use qwen3-vl to identify problem areas
            annotated = await qwen3_vl.analyze(
                screenshot=result["screenshot"],
                prompt=f"""
                Issues found: {result['visual_issues']}
                
                Mark problem areas on the image:
                - Red boxes around broken layouts
                - Yellow highlights for styling issues
                - Green checkmarks for correct elements
                
                Provide coordinates for each annotation.
                """
            )
            
            # Draw annotations on screenshot
            result["annotated_screenshot"] = await draw_annotations(
                result["screenshot"],
                annotated["annotations"]
            )
```

### **Vision Testing Dashboard**

Stream visual test results to OpenManus UI:

```python
async def stream_visual_tests(session_id: str):
    """
    SSE stream of visual test progress
    """
    async for event in run_visual_tests():
        yield json.dumps({
            "type": "visual_test_progress",
            "session_id": session_id,
            "test_name": event["test_name"],
            "screenshot": event["screenshot_base64"],
            "status": event["status"],  # "running", "passed", "failed"
            "analysis": event["vision_analysis"],
            "issues": event["issues_found"]
        })
```

**UI Display:**
- Live screenshot feed (like research agent)
- Vision analysis sidebar (like sequential thinking)
- Pass/Fail indicators on each test
- Annotated screenshots showing issues

### **Benefits of This Integration**

1. **Reuses Existing Infrastructure:**
   - ✅ Browser service with screenshot capture
   - ✅ qwen3-vl:4b already integrated
   - ✅ Rango overlay for element detection
   - ✅ Vision API endpoints operational

2. **Automatic Quality Assurance:**
   - ✅ Every MetaGPT build gets visual testing
   - ✅ Catch UI issues before user sees them
   - ✅ Validate against mockups/designs
   - ✅ Test interactive behavior visually

3. **Self-Healing Workflow:**
   - ✅ MetaGPT builds → Tests fail → Research callback → Fix → Retest
   - ✅ Learning loop: Store visual test failures in Neo4j
   - ✅ Future builds learn from past UI mistakes

4. **Comprehensive Coverage:**
   - ✅ Layout validation
   - ✅ Responsive design checks
   - ✅ Accessibility verification
   - ✅ Interactive element detection
   - ✅ Before/After comparisons

### **TODO: Implementation Checklist**

- [ ] Add `VisualTestAction` to MetaGPT actions
- [ ] Create visual test runner in wrapper
- [ ] Integrate with existing browser service vision API
- [ ] Add visual test scenarios to spec format
- [ ] Create annotated screenshot generator
- [ ] Stream visual test results to UI
- [ ] Store visual test results in Neo4j (learning)
- [ ] Test full workflow: Build → Test → Fix → Retest

---

## 📋 **Implementation Roadmap**

### **Phase 1: Model Configuration** (30 min)
- [ ] Update `metagpt_openmanus_wrapper.py` to use specialized models
- [ ] Configure MetaGPT to use `code_llm` for Engineer2
- [ ] Configure MetaGPT to use `terminal_llm` for commands
- [ ] Test model routing

### **Phase 2: Terminal Bridge** (1 hour)
- [ ] Add model override to OpenManus `/api/terminal`
- [ ] Update `metagpt_tool_bridge.py` terminal execution
- [ ] Configure MetaGPT to use `comanderanch/Linux-Buster`
- [ ] Test commands with specialized model

### **Phase 3: Code Editor Integration** (1-2 hours)
- [ ] Extract MetaGPT's editor to OpenManus
  - Copy `metagpt/tools/libs/editor.py` → `OpenManus/app/tool/validated_editor.py`
  - Copy `metagpt/tools/libs/linter.py` → `OpenManus/app/utils/linter.py`
- [ ] Install dependencies (`grep-ast`, `tree-sitter-languages`, `tiktoken`)
- [ ] Configure editor to use `qwen3-coder:latest`
- [ ] Test code editing with linting

### **Phase 4: Research Callback** (30 min)
- [ ] Add `/api/metagpt/request-research` endpoint
- [ ] Create `RequestResearchAction` in MetaGPT
- [ ] Test bidirectional research flow

### **Phase 5: Spec Execution Unification** (1 hour)
- [ ] Update `spec_execution_api.py` to use wrapper
- [ ] Standardize spec format (remove PRD/ARD terminology)
- [ ] Wire everything together
- [ ] End-to-end test

### **Phase 6: UI Integration** (1 hour)
- [ ] Update OpenManus UI to show MetaGPT progress
- [ ] Display code being written in real-time
- [ ] Show terminal commands as they execute
- [ ] Test complete user flow

---

## 🎯 **Success Criteria**

### **Must Have:**
- ✅ OpenManus creates spec using deepseek-chat
- ✅ MetaGPT receives spec and executes
- ✅ Terminal commands use `comanderanch/Linux-Buster`
- ✅ Code editing uses `qwen3-coder:latest`
- ✅ All work happens in `/workspace` (persistent)
- ✅ MetaGPT can request research from OpenManus
- ✅ UI shows real-time progress

### **Should Have:**
- ✅ Pre-edit code linting (prevents bugs)
- ✅ Approval gates between phases
- ✅ Pause/Resume/Cancel execution
- ✅ Export workspace as zip

### **Nice to Have:**
- ⭕ Cost tracking per session
- ⭕ Auto-commit to Git
- ⭕ PR creation automation

---

## 🔐 **Configuration Summary**

### **Minimal Required Changes:**

**1. MetaGPT Config** (`config/config2.yaml`)
```yaml
# Already configured correctly! ✅
code_llm:
  model: qwen3-coder:latest
terminal_llm:
  model: comanderanch/Linux-Buster:latest
```

**2. OpenManus Terminal API**
Add model override parameter ✅

**3. MetaGPT Wrapper**
Use specialized models for different tasks ✅

---

## 📊 **Data Flow Diagram**

```
┌─────────────────────────────────────────────────────────┐
│                        USER                             │
└──────────────────────┬──────────────────────────────────┘
                       │ "Build a todo app"
                       ↓
┌─────────────────────────────────────────────────────────┐
│               OPENMANUS (Research Phase)                │
│  Model: deepseek-chat + qwen3-vl:4b                    │
├─────────────────────────────────────────────────────────┤
│  1. Research Agent                                      │
│  2. Browser + Vision Analysis                           │
│  3. Sequential Thinking                                 │
│  4. Generate Spec Files:                                │
│     - constitution.md                                    │
│     - spec.md                                            │
│     - plan.md                                            │
│     - tasks.md                                           │
└──────────────────────┬──────────────────────────────────┘
                       │ HITL Approval
                       ↓
┌─────────────────────────────────────────────────────────┐
│           METAGPT (Implementation Phase)                │
│  Orchestration: deepseek-chat                           │
│  Terminal: comanderanch/Linux-Buster                    │
│  Code: qwen3-coder:latest                               │
├─────────────────────────────────────────────────────────┤
│  Team:                                                   │
│  ├─ ProductManager (validates spec)                     │
│  ├─ Architect (system design)                           │
│  └─ Engineer2 (implementation)                          │
│      ├─ Terminal Commands → OpenManus API               │
│      │   ↓ /api/terminal (comanderanch/Linux-Buster)   │
│      │   ↓ Persistent Bash in Docker /workspace        │
│      │                                                   │
│      ├─ Code Writing → MetaGPT Editor                   │
│      │   ↓ Uses qwen3-coder:latest                     │
│      │   ↓ Pre-edit linting                            │
│      │   ↓ Saves to Docker /workspace                  │
│      │                                                   │
│      └─ Need Info? → Research Callback                  │
│          ↓ Signal OpenManus                             │
│          ↓ OpenManus does research                      │
│          ↓ Returns findings                             │
└──────────────────────┬──────────────────────────────────┘
                       │ Streaming Progress
                       ↓
┌─────────────────────────────────────────────────────────┐
│              OPENMANUS UI (Display)                     │
│  - Shows MetaGPT progress                               │
│  - Displays code being written                          │
│  - Shows terminal commands                              │
│  - Real-time updates via SSE                            │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 **Next Steps**

1. **Review this documentation** ← You are here
2. **Approve architecture** (User approval needed)
3. **Begin Phase 1** (Model configuration)
4. **Iterative implementation** (Phase by phase)
5. **Test each phase** before moving forward
6. **Full integration test** at the end

---

## 📝 **Summary: Complete System**

### **Current State:**
- ✅ **Integration exists** (wrapper, bridge, endpoints)
- ✅ **Specialized models configured** (5 models for different tasks)
- ✅ **Persistent workspace** (/workspace volume)
- ✅ **Self-awareness system** (Neo4j + Graphiti)
- ✅ **Tool catalog** (20+ tools with 768D embeddings)
- ⚠️ **Not using specialized models yet** (all using deepseek-chat)
- ⚠️ **Tool catalog in-memory** (needs Qdrant upgrade)

### **Integration Path:**

```
OpenManus Research (deepseek-reasoner)
    ↓
Generate Spec
    ↓
MetaGPT Team (deepseek-chat orchestration)
    ├─ Engineer2 writes code (qwen3-coder)
    ├─ Terminal commands (Linux-Buster) 
    └─ Research callback (back to OpenManus)
    ↓
All work in /workspace (persistent!)
    ↓
Stream to UI (real-time updates)
```

### **Key TODOs Before Production:**

1. **High Priority:**
   - [ ] Wire specialized models (qwen3-coder, Linux-Buster)
   - [ ] Strip reasoning from terminal commands
   - [ ] Test MetaGPT editor integration
   - [ ] Implement research callback

2. **Medium Priority:**
   - [ ] Add Qdrant for tool catalog
   - [ ] Redis caching layer
   - [ ] UI model router (chat ↔ reasoner toggle)
   - [ ] Screenshot cleanup automation

3. **Research/Optimization:**
   - [ ] Review MetaGPT prompting strategies
   - [ ] Optimize deepseek-reasoner usage
   - [ ] Test self-awareness integration

### **Alternative Models Available:**

Consider testing these for specialized tasks:
- `evox_agent:latest` (18 GB) - Alternative agent
- `gemma3:27b` (17 GB) - Alternative LLM
- `ctf_solver_Elona-Pro` (3.3 GB) - Security tasks
- `SlavkoKernel_v3` (2.0 GB) - Lightweight option

---

**Document Status:** ✅ Complete  
**Ready for Review:** YES  
**Ready for Implementation:** Pending approval  
**Last Updated:** November 17, 2025 9:23 PM

