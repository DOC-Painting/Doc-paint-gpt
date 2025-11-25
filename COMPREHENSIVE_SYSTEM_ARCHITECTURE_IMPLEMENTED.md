# Comprehensive OpenManus + MetaGPT System Architecture - Implementation Status

## High-Level Architecture Overview

![Three-Loop System Architecture](/home/thedoc/Pictures/programimage.png)

### The Complete System: Three Interconnected Loops

🟢 **Research Loop (Left - GREEN)**

- OpenManus performs web research, SERP parsing, DOM extraction
- Browser automation with Rango hints overlay
- Vision analysis (qwen3-vl) for screenshot understanding
- **Feeds into →** Data Analyst & Insights Engine

🟣 **Data Analyst & Insights Engine (CENTER - PURPLE)**

- Synthesizes research data into structured specifications
- Generates 5 spec files (constitution.md, spec.md, plan.md, tasks.md, research.md)
- **Human-in-the-Loop approval gate** (HITL)
- Strategy evolution and lesson learning
- **Feeds into →** Terminal/Coder Loop

🟠 **Terminal/Coder Loop (Right - ORANGE)**

- MetaGPT reads approved specs
- Executes terminal commands in Docker sandbox
- Writes code files visible in VNC editor
- Outputs to `/workspace` directory

⭐ **Safe Improvement Loop (Top - BLUE)**

- Monitors execution results across all loops
- Learns from successes and failures
- Informs both Research and Coder strategies
- Stores lessons in Neo4j knowledge graph

---

## Realistic Implementation Status (Nov 2025)

```mermaid
graph TD
    %% Core Brain - The Central Intelligence
    subgraph "🧠 Data Analyst Core (The Brain)"
        direction TB
        Analyst[Data Analyst Agent<br/>🔄 PARTIAL]
        Graphiti[(Neo4j/Graphiti Memory<br/>✅ IMPLEMENTED)]
        
        Analyst <-->|Cypher Queries| Graphiti
        Analyst -->|Generate 5 Files| Specs[Spec Files<br/>constitution.md, spec.md, etc.<br/>🔄 PARTIAL]
    end

    %% Loop 1 - Gathering Information
    subgraph "🔍 Loop 1: Research (The Scout) - ✅ IMPLEMENTED"
        direction TB
        Specs -.->|Requirements| ResearchAgent[Research Agent<br/>✅ WORKING]
        ResearchAgent -->|browser-use| Browser[Browser Service<br/>+ Rango Hints<br/>✅ WORKING]
        
        Browser -->|Raw HTML| Extract[Manual Extraction<br/>⚠️ No Lens Factory Yet]
        Extract -->|Research Data| Evidence[Structured Evidence<br/>✅ WORKING]
    end

    %% Loop 2 - Building Software  
    subgraph "🛠️ Loop 2: Coding (The Builder) - 🔄 PARTIAL"
        direction TB
        Specs -.->|tasks.md| MetaGPT[MetaGPT<br/>✅ Just Installed!]
        MetaGPT -->|Write Code| FileSystem[/workspace/<br/>Docker Volume<br/>✅ WORKING]
        FileSystem -->|Execute| Terminal[Terminal Service<br/>⚠️ Not Connected Yet]
        
        Terminal -->|Errors| SelfHeal{Learning Loop<br/>✅ Graphiti Ready}
        SelfHeal -->|Store Lesson| Graphiti
        SelfHeal -->|Update Strategy| MetaGPT
    end

    %% The Infinity Flows (Connections)
    Evidence -->|Feed Research| Analyst
    Terminal -.->|Failure → Lesson → Strategy| Graphiti
    
    %% Styling
    classDef implemented fill:#2a2,stroke:#fff,stroke-width:2px;
    classDef partial fill:#fa2,stroke:#fff,stroke-width:2px;
    classDef planned fill:#888,stroke:#fff,stroke-width:1px,stroke-dasharray: 5 5;
    
    class Graphiti,ResearchAgent,Browser,Evidence,FileSystem,SelfHeal implemented;
    class MetaGPT,Terminal,Analyst,Specs partial;
    class Extract planned;
```

### Implementation Status Summary

**✅ FULLY IMPLEMENTED:**

