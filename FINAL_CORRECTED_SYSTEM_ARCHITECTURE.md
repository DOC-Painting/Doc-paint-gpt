# Comprehensive OpenManus + MetaGPT System Architecture - Corrected Implementation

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
    subgraph API ["🔴 API Gateway Layer - ✅ IMPLEMENTED"]
        API1["api_server.py<br/>Main FastAPI Server ✅"]
        API2["simple_research_chat.py<br/>Enhanced Research Endpoint ✅"]
        API3["research_chat.py<br/>SSE Research Stream ✅"]
        API4["browser_proxy.py<br/>Browser API Proxy ✅"]
        API5["browser_use_api.py<br/>Browser Tool API ✅"]
        API6["browser_state.py<br/>Browser State Management ✅"]
        API7["system_prompt.py<br/>Dynamic Prompt System ✅"]
        API9["chat_router.py<br/>Chat Endpoint Router ✅"]
        API10["terminal_api.py<br/>Terminal Operations ✅"]
        API11["code_api.py<br/>Code Execution API ✅"]
        API12["visual_grounding.py<br/>Screenshot Analysis ✅"]
        API13["web_chromedev_tools.py<br/>DevTools Integration ⚪"]
        API14["browser_session_manager.py<br/>Session Management ✅"]
        API15["browser_memory_neo4j.py<br/>Browser Memory ⚪"]
        
        API1 --> API2
        API1 --> API3
        API1 --> API4
        API1 --> API5
        API1 --> API6
        API1 --> API7
        API1 --> API9
        API1 --> API10
        API1 --> API11
        API1 --> API12
        API1 --> API13
        API1 --> API14
        API1 --> API15
    end
    
    %% ==================== AGENT ORCHESTRATION LAYER ====================
    subgraph AGENTS ["🔵 Agent Orchestration Layer - ✅ IMPLEMENTED"]
        subgraph RESEARCH ["Enhanced Research Agents - ✅ IMPLEMENTED"]
            RA1["research_agent.py<br/>Comprehensive Research Handler ✅"]
            RA2["manus.py<br/>General Purpose Agent ✅"]
            RA3["sequential_thinking_integration.py<br/>MCP Thinking Process ✅"]
        end
        
        subgraph SPECIALIZED ["Specialized Agents - ✅ IMPLEMENTED"]
            SA1["browser.py<br/>Browser Automation Agent ✅"]
            SA2["data_analysis.py<br/>Data Analysis Specialist ✅"]
            SA3["sandbox_agent.py<br/>Sandbox Execution Agent ✅"]
            SA4["mcp_agent.py<br/>MCP Integration Agent ✅"]
            SA5["react_agent.py<br/>ReAct Reasoning Agent ⚪"]
            SA6["swe_agent<br/>Software Engineering Agent ⚪"]
        end
        
        subgraph METAGPT ["MetaGPT Team Coordination - 🔄 PARTIALLY IMPLEMENTED"]
            MG1["software_company.py<br/>Team Orchestrator ✅"]
            MG2["team.py<br/>Team Management ✅"]
            MG3["roles/ PM, Architect, Engineer<br/>Specialized Role Agents ✅"]
            MG4["metagpt_openmanus_wrapper.py<br/>Wrapper Integration ✅"]
            MG5["metagpt_tool_bridge.py<br/>Tool Bridging ✅"]
        end
        
        RA1 --> RA2
        RA1 --> RA3
        RA1 --> SA1
        RA1 --> SA2
        RA1 --> SA3
        RA1 --> SA4
        RA1 --> SA5
        RA1 --> SA6
        RA1 --> MG1
        MG1 --> MG2
        MG2 --> MG3
        MG2 --> MG4
        MG4 --> MG5
    end
    
    %% ==================== BROWSER AUTOMATION LAYER ====================
    subgraph BROWSER ["🟠 Browser Automation Layer - ✅ IMPLEMENTED"]
        subgraph BROWSER_CORE ["Browser Core Services - ✅ IMPLEMENTED"]
            BC1["browser_service.py<br/>Browser Manager Service ✅"]
            BC2["BrowserUseTool<br/>Playwright + Chromium Bridge ✅"]
            BC3["BrowserContextHelper<br/>State Management ✅"]
            BC4["load_browser_use_tools.py<br/>Tool Loading ✅"]
        end
        
        subgraph BROWSER_PROXY ["Browser Proxy & State - ✅ IMPLEMENTED"]
            BP1["Browser State Stream<br/>Real-time State Updates ✅"]
            BP2["VNC WebSocket Proxy<br/>Visual Browser Interface ✅"]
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
    subgraph TOOLS ["🟤 Tool Ecosystem - ✅ IMPLEMENTED"]
        subgraph CORE_TOOLS ["Core Tool Collection - ✅ IMPLEMENTED"]
            CT1["PythonExecute<br/>Code Execution Engine ✅"]
            CT2["StrReplaceEditor<br/>File Operations ✅"]
            CT3["AskHuman<br/>Human Interaction ✅"]
            CT4["Terminate<br/>Process Control ✅"]
            CT5["BashTool<br/>Terminal Commands ✅"]
        end
        
        subgraph SPECIALIZED_TOOLS ["Specialized Tools - ✅ IMPLEMENTED"]
            ST1["BrowserUseTool<br/>Browser Automation ✅"]
            ST2["WebSearch<br/>Search Engine Integration ✅"]
            ST3["MCPClientTool<br/>External MCP Servers ✅"]
            ST4["ChartVisualization<br/>Data Visualization ✅"]
            ST5["CodeAnalysis<br/>Static Code Analysis ⚪"]
            ST6["VisualGrounding<br/>Image Understanding ✅"]
            ST7["PlanningTool<br/>Research Strategy Management ✅"]
        end
        
        subgraph MCP_TOOLS ["MCP Integration Tools - 🔄 PARTIALLY IMPLEMENTED"]
            MT1["Sequential Thinking MCP<br/>External Reasoning 🔄"]
            MT2["Memory MCP<br/>External Memory Systems ⚪"]
            MT3["Custom MCP Servers<br/>Third-party Integrations 🔄"]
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
        ST4 --> ST6
        ST4 --> ST7
        CT3 --> MT1
        MT1 --> MT2
        MT2 --> MT3
    end
    
    %% ==================== MEMORY & KNOWLEDGE SYSTEMS ====================
    subgraph MEMORY ["⚫ Memory & Knowledge Systems - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph PERSISTENT ["Persistent Memory - 🔄 PARTIALLY IMPLEMENTED"]
            PM1["Neo4j Browser Memory<br/>Graph Database Storage ⚪"]
            PM2["Qdrant Vector Store<br/>Tool Recommendation Index ⚪"]
            PM3["Lessons Memory<br/>Learned Patterns 🔄"]
            PM4["Tool Catalog<br/>Static Tool Reference ✅"]
            PM5["Experience Pool<br/>MetaGPT Learning ✅"]
        end
        
        subgraph SESSION ["Session Memory - ✅ IMPLEMENTED"]
            SM1["Research Session Data<br/>Current Research Context ✅"]
            SM2["Browser State Memory<br/>Current Page State ✅"]
            SM3["Tool Performance Metrics<br/>Usage Analytics ✅"]
            SM4["Conversation History<br/>Chat Session Data ✅"]
        end
        
        subgraph LEARNING ["Learning Systems - 🔄 PARTIALLY IMPLEMENTED"]
            LS1["Pattern Recognition<br/>Research Method Optimization 🔄"]
            LS2["Tool Selection Learning<br/>Automated Tool Choice 🔄"]
            LS3["Success Rate Tracking<br/>Performance Analytics 🔄"]
            LS4["Cross-session Learning<br/>Knowledge Transfer 🔄"]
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
    subgraph REASONING ["🧠 Planning & Reasoning - ✅ IMPLEMENTED"]
        subgraph SEQUENTIAL ["Sequential Thinking - ✅ IMPLEMENTED"]
            SEQ1["Multi-step Reasoning<br/>Complex Problem Solving ✅"]
            SEQ2["Plan Decomposition<br/>Task Breakdown ✅"]
            SEQ3["Step Validation<br/>Progress Checking ✅"]
            SEQ4["Adaptive Planning<br/>Dynamic Strategy Adjustment ✅"]
        end
        
        subgraph STRATEGY ["Strategic Planning - ✅ IMPLEMENTED"]
            STR1["Research Methodology<br/>Systematic Approach ✅"]
            STR2["Tool Selection Strategy<br/>Optimal Tool Choice ✅"]
            STR3["Resource Allocation<br/>Computational Planning ✅"]
            STR4["Quality Assurance<br/>Result Validation ✅"]
        end
        
        subgraph DECISION ["Decision Making - ✅ IMPLEMENTED"]
            DEC1["Research Type Detection<br/>Automatic Classification ✅"]
            DEC2["Handoff Decision Point<br/>Build/Research Split ✅"]
            DEC3["Tool Effectiveness Analysis<br/>Performance Evaluation ✅"]
            DEC4["Learning Opportunity Detection<br/>Knowledge Capture ✅"]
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
    subgraph WORKFLOWS ["🔵 Research Workflows - ✅ IMPLEMENTED"]
        subgraph WEB_RESEARCH ["Web Research Workflow - ✅ IMPLEMENTED"]
            WR1["Search Strategy<br/>Multi-engine Approach ✅"]
            WR2["Content Extraction<br/>Structured Data Harvest ✅"]
            WR3["Visual Analysis<br/>Screenshot Understanding ✅"]
            WR4["Source Validation<br/>Credibility Assessment ✅"]
        end
        
        subgraph CODE_RESEARCH ["Code Research Workflow - 🔄 PARTIALLY IMPLEMENTED"]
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
        
        subgraph BUILD_HANDOFF ["Build Handoff Workflow - 🔄 PARTIALLY IMPLEMENTED"]
            BH1["Requirements Compilation<br/>Research Summary 🔄"]
            BH2["Technical Specifications<br/>Implementation Details 🔄"]
            BH3["MetaGPT Team Assembly<br/>Role Assignment 🔄"]
            BH4["Progress Monitoring<br/>Build Tracking 🔄"]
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
    API4 --> SA1
    API5 --> SA1
    
    %% Agent to Browser Flow
    RA1 --> BC1
    SA1 --> BC1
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
    RA1 --> ST7
    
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
    
    %% ==================== IMPLEMENTATION STATUS LEGEND ====================
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px
    
    %% Apply Classifications
    class UI,UI1,UI2,UI3,UI4,UI5,UI6,UI7 implemented
    class API,API1,API2,API3,API4,API5,API6,API7,API9,API10,API11,API12,API14 implemented
    class API13,API15 partial
    class AGENTS,RA1,RA2,RA3,SA1,SA2,SA3,SA4,MG1,MG2,MG3,MG4,MG5 implemented
    class SA5,SA6 partial
    class BROWSER,BC1,BC2,BC3,BC4,BP1,BP2,BP4,BP5,BT1,BT3,BT4,BT5,BT6 implemented
    class BP3,BT2 partial
    class TOOLS,CT1,CT2,CT3,CT4,CT5,ST1,ST2,ST3,ST4,ST6,ST7 implemented
    class ST5,MT1,MT3 partial
    class MT2,PM1,PM2,LS1,LS2,LS3,LS4 partial
    class PM3,PM4,PM5,SM1,SM2,SM3,SM4 implemented
    class REASONING,SEQ1,SEQ2,SEQ3,SEQ4,STR1,STR2,STR3,STR4,DEC1,DEC2,DEC3,DEC4 implemented
    class WORKFLOWS,WR1,WR2,WR3,WR4,DR1,DR2,DR3,DR4 implemented
    class CR1,CR2,CR3,CR4,BH1,BH2,BH3,BH4 partial
    class CONFIG,CFG1,CFG2,CFG3,CFG4,CFG5 implemented
    class EXTERNAL,EXT1,EXT2,EXT3,EXT4,EXT5 implemented
    class EXT6,EXT7 partial
```

## Layered Architecture Suite

To present the same system with clearer layering, the following targeted diagrams group related subsystems while preserving implementation status (✅ implemented, 🔄 partial, ⚪ planned). Together they provide a concise “big picture” overlay without losing fidelity.

### A. Core Orchestration Spine

```mermaid
flowchart TD
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph CORE["🧠 Core Agent Orchestration"]
        RA["research_agent.py<br/>Central Orchestrator ✅"]:::implemented

        subgraph SPECIALIZED["Specialized Workforce"]
            SA_BROWSER["browser.py<br/>Browser Agent ✅"]:::implemented
            SA_DATA["data_analysis.py<br/>Data Analysis Agent ✅"]:::implemented
            SA_SANDBOX["sandbox_agent.py<br/>Sandbox Agent ✅"]:::implemented
            SA_MCP["mcp_agent.py<br/>MCP Integration Agent ✅"]:::implemented
            SA_REACT["react_agent.py<br/>ReAct Agent ⚪"]:::planned
            SA_SWE["swe_agent.py<br/>Software Engineer Agent ⚪"]:::planned
        end

        subgraph METAGPT["MetaGPT Team Factory"]
            MG_ORCH["software_company.py<br/>Team Orchestrator ✅"]:::implemented
            MG_TEAM["team.py<br/>Role Manager ✅"]:::implemented
            MG_ROLES["roles/*<br/>PM/Architect/Engineer ✅"]:::implemented
            MG_WRAPPER["metagpt_openmanus_wrapper.py<br/>Wrapper 🔄"]:::partial
            MG_BRIDGE["metagpt_tool_bridge.py<br/>Tool Bridge 🔄"]:::partial
        end

        subgraph COGNITIVE["Cognitive Engine"]
            COG_SEQ["SequentialThinkingIntegration<br/>MCP Reasoning ✅"]:::implemented
            COG_PLAN["PlanningTool<br/>Strategic Planning ✅"]:::implemented
            COG_DEC["Decision Logic<br/>Mode Selection ✅"]:::implemented
        end
    end

    subgraph WORKFLOWS["📚 Research Workflow Pipeline"]
        FLOW_WEB["Web Research ✅"]:::implemented
        FLOW_CODE["Code Research 🔄"]:::partial
        FLOW_DATA["Data Research ✅"]:::implemented
        FLOW_BUILD["Build Handoff 🔄"]:::partial
    end

    RA --> SA_BROWSER
    RA --> SA_DATA
    RA --> SA_SANDBOX
    RA --> SA_MCP
    RA --> SA_REACT
    RA --> SA_SWE
    RA --> MG_ORCH
    MG_ORCH --> MG_TEAM
    MG_TEAM --> MG_ROLES
    MG_TEAM --> MG_WRAPPER
    MG_WRAPPER --> MG_BRIDGE
    RA --> COG_SEQ
    RA --> COG_PLAN
    RA --> COG_DEC
    COG_SEQ --> FLOW_WEB
    COG_SEQ --> FLOW_CODE
    COG_PLAN --> FLOW_DATA
    COG_DEC --> FLOW_BUILD
    FLOW_BUILD --> MG_ORCH
```

Key integration points:

- Research Agent coordinates specialized agents, MetaGPT collaboration, and reasoning hooks.
- PlanningTool and Sequential Thinking jointly drive workflow selection and handoff decisions.
- Build handoff channel links the orchestration spine to the MetaGPT build team.

### B. Browser Automation & Real-time Interaction

```mermaid
flowchart TD
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph BROWSER_CORE["🌐 Browser Automation Engine"]
        BC_SERVICE["browser_service.py<br/>Manager Service ✅"]:::implemented
        BC_BRIDGE["BrowserUseTool<br/>Playwright Bridge ✅"]:::implemented
        BC_CONTEXT["BrowserContextHelper<br/>State Manager ✅"]:::implemented
        BC_LOADER["load_browser_use_tools.py<br/>Tool Loader ✅"]:::implemented
    end

    subgraph REALTIME["🛰️ Real-time State Management"]
        RT_STREAM["State Stream<br/>FastAPI SSE ✅"]:::implemented
        RT_VNC["VNC Visual Proxy ✅"]:::implemented
        RT_CDP["Chrome DevTools Protocol ⚪"]:::planned
        RT_SCREEN["Screenshot Manager ✅"]:::implemented
        RT_SESSION["browser_session_manager.py<br/>Session Persistence ✅"]:::implemented
    end

    subgraph TOOLKIT["🧰 Web Interaction Toolkit"]
        TOOL_SEARCH["WebSearch ✅"]:::implemented
        TOOL_CRAWL["Crawl4AI ⚪"]:::planned
        TOOL_INTERACT["Element Interaction ✅"]:::implemented
        TOOL_FORM["Form Automation ✅"]:::implemented
        TOOL_TABS["Tab Management ✅"]:::implemented
        TOOL_JS["JavaScript Execution ✅"]:::implemented
    end

    subgraph VISUAL["🖼️ Visual Understanding"]
        VIS_API["visual_grounding.py<br/>API ✅"]:::implemented
        VIS_MODEL["Qwen3-VL Vision Model ✅"]:::implemented
    end

    BC_SERVICE --> BC_BRIDGE
    BC_BRIDGE --> BC_CONTEXT
    BC_CONTEXT --> RT_STREAM
    BC_CONTEXT --> RT_VNC
    BC_CONTEXT --> RT_CDP
    BC_CONTEXT --> RT_SCREEN
    BC_CONTEXT --> RT_SESSION
    BC_BRIDGE --> TOOL_SEARCH
    BC_BRIDGE --> TOOL_CRAWL
    BC_BRIDGE --> TOOL_INTERACT
    BC_BRIDGE --> TOOL_FORM
    BC_BRIDGE --> TOOL_TABS
    BC_BRIDGE --> TOOL_JS
    RT_SCREEN --> VIS_API
    VIS_API --> VIS_MODEL
```

Key integration points:

- BrowserUseTool pipelines DOM control into structured sub-tools and state streaming.
- Screenshot capture feeds directly into the visual grounding stack for analysis.
- Session manager keeps UI, automation, and state reconstruction in sync across requests.

### C. Tool & Execution Ecosystem

```mermaid
flowchart TD
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph EXECUTION["⚡ Code & Command Execution"]
        EXEC_PY["PythonExecute ✅"]:::implemented
        EXEC_BASH["BashTool ✅"]:::implemented
        EXEC_FILE["StrReplaceEditor ✅"]:::implemented
        EXEC_HUMAN["AskHuman ✅"]:::implemented
        EXEC_TERM["Terminate ✅"]:::implemented
    end

    subgraph SPECIALIZED["🎯 Specialized Toolkits"]
        SPEC_BROWSER["BrowserUseTool ✅"]:::implemented
        SPEC_SEARCH["WebSearch ✅"]:::implemented
        SPEC_MCP["MCPClientTool ✅"]:::implemented
        SPEC_VIZ["ChartVisualization ✅"]:::implemented
        SPEC_VISUAL["VisualGrounding ✅"]:::implemented
        SPEC_PLAN["PlanningTool ✅"]:::implemented
        SPEC_CODE["CodeAnalysis ⚪"]:::planned
    end

    subgraph MCP_BRIDGE["🔌 MCP Bridge"]
        MCP_SEQ["Sequential Thinking MCP 🔄"]:::partial
        MCP_MEMORY["Memory MCP ⚪"]:::planned
        MCP_CUSTOM["Custom MCP Servers 🔄"]:::partial
    end

    EXEC_PY --> SPEC_BROWSER
    EXEC_PY --> SPEC_SEARCH
    EXEC_PY --> SPEC_MCP
    EXEC_PY --> SPEC_VIZ
    EXEC_PY --> SPEC_VISUAL
    EXEC_PY --> SPEC_PLAN
    EXEC_HUMAN --> MCP_BRIDGE
    SPEC_PLAN --> MCP_SEQ
    MCP_SEQ --> MCP_CUSTOM
    MCP_SEQ --> MCP_MEMORY
```

Key integration points:

- PlanningTool and Sequential Thinking combine to drive structured execution plans.
- Human-in-the-loop escalations can trigger MCP-based external reasoning when needed.
- CodeAnalysis and Memory MCP are staged for future observability and adaptive tooling.

### D. Memory & Learning Infrastructure

```mermaid
flowchart TD
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph PERSISTENT["💾 Persistent Memory Stores"]
        MEM_NEO4J["Neo4j Browser Memory ⚪"]:::planned
        MEM_QDRANT["Qdrant Vector Store ⚪"]:::planned
        MEM_LESSONS["Lessons Memory 🔄"]:::partial
        MEM_CATALOG["Tool Catalog ✅"]:::implemented
        MEM_EXP["Experience Pool ✅"]:::implemented
    end

    subgraph SESSION["🗂️ Session Context"]
        MEM_CONTEXT["Research Session Data ✅"]:::implemented
        MEM_BROWSER["Browser State Memory ✅"]:::implemented
        MEM_METRICS["Tool Performance Metrics ✅"]:::implemented
        MEM_CHAT["Conversation History ✅"]:::implemented
    end

    subgraph LEARNING["🔄 Learning Feedback Loop"]
        LEARN_PATTERN["Pattern Recognition 🔄"]:::partial
        LEARN_SELECT["Tool Selection Learning 🔄"]:::partial
        LEARN_SUCCESS["Success Tracking 🔄"]:::partial
        LEARN_CROSS["Cross-session Learning 🔄"]:::partial
    end

    PERSISTENT --> SESSION
    SESSION --> LEARNING
    LEARNING --> PERSISTENT
```

Key integration points:

- Session memory feeds analytics and learning loops that guide future planning.
- Lessons memory and experience pool provide the knowledge backbone for MetaGPT handoffs.
- Neo4j and Qdrant remain planned, highlighting the roadmap for richer long-term recall.

### E. Holistic Data Flow Overlay

```mermaid
flowchart LR
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph INPUT["🎀 Input Layer"]
        INPUT_UI["React Interface ✅"]:::implemented
        INPUT_API["API Gateway ✅"]:::implemented
        INPUT_APPROVAL["Approval Modal ✅"]:::implemented
    end

    subgraph ORCH["🔵 Orchestration"]
        ORCH_AGENT["Research Agent ✅"]:::implemented
        ORCH_REASON["Reasoning Engine ✅"]:::implemented
        ORCH_WORK["Workflow Manager ✅"]:::implemented
        ORCH_METAGPT["MetaGPT Handoff 🔄"]:::partial
    end

    subgraph EXEC["🟠 Execution"]
        EXEC_BROWSER["Browser Automation ✅"]:::implemented
        EXEC_TOOLS["Tool Ecosystem ✅"]:::implemented
        EXEC_MEMORY["Memory Systems 🔄"]:::partial
    end

    subgraph OUTPUT["📊 Output & Learning"]
        OUT_RESULTS["Research Results ✅"]:::implemented
        OUT_VISUAL["Visualizations ✅"]:::implemented
        OUT_METAGPT["MetaGPT Team 🔄"]:::partial
        OUT_LESSONS["Lessons Memory 🔄"]:::partial
    end

    INPUT --> ORCH
    ORCH --> EXEC
    EXEC --> OUTPUT
    OUTPUT -.-> EXEC_MEMORY
    EXEC_MEMORY -.-> ORCH
```

Key integration points:

- Data flows from user entry points through orchestration into execution engines.
- Memory systems close the loop by feeding observations back into planning.
- MetaGPT handoff remains the convergence point for build execution.

### F. Implementation Status Snapshot

```mermaid
flowchart TD
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px,color:#034003
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px,color:#593600
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px,color:#5B0038

    subgraph IMPLEMENTED["✅ Fully Implemented (≈75%)"]
        I1["Core Agent Infrastructure"]:::implemented
        I2["Browser Automation Stack"]:::implemented
        I3["Web & Data Research Workflows"]:::implemented
        I4["Tool Execution Engine"]:::implemented
        I5["API Gateway Layer"]:::implemented
        I6["React UI Components"]:::implemented
    end

    subgraph PARTIAL["🔄 In Progress (≈20%)"]
        P1["Advanced Memory Systems"]:::partial
        P2["Build Handoff Workflow"]:::partial
        P3["Sequential Thinking MCP Scaling"]:::partial
        P4["Code Research Workflow"]:::partial
        P5["Learning Feedback Systems"]:::partial
    end

    subgraph PLANNED["⚪ Planned Next (≈5%)"]
        F1["Neo4j Browser Memory"]:::planned
        F2["Advanced Code Analysis"]:::planned
        F3["Chrome DevTools Protocol"]:::planned
        F4["Memory MCP Expansion"]:::planned
    end

    IMPLEMENTED --> PARTIAL
    PARTIAL --> PLANNED
```

### G. Seven-Layer Mapping Table

| Layer | Core Function | Industry Examples | OpenManus + MetaGPT Mapping |
| --- | --- | --- | --- |
| **7 · Interfaces & APIs** | User/system entry points | REST APIs, Web UI, SSE streams | React chat interface, Simple Research Chat API, browser & terminal endpoints |
| **6 · Evaluation & Observability** | Monitoring, tracing, safety | LangSmith, automated evals, guardrails | Operational metrics hooks (planned), tracing & guardrails roadmap |
| **5 · Orchestration** | Coordinate multi-step workflows | LangGraph, CrewAI, MetaGPT | Research Agent handler, MetaGPT build handoff flow |
| **4 · Tools & Integrations** | External capabilities | MCP, Playwright, planners | BrowserUseTool, PythonExecute/BashTool, MCP Client, PlanningTool |
| **3 · Memory & Context** | Manage state & knowledge | Vector DBs, graph DBs, caches | Session memory, Tool Catalog, Lessons memory, Neo4j/Qdrant (roadmap) |
| **2 · Agent Framework** | Reasoning & planning orchestration | Tool-enabled agent cores | ToolCallAgent core, PlanningTool reasoning hooks |
| **1 · Foundation Model** | Core intelligence | GPT-4, Claude, gateways | Manus Agent (OpenRouter LLM), Sequential Thinking MCP server |

## Key Corrections Made

### ✅ **Fixed Issues**

1. **Removed Duplicate API Entry**: Eliminated the duplicate `browser_state.py` entry (was API6 and API16)
2. **Updated File References**: Changed `sequential_thinking_wrapper.py` to `sequential_thinking_integration.py`
3. **Corrected Sequential Thinking Location**: Moved from API layer to Agent layer (lives in `app/agent/` not `app/api/`)
4. **Added PlanningTool**: Added to Tool ecosystem as `ST7["PlanningTool<br/>Research Strategy Management"]`
5. **Updated Implementation Status**: 
   - ✅ = Fully implemented
   - 🔄 = Partially implemented/planned
   - ⚪ = Not yet implemented/planned
6. **Fixed API Flow Connections**: Removed incorrect API-to-Agent flow for sequential thinking

### 🎯 **Current Implementation Status**

- **Fully Implemented (75%)**: Core infrastructure, browser automation, research workflows, agent orchestration
- **Partially Implemented (20%)**: Advanced memory systems, build handoff, some tool integrations
- **Planned/Future (5%)**: Chrome DevTools, Neo4j memory, advanced code analysis

### 🔧 **Integration Gaps Addressed**

1. **PlanningTool Integration**: ✅ Added to ResearchAgent with full research strategy capabilities
2. **Sequential Thinking MCP**: ✅ Implemented via MCP client connection
3. **MetaGPT Handoff**: 🔄 Partially implemented with wrapper and bridge components
4. **Tool Ecosystem**: ✅ Complete with PlanningTool, BrowserUseTool, WebSearch, etc.

### 📊 **System Architecture Summary**

This corrected architecture accurately reflects:
- **Research Agent** as the central orchestrator with PlanningTool
- **Browser Manager** providing comprehensive web automation  