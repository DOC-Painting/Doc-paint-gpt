"""
MetaGPT Handoff Gating Mechanism - Controls transitions from Manus to MetaGPT
Provides intelligent gating for complex build phases and project scaffolding
"""

import json
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from app.logger import logger
from app.evidence_store import get_evidence_store, EvidenceQuery
from app.evidence_collector import get_evidence_collector

class HandoffDecision(Enum):
    """Possible handoff decisions"""
    CONTINUE_MANUS = "continue_manus"
    HANDOFF_METAGPT = "handoff_metagpt"
    HYBRID_APPROACH = "hybrid_approach"
    REQUIRE_APPROVAL = "require_approval"

@dataclass
class HandoffCriteria:
    """Criteria for evaluating when to hand off to MetaGPT"""
    complexity_threshold: float = 0.7
    code_generation_required: bool = False
    project_scaffolding_needed: bool = False
    multiple_components: bool = False
    build_phase_detected: bool = False
    estimated_effort_hours: float = 2.0

@dataclass
class HandoffAnalysis:
    """Analysis result for handoff decision"""
    session_id: str
    current_phase: str
    task_description: str
    complexity_score: float
    criteria_met: List[str]
    criteria_missed: List[str]
    decision: HandoffDecision
    confidence: float
    reasoning: List[str]
    recommendations: List[str]

