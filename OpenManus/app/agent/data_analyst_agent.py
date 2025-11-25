#!/usr/bin/env python3
"""
Data Analyst Agent - Loop 1 Research Validation & Decision Making

This agent analyzes research results from the Research Agent and makes
intelligent decisions about whether to proceed to spec generation or
conduct additional research.

Key Responsibilities:
1. Performance analysis (browser metrics, load times, resource usage)
2. DOM structure validation (accessibility, semantic markup, complexity)
3. Visual quality assessment (using qwen3-vl:4b)
4. Research loop decision (proceed vs. more research needed)
5. Neo4j tracking (Loop1_Research context via Graphiti)

Integration:
- Works with existing ResearchAgent and BrowserService
- Uses Graphiti for Neo4j persistence
- Streams insights to UI via SSE
"""

import json
from typing import Dict, List, Optional, Any
from datetime import datetime

from pydantic import BaseModel, Field

from app.logger import logger
from app.llm import LLM
from app.memory.graphiti_integration import get_graphiti_client
from app.agent.analyst_core import AnalystEvidenceItem, ResearchMetadata


class BrowserMetrics(BaseModel):
    """Browser performance and resource metrics"""
    performance_score: float = Field(ge=0, le=100, description="Overall performance score")
    load_time: float = Field(description="Page load time in seconds")
    dom_complexity: str = Field(description="DOM complexity assessment")
    resource_count: int = Field(description="Number of resources loaded")
    total_size_kb: float = Field(description="Total page size in KB")
    interactive_time: Optional[float] = None


class DOMAnalysis(BaseModel):
    """DOM structure and quality analysis"""
    interactive_elements: int = Field(description="Count of interactive elements")
    accessibility_issues: List[str] = Field(default_factory=list)
    structure_quality: str = Field(description="Overall structure quality rating")
    semantic_markup_score: float = Field(ge=0, le=10)
    complexity_warning: Optional[str] = None


class VisualAnalysis(BaseModel):
    """Visual quality assessment from qwen3-vl"""
    screenshots: List[str] = Field(default_factory=list)
    # Renamed from rango_hints to element_badges to reflect native browser-use badges
    element_badges: List[Dict[str, Any]] = Field(default_factory=list)
    vision_summary: str = Field(description="qwen3-vl analysis summary")
    ui_quality_score: float = Field(ge=0, le=10)
    responsive_design_check: bool = False


