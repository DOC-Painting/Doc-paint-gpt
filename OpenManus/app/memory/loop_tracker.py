#!/usr/bin/env python3
"""
Loop Tracker - Dual Loop Neo4j Tracking System with Memory MCP Integration

Tracks two independent agent loops using dual memory architecture:
- Loop 1: Research & Data Analysis (OpenManus)
- Loop 2: Implementation (MetaGPT Engineer2)

Dual Memory Architecture:
- Graphiti/Neo4j: Workflow-level tracking, cross-loop learning, temporal analysis
- Memory MCP: Agent-internal knowledge graph, research findings, strategy evolution

Enables:
- Temporal learning across loops (Graphiti)
- Cross-loop failure analysis (Graphiti)
- Self-awareness through graph queries (both systems)
- Strategy evolution based on past experiences (Memory MCP)
- Knowledge graph persistence (Memory MCP)
- Context window management (Memory MCP)

Integrates with both Graphiti and Memory MCP for comprehensive memory management.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum

from app.logger import logger
from app.memory.graphiti_integration import get_graphiti_client
from app.memory.memory_mcp_integration import get_memory_client, MemoryMCPClient


class LoopType(Enum):
    """Two main agent loops in the system"""
    RESEARCH = "Loop1_Research"
    IMPLEMENTATION = "Loop2_Implementation"


class LoopTracker:
    """
    Tracks agent activities across two independent loops using dual memory architecture
    
    Loop 1 (Research): Research Agent + Data Analyst
    Loop 2 (Implementation): MetaGPT Engineer2 + QA
    
    Memory Architecture:
    - Graphiti/Neo4j: Workflow tracking, cross-loop relationships, temporal queries
    - Memory MCP: Knowledge graph for findings, failures, lessons, strategies
    
    Provides queries for cross-loop learning and temporal analysis.
    """
    
    def __init__(self):
        """Initialize loop tracker with dual memory system"""
        self.graphiti = get_graphiti_client()
        self.memory_mcp: Optional[MemoryMCPClient] = None
        self._memory_initialized = False
        logger.info("🔄 LoopTracker initialized for dual-loop tracking with dual memory architecture")
    
    async def _ensure_memory_mcp(self):
        """Ensure Memory MCP client is connected"""
        if not self._memory_initialized:
            try:
                self.memory_mcp = await get_memory_client()
                self._memory_initialized = True
                logger.info("✅ LoopTracker connected to Memory MCP")
            except Exception as e:
                logger.warning(f"⚠️ Memory MCP connection failed, using Graphiti only: {e}")
    
    # ========================================================================
    # LOOP 1: RESEARCH & DATA ANALYSIS TRACKING
    # ========================================================================
    
    async def track_loop1_research(
        self,
        session_id: str,
        query: str,
        agent_name: str = "ResearchAgent",
        action_type: str = "web_search",
        action_data: Optional[Dict[str, Any]] = None,
        task_id: Optional[str] = None
    ) -> None:
        """
        Track Research Agent or Data Analyst activity in Loop 1
        
        Args:
            session_id: Research session identifier
            query: Research query or analysis target
            agent_name: 'ResearchAgent' or 'DataAnalyst'
            action_type: Type of action (web_search, browser_navigation, analysis, etc.)
            action_data: Additional action metadata
            task_id: Optional task ID for linking
        """
        
        try:
            # Create or get Loop1 node
            await self.graphiti.run_cypher("""
                MERGE (loop1:Loop {name: 'Loop1_Research'})
                ON CREATE SET 
                    loop1.agents = ['ResearchAgent', 'DataAnalyst'],
                    loop1.startTime = timestamp(),
                    loop1.created_at = datetime()
                SET loop1.lastActivity = timestamp()
            """)
            
            # Track agent action
            await self.graphiti.run_cypher("""
                MATCH (loop1:Loop {name: 'Loop1_Research'})
                
                // Create or get agent
                MERGE (agent:Agent {
                    name: $agent_name,
                    loop: 'Loop1_Research'
                })
                ON CREATE SET agent.created_at = timestamp()
                
                // Create action
                CREATE (action:Action {
                    id: randomUUID(),
                    type: $action_type,
                    query: $query,
                    session_id: $session_id,
                    timestamp: timestamp(),
                    data: $action_data
                })
                
                // Link relationships
                MERGE (agent)-[:EXECUTED]->(action)
                MERGE (action)-[:PART_OF]->(loop1)
                
                // Link to task if provided
                WITH action
                WHERE $task_id IS NOT NULL
                MATCH (task:Task {id: $task_id})
                MERGE (action)-[:FOR_TASK]->(task)
            """, {
                "agent_name": agent_name,
                "action_type": action_type,
                "query": query,
                "session_id": session_id,
                "action_data": str(action_data) if action_data else "",
                "task_id": task_id
            })
            
            logger.debug(f"✅ Tracked Loop1 {agent_name} action: {action_type}")
        
        except Exception as e:
            logger.error(f"Failed to track Loop1 research: {e}")
    
    async def track_data_analyst_decision(
        self,
        session_id: str,
        query: str,
        recommendation: str,
        confidence: float,
        reasoning: str,
        performance_score: float,
        ui_quality_score: float
    ) -> None:
        """
        Track Data Analyst decision point in Loop 1
        
        Records whether to proceed to spec generation or conduct more research.
        """
        
        try:
            await self.graphiti.run_cypher("""
                MATCH (loop1:Loop {name: 'Loop1_Research'})
                MATCH (agent:Agent {name: 'DataAnalyst', loop: 'Loop1_Research'})
                
                // Create decision node
                CREATE (decision:Decision {
                    id: randomUUID(),
                    recommendation: $recommendation,
                    confidence: $confidence,
                    reasoning: $reasoning,
                    query: $query,
                    session_id: $session_id,
                    performance_score: $performance_score,
                    ui_quality_score: $ui_quality_score,
                    timestamp: timestamp(),
                    loop: 'Loop1_Research'
                })
                
                MERGE (agent)-[:MADE]->(decision)
                MERGE (decision)-[:PART_OF]->(loop1)
                
                // If proceed, mark as ready for Loop2
                WITH decision
                WHERE $recommendation = 'proceed'
                SET decision.ready_for_implementation = true
            """, {
                "recommendation": recommendation,
                "confidence": confidence,
                "reasoning": reasoning[:500],  # Truncate
                "query": query,
                "session_id": session_id,
                "performance_score": performance_score,
                "ui_quality_score": ui_quality_score
            })
            
            logger.debug(f"✅ Tracked Data Analyst decision: {recommendation}")
        
        except Exception as e:
            logger.error(f"Failed to track Data Analyst decision: {e}")
    
    # ========================================================================
    # LOOP 2: IMPLEMENTATION TRACKING (MetaGPT Engineer2)
    # ========================================================================
    
    async def track_loop2_implementation(
        self,
        session_id: str,
        agent_name: str,
        action_type: str,
        file_path: Optional[str] = None,
        model_used: Optional[str] = None,
        action_data: Optional[Dict[str, Any]] = None,
        spec_id: Optional[str] = None
    ) -> None:
        """
        Track MetaGPT Engineer2 or QA activity in Loop 2
        
        Args:
            session_id: Implementation session identifier
            agent_name: 'Engineer2', 'QA', 'ProductManager', 'Architect'
            action_type: 'generate_code', 'execute_command', 'visual_test', etc.
            file_path: File being created/modified
            model_used: LLM model used (qwen3-coder, Linux-Buster, etc.)
            action_data: Additional action metadata
            spec_id: Spec/feature ID being implemented
        """
        
        try:
            # Create or get Loop2 node
            await self.graphiti.run_cypher("""
                MERGE (loop2:Loop {name: 'Loop2_Implementation'})
                ON CREATE SET 
                    loop2.agents = ['Engineer2', 'QA', 'ProductManager', 'Architect'],
                    loop2.startTime = timestamp(),
                    loop2.created_at = datetime()
                SET loop2.lastActivity = timestamp()
            """)
            
            # Track agent action
            await self.graphiti.run_cypher("""
                MATCH (loop2:Loop {name: 'Loop2_Implementation'})
                
                // Create or get agent
                MERGE (agent:Agent {
                    name: $agent_name,
                    loop: 'Loop2_Implementation'
                })
                ON CREATE SET agent.created_at = timestamp()
                
                // Create action
                CREATE (action:Action {
                    id: randomUUID(),
                    type: $action_type,
                    session_id: $session_id,
                    file_path: $file_path,
                    model_used: $model_used,
                    timestamp: timestamp(),
                    data: $action_data
                })
                
                // Link relationships
                MERGE (agent)-[:EXECUTED]->(action)
                MERGE (action)-[:PART_OF]->(loop2)
                
                // Link to spec if provided
                WITH action
                WHERE $spec_id IS NOT NULL
                MATCH (spec:Specification {id: $spec_id})
                MERGE (action)-[:IMPLEMENTS]->(spec)
            """, {
                "agent_name": agent_name,
                "action_type": action_type,
                "session_id": session_id,
                "file_path": file_path or "",
                "model_used": model_used or "",
                "action_data": str(action_data) if action_data else "",
                "spec_id": spec_id
            })
            
            logger.debug(f"✅ Tracked Loop2 {agent_name} action: {action_type}")
        
        except Exception as e:
            logger.error(f"Failed to track Loop2 implementation: {e}")
    
    async def track_visual_test_result(
        self,
        session_id: str,
        component: str,
        passed: bool,
        screenshot_path: Optional[str] = None,
        issues: Optional[List[str]] = None
    ) -> None:
        """Track visual test results from QA agent in Loop 2"""
        
        try:
            await self.graphiti.run_cypher("""
                MATCH (loop2:Loop {name: 'Loop2_Implementation'})
                MATCH (qa:Agent {name: 'QA', loop: 'Loop2_Implementation'})
                
                CREATE (test:VisualTest {
                    id: randomUUID(),
                    component: $component,
                    passed: $passed,
                    screenshot: $screenshot,
                    issues: $issues,
                    session_id: $session_id,
                    timestamp: timestamp()
                })
                
                MERGE (qa)-[:EXECUTED]->(test)
                MERGE (test)-[:PART_OF]->(loop2)
                
                // If failed, create failure node for learning
                WITH test
                WHERE NOT $passed
                CREATE (failure:Failure {
                    id: randomUUID(),
                    reason: $issues,
                    component: $component,
                    timestamp: timestamp(),
                    loop: 'Loop2_Implementation'
                })
                MERGE (failure)-[:CAUSED_BY]->(test)
                MERGE (failure)-[:PART_OF]->(loop2)
            """, {
                "component": component,
                "passed": passed,
                "screenshot": screenshot_path or "",
                "issues": str(issues) if issues else "",
                "session_id": session_id
            })
            
            logger.debug(f"✅ Tracked visual test: {component} ({'✅ passed' if passed else '❌ failed'})")
        
        except Exception as e:
            logger.error(f"Failed to track visual test: {e}")
    
    # ========================================================================
    # CROSS-LOOP LEARNING & QUERIES
    # ========================================================================
    
    async def link_loops(
        self,
        research_session_id: str,
        implementation_session_id: str
    ) -> None:
        """
        Link Loop1 (research) to Loop2 (implementation)
        
        Creates relationship showing how research informed implementation.
        """
        
        try:
            await self.graphiti.run_cypher("""
                MATCH (loop1:Loop {name: 'Loop1_Research'})
                MATCH (loop2:Loop {name: 'Loop2_Implementation'})
                
                // Find the research decision that led to implementation
                MATCH (loop1)<-[:PART_OF]-(decision:Decision {
                    session_id: $research_session_id,
                    recommendation: 'proceed'
                })
                
                // Find implementation actions from this session
                MATCH (loop2)<-[:PART_OF]-(action:Action {
                    session_id: $implementation_session_id
                })
                
                // Create informed relationship
                MERGE (decision)-[:INFORMED]->(action)
                MERGE (loop1)-[:INFORMED]->(loop2)
                
                // Store session mapping
                CREATE (mapping:SessionMapping {
                    research_session: $research_session_id,
                    implementation_session: $implementation_session_id,
                    timestamp: timestamp()
                })
                MERGE (loop1)-[:HAS_MAPPING]->(mapping)
                MERGE (mapping)-[:MAPS_TO]->(loop2)
            """, {
                "research_session_id": research_session_id,
                "implementation_session_id": implementation_session_id
            })
            
            logger.info(f"🔗 Linked Loop1 → Loop2 sessions")
        
        except Exception as e:
            logger.error(f"Failed to link loops: {e}")
    
    async def query_cross_loop_learnings(
        self,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Query what was learned in Loop1 that helped Loop2
        
        Returns insights about how research decisions informed implementation.
        """
        
        try:
            result = await self.graphiti.run_cypher("""
                MATCH (loop1:Loop {name: 'Loop1_Research'})-[:INFORMED]->(loop2:Loop {name: 'Loop2_Implementation'})
                MATCH (da:Agent {name: 'DataAnalyst', loop: 'Loop1_Research'})-[:MADE]->(decision:Decision)
                MATCH (decision)-[:INFORMED]->(action:Action)-[:PART_OF]->(loop2)
                MATCH (eng:Agent {loop: 'Loop2_Implementation'})-[:EXECUTED]->(action)
                
                RETURN 
                    decision.reasoning as research_insight,
                    decision.confidence as research_confidence,
                    action.type as implementation_action,
                    eng.name as implementing_agent,
                    action.file_path as target_file,
                    duration.inSeconds(
                        datetime({epochMillis: decision.timestamp}),
                        datetime({epochMillis: action.timestamp})
                    ) as time_between_seconds
                ORDER BY action.timestamp DESC
                LIMIT $limit
            """, {"limit": limit})
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to query cross-loop learnings: {e}")
            return []
    
    async def query_prevention_strategies(
        self,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Query failures in Loop2 that should inform Loop1 future research
        
        Returns lessons learned from implementation failures.
        """
        
        try:
            result = await self.graphiti.run_cypher("""
                MATCH (f:Failure)-[:PART_OF]->(:Loop {name: 'Loop2_Implementation'})
                
                // Find or create lesson from failure
                MERGE (f)-[:LEARNED_FROM]->(lesson:Lesson {context: f.component})
                ON CREATE SET 
                    lesson.description = 'Failed: ' + f.reason,
                    lesson.timestamp = timestamp()
                
                // Create strategy for Data Analyst
                MERGE (lesson)-[:INFORMED]->(strategy:Strategy)
                ON CREATE SET 
                    strategy.description = 'Research ' + f.component + ' patterns before spec',
                    strategy.informed_by_lesson = true,
                    strategy.timestamp = timestamp()
                
                // Link strategy to Data Analyst
                MATCH (da:Agent {name: 'DataAnalyst', loop: 'Loop1_Research'})
                MERGE (da)-[:HAS_STRATEGY]->(strategy)
                
                RETURN 
                    f.reason as failure_reason,
                    f.component as failed_component,
                    lesson.description as learned_lesson,
                    strategy.description as prevention_strategy
                ORDER BY f.timestamp DESC
                LIMIT $limit
            """, {"limit": limit})
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to query prevention strategies: {e}")
            return []
    
    async def get_loop_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics for both loops
        
        Returns activity counts, success rates, and learning metrics.
        """
        
        try:
            stats = await self.graphiti.run_cypher("""
                // Loop 1 stats
                MATCH (loop1:Loop {name: 'Loop1_Research'})
                OPTIONAL MATCH (loop1)<-[:PART_OF]-(action1:Action)
                OPTIONAL MATCH (loop1)<-[:PART_OF]-(decision:Decision)
                
                // Loop 2 stats
                MATCH (loop2:Loop {name: 'Loop2_Implementation'})
                OPTIONAL MATCH (loop2)<-[:PART_OF]-(action2:Action)
                OPTIONAL MATCH (loop2)<-[:PART_OF]-(test:VisualTest)
                OPTIONAL MATCH (loop2)<-[:PART_OF]-(failure:Failure)
                
                // Cross-loop connections
                OPTIONAL MATCH (loop1)-[:INFORMED]->(loop2)
                
                RETURN {
                    loop1: {
                        total_actions: count(DISTINCT action1),
                        total_decisions: count(DISTINCT decision),
                        proceed_decisions: size([(d:Decision)-[:PART_OF]->(loop1) WHERE d.recommendation = 'proceed' | d]),
                        more_research_decisions: size([(d:Decision)-[:PART_OF]->(loop1) WHERE d.recommendation = 'more_research_needed' | d])
                    },
                    loop2: {
                        total_actions: count(DISTINCT action2),
                        total_tests: count(DISTINCT test),
                        passed_tests: size([(t:VisualTest)-[:PART_OF]->(loop2) WHERE t.passed = true | t]),
                        failed_tests: size([(t:VisualTest)-[:PART_OF]->(loop2) WHERE t.passed = false | t]),
                        total_failures: count(DISTINCT failure)
                    },
                    cross_loop: {
                        informing_relationships: count((loop1)-[:INFORMED]->(loop2))
                    }
                } as stats
            """)
            
            return stats[0]["stats"] if stats else {}
        
        except Exception as e:
            logger.error(f"Failed to get loop statistics: {e}")
            return {}


# Singleton instance
_loop_tracker: Optional[LoopTracker] = None


def get_loop_tracker() -> LoopTracker:
    """Get or create the Loop Tracker singleton"""
    global _loop_tracker
    if _loop_tracker is None:
        _loop_tracker = LoopTracker()
    return _loop_tracker
