# Comprehensive OpenManus + MetaGPT System Architecture

```mermaid
flowchart TD
    %% ==================== USER INTERFACE LAYER ====================
    subgraph UI ["🎀 User Interface Layer"]
        UI1["ChatView.jsx<br/>React Chat Interface"]
        UI2["PromptInput.jsx<br/>Message Input Component"]
        UI3["MessageList.jsx<br/>Chat History Display"]
        UI4["ApprovalModal.jsx<br/>Human-in-the-Loop"]
        UI5["BrowserTab.jsx<br/>Browser View Panel"]
        UI6["TerminalTab.jsx<br/>Terminal Access"]
        UI7["ChatModeSwitcher.jsx<br/>Mode Selection"]
        
        UI1 --> UI2
        UI2 --> UI3
        UI3 --> UI4
        UI3 --> UI5
        UI3 --> UI6
        UI1 --> UI7
    end
    
    %% ==================== API GATEWAY LAYER ====================
    subgraph API ["🔴 API Gateway Layer"]
        API1["api_server.py<br/>Main FastAPI Server"]
        API2["simple_research_chat.py<br/>Enhanced Research Endpoint"]
        API3["research_chat.py<br/>SSE Research Stream"]
        API4["browser_proxy.py<br/>Browser API Proxy"]
        API5["browser_use_api.py<br/>Browser Tool API"]
        API6["browser_state.py<br/>Browser State Management"]
        API7["sequential_thinking_api.py<br/>Thinking Process API"]
        API8["system_prompt.py<br/>Dynamic Prompt System"]
        API9["chat_router.py<br/>Chat Endpoint Router"]
        API10["terminal_api.py<br/>Terminal Operations"]
        API11["code_api.py<br/>Code Execution API"]
        API12["visual_grounding.py<br/>Screenshot Analysis"]
        API13["web_chromedev_tools.py<br/>DevTools Integration"]
        API14["browser_session_manager.py<br/>Session Management"]
        API15["browser_memory_neo4j.py<br/>Browser Memory"]
        API16["browser_state.py<br/>State Synchronization"]
        
        API1 --> API2
        API1 --> API3
        API1 --> API4
        API1 --> API5
        API1 --> API6
        API1 --> API7
        API1 --> API8
        API1 --> API9
        API1 --> API10
        API1 --> API11
        API1 --> API12
        API1 --> API13
        API1 --> API14
        API1 --> API15
        API1 --> API16
    end
    
    %% ==================== AGENT ORCHESTRATION LAYER ====================
    subgraph AGENTS ["🔵 Agent Orchestration Layer"]
        subgraph RESEARCH ["Enhanced Research Agents"]
            RA1["research_agent.py<br/>Comprehensive Research Handler"]
            RA2["comprehensive_research_agent.py<br/>Advanced Research Orchestrator"]
            RA3["sequential_thinking_wrapper.py<br/>External Thinking Process"]
        end
        
        subgraph SPECIALIZED ["Specialized Agents"]
            SA1["manus.py<br/>General Purpose Agent"]
            SA2["browser.py<br/>Browser Automation Agent"]
            SA3["data_analysis.py<br/>Data Analysis Specialist"]
            SA4["sandbox_agent.py<br/>Sandbox Execution Agent"]
            SA5["mcp_agent.py<br/>MCP Integration Agent"]
            SA6["react_agent.py<br/>ReAct Reasoning Agent"]
            SA7["swe_agent<br/>Software Engineering Agent"]
        end
        
        subgraph METAGPT ["MetaGPT Team Coordination"]
            MG1["software_company.py<br/>Team Orchestrator"]
            MG2["team.py<br/>Team Management"]
            MG3["roles/ PM, Architect, Engineer<br/>Specialized Role Agents"]
            MG4["metagpt_openmanus_wrapper.py<br/>Wrapper Integration"]
            MG5["metagpt_tool_bridge.py<br/>Tool Bridging"]
        end
        
        RA1 --> RA2
        RA2 --> RA3
        RA1 --> SA1
        RA1 --> SA2
        RA1 --> SA3
        RA1 --> SA4
        RA1 --> SA5
        RA1 --> SA6
        RA1 --> SA7
        RA1 --> MG1
        MG1 --> MG2
        MG2 --> MG3
        MG2 --> MG4
        MG4 --> MG5
    end
    
    %% ==================== BROWSER AUTOMATION LAYER ====================
    subgraph BROWSER ["🟠 Browser Automation Layer"]
        subgraph BROWSER_CORE ["Browser Core Services"]
            BC1["browser_service.py<br/>Browser Manager Service"]
            BC2["BrowserUseTool<br/>Playwright + Chromium Bridge"]
            BC3["BrowserContextHelper<br/>State Management"]
            BC4["load_browser_use_tools.py<br/>Tool Loading"]
        end
        
        subgraph BROWSER_PROXY ["Browser Proxy & State"]
            BP1["Browser State Stream<br/>Real-time State Updates"]
            BP2["VNC WebSocket Proxy<br/>Visual Browser Interface"]
            BP3["Chrome DevTools Protocol<br/>Low-level Browser Control"]
            BP4["Screenshot Manager<br/>Visual Analysis Service"]
            BP5["Browser Session Manager<br/>Session Persistence"]
        end
        
        subgraph BROWSER_TOOLS ["Browser Tools"]
            BT1["Web Search<br/>Multi-engine Search"]
            BT2["Crawl4AI<br/>Content Extraction"]
            BT3["Element Interaction<br/>Click, Type, Scroll"]
            BT4["Form Automation<br/>Form Filling & Submission"]
            BT5["Tab Management<br/>Multi-tab Operations"]
            BT6["JavaScript Execution<br/>Custom JS Runner"]
        end
        
        BC1 --> BC2
        BC2 --> BC3
        BC3 --> BC4
        BC1 --> BP1
        BP1 --> BP2
        BP1 --> BP3
        BP1 --> BP4
        BP1 --> BP5
        BC2 --> BT1
        BC2 --> BT2
        BC2 --> BT3
        BC2 --> BT4
        BC2 --> BT5
        BC2 --> BT6
    end
    
    %% ==================== TOOL ECOSYSTEM ====================
    subgraph TOOLS ["🟤 Tool Ecosystem"]
        subgraph CORE_TOOLS ["Core Tool Collection"]
            CT1["PythonExecute<br/>Code Execution Engine"]
            CT2["StrReplaceEditor<br/>File Operations"]
            CT3["AskHuman<br/>Human Interaction"]
            CT4["Terminate<br/>Process Control"]
            CT5["BashTool<br/>Terminal Commands"]
        end
        
        subgraph SPECIALIZED_TOOLS ["Specialized Tools"]
            ST1["BrowserUseTool<br/>Browser Automation"]
            ST2["WebSearch<br/>Search Engine Integration"]
            ST3["MCPClientTool<br/>External MCP Servers"]
            ST4["ChartVisualization<br/>Data Visualization"]
            ST5["CodeAnalysis<br/>Static Code Analysis"]
            ST6["VisualGrounding<br/>Image Understanding"]
        end
        
        subgraph MCP_TOOLS ["MCP Integration Tools"]
            MT1["Sequential Thinking MCP<br/>External Reasoning"]
            MT2["Memory MCP<br/>External Memory Systems"]
            MT3["Custom MCP Servers<br/>Third-party Integrations"]
        end
        
        CT1 --> CT2
        CT2 --> CT3
        CT3 --> CT4
        CT1 --> CT5
        CT1 --> ST1
        ST1 --> ST2
        ST2 --> ST3
        ST3 --> ST4
        ST4 --> ST5
        ST5 --> ST6
        CT3 --> MT1
        MT1 --> MT2
        MT2 --> MT3
    end
    
    %% ==================== MEMORY & KNOWLEDGE SYSTEMS ====================
    subgraph MEMORY ["⚫ Memory & Knowledge Systems"]
        subgraph PERSISTENT ["Persistent Memory"]
            PM1["Neo4j Browser Memory<br/>Graph Database Storage"]
            PM2["Qdrant Vector Store<br/>Tool Recommendation Index"]
            PM3["Lessons Memory<br/>Learned Patterns"]
            PM4["Tool Catalog<br/>Static Tool Reference"]
            PM5["Experience Pool<br/>MetaGPT Learning"]
        end
        
        subgraph SESSION ["Session Memory"]
            SM1["Research Session Data<br/>Current Research Context"]
            SM2["Browser State Memory<br/>Current Page State"]
            SM3["Tool Performance Metrics<br/>Usage Analytics"]
            SM4["Conversation History<br/>Chat Session Data"]
        end
        
        subgraph LEARNING ["Learning Systems"]
            LS1["Pattern Recognition<br/>Research Method Optimization"]
            LS2["Tool Selection Learning<br/>Automated Tool Choice"]
            LS3["Success Rate Tracking<br/>Performance Analytics"]
            LS4["Cross-session Learning<br/>Knowledge Transfer"]
        end
        
        PM1 --> PM2
        PM2 --> PM3
        PM3 --> PM4
        PM4 --> PM5
        SM1 --> SM2
        SM2 --> SM3
        SM3 --> SM4
        LS1 --> LS2
        LS2 --> LS3
        LS3 --> LS4
    end
    
    %% ==================== PLANNING & REASONING ====================
    subgraph REASONING ["🧠 Planning & Reasoning"]
        subgraph SEQUENTIAL ["Sequential Thinking"]
            SEQ1["Multi-step Reasoning<br/>Complex Problem Solving"]
            SEQ2["Plan Decomposition<br/>Task Breakdown"]
            SEQ3["Step Validation<br/>Progress Checking"]
            SEQ4["Adaptive Planning<br/>Dynamic Strategy Adjustment"]
        end
        
        subgraph STRATEGY ["Strategic Planning"]
            STR1["Research Methodology<br/>Systematic Approach"]
            STR2["Tool Selection Strategy<br/>Optimal Tool Choice"]
            STR3["Resource Allocation<br/>Computational Planning"]
            STR4["Quality Assurance<br/>Result Validation"]
        end
        
        subgraph DECISION ["Decision Making"]
            DEC1["Research Type Detection<br/>Automatic Classification"]
            DEC2["Handoff Decision Point<br/>Build/Research Split"]
            DEC3["Tool Effectiveness Analysis<br/>Performance Evaluation"]
            DEC4["Learning Opportunity Detection<br/>Knowledge Capture"]
        end
        
        SEQ1 --> SEQ2
        SEQ2 --> SEQ3
        SEQ3 --> SEQ4
        STR1 --> STR2
        STR2 --> STR3
        STR3 --> STR4
        DEC1 --> DEC2
        DEC2 --> DEC3
        DEC3 --> DEC4
    end
    
    %% ==================== RESEARCH WORKFLOWS ====================
    subgraph WORKFLOWS ["🔵 Research Workflows"]
        subgraph WEB_RESEARCH ["Web Research Workflow"]
            WR1["Search Strategy<br/>Multi-engine Approach"]
            WR2["Content Extraction<br/>Structured Data Harvest"]
            WR3["Visual Analysis<br/>Screenshot Understanding"]
            WR4["Source Validation<br/>Credibility Assessment"]
        end
        
        subgraph CODE_RESEARCH ["Code Research Workflow"]
            CR1["Documentation Analysis<br/>API Research"]
            CR2["Example Extraction<br/>Usage Patterns"]
            CR3["Best Practices Identification<br/>Quality Standards"]
            CR4["Implementation Planning<br/>Development Strategy"]
        end
        
        subgraph DATA_RESEARCH ["Data Research Workflow"]
            DR1["Data Source Discovery<br/>Information Gathering"]
            DR2["Statistical Analysis<br/>Pattern Recognition"]
            DR3["Visualization Creation<br/>Insight Presentation"]
            DR4["Hypothesis Generation<br/>Research Questions"]
        end
        
        subgraph BUILD_HANDOFF ["Build Handoff Workflow"]
            BH1["Requirements Compilation<br/>Research Summary"]
            BH2["Technical Specifications<br/>Implementation Details"]
            BH3["MetaGPT Team Assembly<br/>Role Assignment"]
            BH4["Progress Monitoring<br/>Build Tracking"]
        end
        
        WR1 --> WR2
        WR2 --> WR3
        WR3 --> WR4
        CR1 --> CR2
        CR2 --> CR3
        CR3 --> CR4
        DR1 --> DR2
        DR2 --> DR3
        DR3 --> DR4
        BH1 --> BH2
        BH2 --> BH3
        BH3 --> BH4
    end
    
    %% ==================== CONFIGURATION & SETTINGS ====================
    subgraph CONFIG ["⚙️ Configuration & Settings"]
        CFG1["config/config2.yaml<br/>Main Configuration"]
        CFG2["config_mirror.py<br/>Configuration Synchronization"]
        CFG3["metagpt/configs/<br/>MetaGPT Settings"]
        CFG4[".env Environment<br/>Environment Variables"]
        CFG5["vault.example.yaml<br/>Security Configuration"]
        
        CFG1 --> CFG2
        CFG2 --> CFG3
        CFG3 --> CFG4
        CFG4 --> CFG5
    end
    
    %% ==================== EXTERNAL INTEGRATIONS ====================
    subgraph EXTERNAL ["🌐 External Integrations"]
        EXT1["OpenAI GPT Models<br/>LLM Services"]
        EXT2["Qwen3-VL Vision<br/>Image Understanding"]
        EXT3["Nomic Embeddings<br/>Vector Representations"]
        EXT4["DeepSeek Models<br/>Reasoning Services"]
        EXT5["Docker Services<br/>Containerized Components"]
        EXT6["Neo4j Database<br/>Graph Database"]
        EXT7["Qdrant Vector DB<br/>Vector Storage"]
        
        EXT1 --> EXT2
        EXT2 --> EXT3
        EXT3 --> EXT4
        EXT4 --> EXT5
        EXT5 --> EXT6
        EXT6 --> EXT7
    end
    
    %% ==================== MAIN FLOW CONNECTIONS ====================
    
    %% UI to API Flow
    UI1 --> API1
    UI2 --> API2
    UI3 --> API3
    UI5 --> API5
    UI6 --> API10
    
    %% API to Agent Flow
    API2 --> RA1
    API3 --> RA1
    API4 --> SA2
    API5 --> SA2
    API7 --> RA3
    
    %% Agent to Browser Flow
    RA1 --> BC1
    SA2 --> BC1
    MG1 --> BC1
    
    %% Agent to Tool Flow
    RA1 --> CT1
    RA1 --> CT2
    RA1 --> CT3
    RA1 --> CT4
    RA1 --> CT5
    RA1 --> ST1
    RA1 --> ST2
    RA1 --> ST3
    RA1 --> ST4
    RA1 --> ST5
    RA1 --> ST6
    
    %% Agent to Memory Flow
    RA1 --> PM1
    RA1 --> PM2
    RA1 --> PM3
    RA1 --> PM4
    RA1 --> PM5
    RA1 --> SM1
    RA1 --> SM2
    RA1 --> SM3
    RA1 --> SM4
    
    %% Agent to Reasoning Flow
    RA1 --> SEQ1
    RA1 --> STR1
    RA1 --> DEC1
    
    %% Workflow Orchestration
    RA1 --> WR1
    RA1 --> CR1
    RA1 --> DR1
    RA1 --> BH1
    
    %% Learning Loop
    DEC4 --> LS1
    LS1 --> LS2
    LS2 --> LS3
    LS3 --> LS4
    LS4 --> PM3
    LS4 --> SM3
    
    %% Build Handoff
    BH4 --> MG1
    MG1 --> MG2
    MG2 --> MG3
    
    %% Configuration Dependencies
    CFG1 --> API1
    CFG2 --> API1
    CFG3 --> MG1
    CFG4 --> API1
    CFG5 --> API1
    
    %% External Service Dependencies
    EXT1 --> API1
    EXT2 --> API12
    EXT3 --> PM2
    EXT4 --> API1
    EXT5 --> API1
    EXT6 --> PM1
    EXT7 --> PM2
    
    %% ==================== COLOR LEGEND ====================
    classDef interface fill:#ffb3ba,stroke:#ff6b9d,stroke-width:3px
    classDef api fill:#ffdfba,stroke:#ff9f43,stroke-width:3px
    classDef agent fill:#bae1ff,stroke:#4834d4,stroke-width:3px
    classDef browser fill:#ffb3e6,stroke:#be2edd,stroke-width:3px
    classDef tool fill:#c7ceea,stroke:#686de0,stroke-width:3px
    classDef memory fill:#f8c291,stroke:#e58e26,stroke-width:3px
    classDef reasoning fill:#c8e6c9,stroke:#2ecc71,stroke-width:3px
    classDef workflow fill:#dcedc8,stroke:#26de81,stroke-width:3px
    classDef config fill:#f4ecf7,stroke:#8e44ad,stroke-width:3px
    classDef external fill:#e8f4fd,stroke:#3498db,stroke-width:3px
    
    %% Apply Classifications
    class UI,UI1,UI2,UI3,UI4,UI5,UI6,UI7 interface
    class API,API1,API2,API3,API4,API5,API6,API7,API8,API9,API10,API11,API12,API13,API14,API15,API16 api
    class AGENTS,RA1,RA2,RA3,SA1,SA2,SA3,SA4,SA5,SA6,SA7,MG1,MG2,MG3,MG4,MG5 agent
    class BROWSER,BC1,BC2,BC3,BC4,BP1,BP2,BP3,BP4,BP5,BT1,BT2,BT3,BT4,BT5,BT6 browser
    class TOOLS,CT1,CT2,CT3,CT4,CT5,ST1,ST2,ST3,ST4,ST5,ST6,MT1,MT2,MT3 tool
    class MEMORY,PM1,PM2,PM3,PM4,PM5,SM1,SM2,SM3,SM4,LS1,LS2,LS3,LS4 memory
    class REASONING,SEQ1,SEQ2,SEQ3,SEQ4,STR1,STR2,STR3,STR4,DEC1,DEC2,DEC3,DEC4 reasoning
    class WORKFLOWS,WR1,WR2,WR3,WR4,CR1,CR2,CR3,CR4,DR1,DR2,DR3,DR4,BH1,BH2,BH3,BH4 workflow
    class CONFIG,CFG1,CFG2,CFG3,CFG4,CFG5 config
    class EXTERNAL,EXT1,EXT2,EXT3,EXT4,EXT5,EXT6,EXT7 external
```

