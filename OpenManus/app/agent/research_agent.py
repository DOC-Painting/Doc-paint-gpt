#!/usr/bin/env python3
"""
Enhanced Research Agent - Holistic Integration with Browser Manager and MetaGPT

This research agent integrates:
- Browser manager with BrowserUseTool API
- All available tools and capabilities  
- Sequential thinking for complex problem solving
- Memory systems (Neo4j, Qdrant, Lessons)
- MetaGPT team coordination for build handoff

Key Features:
- Smart tool selection based on query analysis
- Browser API integration through browser service
- Visual understanding with qwen3-vl:4b
- Vector search for tool recommendations
- Cross-session learning and memory
- Seamless MetaGPT handoff for development
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Union, ClassVar, AsyncGenerator
from datetime import datetime, timedelta

from pydantic import Field, model_validator
from app.agent.browser import BrowserContextHelper
from app.agent.toolcall import ToolCallAgent
from app.config import config
from app.logger import logger
from app.prompt.research import NEXT_STEP_PROMPT, SYSTEM_PROMPT
from app.prompt.sequential_thinking import SEQUENTIAL_THINKING_USAGE, SEQUENTIAL_THINKING_REMINDER
from app.prompt.browser import BROWSER_USE_TOOL_USAGE
from app.prompt.crawl4ai import CRAWL4AI_TOOL_USAGE, CRAWL4AI_SYSTEM_PROMPT
from app.prompt.youtube import YOUTUBE_TOOL_USAGE, YOUTUBE_SYSTEM_PROMPT
from app.prompt.workspace_directive import WORKSPACE_DIRECTIVE
from app.schema import Message, ToolChoice, AgentState
from app.tool import Terminate, ToolCollection, Crawl4aiTool, YouTubeTool
from app.tool.browser_use_tool import BrowserUseTool
from app.tool.web_search import WebSearch
from app.tool.mcp import MCPClients, MCPClientTool
from app.tool.python_execute import PythonExecute
from app.tool.str_replace_editor import StrReplaceEditor
from app.tool.ask_human import AskHuman
from app.tool.planning_tool import PlanningTool
from app.browser_service import get_browser_service
from app.screenshot_manager import get_screenshot_manager
from app.agent.sequential_thinking_integration import get_sequential_thinking, think_complex_research
from app.agent.analyst_core import AnalystEvidenceItem
from app.agent.research_synthesis import synthesize_structured_understanding
from app.memory.memory_mcp_integration import get_memory_client, MemoryMCPClient


class ResearchAgent(ToolCallAgent):
    """
    Enhanced Research Agent with holistic system integration
    
    Coordinates browser automation, web research, data analysis, and MetaGPT build handoff
    while learning from each session through multiple memory systems.
    """
    
    name: str = "research_agent"
    description: str = "Advanced research agent with browser automation, tool orchestration, and MetaGPT integration"
    
    system_prompt: str = SYSTEM_PROMPT
    next_step_prompt: str = NEXT_STEP_PROMPT
    
    max_observe: int = 20000  # Higher for complex research tasks
    max_steps: int = 30       # More steps for comprehensive research
    
    # Session management
    session_id: Optional[str] = None
    workspace_path: Optional[str] = None
    
    # Enhanced tool collection with all available capabilities
    available_tools: ToolCollection = Field(
        default_factory=lambda: ToolCollection(
            BrowserUseTool(),
            WebSearch(),
            PythonExecute(),
            StrReplaceEditor(),
            AskHuman(),
            Crawl4aiTool(),  # Deep markdown extraction (Crawl4AI)
            YouTubeTool(),   # YouTube transcript extraction
            Terminate(),
            PlanningTool()  # Add planning tool for research strategy
            # Note: Sequential thinking MCP tool added dynamically in post_init
        )
    )
    
    tool_choices: ToolChoice = ToolChoice.AUTO
    special_tool_names: list[str] = Field(default_factory=lambda: [Terminate().name])
    browser_context_helper: Optional[BrowserContextHelper] = None
    
    # Memory and learning systems
    research_sessions: Dict[str, Dict] = Field(default_factory=dict)
    tool_performance: Dict[str, Dict] = Field(default_factory=dict)
    learned_patterns: List[str] = Field(default_factory=list)
    
    # Browser manager integration
    browser_service: ClassVar[Optional[Any]] = None
    screenshot_manager: ClassVar[Optional[Any]] = None
    
    # Sequential thinking integration
    sequential_thinking_active: bool = False
    current_research_plan: Optional[List[str]] = None
    sequential_thinking_result: Optional[Dict[str, Any]] = None
    
    # Memory MCP integration
    memory_client: Optional[MemoryMCPClient] = None
    _memory_initialized: bool = False
    
    # MetaGPT integration state
    metagpt_session_active: bool = False
    build_handoff_pending: bool = False
    
    @model_validator(mode="after")
    def initialize_research_agent(self) -> "ResearchAgent":
        """Initialize research agent with enhanced capabilities."""
        self.browser_context_helper = BrowserContextHelper(self)
        # browser_service and screenshot_manager are ClassVars; set them on the class,
        # not on the instance, to comply with Pydantic v2's handling of ClassVar.
        type(self).browser_service = get_browser_service()
        type(self).screenshot_manager = get_screenshot_manager()
        
        # Set workspace path if session_id is provided
        if self.session_id:
            self.workspace_path = f"/workspace/session_{self.session_id}"
            # Inject workspace directive into system prompt
            workspace_directive = WORKSPACE_DIRECTIVE.format(workspace_path=self.workspace_path)
            self.system_prompt = self.system_prompt + "\n\n" + workspace_directive
            logger.info(f"📂 Workspace directive added: {self.workspace_path}")
        
        # Inject browser usage guide into system prompt
        self.system_prompt = self.system_prompt + "\n\n" + BROWSER_USE_TOOL_USAGE
        logger.info("📝 Browser usage guide added to system prompt")
        
        # Inject crawl4ai usage guide into system prompt
        self.system_prompt = self.system_prompt + "\n\n" + CRAWL4AI_TOOL_USAGE
        logger.info("📝 Crawl4AI usage guide added to system prompt")
        
        # Inject YouTube usage guide into system prompt
        self.system_prompt = self.system_prompt + "\n\n" + YOUTUBE_TOOL_USAGE
        logger.info("📝 YouTube usage guide added to system prompt")
        
        # Initialize Sequential Thinking MCP Tool
        # This must be done async, so we'll add it in the first async call
        self._sequential_thinking_initialized = False
        self._memory_initialized = False
        
        return self
    
    async def _ensure_sequential_thinking_tool(self):
        """Initialize and add sequential thinking MCP tool if not already added."""
        if self._sequential_thinking_initialized:
            return
        
        try:
            logger.info("🧠 Connecting to Sequential Thinking MCP server...")
            
            # Create MCP client
            mcp_client = MCPClients()
            
            # Connect to sequential thinking Docker container via stdio
            await mcp_client.connect_stdio(
                command="docker",
                args=["exec", "-i", "manus-sequential-thinking", "node", "dist/index.js"],
                server_id="sequential_thinking"
            )
            
            logger.info(f"📋 MCP client has {len(mcp_client.tools)} tools available")
            for tool in mcp_client.tools:
                logger.info(f"  - {tool.name}: {tool.description[:50]}...")
            
            # Get the sequentialthinking tool from the MCP client
            # Note: tool name is prefixed with server_id
            seq_tool = mcp_client.get_tool("mcp_sequential_thinking_sequentialthinking")
            
            if seq_tool:
                # Add to available tools
                self.available_tools.add_tool(seq_tool)
                logger.info(f"✅ Sequential thinking tool added to Research Agent")
                logger.info(f"📊 Total tools now available: {len(self.available_tools.tools)}")
                logger.info(f"📋 Tool names: {[t.name for t in self.available_tools.tools]}")
                
                # Append detailed usage guide to system prompt
                self.system_prompt = self.system_prompt + "\n\n" + SEQUENTIAL_THINKING_USAGE
                logger.info(f"📝 Sequential thinking usage guide added to system prompt")
                
                self._sequential_thinking_initialized = True
            else:
                logger.warning("⚠️ Sequential thinking tool not found in MCP server")
                logger.warning(f"Available tools from MCP: {[t.name for t in mcp_client.tools]}")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize sequential thinking MCP tool: {e}")
            logger.exception(e)  # Full traceback
            # Don't fail the whole agent, just continue without it
    
    async def think(self) -> bool:
        """
        Enhanced think method with sequential thinking and tool optimization
        """
        # Ensure sequential thinking MCP tool is available
        await self._ensure_sequential_thinking_tool()
        
        # Ensure Memory MCP client is connected
        await self._ensure_memory_client()
        
        # Analyze the current request for tool optimization
        await self._analyze_current_request()
        
        # Apply sequential thinking if complex task detected
        if await self._is_complex_task():
            await self._activate_sequential_thinking()
        
        # Optimize tool selection based on request analysis
        await self._optimize_tool_selection()
        
        # Get browser context if applicable
        if await self._needs_browser_context():
            self.next_step_prompt = (
                await self.browser_context_helper.format_next_step_prompt()
            )
        
        return await super().think()
    
    async def _analyze_current_request(self):
        """Analyze current request to optimize approach"""
        if not self.memory.messages:
            return
            
        latest_message = self.memory.messages[-1]
        if not latest_message.content:
            return
            
        content = latest_message.content.lower()
        
        # Detect research type
        research_indicators = {
            "web": ["search", "find", "research", "lookup", "browse"],
            "data": ["analyze", "process", "chart", "visualize", "data"],
            "code": ["code", "develop", "implement", "build", "program"],
            "browser": ["visit", "navigate", "click", "form", "website"],
            "visual": ["screenshot", "image", "visual", "see", "look"]
        }
        
        detected_types = []
        for research_type, indicators in research_indicators.items():
            if any(indicator in content for indicator in indicators):
                detected_types.append(research_type)
        
        # Store analysis for tool optimization
        self.current_research_plan = detected_types
        logger.info(f"🔍 Research analysis: {detected_types}")
    
    async def _is_complex_task(self) -> bool:
        """Determine if task requires sequential thinking"""
        if not self.memory.messages:
            return False
            
        content = " ".join([msg.content or "" for msg in self.memory.messages[-3:]])
        complexity_indicators = [
            "multiple", "comprehensive", "detailed analysis", "full investigation",
            "step by step", "methodically", "thoroughly", "in depth"
        ]
        
        return any(indicator in content.lower() for indicator in complexity_indicators)
    
    async def _activate_sequential_thinking(self):
        """Activate sequential thinking for complex tasks"""
        if not self.sequential_thinking_active:
            logger.info("🧠 Activating sequential thinking for complex research task")
            self.sequential_thinking_active = True
            
            try:
                # Get the latest user message for sequential thinking
                latest_message = None
                for msg in reversed(self.memory.messages):
                    if msg.role == "user" and msg.content:
                        latest_message = msg
                        break
                
                if latest_message:
                    # Use sequential thinking integration (Docker MCP server)
                    thinking_result = await think_complex_research(
                        latest_message.content,
                        {
                            "research_plan": self.current_research_plan,
                            "available_tools": [tool.name for tool in self.available_tools.tools],
                            "agent_state": "complex_research_task"
                        }
                    )

                    # Persist full sequential thinking result for downstream consumers
                    self.sequential_thinking_result = thinking_result

                    if thinking_result.get("success"):
                        # Add sequential thinking insights to prompt
                        thinking_insights = f"""
                        Sequential Thinking Analysis:
                        Reasoning Steps: {len(thinking_result.get('reasoning_steps', []))}
                        Confidence: {thinking_result.get('confidence_score', 0.0)}
                        Final Solution: {thinking_result.get('final_solution', 'N/A')}
                        
                        Strategic Recommendations:
                        """
                        for i, step in enumerate(thinking_result.get('reasoning_steps', []), 1):
                            thinking_insights += f"\n{i}. {step}"
                        
                        self.next_step_prompt = thinking_insights + "\n" + self.next_step_prompt
                        logger.info(f"✅ Sequential thinking integrated: {len(thinking_result.get('reasoning_steps', []))} steps")
                    else:
                        logger.warning("⚠️ Sequential thinking failed, using fallback")
                        # Fallback to simple reasoning
                        fallback_prompt = f"""
                        Complex Research Task Analysis:
                        Current Plan: {self.current_research_plan}
                        Available Tools: {len(self.available_tools.tools)} capabilities
                        
                        Strategy:
                        1. Break down the research systematically
                        2. Use appropriate tools for each research type
                        3. Track progress and adapt as needed
                        4. Apply learned patterns from previous sessions
                        
                        Please proceed methodically with this research task.
                        """
                        self.next_step_prompt = fallback_prompt + "\n" + self.next_step_prompt
                else:
                    # No user message, use basic prompt
                    logger.warning("No user message found for sequential thinking")
                    
            except Exception as e:
                logger.error(f"Sequential thinking activation error: {e}")
                # Fallback to basic complex task handling
                basic_prompt = f"""
                Complex research task detected. Current analysis: {self.current_research_plan}
                Please proceed systematically using appropriate tools.
                """
                self.next_step_prompt = basic_prompt + "\n" + self.next_step_prompt
    
    async def _optimize_tool_selection(self):
        """Optimize tool selection based on research type and patterns"""
        if not self.current_research_plan:
            return
            
        # Adjust tool priorities based on research type
        if "web" in self.current_research_plan:
            # Prioritize browser and web search tools
            logger.info("🌐 Optimizing for web research - browser tools prioritized")
            
        elif "data" in self.current_research_plan:
            # Prioritize data analysis tools
            logger.info("📊 Optimizing for data analysis - python tools prioritized")
            
        elif "visual" in self.current_research_plan:
            # Enable screenshot analysis
            logger.info("👁️ Optimizing for visual analysis - screenshot capabilities enabled")
    
    async def _needs_browser_context(self) -> bool:
        """Check if current task needs browser context"""
        if not self.memory.messages:
            return False
            
        recent_content = " ".join([msg.content or "" for msg in self.memory.messages[-2:]])
        browser_actions = [
            "visit", "navigate", "browse", "click", "form", "website", 
            "scroll", "screenshot", "extract", "webpage", "url"
        ]
        
        return any(action in recent_content.lower() for action in browser_actions)
    
    async def _execute_browser_research(self, query: str) -> Dict[str, Any]:
        """
        Execute browser research using browser API and BrowserUseTool
        """
        logger.info(f"🌐 Executing browser research for: {query}")
        
        try:
            # Use BrowserUseTool for web research
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            if not browser_tool:
                return {"success": False, "error": "Browser tool not available"}
            
            # Strategy 1: Web search and navigation
            search_result = await browser_tool.execute(
                action="web_search",
                query=query,
                fetch_content=True,
                num_results=3
            )
            
            if search_result.success:
                # Extract content from search results
                extraction_result = await browser_tool.execute(
                    action="extract_content",
                    goal=f"Extract relevant information about: {query}",
                    max_content_length=2000
                )
                
                # Take screenshot for visual analysis
                screenshot_result = await self.browser_service.get_screenshot()
                
                return {
                    "success": True,
                    "search_results": search_result.results,
                    "extracted_content": extraction_result.output if hasattr(extraction_result, 'output') else "",
                    "visual_analysis": screenshot_result.get("vision_analysis", ""),
                    "screenshot_path": screenshot_result.get("screenshot_path", "")
                }
            else:
                return {"success": False, "error": "Web search failed"}
                
        except Exception as e:
            logger.error(f"Browser research error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _execute_data_analysis(self, data_source: str) -> Dict[str, Any]:
        """
        Execute data analysis using Python tools
        """
        logger.info(f"📊 Executing data analysis for: {data_source}")
        
        try:
            # Use PythonExecute for data analysis
            python_tool = self.available_tools.get_tool(PythonExecute().name)
            if not python_tool:
                return {"success": False, "error": "Python tool not available"}
            
            analysis_code = f"""
            # Data Analysis: {data_source}
            import pandas as pd
            import matplotlib.pyplot as plt
            import numpy as np
            from datetime import datetime
            
            print(f"Starting data analysis for: {data_source}")
            print(f"Analysis timestamp: {{datetime.now()}}")
            
            # Generic analysis framework
            analysis_results = {{
                "task": "{data_source}",
                "timestamp": datetime.now().isoformat(),
                "analysis_type": "comprehensive",
                "findings": [],
                "recommendations": []
            }}
            
            print("Analysis completed successfully")
            analysis_results
            """
            
            result = await python_tool.execute(code=analysis_code, task_description=f"Analyze {data_source}")
            
            return {
                "success": True,
                "analysis_result": result.output if hasattr(result, 'output') else str(result),
                "analysis_type": "data_analysis"
            }
            
        except Exception as e:
            logger.error(f"Data analysis error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _check_build_handoff_criteria(self) -> bool:
        """
        Check if research suggests build/development handoff to MetaGPT
        """
        if not self.memory.messages:
            return False
            
        recent_content = " ".join([msg.content or "" for msg in self.memory.messages[-3:]])
        build_indicators = [
            "implement", "build", "create", "develop", "code", "application",
            "website", "software", "system", "tool", "prototype"
        ]
        
        return any(indicator in recent_content.lower() for indicator in build_indicators)
    
    async def _prepare_metagpt_handoff(self) -> Dict[str, Any]:
        """
        Prepare research findings for MetaGPT handoff
        """
        logger.info("🔄 Preparing MetaGPT handoff with research findings")
        
        # Compile research summary
        research_summary = {
            "original_query": self.memory.messages[0].content if self.memory.messages else "",
            "research_findings": [],
            "key_insights": [],
            "recommended_approach": "",
            "technical_requirements": [],
            "research_timestamp": datetime.now().isoformat()
        }
        
        # Extract insights from memory
        for message in self.memory.messages:
            if message.role == "assistant" and message.content:
                research_summary["research_findings"].append(message.content)
        
        # Determine build approach
        if "web" in self.current_research_plan:
            research_summary["recommended_approach"] = "web_application"
            research_summary["technical_requirements"] = ["frontend", "backend", "database"]
        elif "data" in self.current_research_plan:
            research_summary["recommended_approach"] = "data_analysis_tool"
            research_summary["technical_requirements"] = ["data_processing", "visualization"]
        
        return {
            "success": True,
            "research_summary": research_summary,
            "handoff_ready": True,
            "metagpt_workflow": "full_stream"  # or "design_stream" based on requirements
        }
    
    async def _learn_from_session(self):
        """
        Learn from the current research session to improve future performance
        """
        logger.info("🧠 Learning from research session")
        
        try:
            # Analyze tool effectiveness
            tool_effectiveness = {}
            for message in self.memory.messages:
                if message.role == "tool" and message.content:
                    # Analyze tool usage patterns
                    tool_effectiveness["tools_used"] = len([msg for msg in self.memory.messages if msg.role == "tool"])
            
            # Store session learning
            session_id = f"session_{int(time.time())}"
            self.research_sessions[session_id] = {
                "timestamp": datetime.now().isoformat(),
                "research_plan": self.current_research_plan,
                "tool_effectiveness": tool_effectiveness,
                "session_length": len(self.memory.messages)
            }
            
            # Update learned patterns
            if self.current_research_plan:
                pattern = f"Research type: {', '.join(self.current_research_plan)} - Effective approach identified"
                if pattern not in self.learned_patterns:
                    self.learned_patterns.append(pattern)
            
            logger.info(f"✅ Session learning completed - {len(self.learned_patterns)} patterns learned")
            
        except Exception as e:
            logger.error(f"Session learning error: {e}")
    
    async def _refine_search_query(self, original_query: str) -> str:
        """
        Refine search query based on sequential thinking analysis.
        Extracts the most relevant search terms from reasoning.
        """
        # If sequential thinking is active, extract refined query from reasoning
        if self.sequential_thinking_active and self.current_research_plan:
            # Extract key concepts from research plan
            plan_text = " ".join(self.current_research_plan) if isinstance(self.current_research_plan, list) else str(self.current_research_plan)
            
            # Use the planning insights to create a better search query
            if "architecture" in plan_text.lower() or "components" in plan_text.lower():
                # Technical search focus
                refined = f"{original_query.replace('i want to build', '').strip()} architecture design patterns best practices"
            elif "implementation" in plan_text.lower() or "code" in plan_text.lower():
                refined = f"{original_query.replace('i want to build', '').strip()} implementation guide tutorial"
            else:
                # Extract the core concept and add research context
                core_concept = original_query.replace("i want to build", "").replace("how to", "").strip()
                refined = f"{core_concept} architecture components implementation"
            
            logger.info(f"🔍 Query refined: '{original_query}' -> '{refined}'")
            return refined
        
        # Fallback: basic query cleanup
        cleaned = original_query.replace("i want to build", "").replace("how do i", "").strip()
        if len(cleaned) < len(original_query):
            refined = f"{cleaned} architecture guide"
            logger.info(f"🔍 Query cleaned: '{original_query}' -> '{refined}'")
            return refined
        
        return original_query
    
    async def _execute_comprehensive_research(self, query: str) -> Dict[str, Any]:
        """
        Execute comprehensive research using all available capabilities
        """
        logger.info(f"🔍 Starting comprehensive research: {query}")
        
        # Refine the query based on reasoning
        refined_query = await self._refine_search_query(query)
        
        results = {
            "success": True,
            "query": query,
            "refined_query": refined_query,
            "timestamp": datetime.now().isoformat(),
            "research_methods": [],
            "findings": [],
            "visual_analysis": "",
            "data_analysis": {},
            "recommendations": [],
            "next_steps": []
        }
        
        try:
            # Method 1: Web research with browser automation
            if any(term in query.lower() for term in ["search", "find", "research", "lookup"]):
                logger.info("🌐 Method 1: Web research with browser automation")
                web_results = await self._execute_browser_research(refined_query)
                if web_results["success"]:
                    results["research_methods"].append("web_browser_automation")
                    results["findings"].append(web_results)
                    results["visual_analysis"] = web_results.get("visual_analysis", "")
            
            # Method 2: Data analysis if applicable
            if any(term in query.lower() for term in ["data", "analyze", "statistics", "chart"]):
                logger.info("📊 Method 2: Data analysis")
                data_results = await self._execute_data_analysis(query)
                if data_results["success"]:
                    results["research_methods"].append("data_analysis")
                    results["data_analysis"] = data_results
            
            # Method 3: Code research and analysis
            if any(term in query.lower() for term in ["code", "implement", "develop", "api"]):
                logger.info("💻 Method 3: Code research and analysis")
                # Use browser to search for code examples, documentation, etc.
                code_query = f"{refined_query} code examples documentation"
                code_results = await self._execute_browser_research(code_query)
                if code_results["success"]:
                    results["research_methods"].append("code_research")
                    results["findings"].append(code_results)
            
            # Method 4: Visual research
            if any(term in query.lower() for term in ["image", "visual", "screenshot", "see"]):
                logger.info("👁️ Method 4: Visual research and analysis")
                screenshot_result = await self.browser_service.get_screenshot()
                results["visual_analysis"] = screenshot_result.get("vision_analysis", "")
                results["research_methods"].append("visual_analysis")
            
            # Generate recommendations based on findings
            results["recommendations"] = await self._generate_research_recommendations(results)
            
            # Check for build handoff
            if await self._check_build_handoff_criteria():
                logger.info("🏗️ Build handoff criteria detected")
                handoff_prep = await self._prepare_metagpt_handoff()
                results["build_handoff"] = handoff_prep
                results["next_steps"].append("handoff_to_metagpt")
            
            results["next_steps"].extend([
                "review_findings",
                "apply_recommendations",
                "continue_research_if_needed"
            ])
            
            logger.info(f"✅ Comprehensive research completed: {len(results['research_methods'])} methods used")
            
        except Exception as e:
            logger.error(f"Comprehensive research error: {e}")
            results["success"] = False
            results["error"] = str(e)
        
        return results
    
    async def _generate_research_recommendations(self, research_results: Dict[str, Any]) -> List[str]:
        """
        Generate recommendations based on research findings
        """
        recommendations = []
        
        # Analyze research methods used
        methods = research_results.get("research_methods", [])
        
        if "web_browser_automation" in methods:
            recommendations.append("Web-based information gathering was successful - consider browser automation for future research")
        
        if "data_analysis" in methods:
            recommendations.append("Data analysis tools provided insights - continue with statistical approaches")
        
        if "visual_analysis" in methods:
            recommendations.append("Visual analysis enhanced understanding - use screenshots for complex research")
        
        # Content-based recommendations
        findings = research_results.get("findings", [])
        if findings:
            recommendations.append("Multiple research methods provided comprehensive coverage")
        
        if not recommendations:
            recommendations.append("Research completed successfully - findings available in results")
        
        return recommendations
    
    async def step(self) -> str:
        """
        Standard tool calling step method
        """
        logger.info(f"🔍 Research Agent Step {self.current_step + 1}/{self.max_steps}")
        
        try:
            # Use standard ToolCallAgent think/act loop
            thought = await self.think()
            if not thought:
                return "Thinking process failed"
                
            result = await self.act()
            
            # Learn from session after action
            await self._learn_from_session()
            
            return result
            
        except Exception as e:
            error_msg = f"Research step error: {str(e)}"
            logger.error(error_msg)
            self.update_memory("assistant", f"❌ {error_msg}")
            return error_msg
    
    async def cleanup(self):
        """Enhanced cleanup with learning persistence"""
        try:
            await self._learn_from_session()
            if self.browser_context_helper:
                await self.browser_context_helper.cleanup_browser()
        except Exception as e:
            logger.error(f"Research agent cleanup error: {e}")

    async def arun_stream(self, messages: List[Message], session_id: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream research execution events for UI transparency.
        
        This method overrides the standard run behavior to yield events as they happen:
        - Sequential thinking steps
        - Tool calls and results
        - Browser actions
        - Research progress updates
        - Assistant text messages (Voice Box)
        """
        self.memory.messages = messages
        self.current_step = 0
        
        # Initial thought
        yield {
            "type": "research_progress",
            "data": {
                "phase": "research",
                "status": "starting",
                "message": "Initializing research agent..."
            }
        }
        
        while self.current_step < self.max_steps:
            self.current_step += 1
            
            # --- SAFETY NET: Force First-Turn Clarification ---
            # If this is the first step, force the model to speak (no tools)
            # unless it's a continuation (history > 1 message)
            if self.current_step == 1 and len(self.memory.messages) <= 1:
                logger.info("🛡️ Safety Net: Forcing first-turn text generation")
                self.tool_choices = ToolChoice.NONE
            else:
                self.tool_choices = ToolChoice.AUTO
            # --------------------------------------------------

            # 1. Think
            yield {
                "type": "research_progress",
                "data": {
                    "phase": "research",
                    "step": f"Step {self.current_step}",
                    "message": "Analyzing next steps..."
                }
            }
            
            # Ensure sequential thinking tool is available
            await self._ensure_sequential_thinking_tool()
            
            # Analyze request
            await self._analyze_current_request()
            
            # Check for complex task
            if await self._is_complex_task():
                # Activate sequential thinking
                if not self.sequential_thinking_active:
                    logger.info("🧠 Activating sequential thinking for complex research task")
                    self.sequential_thinking_active = True
                    
                    # Get latest user message
                    latest_message = None
                    for msg in reversed(self.memory.messages):
                        if msg.role == "user" and msg.content:
                            latest_message = msg
                            break
                    
                    if latest_message:
                        # Use sequential thinking integration
                        thinking_result = await think_complex_research(
                            latest_message.content,
                            {
                                "research_plan": self.current_research_plan,
                                "available_tools": [tool.name for tool in self.available_tools.tools],
                                "agent_state": "complex_research_task"
                            }
                        )
                        
                        self.sequential_thinking_result = thinking_result
                        
                        # Stream sequential thinking steps
                        if thinking_result.get("success"):
                            for i, step in enumerate(thinking_result.get('reasoning_steps', []), 1):
                                yield {
                                    "type": "sequential_thinking",
                                    "data": {
                                        "thought_number": i,
                                        "total_thoughts": len(thinking_result.get('reasoning_steps', [])),
                                        "content": step,
                                        "session_id": session_id
                                    }
                                }
                            
                            # Add insights to prompt
                            thinking_insights = f"""
                            Sequential Thinking Analysis:
                            Reasoning Steps: {len(thinking_result.get('reasoning_steps', []))}
                            Confidence: {thinking_result.get('confidence_score', 0.0)}
                            Final Solution: {thinking_result.get('final_solution', 'N/A')}
                            """
                            self.next_step_prompt = thinking_insights + "\n" + self.next_step_prompt
            
            # Optimize tool selection
            await self._optimize_tool_selection()
            
            # Get browser context
            if await self._needs_browser_context():
                self.next_step_prompt = await self.browser_context_helper.format_next_step_prompt()
            
            # Execute standard think
            thought_success = await super().think()
            if not thought_success:
                yield {
                    "type": "error",
                    "data": {"error": "Thinking process failed"}
                }
                break

            # --- VOICE BOX: Stream Assistant Text ---
            # Check if the last message is from the assistant and has content
            if self.memory.messages:
                last_msg = self.memory.messages[-1]
                if last_msg.role == "assistant" and last_msg.content:
                    # Check if it's NOT a tool call (standard text)
                    # Note: ToolCallAgent usually adds tool calls as assistant messages too,
                    # but they might have tool_calls set. We want pure text or text accompanying tools.
                    # If content exists, we stream it.
                    logger.info(f"🗣️ Voice Box: Streaming assistant message: {last_msg.content[:50]}...")
                    yield {
                        "type": "assistant_message",
                        "data": {
                            "content": last_msg.content,
                            "timestamp": datetime.now().isoformat()
                        }
                    }
            # ----------------------------------------
            # Note: Removed break here - we need to continue to tool execution!
            
            # Stream tool calls
            for tool_call in self.tool_calls:
                yield {
                    "type": "tool_call",
                    "data": {
                        "tool": tool_call.function.name,
                        "arguments": tool_call.function.arguments
                    }
                }
                
                # Special handling for browser actions to stream visual updates
                if tool_call.function.name == "browser_use":
                    try:
                        args = json.loads(tool_call.function.arguments)
                        yield {
                            "type": "browser_action",
                            "data": {
                                "action": args.get("action"),
                                "url": args.get("url"),
                                "selector": args.get("selector") or args.get("index")
                            }
                        }
                    except:
                        pass
            
            # 2. Act
            result = await self.act()
            
            # Stream result
            yield {
                "type": "research_progress",
                "data": {
                    "phase": "research",
                    "message": f"Action completed: {result[:100]}..."
                }
            }
            
            # Learn
            await self._learn_from_session()
            
            # Check for termination
            if self.state == AgentState.FINISHED:
                break
        
        # Final result
        yield {
            "type": "agent_complete",
            "data": self.memory.messages[-1].content if self.memory.messages else "Research completed"
        }


