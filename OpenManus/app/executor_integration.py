"""
Executor Integration - Hooks for plan executor and action runner
Integrates CuriosityController with agent execution flow
"""

import asyncio
from typing import Optional, Dict, Any, List
from app.logger import logger
from app.curiosity_controller import get_curiosity_controller
from app.curiosity_integration import get_curiosity_integration
from app.strategy_resolver import get_strategy_resolver


class ExecutorIntegration:
    """
    Integration hooks for plan executor and action runner
    Enables autonomous learning during agent execution
    """
    
    def __init__(self):
        self.curiosity = get_curiosity_controller()
        self.integration = get_curiosity_integration()
        self.strategy_resolver = get_strategy_resolver()
        self._metrics = {
            'curiosity_plans_executed': 0,
            'knowledge_actions_processed': 0,
            'gap_actions_processed': 0,
            'strategy_actions_recorded': 0,
            'strategies_resolved': 0,
            'baseline_strategies_created': 0
        }
    
    async def hook_before_plan_execution(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook called before plan execution starts
        
        Args:
            plan_data: Plan data with name, steps, metadata
            
        Returns:
            Updated plan_data with curiosity integration
        """
        # Process through curiosity integration
        plan_data = await self.integration.hook_plan_execution(plan_data)
        
        if plan_data.get('is_curiosity_plan'):
            logger.info(f"🔍 Starting curiosity plan: {plan_data['name']}")
            self._metrics['curiosity_plans_executed'] += 1
        
        return plan_data
    
    async def hook_after_plan_execution(self, plan_data: Dict[str, Any], 
                                       execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook called after plan execution completes
        
        Args:
            plan_data: Original plan data
            execution_result: Result of plan execution
            
        Returns:
            Updated execution_result with curiosity metadata
        """
        if plan_data.get('is_curiosity_plan'):
            # Check if investigation was successful
            if execution_result.get('success'):
                logger.info(f"✅ Curiosity plan completed successfully: {plan_data['name']}")
                
                # If this was a gap investigation, mark it for resolution
                if 'gap_id' in plan_data:
                    execution_result['curiosity_pending_resolution'] = {
                        'gap_id': plan_data['gap_id'],
                        'plan_name': plan_data['name']
                    }
            else:
                logger.warning(f"⚠️ Curiosity plan failed: {plan_data['name']}")
        
        return execution_result
    
    async def hook_before_action_execution(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook called before action execution
        
        Args:
            action_data: Action data with name, target, parameters
            
        Returns:
            Updated action_data with curiosity metadata and resolved strategy
        """
        # Resolve strategy for this action
        action_name = action_data.get('name', '')
        if action_name:
            try:
                strategy_name, gap_id = await self.strategy_resolver.resolve_strategy(
                    action_name,
                    action_data
                )
                
                # Add strategy to action data
                action_data['strategy'] = strategy_name
                action_data['strategy_gap_id'] = gap_id
                
                # Track metrics
                self._metrics['strategies_resolved'] += 1
                if gap_id:
                    self._metrics['baseline_strategies_created'] += 1
                    logger.info(f"🎯 Created baseline strategy '{strategy_name}' with investigation gap")
                
                logger.info(f"🎯 Resolved strategy for {action_name}: {strategy_name}")
                
            except Exception as e:
                logger.warning(f"⚠️ Strategy resolution failed for {action_name}: {e}")
                # Fallback to generic strategy
                action_data['strategy'] = f"Baseline strategy for {action_name}"
        
        # Check if this action is part of a curiosity investigation
        if 'gap_id' in action_data:
            logger.debug(f"🔍 Action part of curiosity investigation: {action_data['name']}")
            action_data['is_curiosity_action'] = True
        
        return action_data
    
    async def hook_after_action_execution(self, action_data: Dict[str, Any],
                                         execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook called after action execution completes
        
        Args:
            action_data: Original action data
            execution_result: Result of action execution
            
        Returns:
            Updated execution_result with curiosity metadata
        """
        # Record strategy usage if strategy was resolved
        if 'strategy' in action_data:
            try:
                action_id = await self.strategy_resolver.record_strategy_usage(
                    action_data['name'],
                    action_data['strategy']
                )
                
                if action_id:
                    logger.info(f"🎯 Recorded strategy usage: {action_data['strategy']} for {action_data['name']}")
                    
                    # If this was a baseline strategy with a gap, pass gap_id to curiosity
                    if action_data.get('strategy_gap_id'):
                        execution_result['strategy_gap_id'] = action_data['strategy_gap_id']
                
            except Exception as e:
                logger.warning(f"⚠️ Failed to record strategy usage: {e}")
        
        # Combine action data with result for processing
        full_data = {
            **action_data,
            'result': execution_result
        }
        
        # Process through curiosity integration
        full_data = await self.integration.hook_action_execution(full_data)
        
        # Update metrics based on curiosity results
        if 'curiosity_result' in full_data:
            curiosity_result = full_data['curiosity_result']
            
            if curiosity_result.get('knowledge_created'):
                self._metrics['knowledge_actions_processed'] += 1
                logger.info(f"📚 Knowledge created from action: {action_data['name']}")
            
            if curiosity_result.get('gap_identified'):
                self._metrics['gap_actions_processed'] += 1
                logger.info(f"🤔 Gap identified from action: {action_data['name']}")
            
            if curiosity_result.get('strategy_recorded'):
                self._metrics['strategy_actions_recorded'] += 1
                logger.info(f"🎯 Strategy usage recorded for action: {action_data['name']}")
        
        # If this was a curiosity action, update the result
        if action_data.get('is_curiosity_action'):
            execution_result['curiosity_action_processed'] = True
        
        return execution_result
    
    async def hook_boredom_check(self, agent_state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Hook called during idle periods to check for boredom-driven learning
        
        Args:
            agent_state: Current agent state with boredom level, active tasks, etc.
            
        Returns:
            Optional gap to investigate, or None if no gaps found
        """
        boredom_level = agent_state.get('boredom_level', 0)
        is_idle = agent_state.get('is_idle', False)
        
        # Trigger if boredom is high and agent is idle
        if is_idle and boredom_level > 7:  # Threshold for boredom
            logger.info(f"😴 Boredom check triggered: level {boredom_level}")
            
            gap = await self.curiosity.boredom_trigger()
            
            if gap:
                # Create investigation task for the gap
                investigation = await self.curiosity.create_investigation_task(
                    gap_id=gap['gap_id']
                )
                
                logger.info(f"😴 Boredom-driven investigation started: {gap['topic']}")
                
                return {
                    'gap': gap,
                    'investigation_task': investigation,
                    'triggered_by': 'boredom',
                    'boredom_level': boredom_level
                }
        
        return None
    
    async def hook_periodic_watchdog(self):
        """Periodic hook for watchdog checks"""
        await self.run_watchdog_once()
    
    async def run_watchdog_once(self):
        """Run watchdog checks once (single iteration)"""
        await self.curiosity._check_strategy_less_actions()
        await self.curiosity._check_unresolved_failures()
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get executor integration metrics"""
        curiosity_metrics = self.curiosity.get_metrics()
        
        return {
            **self._metrics,
            **curiosity_metrics,
            'total_curiosity_actions': (
                self._metrics['knowledge_actions_processed'] +
                self._metrics['gap_actions_processed'] +
                self._metrics['strategy_actions_recorded']
            )
        }


# Global executor integration instance
_executor_integration: Optional[ExecutorIntegration] = None


def get_executor_integration() -> ExecutorIntegration:
    """Get or create the global ExecutorIntegration instance"""
    global _executor_integration
    if _executor_integration is None:
        _executor_integration = ExecutorIntegration()
    return _executor_integration