## System Flow Summary
## The Relay Race Architecture: Human-Approved Handoff Pattern (verified Nov 2025)

The complete system implements a **Relay Race** pattern where autonomous agents pass a "baton" through a human approval gate before execution. This architecture eliminates hallucination risk through file-based truth grounding and explicit human-in-the-loop (HITL) validation.

### The Three Runners

**Runner 1: Research Loop (Data Gathering)**
- **Agent**: `ManusEnhancedResearchAgent` + `DataAnalystAgent`
- **Endpoint**: `/api/research/with_analysis` (SSE streaming)
- **File**: `app/api/research_with_analyst.py`
- **Output**: 5 markdown specification files (the "baton")
- **Storage**: Docker volume at `/workspace/session_{session_id}/`

**The Handoff Zone: Human-in-the-Loop Approval**
- **UI Component**: `ApprovalModal.jsx` (5 individual file buttons)
- **File**: `manus_ui_frontend/src/components/ApprovalModal.jsx`
- **User Actions**: View, edit, approve, or reject specs
- **Critical Feature**: Constitution.md contains secrets (WiFi credentials, API keys) - user must validate

**Runner 2: Implementation Loop (Code Building)**
- **Agent**: MetaGPT `Engineer2` with constitution injection
- **Endpoint**: `/api/execute-specs` (SSE streaming)
- **File**: `app/api/spec_execution_api.py`
- **Wrapper**: `metagpt_openmanus_wrapper.py`
- **Execution**: Reads specs from disk, injects constitution into system prompt, builds code