- Neo4j/Graphiti memory with Task/Plan/Strategy/Lesson lifecycle
- Research Agent with browser-use automation
- Rango hints overlay for element labeling
- Docker workspace with persistent volumes
- Learning loop foundation (CuriosityController + cypher patterns)

**🔄 PARTIALLY IMPLEMENTED:**

- Data Analyst spec generation (needs testing/refinement)
- MetaGPT installation (installed but not wired to execution flow)
- Terminal service (exists but not connected to MetaGPT)
- Spec file generation (5 files template exists, needs validation)

**⚠️ NOT YET IMPLEMENTED:**

- Lens Factory (intelligent web scraping patterns)
- MetaGPT ↔ Terminal integration
- Strategy → MetaGPT feedback loop
- Automated lesson synthesis from execution failures

**🎯 IMMEDIATE NEXT STEPS:**

1. Test research → spec generation flow
2. Identify gaps in spec quality
3. Wire MetaGPT to terminal execution
4. Connect failure tracking to learning loop

---

## Detailed Implementation Diagram

```mermaid
flowchart TD
    %% ==================== USER INTERFACE LAYER ====================
    subgraph UI ["🎀 User Interface Layer - ✅ IMPLEMENTED"]
        UI1["ChatView.jsx<br/>React Chat Interface ✅"]
        UI2["PromptInput.jsx<br/>Message Input Component ✅"]
        UI3["MessageList.jsx<br/>Chat History Display ✅"]
        UI4["ApprovalModal.jsx<br/>Human-in-the-Loop ✅"]
        UI5["BrowserTab.jsx<br/>Browser View Panel ✅"]
        UI6["TerminalTab.jsx<br/>Terminal Access ✅"]
        UI7["ChatModeSwitcher.jsx<br/>Mode Selection ✅"]
        
        UI1 --> UI2
        UI2 --> UI3
        UI3 --> UI4
        UI3 --> UI5
        UI3 --> UI6
        UI1 --> UI7
    end
    
    %% ==================== API GATEWAY LAYER ====================
    subgraph API ["🔴 API Gateway Layer - ✅ MOSTLY IMPLEMENTED"]
        API1["api_server.py<br/>Main FastAPI Server ✅"]
        API2["simple_research_chat.py<br/>Enhanced Research Endpoint ✅"]
        API3["research_chat.py<br/>SSE Research Stream ✅"]
        API4["browser_proxy.py<br/>Browser API Proxy ✅"]
        API5["browser_use_api.py<br/>Browser Tool API ✅"]
        API6["browser_state.py<br/>Browser State Management ✅"]
        API7["sequential_thinking_api.py<br/>Thinking Process API 🔄"]
        API8["system_prompt.py<br/>Dynamic Prompt System ✅"]
        API9["chat_router.py<br/>Chat Endpoint Router ✅"]
        API10["terminal_api.py<br/>Terminal Operations ✅"]
        API11["code_api.py<br/>Code Execution API ✅"]
        API12["visual_grounding.py<br/>Screenshot Analysis ✅"]
        API13["web_chromedev_tools.py<br/>DevTools Integration ⚪"]
        API14["browser_session_manager.py<br/>Session Management ✅"]
        API15["browser_memory_neo4j.py<br/>Browser Memory ⚪"]
        API16["conversational_chat.py<br/>Chat Variants ✅"]
        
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
    subgraph AGENTS ["🔵 Agent Orchestration Layer - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph RESEARCH ["Enhanced Research Agents - 🔄"]
            RA1["research_agent.py<br/>Basic Research Handler ✅"]
            RA2["comprehensive_research_agent.py<br/>Advanced Research ⚪"]
            RA3["sequential_thinking_wrapper.py<br/>External Thinking ⚪"]
        end
        
        subgraph SPECIALIZED ["Specialized Agents - ✅ IMPLEMENTED"]
            SA1["manus.py<br/>General Purpose Agent ✅"]
            SA2["browser.py<br/>Browser Automation Agent ✅"]
            SA3["data_analysis.py<br/>Data Analysis Specialist ✅"]
            SA4["sandbox_agent.py<br/>Sandbox Execution Agent ✅"]
            SA5["mcp_agent.py<br/>MCP Integration Agent ✅"]
            SA6["react_agent.py<br/>ReAct Reasoning Agent ⚪"]
            SA7["swe_agent<br/>Software Engineering Agent ⚪"]
        end
        
        subgraph METAGPT ["MetaGPT Team Coordination - 🔄"]
            MG1["software_company.py<br/>Team Orchestrator ✅"]
            MG2["team.py<br/>Team Management ✅"]
            MG3["roles/ PM, Architect, Engineer<br/>Specialized Role Agents ✅"]
            MG4["metagpt_openmanus_wrapper.py<br/>Wrapper Integration 🔄"]
            MG5["metagpt_tool_bridge.py<br/>Tool Bridging 🔄"]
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
    subgraph BROWSER ["🟠 Browser Automation Layer - ✅ IMPLEMENTED"]
        subgraph BROWSER_CORE ["Browser Core Services - ✅"]
            BC1["browser_service.py<br/>Browser Manager Service ✅"]
            BC2["BrowserUseTool<br/>Playwright + Chromium Bridge ✅"]
            BC3["BrowserContextHelper<br/>State Management ✅"]
            BC4["load_browser_use_tools.py<br/>Tool Loading ✅"]
        end
        
        subgraph BROWSER_PROXY ["Browser Proxy & State - 🔄"]
            BP1["Browser State Stream<br/>Real-time State Updates ✅"]
            BP2["VNC WebSocket Proxy<br/>Visual Browser Interface ⚪"]
            BP3["Chrome DevTools Protocol<br/>Low-level Browser Control ⚪"]
            BP4["Screenshot Manager<br/>Visual Analysis Service ✅"]
            BP5["Browser Session Manager<br/>Session Persistence ✅"]
        end
        
        subgraph BROWSER_TOOLS ["Browser Tools - ✅ IMPLEMENTED"]
            BT1["Web Search<br/>Multi-engine Search ✅"]
            BT2["Crawl4AI<br/>Content Extraction ⚪"]
            BT3["Element Interaction<br/>Click, Type, Scroll ✅"]
            BT4["Form Automation<br/>Form Filling & Submission ✅"]
            BT5["Tab Management<br/>Multi-tab Operations ✅"]
            BT6["JavaScript Execution<br/>Custom JS Runner ✅"]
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
    subgraph TOOLS ["🟤 Tool Ecosystem - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph CORE_TOOLS ["Core Tool Collection - ✅"]
            CT1["PythonExecute<br/>Code Execution Engine ✅"]
            CT2["StrReplaceEditor<br/>File Operations ✅"]
            CT3["AskHuman<br/>Human Interaction ✅"]
            CT4["Terminate<br/>Process Control ✅"]
            CT5["BashTool<br/>Terminal Commands ✅"]
            CT6["PlanningTool<br/>Research Planning 🔄"]
        end
        
        subgraph SPECIALIZED_TOOLS ["Specialized Tools - 🔄"]
            ST1["BrowserUseTool<br/>Browser Automation ✅"]
            ST2["WebSearch<br/>Search Engine Integration ✅"]
            ST3["MCPClientTool<br/>External MCP Servers ✅"]
            ST4["ChartVisualization<br/>Data Visualization ✅"]
            ST5["CodeAnalysis<br/>Static Code Analysis ⚪"]
            ST6["VisualGrounding<br/>Image Understanding ✅"]
        end
        
        subgraph MCP_TOOLS ["MCP Integration Tools - 🔄"]
            MT1["Sequential Thinking MCP<br/>External Reasoning ⚪"]
            MT2["Memory MCP<br/>External Memory Systems ⚪"]
            MT3["Custom MCP Servers<br/>Third-party Integrations ✅"]
        end
        
        CT1 --> CT2
        CT2 --> CT3
        CT3 --> CT4
        CT1 --> CT5
        CT1 --> CT6
        CT1 --> ST1
        ST1 --> ST2
        ST2 --> ST3
        ST3 --> ST4
        ST4 --> ST5
        ST4 --> ST6
        CT3 --> MT1
        MT1 --> MT2
        MT2 --> MT3
    end
    
    %% ==================== MEMORY & KNOWLEDGE SYSTEMS ====================
    subgraph MEMORY ["⚫ Memory & Knowledge Systems - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph PERSISTENT ["Persistent Memory - 🔄"]
            PM1["Neo4j Browser Memory<br/>Graph Database Storage ⚪"]
            PM2["Qdrant Vector Store<br/>Tool Recommendation Index ⚪"]
            PM3["Lessons Memory<br/>Learned Patterns ✅"]
            PM4["Tool Catalog<br/>Static Tool Reference ✅"]
            PM5["Experience Pool<br/>MetaGPT Learning ✅"]
        end
        
        subgraph SESSION ["Session Memory - ✅ IMPLEMENTED"]
            SM1["Research Session Data<br/>Current Research Context ✅"]
            SM2["Browser State Memory<br/>Current Page State ✅"]
            SM3["Tool Performance Metrics<br/>Usage Analytics ✅"]
            SM4["Conversation History<br/>Chat Session Data ✅"]
        end
        
        subgraph LEARNING ["Learning Systems - 🔄"]
            LS1["Pattern Recognition<br/>Research Method Optimization ✅"]
            LS2["Tool Selection Learning<br/>Automated Tool Choice ⚪"]
            LS3["Success Rate Tracking<br/>Performance Analytics ⚪"]
            LS4["Cross-session Learning<br/>Knowledge Transfer ⚪"]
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
    subgraph REASONING ["🧠 Planning & Reasoning - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph SEQUENTIAL ["Sequential Thinking - 🔄"]
            SEQ1["Multi-step Reasoning<br/>Complex Problem Solving ⚪"]
            SEQ2["Plan Decomposition<br/>Task Breakdown ⚪"]
            SEQ3["Step Validation<br/>Progress Checking ⚪"]
            SEQ4["Adaptive Planning<br/>Dynamic Strategy Adjustment ⚪"]
        end
        
        subgraph STRATEGY ["Strategic Planning - ✅ IMPLEMENTED"]
            STR1["Research Methodology<br/>Systematic Approach ✅"]
            STR2["Tool Selection Strategy<br/>Optimal Tool Choice 🔄"]
            STR3["Resource Allocation<br/>Computational Planning ✅"]
            STR4["Quality Assurance<br/>Result Validation ✅"]
        end
        
        subgraph DECISION ["Decision Making - ✅ IMPLEMENTED"]
            DEC1["Research Type Detection<br/>Automatic Classification ✅"]
            DEC2["Handoff Decision Point<br/>Build/Research Split 🔄"]
            DEC3["Tool Effectiveness Analysis<br/>Performance Evaluation 🔄"]
            DEC4["Learning Opportunity Detection<br/>Knowledge Capture 🔄"]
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
    subgraph WORKFLOWS ["🔵 Research Workflows - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph WEB_RESEARCH ["Web Research Workflow - ✅ IMPLEMENTED"]
            WR1["Search Strategy<br/>Multi-engine Approach ✅"]
            WR2["Content Extraction<br/>Structured Data Harvest ✅"]
            WR3["Visual Analysis<br/>Screenshot Understanding ✅"]
            WR4["Source Validation<br/>Credibility Assessment ✅"]
        end
        
        subgraph CODE_RESEARCH ["Code Research Workflow - 🔄"]
            CR1["Documentation Analysis<br/>API Research 🔄"]
            CR2["Example Extraction<br/>Usage Patterns 🔄"]
            CR3["Best Practices Identification<br/>Quality Standards 🔄"]
            CR4["Implementation Planning<br/>Development Strategy 🔄"]
        end
        
        subgraph DATA_RESEARCH ["Data Research Workflow - ✅ IMPLEMENTED"]
            DR1["Data Source Discovery<br/>Information Gathering ✅"]
            DR2["Statistical Analysis<br/>Pattern Recognition ✅"]
            DR3["Visualization Creation<br/>Insight Presentation ✅"]
            DR4["Hypothesis Generation<br/>Research Questions ✅"]
        end
        
        subgraph BUILD_HANDOFF ["Build Handoff Workflow - ⚪ NOT IMPLEMENTED"]
            BH1["Requirements Compilation<br/>Research Summary ⚪"]
            BH2["Technical Specifications<br/>Implementation Details ⚪"]
            BH3["MetaGPT Team Assembly<br/>Role Assignment ⚪"]
            BH4["Progress Monitoring<br/>Build Tracking ⚪"]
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
    subgraph CONFIG ["⚙️ Configuration & Settings - ✅ IMPLEMENTED"]
        CFG1["config/config2.yaml<br/>Main Configuration ✅"]
        CFG2["config_mirror.py<br/>Configuration Synchronization ✅"]
        CFG3["metagpt/configs/<br/>MetaGPT Settings ✅"]
        CFG4[".env Environment<br/>Environment Variables ✅"]
        CFG5["vault.example.yaml<br/>Security Configuration ✅"]
        
        CFG1 --> CFG2
        CFG2 --> CFG3
        CFG3 --> CFG4
        CFG4 --> CFG5
    end
    
    %% ==================== EXTERNAL INTEGRATIONS ====================
    subgraph EXTERNAL ["🌐 External Integrations - ✅ IMPLEMENTED"]
        EXT1["OpenAI GPT Models<br/>LLM Services ✅"]
        EXT2["Qwen3-VL Vision<br/>Image Understanding ✅"]
        EXT3["Nomic Embeddings<br/>Vector Representations ✅"]
        EXT4["DeepSeek Models<br/>Reasoning Services ✅"]
        EXT5["Docker Services<br/>Containerized Components ✅"]
        EXT6["Neo4j Database<br/>Graph Database ⚪"]
        EXT7["Qdrant Vector DB<br/>Vector Storage ⚪"]
        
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
    RA1 --> CT6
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
    
    %% Learning Loop (Partial Implementation)
    DEC4 --> LS1
    LS1 --> LS2
    LS2 --> LS3
    LS3 --> LS4
    LS4 --> PM3
    LS4 --> SM3
    
    %% Build Handoff (Not Implemented)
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
    classDef implemented fill:#d4edda,stroke:#28a745,stroke-width:3px
    classDef inprogress fill:#fff3cd,stroke:#ffc107,stroke-width:3px
    classDef notimplemented fill:#f8d7da,stroke:#dc3545,stroke-width:3px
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
    
    %% Apply Classifications with Status
    class UI,UI1,UI2,UI3,UI4,UI5,UI6,UI7 interface
    class API,API1,API8,API9,API10,API11,API12,API14,API16 api
    class API2,API3,API4,API5,API6,API7,API13,API15 api
    class AGENTS,RA1,SA1,SA2,SA3,SA4,SA5,MG1,MG2,MG3 agent
    class RA2,RA3,MG4,MG5,SA6,SA7 agent
    class BROWSER,BC1,BC2,BC3,BC4,BP1,BP4,BP5,BT1,BT3,BT4,BT5,BT6 browser
    class BP2,BP3,BT2 browser
    class TOOLS,CT1,CT2,CT3,CT4,CT5,ST1,ST2,ST3,ST4,ST6,MT3 tool
    class CT6,ST5,MT1,MT2 tool
    class MEMORY,PM3,PM4,PM5,SM1,SM2,SM3,SM4,LS1 memory
    class PM1,PM2,LS2,LS3,LS4 memory
    class REASONING,STR1,STR3,STR4,DEC1,DEC2,DEC3,DEC4 reasoning
    class SEQ1,SEQ2,SEQ3,SEQ4,STR2 reasoning
    class WORKFLOWS,WR1,WR2,WR3,WR4,DR1,DR2,DR3,DR4 workflow
    class CR1,CR2,CR3,CR4,BH1,BH2,BH3,BH4 workflow
    class CONFIG,CFG1,CFG2,CFG3,CFG4,CFG5 config
    class EXTERNAL,EXT1,EXT2,EXT3,EXT4,EXT5 external
    class EXT6,EXT7 external
```