class MetaGPTHandoffGating:
    """
    Intelligent gating mechanism for transitioning from Manus to MetaGPT
    Evaluates task complexity and requirements to determine optimal execution path
    """
    
    def __init__(self):
        self.handoff_criteria = HandoffCriteria()
        self.decision_history: Dict[str, List[HandoffAnalysis]] = {}
        self.metagpt_available = self._check_metagpt_availability()
        
    async def evaluate_handoff(
        self,
        session_id: str,
        current_phase: str,
        task_description: str,
        execution_context: Dict[str, Any]
    ) -> HandoffAnalysis:
        """
        Evaluate whether to hand off to MetaGPT based on current context
        """
        logger.info(f"Evaluating MetaGPT handoff for session {session_id}, phase: {current_phase}")
        
        # Analyze task complexity and requirements
        complexity_score = await self._analyze_complexity(task_description, execution_context)
        criteria_met, criteria_missed = await self._evaluate_criteria(task_description, execution_context)
        
        # Make handoff decision
        decision, confidence, reasoning = await self._make_handoff_decision(
            complexity_score, criteria_met, criteria_missed, execution_context
        )
        
        # Generate recommendations
        recommendations = await self._generate_recommendations(decision, criteria_met, execution_context)
        
        analysis = HandoffAnalysis(
            session_id=session_id,
            current_phase=current_phase,
            task_description=task_description,
            complexity_score=complexity_score,
            criteria_met=criteria_met,
            criteria_missed=criteria_missed,
            decision=decision,
            confidence=confidence,
            reasoning=reasoning,
            recommendations=recommendations
        )
        
        # Store decision history
        if session_id not in self.decision_history:
            self.decision_history[session_id] = []
        self.decision_history[session_id].append(analysis)
        
        logger.info(f"Handoff decision: {decision.value} (confidence: {confidence:.2f})")
        return analysis
    
    async def execute_handoff(
        self,
        session_id: str,
        task_description: str,
        analysis: HandoffAnalysis
    ) -> Dict[str, Any]:
        """
        Execute the handoff to MetaGPT with proper context transfer
        """
        if analysis.decision != HandoffDecision.HANDOFF_METAGPT:
            return {
                "handoff_executed": False,
                "reason": f"Decision was {analysis.decision.value}, not HANDOFF_METAGPT",
                "analysis": analysis
            }
        
        try:
            # Prepare context for MetaGPT
            metagpt_context = await self._prepare_metagpt_context(session_id, task_description, analysis)
            
            # Execute MetaGPT handoff
            metagpt_result = await self._call_metagpt(metagpt_context)
            
            # Process and return results
            return {
                "handoff_executed": True,
                "metagpt_result": metagpt_result,
                "context_transferred": metagpt_context,
                "analysis": analysis,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"MetaGPT handoff execution failed: {e}")
            return {
                "handoff_executed": False,
                "error": str(e),
                "analysis": analysis,
                "fallback_action": "continue_with_manus"
            }
    
    async def hybrid_execution(
        self,
        session_id: str,
        task_description: str,
        analysis: HandoffAnalysis
    ) -> Dict[str, Any]:
        """
        Execute hybrid approach with coordinated Manus and MetaGPT execution
        """
        logger.info(f"Starting hybrid execution for session {session_id}")
        
        # Split tasks between Manus and MetaGPT
        task_split = await self._split_tasks_for_hybrid(task_description, analysis)
        
        results = {
            "hybrid_execution": True,
            "task_split": task_split,
            "manus_tasks": [],
            "metagpt_tasks": [],
            "coordination_required": True
        }
        
        # Execute Manus tasks
        for manus_task in task_split.get("manus_tasks", []):
            task_result = await self._execute_manus_task(manus_task, session_id)
            results["manus_tasks"].append(task_result)
        
        # Execute MetaGPT tasks
        for metagpt_task in task_split.get("metagpt_tasks", []):
            task_result = await self._execute_metagpt_task(metagpt_task, session_id)
            results["metagpt_tasks"].append(task_result)
        
        # Coordinate results
        coordinated_result = await self._coordinate_hybrid_results(results)
        results["final_result"] = coordinated_result
        
        return results
    
    async def _analyze_complexity(
        self,
        task_description: str,
        context: Dict[str, Any]
    ) -> float:
        """Analyze task complexity on a 0-1 scale"""
        complexity_factors = []
        
        # Factor 1: Task length and description complexity
        word_count = len(task_description.split())
        if word_count > 100:
            complexity_factors.append(0.8)
        elif word_count > 50:
            complexity_factors.append(0.6)
        elif word_count > 20:
            complexity_factors.append(0.4)
        else:
            complexity_factors.append(0.2)
        
        # Factor 2: Technical requirements
        technical_indicators = [
            "build", "scaffold", "create", "generate", "develop", 
            "implement", "architecture", "framework", "system"
        ]
        tech_indicator_count = sum(1 for indicator in technical_indicators if indicator in task_description.lower())
        if tech_indicator_count >= 3:
            complexity_factors.append(0.9)
        elif tech_indicator_count >= 2:
            complexity_factors.append(0.7)
        elif tech_indicator_count >= 1:
            complexity_factors.append(0.5)
        else:
            complexity_factors.append(0.3)
        
        # Factor 3: Code generation requirements
        code_indicators = [
            "code", "program", "function", "class", "module",
            "package", "library", "api", "endpoint", "database"
        ]
        code_indicator_count = sum(1 for indicator in code_indicators if indicator in task_description.lower())
        if code_indicator_count >= 2:
            complexity_factors.append(0.8)
        elif code_indicator_count >= 1:
            complexity_factors.append(0.6)
        else:
            complexity_factors.append(0.3)
        
        # Factor 4: Multi-component requirements
        component_indicators = [
            "multiple", "several", "various", "different", "integrate",
            "coordinate", "orchestrate", "pipeline", "workflow"
        ]
        component_indicator_count = sum(1 for indicator in component_indicators if indicator in task_description.lower())
        if component_indicator_count >= 2:
            complexity_factors.append(0.7)
        elif component_indicator_count >= 1:
            complexity_factors.append(0.5)
        else:
            complexity_factors.append(0.3)
        
        # Calculate weighted average
        weights = [0.25, 0.3, 0.3, 0.15]  # Weights for each factor
        weighted_complexity = sum(w * f for w, f in zip(weights, complexity_factors))
        
        return min(1.0, weighted_complexity)
    
    async def _evaluate_criteria(
        self,
        task_description: str,
        context: Dict[str, Any]
    ) -> tuple[List[str], List[str]]:
        """Evaluate which handoff criteria are met"""
        criteria_met = []
        criteria_missed = []
        
        # Check complexity threshold
        complexity_score = await self._analyze_complexity(task_description, context)
        if complexity_score >= self.handoff_criteria.complexity_threshold:
            criteria_met.append("complexity_threshold")
        else:
            criteria_missed.append("complexity_threshold")
        
        # Check code generation requirement
        code_indicators = ["code", "program", "function", "class", "implement"]
        if any(indicator in task_description.lower() for indicator in code_indicators):
            criteria_met.append("code_generation_required")
        else:
            criteria_missed.append("code_generation_required")
        
        # Check project scaffolding
        scaffolding_indicators = ["scaffold", "project", "framework", "structure", "template"]
        if any(indicator in task_description.lower() for indicator in scaffolding_indicators):
            criteria_met.append("project_scaffolding_needed")
        else:
            criteria_missed.append("project_scaffolding_needed")
        
        # Check multiple components
        component_indicators = ["multiple", "several", "integrate", "coordinate"]
        if any(indicator in task_description.lower() for indicator in component_indicators):
            criteria_met.append("multiple_components")
        else:
            criteria_missed.append("multiple_components")
        
        # Check build phase
        build_indicators = ["build", "create", "generate", "develop"]
        if any(indicator in task_description.lower() for indicator in build_indicators):
            criteria_met.append("build_phase_detected")
        else:
            criteria_missed.append("build_phase_detected")
        
        return criteria_met, criteria_missed
    
    async def _make_handoff_decision(
        self,
        complexity_score: float,
        criteria_met: List[str],
        criteria_missed: List[str],
        context: Dict[str, Any]
    ) -> tuple[HandoffDecision, float, List[str]]:
        """Make the final handoff decision with confidence and reasoning"""
        reasoning = []
        confidence_factors = []
        
        # Base decision on criteria met
        criteria_count = len(criteria_met)
        total_criteria = len(criteria_met) + len(criteria_missed)
        
        if criteria_count >= 4:
            # Strong case for MetaGPT handoff
            decision = HandoffDecision.HANDOFF_METAGPT
            confidence = 0.85
            reasoning.append("Multiple handoff criteria met (4+), strong case for MetaGPT")
            confidence_factors.append(0.9)
        
        elif criteria_count >= 3:
            # Good case for handoff, but consider hybrid
            if "code_generation_required" in criteria_met and "project_scaffolding_needed" in criteria_met:
                decision = HandoffDecision.HANDOFF_METAGPT
                confidence = 0.75
                reasoning.append("Core code and scaffolding requirements met")
                confidence_factors.append(0.8)
            else:
                decision = HandoffDecision.HYBRID_APPROACH
                confidence = 0.7
                reasoning.append("Multiple criteria met but mixed requirements - hybrid approach recommended")
                confidence_factors.append(0.7)
        
        elif criteria_count >= 2:
            # Consider hybrid or require approval
            if complexity_score > 0.8:
                decision = HandoffDecision.REQUIRE_APPROVAL
                confidence = 0.6
                reasoning.append("High complexity with moderate criteria - approval recommended")
                confidence_factors.append(0.6)
            else:
                decision = HandoffDecision.HYBRID_APPROACH
                confidence = 0.65
                reasoning.append("Moderate criteria met - hybrid approach suitable")
                confidence_factors.append(0.65)
        
        else:
            # Continue with Manus
            decision = HandoffDecision.CONTINUE_MANUS
            confidence = 0.8
            reasoning.append("Insufficient criteria for handoff - continue with Manus")
            confidence_factors.append(0.8)
        
        # Adjust confidence based on complexity
        if complexity_score > 0.8:
            confidence *= 1.1  # Increase confidence for high complexity
            reasoning.append("High complexity reinforces decision")
        elif complexity_score < 0.4:
            confidence *= 0.9  # Decrease confidence for low complexity
            reasoning.append("Low complexity may affect decision accuracy")
        
        # Check MetaGPT availability
        if not self.metagpt_available and decision in [HandoffDecision.HANDOFF_METAGPT, HandoffDecision.HYBRID_APPROACH]:
            decision = HandoffDecision.CONTINUE_MANUS
            confidence = 0.9
            reasoning.append("MetaGPT not available - falling back to Manus")
            confidence_factors.append(0.9)
        
        # Final confidence calculation
        final_confidence = min(1.0, sum(confidence_factors) / len(confidence_factors)) if confidence_factors else 0.5
        
        return decision, final_confidence, reasoning
    
    async def _generate_recommendations(
        self,
        decision: HandoffDecision,
        criteria_met: List[str],
        context: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on the handoff decision"""
        recommendations = []
        
        if decision == HandoffDecision.HANDOFF_METAGPT:
            recommendations.extend([
                "Proceed with MetaGPT for complex code generation",
                "Ensure proper context transfer to MetaGPT",
                "Monitor MetaGPT execution for quality assurance",
                "Plan for result integration back to Manus workflow"
            ])
        
        elif decision == HandoffDecision.HYBRID_APPROACH:
            recommendations.extend([
                "Split tasks between Manus and MetaGPT",
                "Use Manus for research and analysis phases",
                "Use MetaGPT for code generation and scaffolding",
                "Coordinate execution between both systems"
            ])
        
        elif decision == HandoffDecision.REQUIRE_APPROVAL:
            recommendations.extend([
                "Request user approval before MetaGPT handoff",
                "Explain the benefits of MetaGPT for this task",
                "Provide estimated time and resource requirements",
                "Offer alternative Manus-only approach"
            ])
        
        else:  # CONTINUE_MANUS
            recommendations.extend([
                "Continue with Manus autonomous loop",
                "Leverage existing tools and agents",
                "Monitor for emerging complexity that may require handoff",
                "Consider manual MetaGPT invocation if needed"
            ])
        
        return recommendations
    
    async def _prepare_metagpt_context(
        self,
        session_id: str,
        task_description: str,
        analysis: HandoffAnalysis
    ) -> Dict[str, Any]:
        """Prepare context for MetaGPT execution.

        In addition to the original task and gating analysis, this context now
        exposes:

        - A logical description of where spec-kit files live for this session
          (so MetaGPT can open constitution.md, spec.md, plan.md, tasks.md,
          research.md, requirements.txt in the sandbox).
        - A compact evidence summary derived from the normalized evidence store
          (so MetaGPT can consult underlying research when specs are thin or
          need adjustment).
        """

        # -----------------------------
        # Spec files context
        # -----------------------------
        # NOTE: We describe locations logically; the MetaGPT runner inside
        # manus-sandbox is responsible for resolving these into actual paths
        # (e.g., /workspace/session_{session_id}/...).
        spec_files = {
            "sandbox_root_hint": f"/workspace/session_{session_id}",
            "host_root_hint": f"workspace/session_{session_id}",
            "filenames": [
                "constitution.md",
                "spec.md",
                "plan.md",
                "tasks.md",
                "research.md",
                "requirements.txt",
            ],
        }

        # -----------------------------
        # Evidence summary context
        # -----------------------------
        evidence_store = get_evidence_store()
        evidence_collector = get_evidence_collector()

        # High-level counts by type/domain/size
        try:
            evidence_overview = evidence_collector.get_evidence_summary(session_id)
        except Exception as e:
            logger.error(f"Failed to build evidence summary for MetaGPT handoff: {e}")
            evidence_overview = {
                "session_id": session_id,
                "total_evidence": 0,
                "distinct_domains": 0,
                "domain_list": [],
                "evidence_by_type": {},
                "total_size_bytes": 0,
            }

        # Pull a small slice of normalized evidence for detailed inspection
        evidence_items: List[Dict[str, Any]] = []
        try:
            normalized_evidence = await evidence_store.query_evidence(
                EvidenceQuery(session_id=session_id, limit=20)
            )
        except Exception as e:
            logger.error(f"Failed to query normalized evidence for MetaGPT handoff: {e}")
            normalized_evidence = []

        for ev in normalized_evidence:
            try:
                # Normalize potentially Enum-typed fields into primitives
                normalized_type = getattr(ev, "normalized_type", "")
                if not isinstance(normalized_type, str):
                    normalized_type = str(normalized_type)

                content_quality = getattr(ev, "content_quality", None)
                if hasattr(content_quality, "value"):
                    content_quality_val = content_quality.value
                else:
                    content_quality_val = str(content_quality) if content_quality is not None else None

                evidence_items.append(
                    {
                        "evidence_id": getattr(ev, "evidence_id", ""),
                        "title": getattr(ev, "title", ""),
                        "domain": getattr(ev, "domain", ""),
                        "normalized_type": normalized_type,
                        "content_quality": content_quality_val,
                        "content_score": getattr(ev, "content_score", None),
                        "source_url": getattr(ev, "source_url", ""),
                    }
                )
            except Exception as item_error:
                logger.warning(
                    f"Failed to serialize evidence item for MetaGPT context: {item_error}"
                )
                continue

        return {
            "session_id": session_id,
            "original_task": task_description,
            "handoff_analysis": analysis.__dict__,
            "manus_context": {
                "complexity_score": analysis.complexity_score,
                "criteria_met": analysis.criteria_met,
                "recommendations": analysis.recommendations,
            },
            "metagpt_instructions": {
                "focus_areas": self._extract_focus_areas(task_description),
                "expected_outputs": self._define_expected_outputs(task_description),
                "constraints": self._define_constraints(task_description),
            },
            "spec_files": spec_files,
            "evidence_overview": evidence_overview,
            "evidence_items": evidence_items,
            "timestamp": datetime.now().isoformat(),
        }
    
    async def _call_metagpt(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Call MetaGPT with the prepared context"""
        # This would integrate with actual MetaGPT API
        # For now, return mock response
        logger.info(f"Calling MetaGPT with context: {context['session_id']}")
        
        # Simulate MetaGPT execution
        await asyncio.sleep(1)  # Simulate processing time
        
        return {
            "metagpt_execution": True,
            "success": True,
            "generated_artifacts": [
                "project_structure.json",
                "code_files/",
                "documentation.md"
            ],
            "execution_summary": "MetaGPT successfully generated project scaffolding and initial code",
            "next_steps": ["Review generated code", "Test functionality", "Integrate with existing workflow"]
        }
    
    async def _split_tasks_for_hybrid(
        self,
        task_description: str,
        analysis: HandoffAnalysis
    ) -> Dict[str, Any]:
        """Split tasks between Manus and MetaGPT for hybrid execution"""
        manus_tasks = []
        metagpt_tasks = []
        
        # Simple heuristic-based splitting
        if "research" in task_description.lower() or "analyze" in task_description.lower():
            manus_tasks.append("Research and analysis")
        
        if "code" in task_description.lower() or "implement" in task_description.lower():
            metagpt_tasks.append("Code generation and implementation")
        
        if "scaffold" in task_description.lower() or "project" in task_description.lower():
            metagpt_tasks.append("Project scaffolding")
        
        if "test" in task_description.lower() or "validate" in task_description.lower():
            manus_tasks.append("Testing and validation")
        
        # Ensure at least one task for each if hybrid
        if not manus_tasks and metagpt_tasks:
            manus_tasks.append("Coordinate and validate MetaGPT output")
        if not metagpt_tasks and manus_tasks:
            metagpt_tasks.append("Generate supporting documentation")
        
        return {
            "manus_tasks": manus_tasks,
            "metagpt_tasks": metagpt_tasks,
            "coordination_plan": "Sequential execution with validation steps"
        }
    
    async def _execute_manus_task(self, task: str, session_id: str) -> Dict[str, Any]:
        """Execute a Manus task"""
        logger.info(f"Executing Manus task: {task} for session {session_id}")
        
        # Simulate Manus task execution
        await asyncio.sleep(0.5)
        
        return {
            "task": task,
            "executed_by": "manus",
            "success": True,
            "result": f"Completed {task} using Manus autonomous loop",
            "timestamp": datetime.now().isoformat()
        }
    
    async def _execute_metagpt_task(self, task: str, session_id: str) -> Dict[str, Any]:
        """Execute a MetaGPT task"""
        logger.info(f"Executing MetaGPT task: {task} for session {session_id}")
        
        # Simulate MetaGPT task execution
        await asyncio.sleep(1)
        
        return {
            "task": task,
            "executed_by": "metagpt",
            "success": True,
            "result": f"Completed {task} using MetaGPT code generation",
            "generated_files": [f"output_{task.replace(' ', '_').lower()}.py"],
            "timestamp": datetime.now().isoformat()
        }
    
    async def _coordinate_hybrid_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Coordinate and integrate results from hybrid execution"""
        return {
            "hybrid_coordination": True,
            "manus_results": results.get("manus_tasks", []),
            "metagpt_results": results.get("metagpt_tasks", []),
            "integration_status": "success",
            "final_output": "Combined results from Manus and MetaGPT execution",
            "recommendations": [
                "Review MetaGPT generated code",
                "Validate with Manus analysis results",
                "Update documentation as needed"
            ]
        }
    
    def _check_metagpt_availability(self) -> bool:
        """Check if MetaGPT is available and accessible"""
        # This would check for MetaGPT installation and configuration
        # For now, assume it's available in the integrated environment
        try:
            # Attempt to import MetaGPT or check configuration
            # If this fails, MetaGPT is not available
            return True
        except ImportError:
            logger.warning("MetaGPT not available in current environment")
            return False
    
    def _extract_focus_areas(self, task_description: str) -> List[str]:
        """Extract focus areas from task description"""
        focus_areas = []
        
        if any(word in task_description.lower() for word in ["web", "api", "endpoint"]):
            focus_areas.append("web_development")
        if any(word in task_description.lower() for word in ["data", "analysis", "processing"]):
            focus_areas.append("data_processing")
        if any(word in task_description.lower() for word in ["ml", "ai", "model"]):
            focus_areas.append("machine_learning")
        if any(word in task_description.lower() for word in ["cli", "command", "terminal"]):
            focus_areas.append("command_line_tools")
        
        return focus_areas if focus_areas else ["general_software_development"]
    
    def _define_expected_outputs(self, task_description: str) -> List[str]:
        """Define expected outputs based on task description"""
        outputs = []
        
        if any(word in task_description.lower() for word in ["code", "program"]):
            outputs.append("source_code_files")
        if any(word in task_description.lower() for word in ["project", "scaffold"]):
            outputs.append("project_structure")
        if any(word in task_description.lower() for word in ["document", "readme"]):
            outputs.append("documentation")
        if any(word in task_description.lower() for word in ["test", "validation"]):
            outputs.append("test_cases")
        
        return outputs if outputs else ["working_software"]
    
    def _define_constraints(self, task_description: str) -> Dict[str, Any]:
        """Define constraints for MetaGPT execution"""
        constraints = {
            "code_quality": "production_ready",
            "documentation": "comprehensive",
            "testing": "include_unit_tests",
            "architecture": "modular_and_scalable"
        }
        
        # Adjust based on task description
        if "prototype" in task_description.lower() or "quick" in task_description.lower():
            constraints["code_quality"] = "prototype_quality"
            constraints["documentation"] = "minimal"
            constraints["testing"] = "basic_validation"
        
        return constraints

# Global handoff gating instance
handoff_gating = MetaGPTHandoffGating()

async def initialize_handoff_gating():
    """Initialize the MetaGPT handoff gating system"""
    logger.info("MetaGPT handoff gating system initialized")
    return handoff_gating