### The Baton: Five Specification Files

Written to: `/workspace/session_{session_id}/`
- `constitution.md` - Project principles, secrets, guardrails
- `spec.md` - Feature specifications and user stories
- `plan.md` - Technical implementation plan
- `tasks.md` - Actionable task breakdown
- `research.md` - Research findings and evidence

### Exact Implementation: The Handoff Code

**Step 1: Research Agent Writes Specs to Disk**
```python
# File: app/api/research_with_analyst.py:355-370
workspace_dir = Path("/workspace")
session_dir = workspace_dir / f"session_{session_id}"
session_dir.mkdir(parents=True, exist_ok=True)

for file_name, content in spec_files.items():
    file_path = session_dir / f"{file_name}.md"
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)  # WRITES TO DISK (Source of Truth)
```

**Step 2: User Clicks Build - Handoff Triggered**
```typescript
// File: useOpenManus.ts:427-437
const response = await fetch('/api/execute-specs', {
  method: 'POST',
  body: JSON.stringify({
    session_id: state.sessionId,  // Links Loop1 to Loop2
    constitution_md: state.editedSpec.constitution_md,
    spec_md: state.editedSpec.spec_md,
    plan_md: state.editedSpec.plan_md,
    tasks_md: state.editedSpec.tasks_md
  })
});
```