## Implementation Status Summary (Reality Check – Nov 2025)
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


### ✅ **FULLY IMPLEMENTED (≈70%)**
- **Core Infrastructure**: FastAPI server, agent framework, tool collection, sandbox container, and tracing middleware.
- **Browser Automation**: `BrowserUseTool` + `browser_service` with live (headless=false) Chromium, Rango-style overlay, and screenshot manager.
- **Research Workflows**: Web/data research flows with SERP parsing, DOM capture manager, exploration tracker, evidence pipeline (`evidence_collector`/`normalizer`/`store`), and synthesis guard enforcement.
- **Sequential Thinking Core**: `sequential_thinking_api.py`, MCP-based `SequentialThinkingIntegration`, and `sequential_thinking_wrapper` are wired into `conversational_chat`, `research_chat`, `ResearchAgent`, and `ManusEnhancedResearchAgent`.
- **User Interface**: React frontend with chat, browser, terminal, and mode switcher views.
- **Configuration**: Central config files, env mirroring, and MetaGPT configs.
- **External Services**: LLM integrations (DeepSeek, OpenAI-compatible backends), Qwen3-VL vision, and Docker sandbox.
- **Chrome DevTools Path**: `web_chromedev_tools.py` and BrowserService `get_performance_metrics` are implemented and callable via the conversational and research flows.
- **Shared Terminal System (Nov 2025)**: Interactive bash with user+agent state sharing, persistent `/workspace` volume, WebSocket streaming via xterm.js, Kali-style prompt with venv detection, mutex-based race condition prevention, and workspace export API.

