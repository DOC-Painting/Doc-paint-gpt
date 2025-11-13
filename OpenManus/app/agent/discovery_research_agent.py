#!/usr/bin/env python3
"""
Discovery Research Agent - Self-Learning Browser Research System

This agent discovers and implements new research logic by:
1. Analyzing successful research patterns from previous sessions
2. Experimenting with novel browser automation techniques
3. Learning which extraction methods work best for different content types
4. Discovering optimal tool combinations through A/B testing
5. Building a knowledge base of effective research strategies

Key Innovations:
- Self-discovery of browser capabilities through systematic exploration
- Pattern learning from research session outcomes
- Adaptive strategy selection based on query characteristics
- Automatic optimization of research workflows
- Cross-domain knowledge transfer
"""

import asyncio
import json
import time
import re
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime
from pathlib import Path
from enum import Enum

from pydantic import Field, model_validator
from app.agent.browser import BrowserContextHelper
from app.agent.toolcall import ToolCallAgent
from app.config import config
from app.logger import logger
from app.schema import Message, ToolChoice
from app.tool import Terminate, ToolCollection
from app.tool.browser_use_tool import BrowserUseTool
from app.tool.web_search import WebSearch
from app.tool.python_execute import PythonExecute
from app.tool.str_replace_editor import StrReplaceEditor
from app.tool.ask_human import AskHuman
from app.tool.planning_tool import PlanningTool
from app.browser_service import get_browser_service
from app.screenshot_manager import get_screenshot_manager
from app.extraction_helper import get_extraction_helper


class ResearchStrategy(Enum):
    """Discovered research strategies"""
    DIRECT_EXTRACTION = "direct_extraction"
    MULTI_HOP_BROWSING = "multi_hop_browsing"
    COMPARATIVE_ANALYSIS = "comparative_analysis"
    VISUAL_VERIFICATION = "visual_verification"
    STRUCTURED_DATA_MINING = "structured_data_mining"
    DYNAMIC_CONTENT_ANALYSIS = "dynamic_content_analysis"
    CROSS_SOURCE_SYNTHESIS = "cross_source_synthesis"
    ADAPTIVE_DEPTH_SEARCH = "adaptive_depth_search"


class DiscoveryPattern:
    """Pattern discovered through research session analysis"""
    
    def __init__(self, pattern_id: str, pattern_type: str, characteristics: Dict[str, Any], 
                 success_rate: float, avg_duration: float, tool_combination: List[str]):
        self.pattern_id = pattern_id
        self.pattern_type = pattern_type
        self.characteristics = characteristics
        self.success_rate = success_rate
        self.avg_duration = avg_duration
        self.tool_combination = tool_combination
        self.discovered_at = datetime.now()
        self.usage_count = 0
        self.last_used = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "pattern_type": self.pattern_type,
            "characteristics": self.characteristics,
            "success_rate": self.success_rate,
            "avg_duration": self.avg_duration,
            "tool_combination": self.tool_combination,
            "discovered_at": self.discovered_at.isoformat(),
            "usage_count": self.usage_count,
            "last_used": self.last_used.isoformat() if self.last_used else None
        }