**Step 3: MetaGPT Wrapper Injects Constitution**
```python
# File: metagpt_openmanus_wrapper.py:561-592
engineer_system_prompt = f"""You are an expert software engineer.

# PROJECT CONSTITUTION (MUST FOLLOW)
{constitution}

# APPROVED SPECIFICATIONS
{spec}
"""
ctx.system_prompt = engineer_system_prompt
engineer = Engineer2(context=ctx)
```

### Critical Architecture Principles

**1. Controller-Renderer Decoupling (Anti-Hallucination)**
- **LLM Role**: Decide WHAT to do (logic, planning)
- **Backend Role**: Execute actions on disk (source of truth)
- **Frontend Role**: Read and display reality (from disk)
- **Result**: UI can never show hallucinated code because it only reads from filesystem

**2. File-Based Truth Grounding**
```
User asks: "Show me server.py"
UI fetches: GET /api/fs/read?path=/workspace/session_123/server.py
Backend reads: Actual bytes from Docker volume
Monaco displays: REAL file content (not LLM memory)
```

**3. Router Registration (Critical for Handoff)**
```python
# File: app/api_server.py:71-73
from app.api.research_with_analyst import router as research_analyst_router
app.include_router(research_analyst_router, tags=["research-analyst"])

# File: app/api_server.py:110-112
from app.api.spec_execution_api import router as spec_execution_router
app.include_router(spec_execution_router, tags=["spec-execution"])
```