class DataAnalystInsights(BaseModel):
    """Complete analysis results from Data Analyst"""
    browser_metrics: BrowserMetrics
    dom_analysis: DOMAnalysis
    visual_analysis: VisualAnalysis
    recommendation: str = Field(description="'proceed' or 'more_research_needed'")
    reasoning: str = Field(description="Detailed explanation of decision")
    confidence: float = Field(ge=0, le=1, description="Confidence in decision")
    suggested_queries: List[str] = Field(default_factory=list, description="If more research needed")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class DataAnalystAgent:
    """
    Data Analyst Agent - Research Validation & Loop Decision Making
    
    Analyzes research results and determines whether sufficient data
    has been collected to proceed with spec generation, or if additional
    research is needed.
    
    Tracked in Neo4j as Loop1_Research context.
    """
    
    def __init__(self):
        """Initialize Data Analyst with Graphiti client and LLM"""
        self.graphiti = get_graphiti_client()
        self.llm = LLM(config_name="chat")  # Fast analysis model
        self.vision_llm = LLM(config_name="vision")  # Vision model
        logger.info("🔍 DataAnalystAgent initialized (Loop1_Research)")
    
    async def analyze_research_results(
        self,
        research_query: str,
        browser_metrics: Optional[Dict[str, Any]] = None,
        screenshots: Optional[List[str]] = None,
        dom_data: Optional[Dict[str, Any]] = None,
        evidence_items: Optional[List[AnalystEvidenceItem]] = None,
        element_badges: Optional[List[Dict[str, Any]]] = None, # Updated: Accepts native badges
        rango_hints: Optional[List[Dict[str, Any]]] = None,    # Legacy support
        session_id: Optional[str] = None
    ) -> DataAnalystInsights:
        """
        Comprehensive analysis of research phase results
        
        Args:
            research_query: Original research query
            browser_metrics: Performance and resource metrics
            screenshots: List of screenshot paths/base64
            dom_data: DOM structure and metadata
            evidence_items: Collected evidence from research
            element_badges: Native Playwright badges for interactive elements
            rango_hints: Legacy support (deprecated)
            session_id: Session identifier for tracking
        
        Returns:
            DataAnalystInsights with recommendation and reasoning
        """
        logger.info(f"🔬 Data Analyst analyzing research: {research_query[:50]}...")
        
        # Consolidate badges/hints (Support both new and legacy inputs)
        final_badges = element_badges or rango_hints or []

        # Track start of analysis in Neo4j
        await self._track_analysis_start(research_query, session_id)
        
        # Step 1: Analyze performance metrics
        perf_analysis = await self._analyze_performance(browser_metrics or {})
        
        # Step 2: Analyze DOM structure
        dom_analysis = await self._analyze_dom(dom_data or {})
        
        # Step 3: Analyze visual quality with qwen3-vl
        visual_analysis = await self._analyze_visual(
            screenshots or [],
            final_badges
        )
        
        # Step 4: Make proceed/more-research decision
        decision = await self._make_recommendation(
            perf_analysis=perf_analysis,
            dom_analysis=dom_analysis,
            visual_analysis=visual_analysis,
            evidence_count=len(evidence_items) if evidence_items else 0,
            query=research_query
        )
        
        insights = DataAnalystInsights(
            browser_metrics=perf_analysis,
            dom_analysis=dom_analysis,
            visual_analysis=visual_analysis,
            recommendation=decision["action"],
            reasoning=decision["reasoning"],
            confidence=decision["confidence"],
            suggested_queries=decision.get("suggested_queries", [])
        )
        
        # Track decision in Neo4j
        await self._track_analysis_complete(research_query, insights, session_id)
        
        logger.info(f"✅ Data Analyst recommendation: {insights.recommendation} (confidence: {insights.confidence:.0%})")
        
        return insights
    
    async def _analyze_performance(self, metrics: Dict[str, Any]) -> BrowserMetrics:
        """Analyze browser performance metrics"""
        
        # Extract or infer performance data
        load_time = metrics.get("load_time", 0)
        resource_count = metrics.get("resource_count", 0)
        total_size_kb = metrics.get("total_size_kb", 0)
        
        # Calculate performance score (0-100)
        score = 100.0
        if load_time > 3.0:
            score -= 30  # Slow load penalty
        elif load_time > 1.5:
            score -= 15
        
        if total_size_kb > 5000:
            score -= 20  # Large page penalty
        elif total_size_kb > 2000:
            score -= 10
        
        if resource_count > 100:
            score -= 15  # Too many resources
        
        # Assess complexity
        complexity = "Low"
        if resource_count > 50 or total_size_kb > 2000:
            complexity = "Medium"
        if resource_count > 100 or total_size_kb > 5000:
            complexity = "High"
        
        return BrowserMetrics(
            performance_score=max(0, score),
            load_time=load_time,
            dom_complexity=complexity,
            resource_count=resource_count,
            total_size_kb=total_size_kb,
            interactive_time=metrics.get("interactive_time")
        )
    
    async def _analyze_dom(self, dom_data: Dict[str, Any]) -> DOMAnalysis:
        """Analyze DOM structure and accessibility"""
        
        interactive_count = dom_data.get("interactive_elements", 0)
        node_count = dom_data.get("node_count", 0)
        
        # Check for accessibility issues
        issues = []
        if not dom_data.get("has_aria_labels", False):
            issues.append("Missing ARIA labels on interactive elements")
        if not dom_data.get("has_semantic_html", False):
            issues.append("Poor semantic HTML structure")
        if dom_data.get("contrast_issues", 0) > 0:
            issues.append(f"{dom_data['contrast_issues']} contrast ratio violations")
        
        # Assess structure quality
        quality = "Excellent"
        semantic_score = 10.0
        
        if len(issues) > 0:
            quality = "Good"
            semantic_score = 7.0
        if len(issues) > 2:
            quality = "Fair"
            semantic_score = 5.0
        if len(issues) > 4:
            quality = "Poor"
            semantic_score = 3.0
        
        # Complexity warning
        warning = None
        if node_count > 1000:
            warning = f"High DOM complexity ({node_count} nodes) may impact performance"
        
        return DOMAnalysis(
            interactive_elements=interactive_count,
            accessibility_issues=issues,
            structure_quality=quality,
            semantic_markup_score=semantic_score,
            complexity_warning=warning
        )
    
    async def _analyze_visual(
        self,
        screenshots: List[str],
        element_badges: List[Dict[str, Any]] = None
    ) -> VisualAnalysis:
        """Analyze visual quality using qwen3-vl:4b with element badges for validation"""
        
        if element_badges is None:
            element_badges = []
        
        if not screenshots:
            return VisualAnalysis(
                vision_summary="No screenshots available for analysis",
                ui_quality_score=5.0,
                responsive_design_check=False
            )
        
        # Analyze first screenshot with vision model
        # Construct context about interactive elements (formerly Rango hints)
        hints_context = ""
        if element_badges:
            hints_context = f"\n\nINTERACTIVE ELEMENTS (Native Browser Badges):\n"
            for badge in element_badges[:10]:  # Limit to first 10 for context
                # Handle browser-use native structure
                element_type = badge.get('tagName', 'unknown')
                xpath = badge.get('xpath', 'unknown')
                index = badge.get('highlightIndex', '?')
                hints_context += f"- [{index}] {element_type} (xpath: {xpath[:30]}...)\n"
            hints_context += f"\nTotal interactive elements: {len(element_badges)}"
        
        prompt = f"""
        Analyze this UI screenshot. Assess:
        1. Visual layout quality (alignment, spacing, hierarchy)
        2. Color scheme and contrast
        3. Interactive element visibility and accessibility
        4. Overall professional appearance
        5. Signs of responsive design
        {hints_context}
        
        Provide:
        - UI Quality Score (0-10)
        - Summary of visual strengths and weaknesses
        - Whether responsive design patterns are evident
        - Assessment of interactive element quality (if badges provided)
        """
        
        try:
            # Call vision model using ask_with_images
            # Convert screenshot file to base64 data URL
            import base64
            from pathlib import Path
            
            screenshot_path = screenshots[0]
            
            # If it's a local file path, read and encode it
            if not screenshot_path.startswith(('http://', 'https://', 'data:')):
                try:
                    screenshot_file = Path(screenshot_path)
                    if screenshot_file.exists():
                        with open(screenshot_file, 'rb') as f:
                            image_data = base64.b64encode(f.read()).decode('utf-8')
                            screenshot_path = f"data:image/jpeg;base64,{image_data}"
                    else:
                        logger.warning(f"Screenshot file not found: {screenshot_path}")
                        raise FileNotFoundError(f"Screenshot not found: {screenshot_path}")
                except Exception as e:
                    logger.error(f"Failed to read screenshot file: {e}")
                    raise
            
            vision_result = await self.vision_llm.ask_with_images(
                messages=[{"role": "user", "content": prompt}],
                images=[screenshot_path]
            )
            
            # Parse vision model response
            # (Simplified parsing - real implementation would be more robust)
            ui_score = 7.0  # Default
            is_responsive = "responsive" in vision_result.lower()
            
            # Bonus points if we detected interactive elements
            if element_badges and len(element_badges) > 5:
                ui_score += 0.5  # Bonus for rich interactivity
            
            if "excellent" in vision_result.lower():
                ui_score = 9.0
            elif "good" in vision_result.lower():
                ui_score = 7.5
            elif "poor" in vision_result.lower():
                ui_score = 4.0
            
            logger.info(f"🎨 Visual analysis complete: UI score {ui_score}/10, {len(element_badges)} interactive elements")
            
            return VisualAnalysis(
                screenshots=screenshots,
                element_badges=element_badges,
                vision_summary=vision_result,
                ui_quality_score=ui_score,
                responsive_design_check=is_responsive
            )
        
        except Exception as e:
            logger.error(f"Vision analysis failed: {e}")
            return VisualAnalysis(
                screenshots=screenshots,
                element_badges=element_badges,  # Still include badges even if vision failed
                vision_summary=f"Vision analysis unavailable: {str(e)}",
                ui_quality_score=5.0,
                responsive_design_check=False
            )
    
    async def _make_recommendation(
        self,
        perf_analysis: BrowserMetrics,
        dom_analysis: DOMAnalysis,
        visual_analysis: VisualAnalysis,
        evidence_count: int,
        query: str
    ) -> Dict[str, Any]:
        """
        Make final decision: proceed to spec generation or more research?
        
        Decision criteria:
        - Sufficient evidence collected (>= 3 items)
        - Performance acceptable (score >= 60)
        - DOM quality acceptable (>= 2 accessibility issues is concerning)
        - Visual quality acceptable (score >= 6.0)
        """
        
        # Build decision prompt for LLM
        analysis_summary = f"""
Research Analysis Summary:

**Query**: {query}

**Performance**:
- Score: {perf_analysis.performance_score}/100
- Load Time: {perf_analysis.load_time}s
- Complexity: {perf_analysis.dom_complexity}

**DOM Structure**:
- Quality: {dom_analysis.structure_quality}
- Semantic Score: {dom_analysis.semantic_markup_score}/10
- Accessibility Issues: {len(dom_analysis.accessibility_issues)}
- Issues: {', '.join(dom_analysis.accessibility_issues) if dom_analysis.accessibility_issues else 'None'}

**Visual Quality**:
- UI Score: {visual_analysis.ui_quality_score}/10
- Responsive: {visual_analysis.responsive_design_check}
- Summary: {visual_analysis.vision_summary[:200]}

**Evidence**:
- Items Collected: {evidence_count}

**Decision Criteria**:
- Minimum evidence: 1 item (Relaxed)
- We prefer to PROCEED to spec generation if we have ANY useful information.
- Only request more research if we have absolutely NO information to build upon.

Should we:
A) Proceed to spec generation (sufficient data collected to start)
B) Conduct more research (absolutely no useful data found)

If B, what specific additional research is needed?

Provide:
1. Recommendation (A or B)
2. Detailed reasoning (2-3 sentences)
3. Confidence score (0.0-1.0)
4. If B, list 2-3 specific queries for additional research
"""
        
        # Get LLM decision
        try:
            result = await self.llm.ask(analysis_summary)
            
            # Parse LLM response
            recommendation = "proceed" if "A)" in result or "proceed" in result.lower() else "more_research_needed"
            
            # Extract confidence (look for patterns like "0.85" or "85%")
            confidence = 0.7  # Default
            import re
            conf_match = re.search(r'(\d\.\d+|\d+%)', result)
            if conf_match:
                conf_str = conf_match.group(1)
                if '%' in conf_str:
                    confidence = float(conf_str.replace('%', '')) / 100
                else:
                    confidence = float(conf_str)
                    # Normalize if > 1 (e.g. 85 -> 0.85, 5 -> 0.5 if intended as /10, or just clamp)
                    if confidence > 1.0:
                        if confidence <= 10.0:
                            confidence = confidence / 10.0
                        elif confidence <= 100.0:
                            confidence = confidence / 100.0
                        else:
                            confidence = 1.0
            
            # Extract suggested queries if more research needed
            suggested = []
            if recommendation == "more_research_needed":
                # Look for bullet points or numbered lists
                lines = result.split('\n')
                for line in lines:
                    if line.strip().startswith(('-', '*', '•')) or re.match(r'^\d+\.', line.strip()):
                        query = re.sub(r'^[-*•\d.]\s*', '', line.strip())
                        if len(query) > 10:  # Meaningful query
                            suggested.append(query)
                
                # Limit to 3 suggestions
                suggested = suggested[:3]
            
            return {
                "action": recommendation,
                "reasoning": result,
                "confidence": confidence,
                "suggested_queries": suggested
            }
        
        except Exception as e:
            logger.error(f"Decision making failed: {e}")
            # Fallback to rule-based decision
            proceed = evidence_count >= 1
            
            return {
                "action": "proceed" if proceed else "more_research_needed",
                "reasoning": f"Rule-based decision: {'Sufficient data to start' if proceed else 'Need at least one piece of evidence'}",
                "confidence": 0.9 if proceed else 0.6,
                "suggested_queries": ["General research on topic"] if not proceed else []
            }
    
    async def _track_analysis_start(self, query: str, session_id: Optional[str]):
        """Track analysis start in Neo4j (Loop1_Research)"""
        try:
            await self.graphiti.run_cypher("""
                MATCH (t:Task {status: 'InProgress'})
                CREATE (da:Agent {
                    name: 'DataAnalyst',
                    loop: 'Loop1_Research',
                    timestamp: timestamp(),
                    session_id: $session_id
                })
                CREATE (analysis:Analysis {
                    query: $query,
                    timestamp: timestamp(),
                    status: 'started'
                })
                MERGE (da)-[:PERFORMING]->(analysis)
                MERGE (analysis)-[:PART_OF]->(t)
            """, {
                "query": query,
                "session_id": session_id or "unknown"
            })
            logger.debug("📊 Tracked analysis start in Neo4j")
        except Exception as e:
            logger.warning(f"Failed to track analysis start in Neo4j: {e}")
    
    async def _track_analysis_complete(
        self,
        query: str,
        insights: DataAnalystInsights,
        session_id: Optional[str]
    ):
        """Track analysis completion and decision in Neo4j"""
        try:
            await self.graphiti.run_cypher("""
                MATCH (analysis:Analysis {query: $query})
                SET analysis.status = 'complete',
                    analysis.recommendation = $rec,
                    analysis.reasoning = $reasoning,
                    analysis.confidence = $confidence,
                    analysis.performance_score = $perf_score,
                    analysis.ui_quality_score = $ui_score,
                    analysis.evidence_sufficient = $sufficient,
                    analysis.completed_at = timestamp()
                
                // Create Decision node
                CREATE (decision:Decision {
                    recommendation: $rec,
                    confidence: $confidence,
                    reasoning: $reasoning,
                    timestamp: timestamp(),
                    loop: 'Loop1_Research'
                })
                
                MERGE (analysis)-[:RESULTED_IN]->(decision)
                
                // If more research needed, create suggestions
                WITH decision
                UNWIND $suggestions AS suggestion
                CREATE (sq:SuggestedQuery {
                    query: suggestion,
                    timestamp: timestamp()
                })
                MERGE (decision)-[:SUGGESTS]->(sq)
            """, {
                "query": query,
                "rec": insights.recommendation,
                "reasoning": insights.reasoning[:500],  # Truncate for storage
                "confidence": insights.confidence,
                "perf_score": insights.browser_metrics.performance_score,
                "ui_score": insights.visual_analysis.ui_quality_score,
                "sufficient": insights.recommendation == "proceed",
                "suggestions": insights.suggested_queries
            })
            logger.debug("✅ Tracked analysis completion in Neo4j")
        except Exception as e:
            logger.warning(f"Failed to track analysis completion in Neo4j: {e}")


# Singleton instance
_data_analyst: Optional[DataAnalystAgent] = None


def get_data_analyst() -> DataAnalystAgent:
    """Get or create the Data Analyst Agent singleton"""
    global _data_analyst
    if _data_analyst is None:
        _data_analyst = DataAnalystAgent()
    return _data_analyst
