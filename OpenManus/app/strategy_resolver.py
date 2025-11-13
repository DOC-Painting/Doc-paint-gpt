"""
Strategy Resolver - Consults memory for best-practice strategies before action execution
Implements strategy retrieval, baseline creation, and learning loop closure
"""

import re
from typing import Optional, Dict, Any, Tuple
from app.logger import logger
from app.curiosity_controller import get_curiosity_controller


class StrategyResolver:
    """
    Resolves the best strategy for an action by consulting memory.
    Creates baseline strategies when none exist, enabling continuous learning.
    """
    
    def __init__(self):
        self.curiosity = get_curiosity_controller()
    
    async def resolve_strategy(self, action_name: str, action_data: Dict[str, Any]) -> Tuple[str, Optional[str]]:
        """
        Resolve the best strategy for an action.
        
        Args:
            action_name: Full action name (e.g., "browser.click(element)")
            action_data: Action execution data
            
        Returns:
            Tuple of (strategy_name, gap_id_if_created)
        """
        # Extract core verb from action name
        core_verb = self._extract_core_verb(action_name)
        
        if not core_verb:
            logger.warning(f"⚠️ Could not extract core verb from action: {action_name}")
            return "Baseline strategy for unknown action", None
        
        # Query for best non-overridden strategy
        strategy = await self._find_best_strategy(core_verb)
        
        if strategy:
            logger.info(f"🎯 Found strategy for {core_verb}: {strategy['name']}")
            return strategy['name'], None
        
        # No strategy found - create baseline and gap
        logger.info(f"🤔 No strategy found for {core_verb}, creating baseline and investigation gap")
        baseline_name, gap_id = await self._create_baseline_strategy(core_verb)
        
        return baseline_name, gap_id
    
    def _extract_core_verb(self, action_name: str) -> Optional[str]:
        """
        Extract the core verb from an action name.
        
        Examples:
        - "browser.click(element)" -> "click"
        - "terminal.execute('npm --help')" -> "execute"
        - "research.web_search('webpack')" -> "web_search"
        """
        # Remove parameters and quotes for cleaner extraction
        clean_name = action_name.split('(')[0]  # Remove parameters
        clean_name = clean_name.replace("'", "").replace('"', '')
        
        # Extract the last component after dot notation
        if '.' in clean_name:
            parts = clean_name.split('.')
            # Take the last part (the actual action verb)
            return parts[-1].strip()
        
        return clean_name.strip()
    
    async def _find_best_strategy(self, core_verb: str) -> Optional[Dict[str, Any]]:
        """
        Find the best non-overridden strategy for a core verb.
        
        Args:
            core_verb: The core action verb (e.g., "click", "execute", "web_search")
            
        Returns:
            Dict with strategy name and priority, or None if not found
        """
        cypher = """
        MATCH (s:Strategy)
        WHERE s.name CONTAINS $core_verb
          AND NOT (()-[:OVERRIDES]->(s))
        RETURN s.name as name, s.priority as priority
        ORDER BY s.priority DESC
        LIMIT 1
        """
        
        result = await self.curiosity.graphiti.run_cypher(cypher, {
            'core_verb': core_verb
        })
        
        if result and result[0].get('name'):
            return {
                'name': result[0]['name'],
                'priority': result[0].get('priority', 1)
            }
        
        return None
    
    async def _create_baseline_strategy(self, core_verb: str) -> Tuple[str, str]:
        """
        Create a baseline strategy and corresponding knowledge gap for investigation.
        
        Args:
            core_verb: The core action verb
            
        Returns:
            Tuple of (baseline_strategy_name, gap_id)
        """
        baseline_name = f"Baseline strategy for {core_verb}"
        
        # Create the baseline strategy
        cypher = """
        CREATE (s:Strategy {
            name: $baseline_name,
            priority: 1,
            timestamp: timestamp(),
            is_baseline: true
        })
        RETURN id(s) as strategy_id, s.name as name
        """
        
        result = await self.curiosity.graphiti.run_cypher(cypher, {
            'baseline_name': baseline_name
        })
        
        if not result:
            raise RuntimeError(f"Failed to create baseline strategy for {core_verb}")
        
        strategy_id = result[0]['strategy_id']
        
        # Create knowledge gap for strategy investigation
        gap_result = await self.curiosity.identify_gap(
            topic=f"Best practices for {core_verb} actions",
            source_drive='Meta-cognition',
            priority=6  # Medium-high priority for strategy gaps
        )
        
        gap_id = gap_result['gap_id']
        
        # Create NEEDS_INVESTIGATION relationship
        cypher = """
        MATCH (s:Strategy) WHERE id(s) = $strategy_id
        MATCH (g:KnowledgeGap) WHERE id(g) = $gap_id
        MERGE (s)-[r:NEEDS_INVESTIGATION]->(g)
        SET r.created_at = timestamp()
        RETURN r
        """
        
        await self.curiosity.graphiti.run_cypher(cypher, {
            'strategy_id': strategy_id,
            'gap_id': gap_id
        })
        
        logger.info(f"🎯 Created baseline strategy '{baseline_name}' with investigation gap")
        
        return baseline_name, gap_id
    
    async def record_strategy_usage(self, action_name: str, strategy_name: str, 
                                   action_id: Optional[str] = None):
        """
        Record that an action used a specific strategy.
        
        Args:
            action_name: Name of the action
            strategy_name: Name of the strategy used
            action_id: Optional ID of the action node
        """
        try:
            # Find or create the action node
            if action_id:
                # Link existing action to strategy
                cypher = """
                MATCH (a:Action) WHERE id(a) = $action_id
                MATCH (s:Strategy {name: $strategy_name})
                MERGE (a)-[r:USED_STRATEGY]->(s)
                SET r.timestamp = timestamp()
                RETURN r
                """
                
                await self.curiosity.graphiti.run_cypher(cypher, {
                    'action_id': action_id,
                    'strategy_name': strategy_name
                })
            else:
                # Create action node and link to strategy
                cypher = """
                MATCH (s:Strategy {name: $strategy_name})
                CREATE (a:Action {
                    name: $action_name,
                    timestamp: timestamp()
                })
                MERGE (a)-[r:USED_STRATEGY]->(s)
                SET r.timestamp = timestamp()
                RETURN id(a) as action_id
                """
                
                result = await self.curiosity.graphiti.run_cypher(cypher, {
                    'action_name': action_name,
                    'strategy_name': strategy_name
                })
                
                if result:
                    action_id = result[0].get('action_id')
            
            logger.info(f"🎯 Recorded strategy usage: {strategy_name} for {action_name}")
            return action_id
            
        except Exception as e:
            logger.error(f"❌ Failed to record strategy usage: {e}")
            return None
    
    async def evolve_strategy(self, strategy_name: str, lesson_content: str, 
                             new_priority: int = 5) -> Dict[str, Any]:
        """
        Evolve a strategy based on a learned lesson.
        
        Args:
            strategy_name: Name of the strategy to evolve
            lesson_content: Content of the lesson learned
            new_priority: New priority for the evolved strategy
            
        Returns:
            Dict with evolved_strategy_id and metadata
        """
        # Create new evolved strategy
        evolved_name = f"{strategy_name} (Evolved)"
        
        cypher = """
        MATCH (old_s:Strategy {name: $strategy_name})
        
        CREATE (new_s:Strategy {
            name: $evolved_name,
            priority: $new_priority,
            timestamp: timestamp(),
            evolved_from: $strategy_name
        })
        
        CREATE (old_s)-[:EVOLVED_INTO]->(new_s)
        
        RETURN id(new_s) as strategy_id, new_s.name as name
        """
        
        result = await self.curiosity.graphiti.run_cypher(cypher, {
            'strategy_name': strategy_name,
            'evolved_name': evolved_name,
            'new_priority': new_priority
        })
        
        if result:
            logger.info(f"🧬 Strategy evolved: {strategy_name} → {evolved_name}")
            
            # Create lesson and link to new strategy
            await self._create_lesson_for_strategy(evolved_name, lesson_content)
            
            return {
                'strategy_id': result[0]['strategy_id'],
                'name': result[0]['name'],
                'evolved_from': strategy_name
            }
        
        raise RuntimeError(f"Failed to evolve strategy: {strategy_name}")
    
    async def _create_lesson_for_strategy(self, strategy_name: str, lesson_content: str):
        """Create a lesson that informs a strategy"""
        cypher = """
        MATCH (s:Strategy {name: $strategy_name})
        
        CREATE (l:Lesson {
            name: $lesson_content,
            timestamp: timestamp()
        })
        
        CREATE (s)-[:INFORMED_BY]->(l)
        
        RETURN id(l) as lesson_id
        """
        
        result = await self.curiosity.graphiti.run_cypher(cypher, {
            'strategy_name': strategy_name,
            'lesson_content': lesson_content[:200]  # Truncate long lessons
        })
        
        if result:
            logger.info(f"📚 Lesson created for strategy: {strategy_name}")


# Global strategy resolver instance
_resolver: Optional[StrategyResolver] = None


def get_strategy_resolver() -> StrategyResolver:
    """Get or create the global StrategyResolver instance"""
    global _resolver
    if _resolver is None:
        _resolver = StrategyResolver()
    return _resolver