### 🔄 **IN PROGRESS (≈20%)**
- **Planning System**: `PlanningTool` is implemented and actively used by `ResearchAgent`, `ManusEnhancedResearchAgent`, and `PlanningFlow`; remaining work is richer plan UX/telemetry and deeper integration with the learning loop.
- **Sequential Thinking Expansion**: Core MCP wiring is in place and used, but cross-session reasoning, tighter Neo4j linkage, and unified sequential-thinking dashboards are still being developed.
- **MetaGPT Integration**: Handoff endpoints in `simple_research_chat` call `MetaGPTOpenManusWrapper`, but the wrapper/tool bridge and full build-tracking loop are still evolving.
- **Tool Learning**: Research telemetry (`research_metrics`) is live, but Qdrant-backed vector recommendations for tools/strategies are still under construction.
- **Advanced Memory**: `browser_memory_neo4j.py` can persist `ChatSession`/`BrowserSession` graphs; broader use across agents and integration with the curiosity/strategy graph are in progress.

### ⚪ **PLANNED / PARTIAL (≈10%)**
- **Full Build Handoff Loop**: End-to-end MetaGPT team orchestration, approval gates, and feedback into Lessons/Strategies.
- **Qdrant Vector Store**: Unified vector memory for tools/episodes; currently only referenced in design (e.g., tool catalog embedding examples).
- **Crawl4AI Deep Extraction**: Advanced crawling is scaffolded but not yet a first-class part of the research quotas.
- **Complex Reasoning at Scale**: Sequential reasoning is implemented for individual sessions; large-scale replay/evaluation and offline benchmarking remain roadmap items.

