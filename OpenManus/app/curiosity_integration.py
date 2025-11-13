"""
Curiosity Integration - Hooks for plan executor and action runner
Integrates CuriosityController with existing agent execution flow
"""

import re
from typing import Optional, Dict, Any
from app.logger import logger
from app.curiosity_controller import get_curiosity_controller
from app.cypher_validator import get_cypher_validator


class CuriosityIntegration:
    """
    Integration layer between CuriosityController and agent execution
    Hooks into plan executor and action runner to enable autonomous learning
    """
    
    def __init__(self):
        self.curiosity = get_curiosity_controller()
        self.validator = get_cypher_validator()
    
    async def hook_plan_execution(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook into plan executor to handle curiosity-driven investigation plans
        
        Args:
            plan_data: Plan execution data with name, steps, etc.
            
        Returns:
            Updated plan_data with curiosity metadata
        """
        plan_name = plan_data.get('name', '')
        
        # Check if this is a curiosity investigation plan
        if 'Investigate' in plan_name or 'investigate' in plan_name.lower():
            logger.info(f"🔍 Curiosity plan detected: {plan_name}")
            
            # Validate plan structure
            is_valid, errors = self.validator.validate_query(
                f"CREATE (p:Plan {{name: '{plan_name}', status: 'InProgress'}})",
                query_type='write'
            )
            
            if not is_valid:
                logger.warning(f"⚠️ Curiosity plan validation failed: {errors}")
            
            # Add curiosity metadata
            plan_data['is_curiosity_plan'] = True
            plan_data['curiosity_phase'] = 'investigation'
            
            # Ensure proper relationships will be created
            plan_data['requires_investigates_gap'] = True
            plan_data['requires_part_of'] = True
        
        return plan_data
    
    async def hook_action_execution(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook into action runner to detect gaps and create knowledge
        
        Args:
            action_data: Action execution data with name, target, result, etc.
            
        Returns:
            Updated action_data with curiosity metadata
        """
        action_name = action_data.get('name', '')
        result = action_data.get('result', {})
        
        # Check if this action resolved a knowledge gap
        if self._is_knowledge_gathering_action(action_name, result):
            await self._handle_knowledge_creation(action_data)
        
        # Check if this action encountered an unknown concept
        if self._encountered_unknown_concept(result):
            await self._handle_gap_identification(action_data)
        
        # Check if this action used a strategy
        if 'strategy' in action_data:
            await self._handle_strategy_usage(action_data)
        
        return action_data
    
    def _is_knowledge_gathering_action(self, action_name: str, result: Dict[str, Any]) -> bool:
        """Determine if this action likely gathered knowledge"""
        knowledge_indicators = [
            'research', 'search', 'execute', 'read', 'investigate',
            'npm --help', 'man', '--help', 'help', 'explain'
        ]
        
        output = result.get('output', '').lower()
        return any(indicator in action_name.lower() or indicator in output 
                  for indicator in knowledge_indicators)
    
    def _encountered_unknown_concept(self, result: Dict[str, Any]) -> bool:
        """Check if action result indicates an unknown concept"""
        output = result.get('output', '').lower()
        error = result.get('error', '').lower()
        
        unknown_indicators = [
            'unknown', 'not found', 'unrecognized', 'undefined',
            'command not found', 'no such file', 'error', 'failed'
        ]
        
        return any(indicator in output or indicator in error 
                  for indicator in unknown_indicators)
    
    async def _handle_knowledge_creation(self, action_data: Dict[str, Any]):
        """Create knowledge node when action gathers information"""
        try:
            action_name = action_data.get('name', '')
            result = action_data.get('result', {})
            output = result.get('output', '')
            
            # Extract topic from action
            topic = self._extract_topic_from_action(action_name, output)
            
            if not topic:
                return
            
            # Check if there's an active investigation for this topic
            cypher = """
            MATCH (g:KnowledgeGap {topic: $topic, status: 'Under Investigation'})
            OPTIONAL MATCH (a:Action {name: $action_name})
            RETURN id(g) as gap_id, id(a) as action_id
            LIMIT 1
            """
            
            result = await self.curiosity.graphiti.run_cypher(cypher, {
                'topic': topic,
                'action_name': action_name
            })
            
            if result and result[0].get('gap_id'):
                gap_id = result[0]['gap_id']
                action_id = result[0].get('action_id')
                
                # Create knowledge and resolve gap
                knowledge = await self.curiosity.resolve_gap(
                    gap_id=gap_id,
                    knowledge_content=output[:500],  # Truncate long outputs
                    source_action_id=action_id
                )
                
                logger.info(f"✅ Knowledge created from action: {action_name}")
                action_data['curiosity_result'] = {
                    'knowledge_created': True,
                    'knowledge_id': knowledge.get('knowledge_id'),
                    'topic': topic
                }
        
        except Exception as e:
            logger.error(f"❌ Knowledge creation failed: {e}")
    
    async def _handle_gap_identification(self, action_data: Dict[str, Any]):
        """Identify knowledge gap when unknown concept encountered"""
        try:
            action_name = action_data.get('name', '')
            result = action_data.get('result', {})
            error = result.get('error', '')
            
            # Extract unknown concept from error
            topic = self._extract_unknown_concept(error)
            
            if not topic:
                return
            
            # Identify the gap
            gap = await self.curiosity.identify_gap(
                topic=topic,
                source_drive='Curiosity',
                priority=7  # Higher priority for errors
            )
            
            logger.info(f"🤔 Gap identified from error: {topic}")
            action_data['curiosity_result'] = {
                'gap_identified': True,
                'gap_id': gap.get('gap_id'),
                'topic': topic
            }
        
        except Exception as e:
            logger.error(f"❌ Gap identification failed: {e}")
    
    async def _handle_strategy_usage(self, action_data: Dict[str, Any]):
        """Record strategy usage for action"""
        try:
            strategy = action_data.get('strategy', {})
            strategy_name = strategy.get('name')
            action_name = action_data.get('name', '')
            
            if not strategy_name:
                return
            
            # Create USED_STRATEGY relationship
            cypher = """
            MATCH (a:Action {name: $action_name})
            MATCH (s:Strategy {name: $strategy_name})
            MERGE (a)-[r:USED_STRATEGY]->(s)
            RETURN r
            """
            
            await self.curiosity.graphiti.run_cypher(cypher, {
                'action_name': action_name,
                'strategy_name': strategy_name
            })
            
            logger.info(f"🎯 Strategy usage recorded: {strategy_name} for {action_name}")
        
        except Exception as e:
            logger.error(f"❌ Strategy usage recording failed: {e}")
    
    def _extract_topic_from_action(self, action_name: str, output: str) -> Optional[str]:
        """Extract topic from action name and output"""
        # Simple extraction - in practice, use LLM for better extraction
        if 'npm --help' in action_name:
            return 'npm command'
        elif 'research' in action_name or 'search' in action_name:
            # Extract search query
            match = re.search(r"research\.web_search\('([^']+)'\)", action_name)
            if match:
                return match.group(1)
        elif 'execute' in action_name:
            # Extract command
            match = re.search(r"execute\(([^)]+)\)", action_name)
            if match:
                return match.group(1)
        
        return action_name.split('.')[-1] if '.' in action_name else action_name
    
    def _extract_unknown_concept(self, error: str) -> Optional[str]:
        """Extract unknown concept from error message"""
        # Simple extraction patterns
        patterns = [
            r"command not found:\s*(\w+)",
            r"unknown command:\s*'([^']+)'",
            r"unrecognized.*:\s*(\w+)",
            r"error:\s*(\w+).*not found",
            r"failed:\s*(\w+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # Fallback: first word in error
        words = error.split()
        if words:
            return words[0]
        
        return None
    
    async def validate_curiosity_cypher(self, cypher: str, operation: str) -> tuple[bool, List[str]]:
        """
        Validate Cypher queries used in curiosity operations
        
        Args:
            cypher: The Cypher query to validate
            operation: Description of the operation (e.g., 'identify_gap', 'resolve_gap')
            
        Returns:
            tuple: (is_valid, list of validation errors)
        """
        is_valid, errors = self.validator.validate_query(cypher, query_type='write')
        
        if not is_valid:
            logger.warning(f"⚠️ Curiosity {operation} validation failed: {errors}")
        
        return is_valid, errors


# Global integration instance
_integration: Optional[CuriosityIntegration] = None


def get_curiosity_integration() -> CuriosityIntegration:
    """Get or create the global CuriosityIntegration instance"""
    global _integration
    if _integration is None:
        _integration = CuriosityIntegration()
    return _integration