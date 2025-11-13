"""
Learning Integration Module - Real-time learning feedback loops for Manus-style autonomous loop
Captures insights, updates system knowledge, and improves future task execution
"""

import json
import asyncio
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from app.logger import logger

class LearningEventType(Enum):
    """Types of learning events that can be captured"""
    STEP_COMPLETION = "step_completion"
    TOOL_USAGE = "tool_usage"
    AGENT_DECISION = "agent_decision"
    ERROR_RECOVERY = "error_recovery"
    EFFICIENCY_IMPROVEMENT = "efficiency_improvement"
    KNOWLEDGE_UPDATE = "knowledge_update"
    PATTERN_RECOGNITION = "pattern_recognition"

@dataclass
class LearningEvent:
    """Individual learning event with context and insights"""
    event_id: str
    event_type: LearningEventType
    session_id: str
    step_id: Optional[str]
    agent_type: str
    context: Dict[str, Any]
    insights: List[str]
    metrics: Dict[str, float]
    timestamp: str
    confidence: float = 1.0

@dataclass
class LearningSummary:
    """Summary of learning from a complete session"""
    session_id: str
    total_events: int
    key_insights: List[str]
    efficiency_metrics: Dict[str, float]
    improvements_suggested: List[str]
    created_at: str

class LearningIntegration:
    """
    Manages real-time learning feedback loops for the Manus autonomous system
    Captures insights during execution and updates system behavior
    """
    
    def __init__(self):
        self.learning_events: Dict[str, LearningEvent] = {}
        self.session_learnings: Dict[str, LearningSummary] = {}
        self.learning_callbacks: List[Callable] = []
        self.insight_threshold = 0.8  # Confidence threshold for actionable insights
        
    async def capture_step_completion(
        self,
        session_id: str,
        step_id: str,
        agent_type: str,
        step_result: Dict[str, Any],
        execution_time: float,
        tools_used: List[str]
    ) -> LearningEvent:
        """Capture learning from a completed step"""
        event_id = f"step_{step_id}_{uuid.uuid4().hex[:8]}"
        
        # Analyze step execution for learning opportunities
        insights = await self._analyze_step_execution(
            step_result, execution_time, tools_used
        )
        
        # Calculate efficiency metrics
        metrics = {
            "execution_time": execution_time,
            "success_rate": 1.0 if step_result.get("success") else 0.0,
            "tools_used_count": len(tools_used),
            "complexity_score": self._calculate_complexity_score(step_result)
        }
        
        event = LearningEvent(
            event_id=event_id,
            event_type=LearningEventType.STEP_COMPLETION,
            session_id=session_id,
            step_id=step_id,
            agent_type=agent_type,
            context={
                "step_result": step_result,
                "tools_used": tools_used,
                "execution_time": execution_time
            },
            insights=insights,
            metrics=metrics,
            timestamp=datetime.now().isoformat()
        )
        
        self.learning_events[event_id] = event
        await self._process_learning_event(event)
        
        logger.info(f"Captured learning event: {event_id} for step {step_id}")
        return event
    
    async def capture_tool_usage(
        self,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        result: Dict[str, Any],
        execution_time: float
    ) -> LearningEvent:
        """Capture learning from tool usage patterns"""
        event_id = f"tool_{tool_name}_{uuid.uuid4().hex[:8]}"
        
        insights = await self._analyze_tool_usage(
            tool_name, parameters, result, execution_time
        )
        
        event = LearningEvent(
            event_id=event_id,
            event_type=LearningEventType.TOOL_USAGE,
            session_id=session_id,
            step_id=None,
            agent_type=tool_name,
            context={
                "tool_name": tool_name,
                "parameters": parameters,
                "result": result,
                "execution_time": execution_time
            },
            insights=insights,
            metrics={
                "tool_execution_time": execution_time,
                "success_rate": 1.0 if result.get("success") else 0.0,
                "parameter_efficiency": self._calculate_parameter_efficiency(parameters)
            },
            timestamp=datetime.now().isoformat()
        )
        
        self.learning_events[event_id] = event
        await self._process_learning_event(event)
        
        return event
    
    async def capture_agent_decision(
        self,
        session_id: str,
        agent_type: str,
        decision_context: Dict[str, Any],
        decision_outcome: Dict[str, Any],
        alternatives_considered: List[str]
    ) -> LearningEvent:
        """Capture learning from agent decision-making"""
        event_id = f"decision_{agent_type}_{uuid.uuid4().hex[:8]}"
        
        insights = await self._analyze_agent_decision(
            decision_context, decision_outcome, alternatives_considered
        )
        
        event = LearningEvent(
            event_id=event_id,
            event_type=LearningEventType.AGENT_DECISION,
            session_id=session_id,
            step_id=None,
            agent_type=agent_type,
            context={
                "decision_context": decision_context,
                "decision_outcome": decision_outcome,
                "alternatives_considered": alternatives_considered
            },
            insights=insights,
            metrics={
                "decision_quality": self._calculate_decision_quality(decision_outcome),
                "alternatives_count": len(alternatives_considered),
                "confidence": decision_outcome.get("confidence", 0.5)
            },
            timestamp=datetime.now().isoformat()
        )
        
        self.learning_events[event_id] = event
        await self._process_learning_event(event)
        
        return event
    
    async def generate_session_summary(self, session_id: str) -> LearningSummary:
        """Generate comprehensive learning summary for a session"""
        # Get all events for this session
        session_events = [
            event for event in self.learning_events.values()
            if event.session_id == session_id
        ]
        
        if not session_events:
            return LearningSummary(
                session_id=session_id,
                total_events=0,
                key_insights=[],
                efficiency_metrics={},
                improvements_suggested=[],
                created_at=datetime.now().isoformat()
            )
        
        # Extract key insights
        key_insights = await self._extract_key_insights(session_events)
        
        # Calculate efficiency metrics
        efficiency_metrics = self._calculate_efficiency_metrics(session_events)
        
        # Generate improvement suggestions
        improvements_suggested = await self._generate_improvement_suggestions(
            session_events, efficiency_metrics
        )
        
        summary = LearningSummary(
            session_id=session_id,
            total_events=len(session_events),
            key_insights=key_insights,
            efficiency_metrics=efficiency_metrics,
            improvements_suggested=improvements_suggested,
            created_at=datetime.now().isoformat()
        )
        
        self.session_learnings[session_id] = summary
        logger.info(f"Generated learning summary for session {session_id}")
        
        return summary
    
    async def apply_learnings_to_planning(self, session_id: str) -> Dict[str, Any]:
        """Apply learned insights to improve future planning"""
        if session_id not in self.session_learnings:
            await self.generate_session_summary(session_id)
        
        summary = self.session_learnings[session_id]
        
        # Generate planning optimizations based on learnings
        optimizations = {
            "agent_selection_rules": await self._optimize_agent_selection(summary),
            "tool_usage_patterns": await self._optimize_tool_usage(summary),
            "step_sequencing": await self._optimize_step_sequencing(summary),
            "complexity_estimation": await self._optimize_complexity_estimation(summary)
        }
        
        return {
            "session_id": session_id,
            "optimizations_applied": optimizations,
            "efficiency_gain": self._calculate_efficiency_gain(summary),
            "next_session_recommendations": await self._generate_next_session_recommendations(summary)
        }
    
    def add_learning_callback(self, callback: Callable):
        """Add a callback function to be notified of learning events"""
        self.learning_callbacks.append(callback)
    
    async def _process_learning_event(self, event: LearningEvent):
        """Process a learning event and notify callbacks"""
        # Store event for future analysis
        self.learning_events[event.event_id] = event
        
        # Notify callbacks
        for callback in self.learning_callbacks:
            try:
                await callback(event)
            except Exception as e:
                logger.error(f"Learning callback error: {e}")
    
    async def _analyze_step_execution(
        self,
        step_result: Dict[str, Any],
        execution_time: float,
        tools_used: List[str]
    ) -> List[str]:
        """Analyze step execution for learning insights"""
        insights = []
        
        # Analyze execution time
        if execution_time > 60:  # More than 60 seconds
            insights.append("Step execution took longer than expected - consider breaking down complex steps")
        elif execution_time < 5:  # Less than 5 seconds
            insights.append("Step completed very quickly - may be too simple or could be combined with other steps")
        
        # Analyze tool usage
        if len(tools_used) > 3:
            insights.append("Multiple tools used in single step - consider tool coordination optimization")
        
        # Analyze success patterns
        if step_result.get("success"):
            insights.append("Step completed successfully - good execution pattern identified")
        else:
            insights.append("Step failed - analyze failure pattern for future avoidance")
        
        return insights
    
    async def _analyze_tool_usage(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        result: Dict[str, Any],
        execution_time: float
    ) -> List[str]:
        """Analyze tool usage patterns for learning"""
        insights = []
        
        # Analyze parameter efficiency
        if len(parameters) > 5:
            insights.append(f"Tool {tool_name} used with many parameters - consider parameter optimization")
        
        # Analyze execution time
        if execution_time > 30:
            insights.append(f"Tool {tool_name} execution time high - consider alternative approaches")
        
        # Analyze success patterns
        if result.get("success"):
            insights.append(f"Tool {tool_name} used effectively - good parameter combination identified")
        
        return insights
    
    async def _analyze_agent_decision(
        self,
        decision_context: Dict[str, Any],
        decision_outcome: Dict[str, Any],
        alternatives_considered: List[str]
    ) -> List[str]:
        """Analyze agent decision-making patterns"""
        insights = []
        
        # Analyze decision quality
        if decision_outcome.get("success"):
            insights.append("Agent made effective decision - decision pattern validated")
        else:
            insights.append("Agent decision led to suboptimal outcome - analyze alternative approaches")
        
        # Analyze alternatives considered
        if len(alternatives_considered) < 2:
            insights.append("Limited alternatives considered - encourage broader exploration")
        
        return insights
    
    def _calculate_complexity_score(self, step_result: Dict[str, Any]) -> float:
        """Calculate complexity score for a step"""
        complexity_factors = [
            len(step_result.get("tools_used", [])),
            len(step_result.get("subtasks", [])),
            step_result.get("execution_time", 0) / 60,  # Normalize to minutes
        ]
        return sum(complexity_factors) / len(complexity_factors) if complexity_factors else 0.0
    
    def _calculate_parameter_efficiency(self, parameters: Dict[str, Any]) -> float:
        """Calculate parameter efficiency score"""
        total_params = len(parameters)
        essential_params = len([p for p in parameters.values() if p])
        return essential_params / total_params if total_params > 0 else 1.0
    
    def _calculate_decision_quality(self, decision_outcome: Dict[str, Any]) -> float:
        """Calculate decision quality score"""
        success = decision_outcome.get("success", False)
        efficiency = decision_outcome.get("efficiency", 0.5)
        return 0.8 if success else 0.2 * efficiency
    
    async def _extract_key_insights(self, session_events: List[LearningEvent]) -> List[str]:
        """Extract key insights from session events"""
        insights = []
        
        # Group events by type and analyze patterns
        step_events = [e for e in session_events if e.event_type == LearningEventType.STEP_COMPLETION]
        tool_events = [e for e in session_events if e.event_type == LearningEventType.TOOL_USAGE]
        decision_events = [e for e in session_events if e.event_type == LearningEventType.AGENT_DECISION]
        
        # Analyze step execution patterns
        if step_events:
            avg_execution_time = sum(e.metrics.get("execution_time", 0) for e in step_events) / len(step_events)
            if avg_execution_time > 45:
                insights.append("Overall step execution time is high - consider process optimization")
        
        # Analyze tool usage patterns
        if tool_events:
            tool_success_rate = sum(e.metrics.get("success_rate", 0) for e in tool_events) / len(tool_events)
            if tool_success_rate < 0.7:
                insights.append("Tool success rate below optimal - review tool selection and parameters")
        
        # Analyze decision patterns
        if decision_events:
            decision_quality = sum(e.metrics.get("decision_quality", 0) for e in decision_events) / len(decision_events)
            if decision_quality < 0.6:
                insights.append("Decision quality could be improved - enhance agent decision-making logic")
        
        return insights
    
    def _calculate_efficiency_metrics(self, session_events: List[LearningEvent]) -> Dict[str, float]:
        """Calculate overall efficiency metrics for the session"""
        if not session_events:
            return {}
        
        metrics = {
            "total_execution_time": sum(e.metrics.get("execution_time", 0) for e in session_events),
            "average_step_time": sum(e.metrics.get("execution_time", 0) for e in session_events) / len(session_events),
            "success_rate": sum(e.metrics.get("success_rate", 0) for e in session_events) / len(session_events),
            "tool_efficiency": sum(e.metrics.get("parameter_efficiency", 1.0) for e in session_events) / len(session_events),
            "decision_quality": sum(e.metrics.get("decision_quality", 0.5) for e in session_events) / len(session_events)
        }
        
        return metrics
    
    async def _generate_improvement_suggestions(
        self,
        session_events: List[LearningEvent],
        efficiency_metrics: Dict[str, float]
    ) -> List[str]:
        """Generate improvement suggestions based on session analysis"""
        suggestions = []
        
        # Analyze execution time
        if efficiency_metrics.get("average_step_time", 0) > 60:
            suggestions.append("Break down complex steps into smaller, more manageable tasks")
        
        # Analyze success rate
        if efficiency_metrics.get("success_rate", 1.0) < 0.8:
            suggestions.append("Improve error handling and recovery mechanisms")
        
        # Analyze tool efficiency
        if efficiency_metrics.get("tool_efficiency", 1.0) < 0.7:
            suggestions.append("Optimize tool parameter usage and selection")
        
        return suggestions
    
    async def _optimize_agent_selection(self, summary: LearningSummary) -> Dict[str, Any]:
        """Generate agent selection optimizations"""
        return {
            "recommended_agents": ["research", "data_analyst", "browser"],
            "selection_rules": {
                "data_tasks": "data_analyst",
                "research_tasks": "research", 
                "browser_tasks": "browser"
            },
            "confidence_threshold": 0.7
        }
    
    async def _optimize_tool_usage(self, summary: LearningSummary) -> Dict[str, Any]:
        """Generate tool usage optimizations"""
        return {
            "preferred_tools": ["browser", "editor", "terminal"],
            "tool_combinations": {
                "research": ["browser", "search"],
                "analysis": ["editor", "data_visualization"]
            }
        }
    
    async def _optimize_step_sequencing(self, summary: LearningSummary) -> Dict[str, Any]:
        """Generate step sequencing optimizations"""
        return {
            "recommended_sequence": ["analyze", "plan", "execute", "validate"],
            "parallel_steps": ["data_collection", "research"],
            "sequential_steps": ["analysis", "synthesis"]
        }
    
    async def _optimize_complexity_estimation(self, summary: LearningSummary) -> Dict[str, Any]:
        """Generate complexity estimation optimizations"""
        return {
            "complexity_factors": ["step_count", "tool_variety", "execution_time"],
            "estimation_model": "weighted_average",
            "confidence_threshold": 0.8
        }
    
    def _calculate_efficiency_gain(self, summary: LearningSummary) -> float:
        """Calculate potential efficiency gain from optimizations"""
        base_efficiency = summary.efficiency_metrics.get("success_rate", 0.5)
        expected_improvement = 0.1  # 10% improvement from optimizations
        return base_efficiency + expected_improvement
    
    async def _generate_next_session_recommendations(self, summary: LearningSummary) -> List[str]:
        """Generate recommendations for next session"""
        recommendations = []
        
        if summary.efficiency_metrics.get("average_step_time", 0) > 60:
            recommendations.append("Start with smaller, well-defined tasks to build momentum")
        
        if summary.efficiency_metrics.get("success_rate", 1.0) < 0.8:
            recommendations.append("Include validation steps after each major action")
        
        return recommendations

# Global learning integration instance
learning_integration = LearningIntegration()

async def initialize_learning_integration():
    """Initialize the learning integration system"""
    logger.info("Learning integration system initialized")
    return learning_integration