## Key Integration Gaps to Address

1. **Executor + Learning Hooks**: Ensure all major execution paths (planning flow, Manus research, build workflows) call `ExecutorIntegration`/curiosity hooks so Neo4j learning graphs are saturated, not just defined.
2. **Sequential Thinking + Memory**: Tighten the connection between sequential thinking sessions and Neo4j/Graphiti/BrowserMemory nodes for cross-session reasoning.
3. **Vector Retrieval**: Implement Qdrant queries for tool/strategy recommendations and tool catalog retrieval.
4. **MetaGPT Handoff**: Harden `MetaGPTOpenManusWrapper` and wire build status back into the UI and learning loop.
5. **Agent Consolidation**: Treat `ManusEnhancedResearchAgent` and `ResearchAgent` as the canonical research surfaces and phase out older variants.
6. **Frontend Wiring**: Surface research telemetry (metrics, evidence events) and richer research metadata in the UI.

## Current Architecture Strengths

- **Solid Foundation**: Core infrastructure is robust and operational
- **Browser Integration**: Comprehensive web automation capabilities
- **Tool Ecosystem**: Well-designed tool collection with good coverage
- **User Experience**: Complete frontend with multiple interaction modes
- **Extensibility**: Good architecture for adding new capabilities

## Next Steps for Full Implementation

1. Complete planning tool integration
2. Add vector retrieval for intelligent tool selection
3. Wire up MetaGPT handoff workflow
4. Consolidate agent architecture
5. Enhance frontend with new metadata display
6. Fully integrate advanced memory systems (Graphiti/Neo4j + browser memory + Qdrant) into all primary flows.

This architecture description now matches the current codebase more closely: sequential thinking, browser Neo4j memory, Chrome DevTools integration, and research telemetry are implemented and in active use, while Qdrant-based tool learning and full MetaGPT build handoff remain on the roadmap.