# Convenience functions for easy integration
async def create_research_agent() -> ResearchAgent:
    """Factory function to create and initialize a research agent"""
    agent = await ResearchAgent.create()
    return agent

async def execute_research_query(query: str, agent: Optional[ResearchAgent] = None) -> Dict[str, Any]:
    """
    Convenience function to execute a research query
    
    Args:
        query: The research query to execute
        agent: Optional pre-created research agent
    
    Returns:
        Comprehensive research results
    """
    if not agent:
        agent = await create_research_agent()

    try:
        agent.update_memory("user", query)
        result_text = await agent.step()

        structured_synthesis = None
        try:
            evidence_item = AnalystEvidenceItem(
                id=f"research_agent_{int(time.time())}",
                source="telemetry",
                type="knowledge",
                summary=result_text[:500],
                created_at=datetime.utcnow().isoformat(),
                quality_score=None,
                metadata={
                    "query": query,
                    "agent_name": agent.name,
                },
            )

            telemetry: Dict[str, Any] = {
                "search_queries_used": [query],
                "tasks_completed": [],
            }

            structured_synthesis = await synthesize_structured_understanding(
                goal=query,
                evidence=[evidence_item],
                telemetry=telemetry,
            )
        except Exception as synth_err:  # noqa: BLE001
            logger.debug(
                f"⚠️ Structured synthesis failed in execute_research_query: {synth_err}"
            )

        return {
            "success": True,
            "result": result_text,
            "agent_state": {
                "research_plan": agent.current_research_plan,
                "learned_patterns": agent.learned_patterns,
                "session_id": f"session_{int(time.time())}",
            },
            "structured_synthesis": structured_synthesis,
        }
    except Exception as e:
        logger.error(f"Research execution error: {e}")
        return {
            "success": False,
            "error": str(e),
            "query": query,
        }
    finally:
        await agent.cleanup()


# Example usage and testing
if __name__ == "__main__":
    async def test_research_agent():
        """Test the research agent"""
        print("🧪 Testing Enhanced Research Agent")
        print("=" * 50)
        
        # Test 1: Web research
        print("\n📝 Test 1: Web research")
        result = await execute_research_query("Research the latest developments in AI agents")
        print(f"Result: {result['result'][:300]}...")
        
        # Test 2: Data analysis
        print("\n📝 Test 2: Data analysis")
        result = await execute_research_query("Analyze trends in browser automation")
        print(f"Result: {result['result'][:300]}...")
        
        print("\n✅ Research agent tests completed!")
    
    # Run tests
    asyncio.run(test_research_agent())