"""
Curiosity Controller - Self-directed learning system for AI agents
Implements autonomous knowledge gap detection, prioritization, investigation, and resolution
"""

import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.logger import logger
from app.memory.graphiti_integration import GraphitiClient


class CuriosityController:
    """
    Manages autonomous learning through knowledge gap detection and resolution.
    Integrates with Graphiti for memory storage and retrieval.
    """
    
    def __init__(self, graphiti_client: Optional[GraphitiClient] = None):
        from app.curiosity_metrics import get_curiosity_metrics
        self.graphiti = graphiti_client or GraphitiClient()
        self._watchdog_task: Optional[asyncio.Task] = None
        self._metrics = {
            'gaps_discovered': 0,
            'gaps_resolved': 0,
            'total_resolution_time': 0,
            'boredom_triggers': 0
        }
        self._metrics_collector = get_curiosity_metrics()
    
    async def start_watchdog(self):
        """Start background watchdog for passive gap detection"""
        if self._watchdog_task is None:
            self._watchdog_task = asyncio.create_task(self._run_watchdog())
            logger.info("🐕 Curiosity watchdog started")
    
    async def stop_watchdog(self):
        """Stop background watchdog"""
        if self._watchdog_task:
            self._watchdog_task.cancel()
            self._watchdog_task = None
            logger.info("🐕 Curiosity watchdog stopped")
    
    async def _run_watchdog(self):
        """Background task for passive gap detection"""
        while True:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                await self._check_strategy_less_actions()
                await self._check_unresolved_failures()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Watchdog error: {e}")
    
    async def _check_strategy_less_actions(self):
        """Detect actions without strategies (meta-cognitive gap)"""
        cypher = """
        MATCH (a:Action)
        WHERE NOT (a)-[:USED_STRATEGY]->(:Strategy)
        WITH count(a) as unstrategized_count
        CALL {
            WITH unstrategized_count
            MATCH (t:Task {status: 'InProgress'})
            MERGE (g:KnowledgeGap {topic: 'Decision-making frameworks'})
            SET g.source_drive = 'Meta-cognition',
                g.status = 'Pending Investigation',
                g.timestamp_discovered = timestamp(),
                g.priority = 8,
                g.created_at = timestamp()
            CREATE (g)-[:DISCOVERED_DURING]->(t)
            RETURN g
        }
        RETURN unstrategized_count
        """
        result = await self.graphiti.run_cypher(cypher)
        if result and result[0].get('unstrategized_count', 0) > 0:
            logger.info(f"🐕 Watchdog: Found {result[0]['unstrategized_count']} actions without strategies")
            self._metrics['gaps_discovered'] += 1
    
    async def _check_unresolved_failures(self):
        """Detect unresolved failures that need investigation"""
        cypher = """
        MATCH (f:Failure)
        WHERE NOT (f)-[:LEARNED_FROM]->(:Lesson)
        WITH count(f) as unresolved_failures
        CALL {
            WITH unresolved_failures
            MATCH (t:Task {status: 'InProgress'})
            MERGE (g:KnowledgeGap {topic: 'Failure analysis and prevention'})
            SET g.source_drive = 'Meta-cognition',
                g.status = 'Pending Investigation',
                g.timestamp_discovered = timestamp(),
                g.priority = 10,
                g.created_at = timestamp()
            CREATE (g)-[:DISCOVERED_DURING]->(t)
            RETURN g
        }
        RETURN unresolved_failures
        """
        result = await self.graphiti.run_cypher(cypher)
        if result and result[0].get('unresolved_failures', 0) > 0:
            logger.info(f"🐕 Watchdog: Found {result[0]['unresolved_failures']} unresolved failures")
            self._metrics['gaps_discovered'] += 1
    
    async def ensure_task_context(self) -> str:
        """
        Ensure valid task context exists for gap identification.
        Creates "Self-Reflection" task if no active task exists.
        
        Returns:
            str: Task ID of the active or created task
        """
        # Check for existing active task
        cypher = """
        MATCH (t:Task {status: 'InProgress'})
        RETURN id(t) as task_id
        LIMIT 1
        """
        result = await self.graphiti.run_cypher(cypher)
        
        if result and result[0].get('task_id'):
            return result[0]['task_id']
        
        # Create Self-Reflection task
        logger.info("🤔 No active task found, creating Self-Reflection task")
        cypher = """
        CREATE (t:Task {
            name: 'Self-Reflection: Identify Knowledge Gaps',
            status: 'InProgress',
            startTime: timestamp(),
            is_self_reflection: true
        })
        RETURN id(t) as task_id
        """
        result = await self.graphiti.run_cypher(cypher)
        return result[0]['task_id']
    
    async def identify_gap(self, topic: str, task_id: Optional[str] = None, 
                          source_drive: str = 'Curiosity', priority: int = 5) -> Dict[str, Any]:
        """
        Phase 1: Identify and record a knowledge gap
        
        Args:
            topic: The knowledge gap topic (e.g., "webpack")
            task_id: Optional task ID (will create Self-Reflection task if None)
            source_drive: Drive that triggered this gap (Curiosity, Meta-cognition, etc.)
            priority: Priority score (0-10)
            
        Returns:
            Dict with gap_id, topic, status
        """
        task_id = task_id or await self.ensure_task_context()
        
        cypher = """
        MATCH (t:Task) WHERE id(t) = $task_id
        MERGE (g:KnowledgeGap {topic: $topic})
        SET g.source_drive = $source_drive,
            g.status = 'Pending Investigation',
            g.timestamp_discovered = timestamp(),
            g.priority = $priority,
            g.created_at = timestamp()
        CREATE (g)-[:DISCOVERED_DURING]->(t)
        RETURN id(g) as gap_id, g.topic as topic, g.status as status
        """
        
        result = await self.graphiti.run_cypher(cypher, {
            'task_id': task_id,
            'topic': topic,
            'source_drive': source_drive,
            'priority': priority
        })
        
        if result:
            self._metrics['gaps_discovered'] += 1
            # Record in detailed metrics collector
            await self._metrics_collector.record_gap_discovered(
                gap_id=result[0]['gap_id'],
                topic=topic,
                source_drive=source_drive,
                priority=priority
            )
            logger.info(f"🤔 Gap identified: {topic} (priority: {priority})")
            return result[0]
        
        raise RuntimeError(f"Failed to identify gap: {topic}")
    
    async def prioritize_gaps(self, limit: int = 1) -> List[Dict[str, Any]]:
        """
        Phase 2: Query and prioritize knowledge gaps
        
        Args:
            limit: Number of top gaps to return
            
        Returns:
            List of gap dictionaries with topic and total_priority
        """
        cypher = """
        MATCH (g:KnowledgeGap)
        WHERE g.status = 'Pending Investigation' OR g.status = 'Under Investigation'
        
        OPTIONAL MATCH (g)-[:DISCOVERED_DURING]->(t:Task)<-[:PART_OF]-(f:Failure)
        OPTIONAL MATCH (g)-[:DISCOVERED_DURING]->(t2:Task)-[:ATTENDED_BY]->(u:User {name: 'thedoc'})
        
        WITH g,
             CASE WHEN f IS NOT NULL THEN 10 ELSE 0 END AS failure_boost,
             CASE WHEN u IS NOT NULL THEN 20 ELSE 0 END AS user_boost
        
        RETURN 
            id(g) as gap_id,
            g.topic as topic,
            (g.priority + failure_boost + user_boost) AS total_priority,
            g.status as status
        
        ORDER BY total_priority DESC
        LIMIT $limit
        """
        
        result = await self.graphiti.run_cypher(cypher, {'limit': limit})
        gaps = result or []
        
        if gaps:
            logger.info(f"🎯 Prioritized {len(gaps)} gaps: {[g['topic'] for g in gaps]}")
        
        return gaps
    
    async def create_investigation_task(self, gap_id: str, investigation_plan: Optional[str] = None) -> Dict[str, Any]:
        """
        Phase 3: Create dedicated investigation task and plan
        
        Args:
            gap_id: ID of the KnowledgeGap to investigate
            investigation_plan: Optional custom investigation plan
            
        Returns:
            Dict with task_id, plan_id, step_id
        """
        # Get gap details
        cypher = "MATCH (g:KnowledgeGap) WHERE id(g) = $gap_id RETURN g.topic as topic"
        gap_result = await self.graphiti.run_cypher(cypher, {'gap_id': gap_id})
        
        if not gap_result:
            raise ValueError(f"Gap not found: {gap_id}")
        
        topic = gap_result[0]['topic']
        plan_name = investigation_plan or f"Investigate: {topic}"
        
        cypher = """
        MATCH (g:KnowledgeGap) WHERE id(g) = $gap_id
        
        CREATE (t:Task {
            name: $task_name,
            status: 'InProgress',
            startTime: timestamp()
        })
        
        CREATE (p:Plan {
            name: $plan_name,
            status: 'InProgress'
        })
        
        CREATE (s:Step {
            action: $step_action,
            sequence: 1,
            status: 'InProgress'
        })
        
        CREATE (p)-[:HAS_STEP]->(s)
        CREATE (p)-[:PART_OF]->(t)
        CREATE (p)-[:INVESTIGATES_GAP]->(g)
        CREATE (p)-[:CURRENT_STEP]->(s)
        
        SET g.status = 'Under Investigation'
        
        RETURN 
            id(t) as task_id,
            id(p) as plan_id,
            id(s) as step_id,
            t.name as task_name
        """
        
        result = await self.graphiti.run_cypher(cypher, {
            'gap_id': gap_id,
            'task_name': f"Investigate: {topic}",
            'plan_name': plan_name,
            'step_action': f"research.web_search('{topic}')"
        })
        
        if result:
            logger.info(f"🔍 Investigation task created: {result[0]['task_name']}")
            return result[0]
        
        raise RuntimeError(f"Failed to create investigation task for gap: {gap_id}")
    
    async def resolve_gap(self, gap_id: str, knowledge_content: str, 
                         source_action_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Phase 4: Record knowledge and close the gap
        
        Args:
            gap_id: ID of the KnowledgeGap to resolve
            knowledge_content: The learned knowledge content
            source_action_id: Optional ID of the action that led to this knowledge
            
        Returns:
            Dict with knowledge_id, topic, content
        """
        cypher = """
        MATCH (g:KnowledgeGap) WHERE id(g) = $gap_id
        
        OPTIONAL MATCH (a:Action) WHERE id(a) = $source_action_id
        
        SET g.status = 'Resolved',
            g.resolved_at = timestamp()
        
        CREATE (k:Knowledge {
            topic: g.topic,
            content: $knowledge_content,
            source: COALESCE(a.command, 'unknown source'),
            timestamp: timestamp()
        })
        
        CREATE (k)-[:FILLS_GAP]->(g)
        
        FOREACH (action IN CASE WHEN a IS NOT NULL THEN [a] ELSE [] END |
            CREATE (action)-[:LED_TO_KNOWLEDGE]->(k)
        )
        
        RETURN 
            id(k) as knowledge_id,
            k.topic as topic,
            k.content as content,
            k.source as source
        """
        
        result = await self.graphiti.run_cypher(cypher, {
            'gap_id': gap_id,
            'knowledge_content': knowledge_content,
            'source_action_id': source_action_id
        })
        
        if result:
            self._metrics['gaps_resolved'] += 1
            resolution_time = 0  # Calculate from gap.created_at if needed
            self._metrics['total_resolution_time'] += resolution_time
            
            # Record in detailed metrics collector
            await self._metrics_collector.record_gap_resolved(gap_id=gap_id)
            await self._metrics_collector.record_knowledge_created(topic=result[0]['topic'])
            
            logger.info(f"✅ Gap resolved: {result[0]['topic']}")
            return result[0]
        
        raise RuntimeError(f"Failed to resolve gap: {gap_id}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get curiosity controller metrics"""
        avg_resolution_time = 0
        if self._metrics['gaps_resolved'] > 0:
            avg_resolution_time = self._metrics['total_resolution_time'] / self._metrics['gaps_resolved']
        
        return {
            **self._metrics,
            'average_resolution_time': avg_resolution_time,
            'active_gaps': self._metrics['gaps_discovered'] - self._metrics['gaps_resolved']
        }
    
    async def boredom_trigger(self) -> Optional[Dict[str, Any]]:
        """
        Triggered when agent is idle and boredom level is high
        Returns the highest priority gap to investigate
        """
        self._metrics['boredom_triggers'] += 1
        await self._metrics_collector.record_boredom_trigger()
        logger.info("😴 Boredom trigger: Looking for knowledge gaps to investigate")
        
        gaps = await self.prioritize_gaps(limit=1)
        if gaps:
            gap = gaps[0]
            logger.info(f"😴 Boredom trigger: Selected gap '{gap['topic']}' (priority: {gap['total_priority']})")
            return gap
        
        logger.info("😴 Boredom trigger: No gaps found to investigate")
        return None


# Global curiosity controller instance
_curiosity_controller: Optional[CuriosityController] = None


def get_curiosity_controller() -> CuriosityController:
    """Get or create the global curiosity controller instance"""
    global _curiosity_controller
    if _curiosity_controller is None:
        _curiosity_controller = CuriosityController()
    return _curiosity_controller