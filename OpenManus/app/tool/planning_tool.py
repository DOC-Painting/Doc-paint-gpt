#!/usr/bin/env python3
"""
Planning Tool - Research Planning and Strategy Management

Enables systematic research planning, task decomposition, and strategy optimization
for the enhanced research agent.
"""

import json
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime

from app.tool import BaseTool
from app.logger import logger


class PlanningTool(BaseTool):
    """
    Planning Tool for Research Strategy and Task Management
    
    Provides capabilities for:
    - Research plan generation and updating
    - Task decomposition into steps
    - Strategy optimization based on research type
    - Progress tracking and validation
    """
    
    name: str = "planning_tool"
    description: str = "Research planning and strategy management tool"
    
    async def execute(
        self,
        action: str,
        task_description: str,
        research_type: Optional[str] = None,
        current_plan: Optional[List[str]] = None,
        progress_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute planning operations
        
        Args:
            action: "create_plan", "update_plan", "validate_progress", "optimize_strategy"
            task_description: Description of the research task
            research_type: "web", "data", "code", "visual", "comprehensive"
            current_plan: Existing plan to update or build upon
            progress_context: Current progress and context information
            
        Returns:
            Dict with planning results and strategy recommendations
        """
        try:
            if action == "create_plan":
                return await self._create_research_plan(task_description, research_type, progress_context)
            elif action == "update_plan":
                return await self._update_plan(current_plan, progress_context)
            elif action == "validate_progress":
                return await self._validate_progress(current_plan, progress_context)
            elif action == "optimize_strategy":
                return await self._optimize_strategy(research_type, progress_context)
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
                
        except Exception as e:
            logger.error(f"Planning tool error: {e}")
            return {"success": False, "error": str(e)}
    
    async def _create_research_plan(
        self, 
        task_description: str, 
        research_type: Optional[str],
        progress_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create a comprehensive research plan"""
        
        # Analyze task complexity and type
        complexity_score = self._analyze_complexity(task_description)
        optimal_types = self._determine_optimal_types(task_description)
        
        # Generate base plan structure
        base_plan = self._generate_base_plan(complexity_score, optimal_types)
        
        # Customize based on research type
        if research_type:
            customized_plan = self._customize_plan_for_type(base_plan, research_type)
        else:
            customized_plan = base_plan
        
        # Add timing and resource estimates
        plan_with_estimates = self._add_estimates(customized_plan)
        
        return {
            "success": True,
            "plan": plan_with_estimates,
            "research_strategy": {
                "complexity_score": complexity_score,
                "optimal_types": optimal_types,
                "recommended_tools": self._recommend_tools(optimal_types),
                "estimated_duration": self._estimate_duration(complexity_score),
                "success_criteria": self._define_success_criteria(optimal_types)
            },
            "timestamp": datetime.now().isoformat()
        }
    
    async def _update_plan(
        self,
        current_plan: Optional[List[str]],
        progress_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Update existing plan based on progress"""
        
        if not current_plan or not progress_context:
            return {"success": False, "error": "Current plan and progress context required"}
        
        # Analyze current progress
        completion_status = progress_context.get("completion_status", {})
        insights = progress_context.get("insights", [])
        tool_effectiveness = progress_context.get("tool_effectiveness", {})
        
        # Generate updates
        updates = {
            "remaining_steps": [],
            "optimized_approach": [],
            "tool_adjustments": [],
            "strategic_recommendations": []
        }
        
        # Suggest remaining steps
        remaining = [step for step in current_plan if step not in completion_status]
        updates["remaining_steps"] = remaining
        
        # Optimize approach based on insights
        if insights:
            updates["optimized_approach"] = self._generate_optimizations(insights)
        
        # Adjust tool recommendations
        if tool_effectiveness:
            updates["tool_adjustments"] = self._adjust_tool_selection(tool_effectiveness)
        
        return {
            "success": True,
            "updates": updates,
            "next_actions": self._prioritize_next_actions(updates),
            "strategy_refinements": self._generate_strategy_refinements(insights),
            "timestamp": datetime.now().isoformat()
        }
    
    async def _validate_progress(
        self,
        current_plan: Optional[List[str]],
        progress_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Validate current progress and suggest next steps"""
        
        if not current_plan or not progress_context:
            return {"success": False, "error": "Current plan and progress context required"}
        
        # Check plan completion
        completion_rate = self._calculate_completion_rate(current_plan, progress_context)
        quality_score = self._assess_quality(progress_context)
        efficiency_metrics = self._measure_efficiency(progress_context)
        
        # Generate validation results
        validation_results = {
            "completion_rate": completion_rate,
            "quality_score": quality_score,
            "efficiency_metrics": efficiency_metrics,
            "readiness_assessment": self._assess_readiness(completion_rate, quality_score),
            "next_step_recommendations": [],
            "quality_improvements": [],
            "optimization_suggestions": []
        }
        
        # Determine next steps
        if completion_rate >= 0.8:
            validation_results["next_step_recommendations"].append("Prepare for next research phase")
        elif completion_rate >= 0.5:
            validation_results["next_step_recommendations"].append("Continue with planned steps")
        else:
            validation_results["next_step_recommendations"].append("Reassess plan and approach")
        
        # Add quality improvements
        if quality_score < 0.7:
            validation_results["quality_improvements"].extend([
                "Verify source credibility",
                "Cross-reference findings",
                "Validate data accuracy"
            ])
        
        return {
            "success": True,
            "validation": validation_results,
            "action_plan": self._generate_action_plan(validation_results),
            "timestamp": datetime.now().isoformat()
        }
    
    async def _optimize_strategy(
        self,
        research_type: Optional[str],
        progress_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Optimize research strategy based on current context"""
        
        # Analyze current strategy effectiveness
        if progress_context:
            strategy_performance = self._analyze_strategy_performance(progress_context)
            adaptation_needed = self._determine_adaptation_needs(strategy_performance)
        else:
            strategy_performance = {}
            adaptation_needed = False
        
        # Generate optimizations
        optimizations = {
            "tool_optimizations": self._optimize_tool_selection(research_type),
            "process_improvements": self._suggest_process_improvements(research_type),
            "quality_enhancements": self._propose_quality_enhancements(research_type),
            "efficiency_gains": self._identify_efficiency_gains(research_type)
        }
        
        return {
            "success": True,
            "optimizations": optimizations,
            "strategy_updates": self._generate_strategy_updates(adaptation_needed),
            "expected_improvements": self._calculate_expected_improvements(optimizations),
            "implementation_priority": self._prioritize_implementations(optimizations),
            "timestamp": datetime.now().isoformat()
        }
    
    def _analyze_complexity(self, task_description: str) -> float:
        """Analyze task complexity on a scale of 0-1"""
        complexity_indicators = {
            "comprehensive": 0.3,
            "detailed": 0.2,
            "analysis": 0.15,
            "compare": 0.25,
            "evaluate": 0.2,
            "multiple": 0.3,
            "thorough": 0.25,
            "systematic": 0.2,
            "step by step": 0.15,
            "investigate": 0.2,
            "explore": 0.15,
            "examine": 0.1
        }
        
        text_lower = task_description.lower()
        complexity_score = sum(complexity_indicators.get(word, 0) for word in complexity_indicators if word in text_lower)
        
        return min(complexity_score, 1.0)
    
    def _determine_optimal_types(self, task_description: str) -> List[str]:
        """Determine optimal research types for the task"""
        text_lower = task_description.lower()
        
        type_indicators = {
            "web": ["search", "find", "lookup", "browse", "web", "internet", "online"],
            "data": ["analyze", "statistics", "data", "chart", "graph", "numbers", "trends"],
            "code": ["code", "develop", "implement", "program", "software", "api", "technical"],
            "visual": ["image", "screenshot", "visual", "see", "look", "display", "ui", "interface"],
            "document": ["document", "pdf", "read", "text", "article", "paper", "report"]
        }
        
        optimal_types = []
        for research_type, indicators in type_indicators.items():
            if any(indicator in text_lower for indicator in indicators):
                optimal_types.append(research_type)
        
        # Ensure at least one type is selected
        if not optimal_types:
            optimal_types = ["web"]  # Default to web research
        
        return optimal_types
    
    def _generate_base_plan(self, complexity_score: float, optimal_types: List[str]) -> List[Dict[str, Any]]:
        """Generate base research plan structure"""
        
        plan_steps = []
        
        # Analysis phase
        plan_steps.append({
            "phase": "analysis",
            "description": "Analyze research requirements and scope",
            "estimated_duration": "5-10 minutes",
            "tools": ["TaskAnalysis"],
            "success_criteria": ["Clear understanding of requirements", "Defined scope boundaries"]
        })
        
        # Research phases based on types
        if "web" in optimal_types:
            plan_steps.append({
                "phase": "web_research",
                "description": "Conduct web-based information gathering",
                "estimated_duration": "15-30 minutes",
                "tools": ["BrowserUseTool", "WebSearch"],
                "success_criteria": ["Comprehensive web coverage", "Credible sources identified"]
            })
        
        if "data" in optimal_types:
            plan_steps.append({
                "phase": "data_analysis",
                "description": "Analyze and process relevant data",
                "estimated_duration": "10-20 minutes",
                "tools": ["PythonExecute", "ChartVisualization"],
                "success_criteria": ["Data processed accurately", "Insights extracted"]
            })
        
        if "code" in optimal_types:
            plan_steps.append({
                "phase": "code_research",
                "description": "Research code examples and technical details",
                "estimated_duration": "10-15 minutes",
                "tools": ["WebSearch", "CodeAnalysis"],
                "success_criteria": ["Technical requirements identified", "Implementation approach defined"]
            })
        
        # Synthesis phase
        plan_steps.append({
            "phase": "synthesis",
            "description": "Compile and synthesize findings",
            "estimated_duration": "10-15 minutes",
            "tools": ["ContentOrganization"],
            "success_criteria": ["Findings organized coherently", "Key insights highlighted"]
        })
        
        # Quality assurance
        if complexity_score > 0.5:
            plan_steps.append({
                "phase": "quality_assurance",
                "description": "Validate findings and ensure quality",
                "estimated_duration": "5-10 minutes",
                "tools": ["Validation", "CrossReference"],
                "success_criteria": ["Sources verified", "Accuracy confirmed"]
            })
        
        return plan_steps
    
    def _customize_plan_for_type(self, base_plan: List[Dict[str, Any]], research_type: str) -> List[Dict[str, Any]]:
        """Customize plan based on specific research type"""
        # This would contain type-specific customizations
        # For now, return the base plan
        return base_plan
    
    def _add_estimates(self, plan: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Add timing and resource estimates to plan"""
        for step in plan:
            step["resources_needed"] = self._estimate_resources(step)
            step["dependencies"] = self._identify_dependencies(step, plan)
        
        return plan
    
    def _estimate_resources(self, step: Dict[str, Any]) -> List[str]:
        """Estimate resources needed for a step"""
        phase = step.get("phase", "")
        
        resource_map = {
            "analysis": ["Time", "Attention"],
            "web_research": ["Browser", "Internet", "Time"],
            "data_analysis": ["Python", "Processing", "Time"],
            "code_research": ["Documentation", "Time"],
            "synthesis": ["Organization", "Analysis"],
            "quality_assurance": ["Validation", "Cross-reference"]
        }
        
        return resource_map.get(phase, ["Time", "Attention"])
    
    def _identify_dependencies(self, step: Dict[str, Any], plan: List[Dict[str, Any]]) -> List[str]:
        """Identify dependencies for a step"""
        # Simple dependency logic - phases depend on previous phases
        phase = step.get("phase", "")
        phase_order = ["analysis", "web_research", "data_analysis", "code_research", "synthesis", "quality_assurance"]
        
        try:
            current_index = phase_order.index(phase)
            dependencies = []
            for i in range(current_index):
                if i < len(plan):
                    dependencies.append(plan[i]["phase"])
            return dependencies
        except ValueError:
            return []
    
    def _recommend_tools(self, optimal_types: List[str]) -> List[str]:
        """Recommend tools based on research types"""
        tool_recommendations = {
            "web": ["BrowserUseTool", "WebSearch"],
            "data": ["PythonExecute", "ChartVisualization"],
            "code": ["WebSearch", "CodeAnalysis"],
            "visual": ["BrowserUseTool", "ScreenshotAnalysis"],
            "document": ["BrowserUseTool", "ContentExtraction"]
        }
        
        recommended = []
        for research_type in optimal_types:
            recommended.extend(tool_recommendations.get(research_type, []))
        
        return list(set(recommended))  # Remove duplicates
    
    def _estimate_duration(self, complexity_score: float) -> str:
        """Estimate total research duration"""
        base_duration = 30  # minutes
        
        if complexity_score > 0.8:
            return f"{int(base_duration * 2)}-{int(base_duration * 2.5)} minutes"
        elif complexity_score > 0.5:
            return f"{int(base_duration * 1.5)}-{int(base_duration * 1.8)} minutes"
        else:
            return f"{base_duration}-{int(base_duration * 1.3)} minutes"
    
    def _define_success_criteria(self, optimal_types: List[str]) -> List[str]:
        """Define success criteria based on research types"""
        criteria_map = {
            "web": ["Comprehensive information gathered", "Credible sources identified"],
            "data": ["Accurate analysis completed", "Clear insights provided"],
            "code": ["Technical requirements understood", "Implementation approach defined"],
            "visual": ["Visual elements analyzed", "Interface insights gained"],
            "document": ["Content extracted and organized", "Key information identified"]
        }
        
        criteria = []
        for research_type in optimal_types:
            criteria.extend(criteria_map.get(research_type, []))
        
        return list(set(criteria))  # Remove duplicates
    
    def _generate_optimizations(self, insights: List[str]) -> List[str]:
        """Generate optimizations based on insights"""
        optimizations = []
        
        if any("inefficient" in insight.lower() for insight in insights):
            optimizations.append("Streamline research process")
        
        if any("missing" in insight.lower() for insight in insights):
            optimizations.append("Fill information gaps")
        
        if any("inconsistent" in insight.lower() for insight in insights):
            optimizations.append("Ensure consistency across findings")
        
        return optimizations
    
    def _adjust_tool_selection(self, tool_effectiveness: Dict[str, float]) -> List[str]:
        """Adjust tool selection based on effectiveness"""
        adjustments = []
        
        for tool, effectiveness in tool_effectiveness.items():
            if effectiveness > 0.8:
                adjustments.append(f"Continue using {tool} (high effectiveness)")
            elif effectiveness < 0.5:
                adjustments.append(f"Consider alternative to {tool} (low effectiveness)")
        
        return adjustments
    
    def _prioritize_next_actions(self, updates: Dict[str, Any]) -> List[str]:
        """Prioritize next actions based on updates"""
        actions = []
        
        if updates.get("remaining_steps"):
            actions.append("Complete remaining planned steps")
        
        if updates.get("optimized_approach"):
            actions.append("Implement optimized approach")
        
        if updates.get("tool_adjustments"):
            actions.append("Adjust tool selection based on effectiveness")
        
        return actions
    
    def _calculate_completion_rate(self, plan: List[str], progress_context: Dict[str, Any]) -> float:
        """Calculate plan completion rate"""
        completion_status = progress_context.get("completion_status", {})
        completed_steps = sum(1 for step in plan if completion_status.get(step, False))
        
        return completed_steps / len(plan) if plan else 0.0
    
    def _assess_quality(self, progress_context: Dict[str, Any]) -> float:
        """Assess research quality"""
        # Simple quality assessment based on available metrics
        insights = progress_context.get("insights", [])
        sources = progress_context.get("sources", [])
        
        quality_score = 0.0
        
        if len(insights) > 5:
            quality_score += 0.3
        if len(sources) > 3:
            quality_score += 0.2
        if any("verified" in str(insight).lower() for insight in insights):
            quality_score += 0.3
        if len(sources) > 0:
            quality_score += 0.2
        
        return min(quality_score, 1.0)
    
    def _measure_efficiency(self, progress_context: Dict[str, Any]) -> Dict[str, float]:
        """Measure research efficiency metrics"""
        return {
            "steps_per_hour": progress_context.get("steps_completed", 0) / max(progress_context.get("time_elapsed", 1), 0.1),
            "tools_per_step": progress_context.get("tools_used", 0) / max(progress_context.get("steps_completed", 1), 1),
            "sources_per_hour": progress_context.get("sources_found", 0) / max(progress_context.get("time_elapsed", 1), 0.1)
        }
    
    def _assess_readiness(self, completion_rate: float, quality_score: float) -> str:
        """Assess readiness for next phase"""
        if completion_rate >= 0.8 and quality_score >= 0.7:
            return "Ready for next phase"
        elif completion_rate >= 0.5:
            return "Making good progress"
        else:
            return "Need to accelerate progress"
    
    def _generate_action_plan(self, validation_results: Dict[str, Any]) -> List[str]:
        """Generate specific action plan"""
        actions = []
        
        completion_rate = validation_results.get("completion_rate", 0)
        quality_score = validation_results.get("quality_score", 0)
        
        if completion_rate < 0.5:
            actions.append("Increase research intensity")
        if quality_score < 0.7:
            actions.append("Focus on quality improvements")
        if completion_rate >= 0.8:
            actions.append("Prepare for synthesis phase")
        
        return actions
    
    def _analyze_strategy_performance(self, progress_context: Dict[str, Any]) -> Dict[str, float]:
        """Analyze current strategy performance"""
        return {
            "efficiency_score": progress_context.get("efficiency_score", 0.5),
            "effectiveness_score": progress_context.get("effectiveness_score", 0.5),
            "quality_score": progress_context.get("quality_score", 0.5)
        }
    
    def _determine_adaptation_needs(self, strategy_performance: Dict[str, float]) -> bool:
        """Determine if strategy adaptation is needed"""
        avg_score = sum(strategy_performance.values()) / len(strategy_performance)
        return avg_score < 0.6
    
    def _optimize_tool_selection(self, research_type: Optional[str]) -> Dict[str, List[str]]:
        """Optimize tool selection for research type"""
        optimizations = {
            "high_efficiency_tools": ["BrowserUseTool", "WebSearch"],
            "quality_tools": ["Validation", "CrossReference"],
            "comprehensive_tools": ["PythonExecute", "ContentExtraction"]
        }
        
        if research_type == "data":
            optimizations["specialized_tools"] = ["ChartVisualization", "StatisticalAnalysis"]
        elif research_type == "code":
            optimizations["specialized_tools"] = ["CodeAnalysis", "DocumentationSearch"]
        
        return optimizations
    
    def _suggest_process_improvements(self, research_type: Optional[str]) -> List[str]:
        """Suggest process improvements"""
        improvements = [
            "Implement parallel research streams",
            "Add automated quality checks",
            "Enhance source validation",
            "Streamline information synthesis"
        ]
        
        if research_type == "data":
            improvements.extend([
                "Implement data validation pipeline",
                "Add statistical significance testing"
            ])
        elif research_type == "code":
            improvements.extend([
                "Add technical accuracy validation",
                "Implement code example verification"
            ])
        
        return improvements
    
    def _propose_quality_enhancements(self, research_type: Optional[str]) -> List[str]:
        """Propose quality enhancements"""
        return [
            "Implement multi-source verification",
            "Add expert source prioritization",
            "Enhance fact-checking processes",
            "Improve accuracy validation"
        ]
    
    def _identify_efficiency_gains(self, research_type: Optional[str]) -> List[str]:
        """Identify potential efficiency gains"""
        return [
            "Automate repetitive research tasks",
            "Implement intelligent tool selection",
            "Add parallel processing capabilities",
            "Optimize search query strategies"
        ]
    
    def _generate_strategy_updates(self, adaptation_needed: bool) -> List[str]:
        """Generate strategy updates"""
        if adaptation_needed:
            return [
                "Pivot to more effective research methods",
                "Adjust tool selection strategy",
                "Improve quality control processes",
                "Enhance efficiency optimization"
            ]
        else:
            return [
                "Maintain current successful strategies",
                "Fine-tune existing approaches",
                "Optimize based on performance metrics"
            ]
    
    def _calculate_expected_improvements(self, optimizations: Dict[str, Any]) -> Dict[str, float]:
        """Calculate expected improvements from optimizations"""
        return {
            "efficiency_gain": 0.15,
            "quality_improvement": 0.20,
            "time_reduction": 0.25,
            "accuracy_increase": 0.18
        }
    
    def _prioritize_implementations(self, optimizations: Dict[str, Any]) -> List[str]:
        """Prioritize optimization implementations"""
        return [
            "Implement high-impact, low-effort improvements first",
            "Focus on tool selection optimization",
            "Add quality enhancement measures",
            "Implement efficiency optimization features"
        ]