### 🔄 Primary User Journey
1. **User Interaction** → Chat UI components send requests
2. **API Gateway** → FastAPI routes handle different endpoints
3. **Agent Orchestration** → Research agents coordinate specialized agents
4. **Browser Automation** → Browser service handles web interactions
5. **Tool Execution** → Appropriate tools are selected and executed
6. **Memory Processing** → Results stored and learned from
7. **Reasoning & Planning** → Next steps determined through reasoning
8. **Response Generation** → Comprehensive results returned to user

### 🎯 Key Integration Points

- **Enhanced Research Agent** acts as the central orchestrator
- **Browser Manager** provides comprehensive web automation
- **Tool Ecosystem** offers 15+ specialized tools
- **Memory Systems** enable continuous learning
- **MetaGPT Integration** enables seamless build handoff
- **Sequential Thinking** handles complex reasoning tasks

### 🚀 Advanced Capabilities

- **Holistic Integration**: All components work together seamlessly
- **Cross-System Learning**: Memory systems share insights across sessions
- **Dynamic Tool Selection**: AI-powered tool recommendation
- **Visual Understanding**: Screenshot analysis with qwen3-vl
- **Multi-Modal Research**: Text, image, and code analysis
- **Build Handoff**: Seamless transition from research to development

This comprehensive architecture represents a fully integrated, intelligent research and development system with advanced automation, learning, and coordination capabilities.