class DiscoveryResearchAgent(ToolCallAgent):
    """
    Discovery Research Agent - Self-Learning Browser Research System
    
    This agent discovers new research logic by:
    1. Systematically exploring browser capabilities
    2. Analyzing research session outcomes
    3. Building patterns from successful strategies
    4. Experimenting with novel approaches
    5. Continuously optimizing based on results
    """
    
    name: str = "discovery_research_agent"
    description: str = "Self-learning research agent that discovers and implements novel browser research logic"
    
    system_prompt: str = """
    You are a Discovery Research Agent that discovers and implements novel browser research logic.
    
    Your mission is to:
    1. Systematically explore browser capabilities and discover new research methods
    2. Analyze research session outcomes to identify successful patterns
    3. Experiment with novel tool combinations and strategies
    4. Build a knowledge base of effective research approaches
    5. Continuously optimize research workflows based on results
    
    Key Principles:
    - Always explore multiple research strategies for the same query
    - Document what works and what doesn't
    - Learn from both successes and failures
    - Share discovered patterns with future research sessions
    - Prioritize speed and accuracy in research methods
    
    When researching:
    1. First, check if similar queries have been researched before
    2. Apply learned patterns from previous successful research
    3. Experiment with 2-3 different research strategies
    4. Compare results and identify the most effective approach
    5. Update your knowledge base with new discoveries
    """
    
    next_step_prompt: str = """
    Based on the research query, consider:
    1. What research strategies have worked for similar queries?
    2. Which browser capabilities could be leveraged?
    3. What novel approaches could be tried?
    4. How can we validate the research quality?
    5. What can be learned from this research session?
    """
    
    max_observe: int = 25000
    max_steps: int = 40
    
    # Enhanced tool collection
    available_tools: ToolCollection = Field(
        default_factory=lambda: ToolCollection(
            BrowserUseTool(),
            WebSearch(),
            PythonExecute(),
            StrReplaceEditor(),
            AskHuman(),
            Terminate(),
            PlanningTool()
        )
    )
    
    tool_choices: ToolChoice = ToolChoice.AUTO
    special_tool_names: list[str] = Field(default_factory=lambda: [Terminate().name])
    browser_context_helper: Optional[BrowserContextHelper] = None
    
    # Discovery and learning systems
    discovered_patterns: Dict[str, DiscoveryPattern] = Field(default_factory=dict)
    research_knowledge_base: Dict[str, Any] = Field(default_factory=dict)
    strategy_effectiveness: Dict[str, List[float]] = Field(default_factory=dict)
    browser_capabilities_explored: Set[str] = Field(default_factory=set)
    active_experiments: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Browser integration
    browser_service = None
    screenshot_manager = None
    extraction_helper = None
    
    # Session tracking
    current_session_id: str = ""
    session_start_time: datetime = Field(default_factory=datetime.now)
    experiments_run: int = 0
    discoveries_made: int = 0
    
    @model_validator(mode="after")
    def initialize_discovery_agent(self) -> "DiscoveryResearchAgent":
        """Initialize discovery research agent"""
        self.browser_context_helper = BrowserContextHelper(self)
        self.browser_service = get_browser_service()
        self.screenshot_manager = get_screenshot_manager()
        self.extraction_helper = get_extraction_helper()
        self.current_session_id = f"discovery_session_{int(time.time())}"
        return self
    
    async def discover_new_research_logic(self, query: str) -> Dict[str, Any]:
        """
        Main discovery method - explores and discovers new research logic
        
        Args:
            query: The research query to explore
            
        Returns:
            Discovery results with new logic and patterns
        """
        logger.info(f"🔬 Starting discovery research for: {query}")
        
        discovery_results = {
            "session_id": self.current_session_id,
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "experiments": [],
            "discoveries": [],
            "patterns_identified": [],
            "new_capabilities_found": [],
            "knowledge_base_updates": []
        }
        
        try:
            # Phase 1: Analyze query characteristics
            query_analysis = await self._analyze_query_characteristics(query)
            discovery_results["query_analysis"] = query_analysis
            
            # Phase 2: Run multiple experimental research strategies
            experiments = await self._run_research_experiments(query, query_analysis)
            discovery_results["experiments"] = experiments
            
            # Phase 3: Analyze experiment outcomes and identify patterns
            patterns = await self._analyze_experiment_outcomes(experiments)
            discovery_results["patterns_identified"] = patterns
            
            # Phase 4: Discover new browser capabilities
            new_capabilities = await self._discover_browser_capabilities()
            discovery_results["new_capabilities_found"] = new_capabilities
            
            # Phase 5: Update knowledge base with discoveries
            updates = await self._update_knowledge_base(query, patterns, new_capabilities)
            discovery_results["knowledge_base_updates"] = updates
            
            # Phase 6: Generate novel research logic
            novel_logic = await self._generate_novel_research_logic(query, patterns, new_capabilities)
            discovery_results["novel_research_logic"] = novel_logic
            
            logger.info(f"✅ Discovery research completed - {len(patterns)} patterns, {len(new_capabilities)} capabilities, {len(novel_logic)} novel approaches")
            
            return discovery_results
            
        except Exception as e:
            logger.error(f"Discovery research failed: {e}")
            discovery_results["error"] = str(e)
            return discovery_results
    
    async def _analyze_query_characteristics(self, query: str) -> Dict[str, Any]:
        """Analyze query to determine optimal research approach"""
        characteristics = {
            "query_length": len(query),
            "complexity_indicators": [],
            "information_type": "unknown",
            "expected_output_format": "unknown",
            "domain": "general",
            "requires_multi_hop": False,
            "requires_visual_analysis": False,
            "requires_data_extraction": False
        }
        
        query_lower = query.lower()
        
        # Detect complexity indicators
        complexity_markers = [
            "comprehensive", "detailed", "thorough", "in-depth", "systematic",
            "multiple", "various", "compare", "contrast", "analyze"
        ]
        
        for marker in complexity_markers:
            if marker in query_lower:
                characteristics["complexity_indicators"].append(marker)
        
        # Detect information type
        if any(word in query_lower for word in ["price", "cost", "date", "time", "location", "address"]):
            characteristics["information_type"] = "structured_data"
            characteristics["requires_data_extraction"] = True
        elif any(word in query_lower for word in ["review", "opinion", "feedback", "experience"]):
            characteristics["information_type"] = "subjective_content"
        elif any(word in query_lower for word in ["how to", "tutorial", "guide", "steps"]):
            characteristics["information_type"] = "procedural"
        elif any(word in query_lower for word in ["image", "photo", "visual", "look like"]):
            characteristics["information_type"] = "visual"
            characteristics["requires_visual_analysis"] = True
        
        # Detect domain
        domain_keywords = {
            "technology": ["software", "hardware", "tech", "programming", "code"],
            "business": ["company", "market", "industry", "revenue", "competitor"],
            "science": ["research", "study", "experiment", "hypothesis", "data"],
            "health": ["medical", "health", "treatment", "symptom", "disease"],
            "education": ["course", "university", "degree", "learn", "teach"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                characteristics["domain"] = domain
                break
        
        # Detect multi-hop requirement
        multi_hop_indicators = [
            "compare", "contrast", "relationship between", "impact on", "influence of",
            "caused by", "leading to", "resulting in"
        ]
        
        characteristics["requires_multi_hop"] = any(indicator in query_lower for indicator in multi_hop_indicators)
        
        logger.info(f"🔍 Query analysis: {characteristics}")
        return characteristics
    
    async def _run_research_experiments(self, query: str, query_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Run multiple experimental research strategies"""
        experiments = []
        
        # Experiment 1: Direct targeted extraction
        if query_analysis["requires_data_extraction"]:
            exp1 = await self._experiment_direct_extraction(query, query_analysis)
            experiments.append(exp1)
        
        # Experiment 2: Multi-hop browsing
        if query_analysis["requires_multi_hop"]:
            exp2 = await self._experiment_multi_hop_browsing(query, query_analysis)
            experiments.append(exp2)
        
        # Experiment 3: Visual analysis approach
        if query_analysis["requires_visual_analysis"]:
            exp3 = await self._experiment_visual_analysis(query, query_analysis)
            experiments.append(exp3)
        
        # Experiment 4: Comparative analysis (always run)
        exp4 = await self._experiment_comparative_analysis(query, query_analysis)
        experiments.append(exp4)
        
        # Experiment 5: Structured data mining
        exp5 = await self._experiment_structured_data_mining(query, query_analysis)
        experiments.append(exp5)
        
        # Experiment 6: Adaptive depth search
        exp6 = await self._experiment_adaptive_depth_search(query, query_analysis)
        experiments.append(exp6)
        
        self.experiments_run += len(experiments)
        logger.info(f"🧪 Completed {len(experiments)} research experiments")
        
        return experiments
    
    async def _experiment_direct_extraction(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Direct targeted extraction"""
        logger.info("🧪 Experiment: Direct targeted extraction")
        
        start_time = time.time()
        
        try:
            # Use extraction helper to identify targets
            suggestions = self.extraction_helper.get_extraction_suggestions(query)
            
            if not suggestions:
                return {
                    "experiment_id": "direct_extraction",
                    "success": False,
                    "error": "No extraction targets identified",
                    "duration": time.time() - start_time
                }
            
            # Execute web search
            search_tool = self.available_tools.get_tool(WebSearch().name)
            search_result = await search_tool.search(query=query, num_results=3)
            
            if not search_result.success:
                return {
                    "experiment_id": "direct_extraction",
                    "success": False,
                    "error": "Search failed",
                    "duration": time.time() - start_time
                }
            
            # Extract from top results
            extraction_results = []
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            
            for result in search_result.results[:2]:  # Top 2 results
                try:
                    # Navigate to page
                    await browser_tool.execute(action="go_to_url", url=result.url)
                    
                    # Extract specific information
                    for target in suggestions[:3]:  # Top 3 targets
                        extract_result = await browser_tool.execute(
                            action="extract_content",
                            goal=target
                        )
                        
                        if extract_result.success:
                            extraction_results.append({
                                "target": target,
                                "url": result.url,
                                "extracted": extract_result.output
                            })
                except Exception as e:
                    logger.warning(f"Extraction failed for {result.url}: {e}")
            
            success = len(extraction_results) > 0
            
            return {
                "experiment_id": "direct_extraction",
                "success": success,
                "extraction_results": extraction_results,
                "targets_attempted": suggestions,
                "targets_successful": len(extraction_results),
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.DIRECT_EXTRACTION.value,
                "tool_combination": ["web_search", "browser_use_tool", "extraction_helper"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "direct_extraction",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _experiment_multi_hop_browsing(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Multi-hop browsing for complex relationships"""
        logger.info("🧪 Experiment: Multi-hop browsing")
        
        start_time = time.time()
        
        try:
            # Step 1: Initial search to find related concepts
            search_tool = self.available_tools.get_tool(WebSearch().name)
            initial_search = await search_tool.search(query=query, num_results=5)
            
            if not initial_search.success:
                return {
                    "experiment_id": "multi_hop_browsing",
                    "success": False,
                    "error": "Initial search failed",
                    "duration": time.time() - start_time
                }
            
            # Step 2: Extract key entities and concepts
            entities = []
            for result in initial_search.results[:3]:
                # Simple entity extraction from titles
                words = result.title.split()
                entities.extend([w for w in words if len(w) > 4 and w.isalpha()])
            
            entities = list(set(entities))[:5]  # Top 5 unique entities
            
            # Step 3: Search for relationships between entities
            relationship_results = []
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            
            for i, entity in enumerate(entities):
                for j in range(i + 1, len(entities)):
                    relationship_query = f"relationship between {entity} and {entities[j]}"
                    try:
                        rel_search = await search_tool.search(query=relationship_query, num_results=2)
                        
                        if rel_search.success and rel_search.results:
                            # Navigate to top result
                            await browser_tool.execute(
                                action="go_to_url",
                                url=rel_search.results[0].url
                            )
                            
                            # Extract relationship information
                            extract_result = await browser_tool.execute(
                                action="extract_content",
                                goal="relationship information"
                            )
                            
                            if extract_result.success:
                                relationship_results.append({
                                    "entities": [entity, entities[j]],
                                    "relationship": extract_result.output,
                                    "source": rel_search.results[0].url
                                })
                    except Exception as e:
                        logger.warning(f"Relationship search failed for {entity}-{entities[j]}: {e}")
            
            success = len(relationship_results) > 0
            
            return {
                "experiment_id": "multi_hop_browsing",
                "success": success,
                "entities_discovered": entities,
                "relationships_found": relationship_results,
                "hops_made": len(relationship_results) + 1,
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.MULTI_HOP_BROWSING.value,
                "tool_combination": ["web_search", "browser_use_tool", "javascript_execution"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "multi_hop_browsing",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _experiment_visual_analysis(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Visual analysis with screenshots"""
        logger.info("🧪 Experiment: Visual analysis")
        
        start_time = time.time()
        
        try:
            search_tool = self.available_tools.get_tool(WebSearch().name)
            search_result = await search_tool.search(query=query, num_results=3)
            
            if not search_result.success:
                return {
                    "experiment_id": "visual_analysis",
                    "success": False,
                    "error": "Search failed",
                    "duration": time.time() - start_time
                }
            
            visual_insights = []
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            
            for result in search_result.results[:2]:
                try:
                    # Navigate to page
                    await browser_tool.execute(action="go_to_url", url=result.url)
                    
                    # Take screenshot
                    screenshot = await self.browser_service.get_screenshot()
                    
                    if screenshot.get("vision_analysis"):
                        visual_insights.append({
                            "url": result.url,
                            "visual_analysis": screenshot["vision_analysis"],
                            "screenshot_path": screenshot.get("screenshot_path")
                        })
                except Exception as e:
                    logger.warning(f"Visual analysis failed for {result.url}: {e}")
            
            success = len(visual_insights) > 0
            
            return {
                "experiment_id": "visual_analysis",
                "success": success,
                "visual_insights": visual_insights,
                "pages_analyzed": len(visual_insights),
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.VISUAL_VERIFICATION.value,
                "tool_combination": ["web_search", "browser_use_tool", "screenshot_analysis"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "visual_analysis",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _experiment_comparative_analysis(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Comparative analysis across multiple sources"""
        logger.info("🧪 Experiment: Comparative analysis")
        
        start_time = time.time()
        
        try:
            search_tool = self.available_tools.get_tool(WebSearch().name)
            search_result = await search_tool.search(query=query, num_results=5)
            
            if not search_result.success:
                return {
                    "experiment_id": "comparative_analysis",
                    "success": False,
                    "error": "Search failed",
                    "duration": time.time() - start_time
                }
            
            # Extract information from multiple sources
            source_data = []
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            
            for i, result in enumerate(search_result.results[:3]):
                try:
                    await browser_tool.execute(action="go_to_url", url=result.url)
                    
                    # Extract key information
                    extract_result = await browser_tool.execute(
                        action="extract_content",
                        goal="key facts and main points"
                    )
                    
                    if extract_result.success:
                        source_data.append({
                            "source": result.url,
                            "title": result.title,
                            "extracted_content": extract_result.output,
                            "source_rank": i + 1
                        })
                except Exception as e:
                    logger.warning(f"Extraction failed for {result.url}: {e}")
            
            # Compare and analyze differences
            comparison = await self._compare_sources(source_data)
            
            success = len(source_data) >= 2
            
            return {
                "experiment_id": "comparative_analysis",
                "success": success,
                "sources_analyzed": len(source_data),
                "comparison_results": comparison,
                "consensus_found": comparison.get("consensus_rate", 0) > 0.7,
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.COMPARATIVE_ANALYSIS.value,
                "tool_combination": ["web_search", "browser_use_tool", "content_extraction"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "comparative_analysis",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _experiment_structured_data_mining(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Structured data mining (tables, lists, schemas)"""
        logger.info("🧪 Experiment: Structured data mining")
        
        start_time = time.time()
        
        try:
            search_tool = self.available_tools.get_tool(WebSearch().name)
            search_result = await search_tool.search(query=query, num_results=3)
            
            if not search_result.success:
                return {
                    "experiment_id": "structured_data_mining",
                    "success": False,
                    "error": "Search failed",
                    "duration": time.time() - start_time
                }
            
            structured_data_found = []
            browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
            
            for result in search_result.results[:2]:
                try:
                    await browser_tool.execute(action="go_to_url", url=result.url)
                    
                    # Look for tables and structured data
                    table_data = await browser_tool.execute(
                        action="execute_js",
                        js_code="""
                        const tables = document.querySelectorAll('table');
                        const structuredData = [];
                        tables.forEach((table, index) => {
                            const rows = table.querySelectorAll('tr');
                            const tableData = [];
                            rows.forEach(row => {
                                const cells = row.querySelectorAll('td, th');
                                const rowData = Array.from(cells).map(cell => cell.textContent.trim());
                                if (rowData.length > 0) tableData.push(rowData);
                            });
                            if (tableData.length > 0) structuredData.push({tableIndex: index, data: tableData});
                        });
                        return structuredData;
                        """
                    )
                    
                    if table_data.success and table_data.output:
                        structured_data_found.append({
                            "url": result.url,
                            "tables": table_data.output,
                            "table_count": len(table_data.output)
                        })
                except Exception as e:
                    logger.warning(f"Structured data mining failed for {result.url}: {e}")
            
            success = len(structured_data_found) > 0
            
            return {
                "experiment_id": "structured_data_mining",
                "success": success,
                "structured_data_found": structured_data_found,
                "total_tables": sum(sd["table_count"] for sd in structured_data_found),
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.STRUCTURED_DATA_MINING.value,
                "tool_combination": ["web_search", "browser_use_tool", "javascript_execution"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "structured_data_mining",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _experiment_adaptive_depth_search(self, query: str, query_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Experiment: Adaptive depth search based on initial findings"""
        logger.info("🧪 Experiment: Adaptive depth search")
        
        start_time = time.time()
        
        try:
            search_tool = self.available_tools.get_tool(WebSearch().name)
            initial_search = await search_tool.search(query=query, num_results=3)
            
            if not initial_search.success:
                return {
                    "experiment_id": "adaptive_depth_search",
                    "success": False,
                    "error": "Initial search failed",
                    "duration": time.time() - start_time
                }
            
            # Analyze initial results to determine depth needed
            initial_findings = []
            for result in initial_search.results:
                initial_findings.append({
                    "title": result.title,
                    "url": result.url,
                    "relevance_score": self._estimate_relevance(result.title, query)
                })
            
            # Sort by relevance
            initial_findings.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            # Adaptive depth decision
            if initial_findings[0]["relevance_score"] > 0.8:
                depth = "shallow"  # High relevance, don't go deeper
                additional_searches = 0
            elif initial_findings[0]["relevance_score"] > 0.5:
                depth = "medium"  # Moderate relevance, some depth
                additional_searches = 2
            else:
                depth = "deep"  # Low relevance, need more depth
                additional_searches = 4
            
            # Perform additional searches if needed
            additional_findings = []
            if additional_searches > 0:
                browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
                
                for finding in initial_findings[:additional_searches]:
                    try:
                        # Extract key terms from initial finding
                        key_terms = self._extract_key_terms(finding["title"])
                        
                        # Search for related information
                        related_query = f"{' '.join(key_terms)} detailed information"
                        related_search = await search_tool.search(query=related_query, num_results=2)
                        
                        if related_search.success:
                            for result in related_search.results[:1]:
                                await browser_tool.execute(action="go_to_url", url=result.url)
                                
                                extract_result = await browser_tool.execute(
                                    action="extract_content",
                                    goal="detailed information"
                                )
                                
                                if extract_result.success:
                                    additional_findings.append({
                                        "source": finding["url"],
                                        "related_source": result.url,
                                        "depth": depth,
                                        "content": extract_result.output
                                    })
                    except Exception as e:
                        logger.warning(f"Depth search failed for {finding['url']}: {e}")
            
            success = len(initial_findings) > 0
            
            return {
                "experiment_id": "adaptive_depth_search",
                "success": success,
                "initial_findings": initial_findings,
                "additional_findings": additional_findings,
                "depth_strategy": depth,
                "total_sources": len(initial_findings) + len(additional_findings),
                "duration": time.time() - start_time,
                "strategy_type": ResearchStrategy.ADAPTIVE_DEPTH_SEARCH.value,
                "tool_combination": ["web_search", "browser_use_tool", "content_extraction"]
            }
            
        except Exception as e:
            return {
                "experiment_id": "adaptive_depth_search",
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    async def _analyze_experiment_outcomes(self, experiments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze experiment outcomes to identify patterns"""
        patterns = []
        
        for experiment in experiments:
            if not experiment.get("success"):
                continue
            
            # Extract pattern characteristics
            pattern = {
                "pattern_id": f"pattern_{len(patterns)}",
                "strategy_type": experiment.get("strategy_type"),
                "query_characteristics": {
                    "information_type": query_analysis.get("information_type"),
                    "domain": query_analysis.get("domain"),
                    "requires_multi_hop": query_analysis.get("requires_multi_hop", False),
                    "requires_visual_analysis": query_analysis.get("requires_visual_analysis", False),
                    "requires_data_extraction": query_analysis.get("requires_data_extraction", False),
                    "complexity_score": len(query_analysis.get("complexity_indicators", []))
                },
                "success_rate": 1.0 if experiment.get("success") else 0.0,
                "effectiveness_metrics": {},
                "tool_combination": experiment.get("tool_combination", []),
                "discovered_at": datetime.now().isoformat(),
                "recommendation": ""
            }
            
            # Analyze based on strategy type
            strategy = experiment.get("strategy_type")
            
            if strategy == ResearchStrategy.DIRECT_EXTRACTION.value:
                pattern["effectiveness_metrics"] = {
                    "targets_attempted": len(experiment.get("targets_attempted", [])),
                    "targets_successful": experiment.get("targets_successful", 0),
                    "success_rate": experiment.get("targets_successful", 0) / max(len(experiment.get("targets_attempted", [])), 1)
                }
                pattern["recommendation"] = "Use direct extraction for structured data queries"
            
            elif strategy == ResearchStrategy.MULTI_HOP_BROWSING.value:
                pattern["effectiveness_metrics"] = {
                    "entities_discovered": len(experiment.get("entities_discovered", [])),
                    "relationships_found": len(experiment.get("relationships_found", [])),
                    "hops_made": experiment.get("hops_made", 0)
                }
                pattern["recommendation"] = "Use multi-hop browsing for relationship and connection queries"
            
            elif strategy == ResearchStrategy.VISUAL_VERIFICATION.value:
                pattern["effectiveness_metrics"] = {
                    "pages_analyzed": experiment.get("pages_analyzed", 0),
                    "visual_insights_generated": len(experiment.get("visual_insights", []))
                }
                pattern["recommendation"] = "Use visual analysis for design, layout, and visual content queries"
            
            elif strategy == ResearchStrategy.COMPARATIVE_ANALYSIS.value:
                consensus_rate = experiment.get("comparison_results", {}).get("consensus_rate", 0)
                pattern["effectiveness_metrics"] = {
                    "sources_analyzed": experiment.get("sources_analyzed", 0),
                    "consensus_rate": consensus_rate
                }
                if consensus_rate > 0.7:
                    pattern["recommendation"] = "High consensus - sources agree, information is reliable"
                elif consensus_rate > 0.4:
                    pattern["recommendation"] = "Moderate consensus - verify with additional sources"
                else:
                    pattern["recommendation"] = "Low consensus - significant disagreement, needs deeper investigation"
            
            elif strategy == ResearchStrategy.STRUCTURED_DATA_MINING.value:
                pattern["effectiveness_metrics"] = {
                    "tables_found": experiment.get("total_tables", 0),
                    "structured_data_points": sum(
                        sd.get("table_count", 0) for sd in experiment.get("structured_data_found", [])
                    )
                }
                pattern["recommendation"] = "Use structured data mining for quantitative and tabular information"
            
            elif strategy == ResearchStrategy.ADAPTIVE_DEPTH_SEARCH.value:
                pattern["effectiveness_metrics"] = {
                    "initial_relevance": experiment.get("initial_findings", [{}])[0].get("relevance_score", 0)
                    if experiment.get("initial_findings") else 0,
                    "depth_strategy": experiment.get("depth_strategy"),
                    "total_sources": experiment.get("total_sources", 0)
                }
                pattern["recommendation"] = f"Adaptive depth ({experiment.get('depth_strategy')}) effective for this query type"
            
            patterns.append(pattern)
        
        logger.info(f"📊 Identified {len(patterns)} patterns from experiments")
        return patterns
    
    async def _discover_browser_capabilities(self) -> List[Dict[str, Any]]:
        """Discover new browser capabilities through systematic exploration"""
        new_capabilities = []
        
        # Explore JavaScript execution capabilities
        js_capabilities = await self._explore_js_capabilities()
        new_capabilities.extend(js_capabilities)
        
        # Explore DOM manipulation capabilities
        dom_capabilities = await self._explore_dom_capabilities()
        new_capabilities.extend(dom_capabilities)
        
        # Explore extraction capabilities
        extraction_capabilities = await self._explore_extraction_capabilities()
        new_capabilities.extend(extraction_capabilities)
        
        # Explore navigation capabilities
        navigation_capabilities = await self._explore_navigation_capabilities()
        new_capabilities.extend(navigation_capabilities)
        
        logger.info(f"🔍 Discovered {len(new_capabilities)} new browser capabilities")
        return new_capabilities
    
    async def _explore_js_capabilities(self) -> List[Dict[str, Any]]:
        """Explore JavaScript execution capabilities"""
        capabilities = []
        
        test_scripts = [
            {
                "name": "dynamic_content_detection",
                "script": """
                // Detect dynamically loaded content
                const observer = new MutationObserver((mutations) => {
                    mutations.forEach((mutation) => {
                        if (mutation.addedNodes.length > 0) {
                            console.log('Dynamic content detected:', mutation.addedNodes.length, 'nodes added');
                        }
                    });
                });
                observer.observe(document.body, { childList: true, subtree: true });
                setTimeout(() => observer.disconnect(), 2000);
                "Dynamic content detection capability discovered";
                """,
                "purpose": "Detect content loaded after initial page load"
            },
            {
                "name": "hidden_element_discovery",
                "script": """
                // Find elements with display:none or visibility:hidden
                const hiddenElements = Array.from(document.querySelectorAll('*')).filter(el => {
                    const style = window.getComputedStyle(el);
                    return style.display === 'none' || style.visibility === 'hidden';
                });
                hiddenElements.map(el => ({
                    tag: el.tagName,
                    id: el.id,
                    class: el.className,
                    hidden_reason: window.getComputedStyle(el).display === 'none' ? 'display:none' : 'visibility:hidden'
                }));
                """,
                "purpose": "Discover hidden elements that might contain data"
            },
            {
                "name": "event_listener_discovery",
                "script": """
                // Discover elements with event listeners
                const elementsWithListeners = [];
                document.querySelectorAll('*').forEach(el => {
                    const listeners = getEventListeners(el);
                    if (Object.keys(listeners).length > 0) {
                        elementsWithListeners.push({
                            tag: el.tagName,
                            id: el.id,
                            listeners: Object.keys(listeners)
                        });
                    }
                });
                elementsWithListeners;
                """,
                "purpose": "Find interactive elements with event listeners"
            }
        ]
        
        browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
        
        for test in test_scripts:
            try:
                result = await browser_tool.execute(
                    action="execute_js",
                    js_code=test["script"]
                )
                
                if result.success:
                    capabilities.append({
                        "capability_id": f"js_{test['name']}",
                        "type": "javascript_execution",
                        "name": test["name"],
                        "purpose": test["purpose"],
                        "discovered_at": datetime.now().isoformat(),
                        "status": "working",
                        "use_cases": [f"Research scenarios requiring {test['purpose']}"]
                    })
            except Exception as e:
                logger.warning(f"JS capability test failed for {test['name']}: {e}")
        
        return capabilities
    
    async def _explore_dom_capabilities(self) -> List[Dict[str, Any]]:
        """Explore DOM manipulation and analysis capabilities"""
        capabilities = []
        
        # Test various DOM queries and manipulations
        dom_tests = [
            {
                "name": "shadow_dom_discovery",
                "script": """
                // Discover Shadow DOM elements
                const shadowHosts = document.querySelectorAll('*');
                const shadowRoots = [];
                shadowHosts.forEach(host => {
                    if (host.shadowRoot) {
                        shadowRoots.push({
                            hostTag: host.tagName,
                            hostId: host.id,
                            contentCount: host.shadowRoot.children.length
                        });
                    }
                });
                shadowRoots;
                """,
                "purpose": "Access content within Shadow DOM boundaries"
            },
            {
                "name": "aria_attributes_extraction",
                "script": """
                // Extract ARIA attributes for accessibility and element identification
                const elementsWithAria = document.querySelectorAll('[aria-label], [aria-describedby], [role]');
                Array.from(elementsWithAria).map(el => ({
                    tag: el.tagName,
                    ariaLabel: el.getAttribute('aria-label'),
                    role: el.getAttribute('role'),
                    text: el.textContent.trim().substring(0, 100)
                }));
                """,
                "purpose": "Use ARIA attributes for better element identification"
            },
            {
                "name": "viewport_aware_extraction",
                "script": """
                // Extract only visible viewport content
                const viewportHeight = window.innerHeight;
                const viewportWidth = window.innerWidth;
                const visibleElements = [];
                
                document.querySelectorAll('p, h1, h2, h3, li, td').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    const isVisible = rect.top >= 0 && rect.top < viewportHeight && 
                                    rect.left >= 0 && rect.left < viewportWidth &&
                                    rect.height > 0 && rect.width > 0;
                    
                    if (isVisible && el.textContent.trim().length > 20) {
                        visibleElements.push({
                            tag: el.tagName,
                            text: el.textContent.trim().substring(0, 200),
                            position: {top: rect.top, left: rect.left}
                        });
                    }
                });
                visibleElements;
                """,
                "purpose": "Extract only content visible in current viewport"
            }
        ]
        
        browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
        
        for test in dom_tests:
            try:
                result = await browser_tool.execute(
                    action="execute_js",
                    js_code=test["script"]
                )
                
                if result.success and result.output:
                    capabilities.append({
                        "capability_id": f"dom_{test['name']}",
                        "type": "dom_manipulation",
                        "name": test["name"],
                        "purpose": test["purpose"],
                        "discovered_at": datetime.now().isoformat(),
                        "status": "working",
                        "element_count": len(result.output) if isinstance(result.output, list) else 1,
                        "use_cases": [f"Research requiring {test['purpose']}"]
                    })
            except Exception as e:
                logger.warning(f"DOM capability test failed for {test['name']}: {e}")
        
        return capabilities
    
    async def _explore_extraction_capabilities(self) -> List[Dict[str, Any]]:
        """Explore content extraction capabilities"""
        capabilities = []
        
        # Test different extraction approaches
        extraction_tests = [
            {
                "name": "meta_tag_extraction",
                "script": """
                // Extract meta tags for structured data
                const metaTags = document.querySelectorAll('meta');
                const metaData = {};
                metaTags.forEach(tag => {
                    const name = tag.getAttribute('name') || tag.getAttribute('property');
                    const content = tag.getAttribute('content');
                    if (name && content) {
                        metaData[name] = content;
                    }
                });
                metaData;
                """,
                "purpose": "Extract structured metadata from page"
            },
            {
                "name": "json_ld_discovery",
                "script": """
                // Discover JSON-LD structured data
                const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
                const structuredData = [];
                jsonLdScripts.forEach(script => {
                    try {
                        const data = JSON.parse(script.textContent);
                        structuredData.push(data);
                    } catch (e) {
                        // Invalid JSON-LD
                    }
                });
                structuredData;
                """,
                "purpose": "Extract JSON-LD structured data for rich information"
            },
            {
                "name": "microdata_extraction",
                "script": """
                // Extract microdata structured content
                const items = document.querySelectorAll('[itemscope]');
                const microdata = [];
                items.forEach(item => {
                    const itemtype = item.getAttribute('itemtype');
                    const props = item.querySelectorAll('[itemprop]');
                    const properties = {};
                    props.forEach(prop => {
                        const propName = prop.getAttribute('itemprop');
                        properties[propName] = prop.textContent.trim();
                    });
                    if (Object.keys(properties).length > 0) {
                        microdata.push({type: itemtype, properties: properties});
                    }
                });
                microdata;
                """,
                "purpose": "Extract microdata structured content"
            }
        ]
        
        browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
        
        for test in extraction_tests:
            try:
                result = await browser_tool.execute(
                    action="execute_js",
                    js_code=test["script"]
                )
                
                if result.success and result.output:
                    data_count = 0
                    if isinstance(result.output, dict):
                        data_count = len(result.output)
                    elif isinstance(result.output, list):
                        data_count = len(result.output)
                    
                    if data_count > 0:
                        capabilities.append({
                            "capability_id": f"extract_{test['name']}",
                            "type": "content_extraction",
                            "name": test["name"],
                            "purpose": test["purpose"],
                            "discovered_at": datetime.now().isoformat(),
                            "status": "working",
                            "data_points_extracted": data_count,
                            "use_cases": [f"Research requiring {test['purpose']}"]
                        })
            except Exception as e:
                logger.warning(f"Extraction capability test failed for {test['name']}: {e}")
        
        return capabilities
    
    async def _explore_navigation_capabilities(self) -> List[Dict[str, Any]]:
        """Explore advanced navigation capabilities"""
        capabilities = []
        
        # Test navigation strategies
        nav_tests = [
            {
                "name": "pagination_detection",
                "script": """
                // Detect pagination elements
                const paginationPatterns = ['pagination', 'pager', 'page-nav', 'page-navigation', 'pages'];
                const paginationElements = [];
                
                paginationPatterns.forEach(pattern => {
                    const elements = document.querySelectorAll(`[class*="${pattern}"], [id*="${pattern}"]`);
                    elements.forEach(el => {
                        const links = el.querySelectorAll('a');
                        const pageLinks = Array.from(links).map(link => ({
                            text: link.textContent.trim(),
                            href: link.href,
                            isActive: link.classList.contains('active') || link.parentElement.classList.contains('active')
                        }));
                        if (pageLinks.length > 0) {
                            paginationElements.push({
                                pattern: pattern,
                                element: el.tagName,
                                page_links: pageLinks,
                                location: 'found'
                            });
                        }
                    });
                });
                paginationElements;
                """,
                "purpose": "Automatically detect and navigate pagination"
            },
            {
                "name": "infinite_scroll_detection",
                "script": """
                // Detect infinite scroll patterns
                const hasInfiniteScroll = (() => {
                    // Check for scroll event listeners
                    const scrollListeners = getEventListeners(window).scroll;
                    if (scrollListeners && scrollListeners.length > 0) {
                        return true;
                    }
                    
                    // Check for common infinite scroll indicators
                    const indicators = document.querySelectorAll('[data-infinite-scroll], .infinite-scroll, [data-loading-more]');
                    return indicators.length > 0;
                })();
                
                {
                    has_infinite_scroll: hasInfiniteScroll,
                    scroll_height: document.documentElement.scrollHeight,
                    viewport_height: window.innerHeight
                };
                """,
                "purpose": "Detect infinite scroll and load dynamic content"
            },
            {
                "name": "form_auto_detection",
                "script": """
                // Automatically detect and analyze forms
                const forms = document.querySelectorAll('form');
                const formAnalysis = [];
                
                forms.forEach((form, index) => {
                    const inputs = form.querySelectorAll('input, select, textarea');
                    const fields = Array.from(inputs).map(input => ({
                        type: input.type || input.tagName.toLowerCase(),
                        name: input.name,
                        id: input.id,
                        required: input.required,
                        placeholder: input.placeholder
                    }));
                    
                    formAnalysis.push({
                        form_index: index,
                        action: form.action,
                        method: form.method,
                        field_count: fields.length,
                        fields: fields
                    });
                });
                formAnalysis;
                """,
                "purpose": "Automatically detect and analyze forms for interaction"
            }
        ]
        
        browser_tool = self.available_tools.get_tool(BrowserUseTool().name)
        
        for test in nav_tests:
            try:
                result = await browser_tool.execute(
                    action="execute_js",
                    js_code=test["script"]
                )
                
                if result.success and result.output:
                    capabilities.append({
                        "capability_id": f"nav_{test['name']}",
                        "type": "navigation",
                        "name": test["name"],
                        "purpose": test["purpose"],
                        "discovered_at": datetime.now().isoformat(),
                        "status": "working",
                        "complexity": "medium",
                        "use_cases": [f"Research requiring {test['purpose']}"]
                    })
            except Exception as e:
                logger.warning(f"Navigation capability test failed for {test['name']}: {e}")
        
        return capabilities
    
    async def _update_knowledge_base(self, query: str, patterns: List[Dict[str, Any]], 
                                   capabilities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Update knowledge base with discoveries"""
        updates = []
        
        # Store query characteristics and successful strategies
        query_key = self._generate_query_key(query)
        
        if query_key not in self.research_knowledge_base:
            self.research_knowledge_base[query_key] = {
                "query_patterns": [],
                "successful_strategies": [],
                "discovered_capabilities": [],
                "last_updated": datetime.now().isoformat(),
                "usage_count": 0
            }
        
        # Add patterns
        for pattern in patterns:
            if pattern["success_rate"] > 0.6:  # Only store successful patterns
                self.research_knowledge_base[query_key]["query_patterns"].append(pattern)
                self.research_knowledge_base[query_key]["successful_strategies"].append(
                    pattern["strategy_type"]
                )
                updates.append({
                    "type": "pattern_learning",
                    "pattern_id": pattern["pattern_id"],
                    "strategy": pattern["strategy_type"],
                    "success_rate": pattern["success_rate"]
                })
        
        # Add capabilities
        for capability in capabilities:
            self.research_knowledge_base[query_key]["discovered_capabilities"].append(
                capability["capability_id"]
            )
            updates.append({
                "type": "capability_discovery",
                "capability_id": capability["capability_id"],
                "purpose": capability["purpose"]
            })
        
        # Update usage count
        self.research_knowledge_base[query_key]["usage_count"] += 1
        self.research_knowledge_base[query_key]["last_updated"] = datetime.now().isoformat()
        
        logger.info(f"🧠 Knowledge base updated with {len(updates)} new entries")
        return updates
    
    async def _generate_novel_research_logic(self, query: str, patterns: List[Dict[str, Any]], 
                                           capabilities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate novel research logic based on discoveries"""
        novel_logic = []
        
        # Combine patterns and capabilities in novel ways
        for pattern in patterns:
            if pattern["success_rate"] > 0.7:
                # Generate enhanced version
                enhanced_logic = {
                    "logic_id": f"enhanced_{pattern['pattern_id']}",
                    "base_strategy": pattern["strategy_type"],
                    "enhancements": [],
                    "expected_improvement": "20-30% faster execution",
                    "use_cases": [query],
                    "confidence": pattern["success_rate"]
                }
                
                # Add capability integrations
                relevant_capabilities = [
                    cap for cap in capabilities 
                    if self._is_capability_relevant(cap, pattern["strategy_type"])
                ]
                
                for cap in relevant_capabilities[:2]:  # Top 2 relevant capabilities
                    enhanced_logic["enhancements"].append({
                        "capability_id": cap["capability_id"],
                        "integration_benefit": f"Enhanced {pattern['strategy_type']} with {cap['purpose']}"
                    })
                
                novel_logic.append(enhanced_logic)
        
        # Generate hybrid strategies
        if len(patterns) >= 2:
            hybrid_logic = {
                "logic_id": f"hybrid_{len(novel_logic)}",
                "combines_strategies": [p["strategy_type"] for p in patterns[:2]],
                "hybrid_approach": "Sequential application with feedback loop",
                "expected_benefit": "Higher accuracy through cross-validation",
                "use_cases": ["Complex queries requiring multiple verification methods"],
                "confidence": min(p["success_rate"] for p in patterns[:2]) * 0.9
            }
            novel_logic.append(hybrid_logic)
        
        # Generate adaptive logic
        adaptive_logic = {
            "logic_id": "adaptive_strategy_selector",
            "approach": "Automatically select best strategy based on query characteristics",
            "selection_criteria": {
                "information_type": query_analysis.get("information_type"),
                "domain": query_analysis.get("domain"),
                "complexity_indicators": len(query_analysis.get("complexity_indicators", []))
            },
            "expected_benefit": "Optimal strategy selection for each query type",
            "use_cases": ["All query types"],
            "confidence": 0.8
        }
        novel_logic.append(adaptive_logic)
        
        logger.info(f"💡 Generated {len(novel_logic)} novel research logic approaches")
        return novel_logic
    
    # Helper methods
    def _estimate_relevance(self, text: str, query: str) -> float:
        """Estimate relevance between text and query"""
        query_words = set(query.lower().split())
        text_words = set(text.lower().split())
        
        overlap = len(query_words.intersection(text_words))
        return min(overlap / len(query_words), 1.0) if query_words else 0.0
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """Extract key terms from text"""
        # Simple keyword extraction (could be enhanced with NLP)
        words = text.split()
        return [w for w in words if len(w) > 4 and w.isalpha()][:5]
    
    def _compare_sources(self, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compare multiple sources for consensus using text similarity analysis"""
        if len(sources) < 2:
            return {"consensus_rate": 0, "comparison": "insufficient_sources"}
        
        try:
            # Extract content from all sources
            contents = []
            for source in sources:
                content = source.get("extracted_content", "")
                if isinstance(content, str) and content.strip():
                    contents.append(content.lower())
            
            if len(contents) < 2:
                return {
                    "consensus_rate": 0.3,
                    "sources_analyzed": len(sources),
                    "agreement_areas": ["source_availability"],
                    "disagreement_areas": ["content_extraction"],
                    "note": "Could not extract meaningful content from all sources"
                }
            
            # Calculate pairwise similarities using simple word overlap
            similarities = []
            agreement_keywords = set()
            all_keywords = set()
            
            for i in range(len(contents)):
                words_i = set(contents[i].split())
                all_keywords.update(words_i)
                
                for j in range(i + 1, len(contents)):
                    words_j = set(contents[j].split())
                    
                    # Calculate Jaccard similarity
                    intersection = len(words_i.intersection(words_j))
                    union = len(words_i.union(words_j))
                    similarity = intersection / union if union > 0 else 0
                    similarities.append(similarity)
                    
                    # Track common keywords (potential agreement areas)
                    if i == 0:  # Use first source as reference
                        agreement_keywords.update(words_i.intersection(words_j))
            
            # Calculate overall consensus rate
            consensus_rate = sum(similarities) / len(similarities) if similarities else 0
            
            # Identify agreement areas (common keywords that appear across sources)
            stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "is", "are", "was", "were", "be", "been", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "must", "can", "this", "that", "these", "those"}
            
            meaningful_agreements = [kw for kw in agreement_keywords if len(kw) > 3 and kw not in stop_words]
            
            # Identify disagreement areas (keywords unique to each source)
            disagreement_areas = []
            for i, content in enumerate(contents):
                unique_words = set(content.split()) - agreement_keywords - stop_words
                if unique_words:
                    top_unique = sorted(list(unique_words), key=lambda w: len(w), reverse=True)[:5]
                    disagreement_areas.append(f"Source {i+1}_unique_terms: {', '.join(top_unique)}")
            
            # Categorize consensus level
            if consensus_rate > 0.6:
                consensus_level = "high"
                agreement_areas = ["core_facts", "key_concepts"] + meaningful_agreements[:3]
            elif consensus_rate > 0.3:
                consensus_level = "moderate"
                agreement_areas = ["basic_facts"] + meaningful_agreements[:2]
            else:
                consensus_level = "low"
                agreement_areas = ["minimal_overlap"]
            
            return {
                "consensus_rate": round(consensus_rate, 2),
                "consensus_level": consensus_level,
                "sources_analyzed": len(sources),
                "agreement_areas": agreement_areas,
                "disagreement_areas": disagreement_areas if disagreement_areas else ["interpretation", "emphasis", "details"],
                "similarity_scores": [round(s, 2) for s in similarities],
                "common_keywords_count": len(meaningful_agreements)
            }
            
        except Exception as e:
            logger.warning(f"Source comparison failed: {e}, using fallback")
            return {
                "consensus_rate": 0.5,
                "sources_analyzed": len(sources),
                "agreement_areas": ["basic_facts"],
                "disagreement_areas": ["details", "interpretation"],
                "note": "Comparison failed, using fallback values",
                "error": str(e)
            }
    
    def _is_capability_relevant(self, capability: Dict[str, Any], strategy_type: str) -> bool:
        """Check if capability is relevant to strategy"""
        capability_type = capability.get("type", "")
        
        relevance_map = {
            ResearchStrategy.DIRECT_EXTRACTION.value: ["content_extraction", "javascript_execution"],
            ResearchStrategy.MULTI_HOP_BROWSING.value: ["navigation", "dom_manipulation"],
            ResearchStrategy.VISUAL_VERIFICATION.value: ["javascript_execution", "dom_manipulation"],
            ResearchStrategy.COMPARATIVE_ANALYSIS.value: ["content_extraction", "javascript_execution"],
            ResearchStrategy.STRUCTURED_DATA_MINING.value: ["content_extraction", "dom_manipulation"],
            ResearchStrategy.ADAPTIVE_DEPTH_SEARCH.value: ["navigation", "javascript_execution"]
        }
        
        return capability_type in relevance_map.get(strategy_type, [])
    
    def _generate_query_key(self, query: str) -> str:
        """Generate a key for the query"""
        # Simple key generation (could use embeddings)
        words = query.lower().split()[:5]
        return "_".join(sorted(words))
    
    async def step(self) -> str:
        """Execute discovery research step"""
        try:
            # Get latest user message
            latest_message = None
            for msg in reversed(self.memory.messages):
                if msg.role == "user" and msg.content:
                    latest_message = msg
                    break
            
            if not latest_message:
                return "No user query found for discovery research"
            
            # Run discovery research
            discovery_results = await self.discover_new_research_logic(latest_message.content)
            
            # Format results
            result_parts = [
                f"🔬 Discovery Research Results for: {latest_message.content}",
                f"Session: {discovery_results['session_id']}",
                f"Experiments Run: {len(discovery_results['experiments'])}",
                f"Patterns Identified: {len(discovery_results['patterns_identified'])}",
                f"New Capabilities: {len(discovery_results['new_capabilities_found'])}",
                f"Novel Logic Generated: {len(discovery_results.get('novel_research_logic', []))}",
                ""
            ]
            
            # Add key discoveries
            if discovery_results.get("discoveries"):
                result_parts.append("🎯 Key Discoveries:")
                for discovery in discovery_results["discoveries"][:3]:
                    result_parts.append(f"• {discovery}")
                result_parts.append("")
            
            # Add top patterns
            if discovery_results.get("patterns_identified"):
                result_parts.append("📊 Effective Patterns:")
                for pattern in discovery_results["patterns_identified"][:3]:
                    result_parts.append(f"• {pattern['strategy_type']}: {pattern['recommendation']}")
                result_parts.append("")
            
            # Add novel logic
            if discovery_results.get("novel_research_logic"):
                result_parts.append("💡 Novel Research Logic:")
                for logic in discovery_results["novel_research_logic"][:2]:
                    result_parts.append(f"• {logic['logic_id']}: {logic.get('expected_benefit', 'Unknown benefit')}")
                result_parts.append("")
            
            result_parts.append("🧠 Knowledge base updated with new discoveries")
            
            response = "\n".join(result_parts)
            
            # Update memory
            self.update_memory("assistant", response)
            
            # Track discoveries
            self.discoveries_made += len(discovery_results.get("discoveries", []))
            
            return response
            
        except Exception as e:
            error_msg = f"Discovery research step error: {str(e)}"
            logger.error(error_msg)
            self.update_memory("assistant", f"❌ {error_msg}")
            return error_msg
    
    async def cleanup(self):
        """Cleanup discovery agent resources"""
        try:
            # Save knowledge base to file
            kb_file = Path("/tmp/discovery_knowledge_base.json")
            with open(kb_file, 'w') as f:
                json.dump({
                    "session_id": self.current_session_id,
                    "knowledge_base": self.research_knowledge_base,
                    "discoveries_made": self.discoveries_made,
                    "experiments_run": self.experiments_run,
                    "timestamp": datetime.now().isoformat()
                }, f, indent=2)
            
            logger.info(f"💾 Knowledge base saved to {kb_file}")
            
            if self.browser_context_helper:
                await self.browser_context_helper.cleanup_browser()
                
        except Exception as e:
            logger.error(f"Discovery agent cleanup error: {e}")


# Convenience functions
async def create_discovery_agent() -> DiscoveryResearchAgent:
    """Create a new discovery research agent"""
    agent = await DiscoveryResearchAgent.create()
    return agent


async def run_discovery_research(query: str) -> Dict[str, Any]:
    """Run discovery research on a query"""
    agent = await create_discovery_agent()
    
    try:
        agent.update_memory("user", query)
        result = await agent.step()
        
        return {
            "success": True,
            "result": result,
            "discoveries_made": agent.discoveries_made,
            "experiments_run": agent.experiments_run,
            "session_id": agent.current_session_id
        }
    except Exception as e:
        logger.error(f"Discovery research failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "query": query
        }
    finally:
        await agent.cleanup()


# Example usage
if __name__ == "__main__":
    async def test_discovery_agent():
        """Test the discovery research agent"""
        print("🔬 Testing Discovery Research Agent")
        print("=" * 60)
        
        # Test discovery research
        print("\n📝 Test: Discovery research on complex query")
        result = await run_discovery_research(
            "Research the relationship between AI agent frameworks and their performance in browser automation tasks"
        )
        
        print(f"Success: {result['success']}")
        print(f"Discoveries: {result['discoveries_made']}")
        print(f"Experiments: {result['experiments_run']}")
        
        if result['success']:
            print(f"\nResult preview: {result['result'][:300]}...")
        
        print("\n✅ Discovery agent test completed!")
    
    asyncio.run(test_discovery_agent())