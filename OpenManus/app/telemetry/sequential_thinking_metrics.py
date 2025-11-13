#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sequential Thinking Telemetry - Structured logging for repetitive thought prevention
Implements comprehensive metrics and logging for the sequential-thinking loop prevention system
"""

import time
import json
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum
from dataclasses import dataclass, asdict

from app.utils.logger import logger


class RejectionReason(Enum):
    """Rejection reasons for sequential thinking validation"""
    EXACT_DUPLICATE = "exact_duplicate"
    SEMANTIC_DUPLICATE = "semantic_duplicate"
    PLANNING_LANGUAGE = "planning_language"
    MISSING_EXECUTION = "missing_execution"
    MISSING_BROWSER_VERB = "missing_browser_verb"
    NOT_ACTIONABLE = "not_actionable"
    SUMMARY_THOUGHT = "summary_thought"
    VAGUE_PARAMETERS = "vague_parameters"
    CONSECUTIVE_NON_ACTIONABLE = "consecutive_non_actionable"
    LOW_ACTION_RATIO = "low_action_ratio"
    EMBEDDING_ERROR = "embedding_error"
    UNKNOWN = "unknown"


class ThoughtValidationResult(Enum):
    """Validation result types"""
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    ERROR = "error"


@dataclass
class SequentialThinkingMetric:
    """Base sequential thinking metric structure"""
    action: str  # "thought_validation", "embedding_generation", "similarity_check", etc.
    status: str  # "success", "error", "rejected"
    duration_ms: int
    session_id: Optional[str] = None
    thought_id: Optional[str] = None
    thought_number: Optional[int] = None
    total_thoughts: Optional[int] = None
    validation_result: Optional[ThoughtValidationResult] = None
    rejection_reason: Optional[RejectionReason] = None
    similarity_score: Optional[float] = None
    embedding_cache_size: Optional[int] = None
    consecutive_rejections: Optional[int] = None
    action_ratio: Optional[float] = None
    timestamp: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging"""
        result = asdict(self)
        if self.validation_result:
            result["validation_result"] = self.validation_result.value
        if self.rejection_reason:
            result["rejection_reason"] = self.rejection_reason.value
        if self.timestamp is None:
            result["timestamp"] = datetime.now().isoformat()
        return result


class SequentialThinkingMetricsCollector:
    """
    Collects and logs sequential thinking metrics with structured format
    """
    
    def __init__(self):
        self.metrics_buffer: List[SequentialThinkingMetric] = []
        self.session_metrics: Dict[str, Dict[str, Any]] = {}
        self.embedding_cache_metrics: Dict[str, Any] = {
            "total_embeddings": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "cache_size": 0,
            "last_reset": datetime.now().isoformat()
        }
    
    def log_metric(self, metric: SequentialThinkingMetric) -> None:
        """Log a sequential thinking metric with structured format"""
        metric_dict = metric.to_dict()
        
        # Use appropriate log level based on status and validation result
        if metric.status == "success" and metric.validation_result == ThoughtValidationResult.ACCEPTED:
            logger.info("🧠 Sequential thinking metric - ACCEPTED", **metric_dict)
        elif metric.status == "rejected" or metric.validation_result == ThoughtValidationResult.REJECTED:
            logger.warning("⚠️ Sequential thinking metric - REJECTED", **metric_dict)
        elif metric.status == "error" or metric.validation_result == ThoughtValidationResult.ERROR:
            logger.error("❌ Sequential thinking metric - ERROR", **metric_dict)
        else:
            logger.info("📊 Sequential thinking metric", **metric_dict)
        
        # Buffer for batch processing if needed
        self.metrics_buffer.append(metric)
        
        # Update session metrics
        if metric.session_id:
            self._update_session_metrics(metric)
        
        # Update embedding cache metrics
        if metric.action == "embedding_generation":
            self._update_embedding_cache_metrics(metric)
    
    def _update_session_metrics(self, metric: SequentialThinkingMetric) -> None:
        """Update session-level metrics aggregation"""
        session_id = metric.session_id
        if session_id not in self.session_metrics:
            self.session_metrics[session_id] = {
                "session_id": session_id,
                "start_time": datetime.now().isoformat(),
                "total_thoughts": 0,
                "accepted_thoughts": 0,
                "rejected_thoughts": 0,
                "error_thoughts": 0,
                "rejection_reasons": {},
                "consecutive_rejections_max": 0,
                "current_consecutive_rejections": 0,
                "action_ratio_history": [],
                "embedding_cache_hits": 0,
                "embedding_cache_misses": 0,
                "average_similarity_score": 0.0,
                "similarity_score_count": 0
            }
        
        session_data = self.session_metrics[session_id]
        
        # Update thought counts
        session_data["total_thoughts"] += 1
        
        if metric.validation_result == ThoughtValidationResult.ACCEPTED:
            session_data["accepted_thoughts"] += 1
            session_data["current_consecutive_rejections"] = 0
        elif metric.validation_result == ThoughtValidationResult.REJECTED:
            session_data["rejected_thoughts"] += 1
            session_data["current_consecutive_rejections"] += 1
            session_data["consecutive_rejections_max"] = max(
                session_data["consecutive_rejections_max"],
                session_data["current_consecutive_rejections"]
            )
            
            # Update rejection reasons
            if metric.rejection_reason:
                reason = metric.rejection_reason.value
                session_data["rejection_reasons"][reason] = session_data["rejection_reasons"].get(reason, 0) + 1
        elif metric.validation_result == ThoughtValidationResult.ERROR:
            session_data["error_thoughts"] += 1
        
        # Update similarity score metrics
        if metric.similarity_score is not None:
            current_avg = session_data["average_similarity_score"]
            count = session_data["similarity_score_count"]
            session_data["similarity_score_count"] += 1
            session_data["average_similarity_score"] = (
                (current_avg * count + metric.similarity_score) / (count + 1)
            )
        
        # Update action ratio history
        if metric.action_ratio is not None:
            session_data["action_ratio_history"].append({
                "timestamp": metric.timestamp or datetime.now().isoformat(),
                "action_ratio": metric.action_ratio,
                "thought_number": metric.thought_number
            })
            # Keep only last 50 entries to prevent unbounded growth
            if len(session_data["action_ratio_history"]) > 50:
                session_data["action_ratio_history"] = session_data["action_ratio_history"][-50:]
    
    def _update_embedding_cache_metrics(self, metric: SequentialThinkingMetric) -> None:
        """Update embedding cache performance metrics"""
        if metric.metadata:
            if metric.metadata.get("cache_hit", False):
                self.embedding_cache_metrics["cache_hits"] += 1
            else:
                self.embedding_cache_metrics["cache_misses"] += 1
            
            if "cache_size" in metric.metadata:
                self.embedding_cache_metrics["cache_size"] = metric.metadata["cache_size"]
            
            self.embedding_cache_metrics["total_embeddings"] = (
                self.embedding_cache_metrics["cache_hits"] + self.embedding_cache_metrics["cache_misses"]
            )
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get comprehensive session metrics summary"""
        if session_id not in self.session_metrics:
            return {"error": f"No metrics found for session {session_id}"}
        
        session_data = self.session_metrics[session_id]
        
        # Calculate derived metrics
        total_thoughts = session_data["total_thoughts"]
        accepted_thoughts = session_data["accepted_thoughts"]
        rejected_thoughts = session_data["rejected_thoughts"]
        
        acceptance_rate = (accepted_thoughts / total_thoughts * 100) if total_thoughts > 0 else 0
        rejection_rate = (rejected_thoughts / total_thoughts * 100) if total_thoughts > 0 else 0
        
        # Calculate embedding cache hit rate
        total_cache_operations = self.embedding_cache_metrics["cache_hits"] + self.embedding_cache_metrics["cache_misses"]
        cache_hit_rate = (
            (self.embedding_cache_metrics["cache_hits"] / total_cache_operations * 100)
            if total_cache_operations > 0 else 0
        )
        
        return {
            "session_id": session_id,
            "start_time": session_data["start_time"],
            "end_time": datetime.now().isoformat(),
            "total_thoughts": total_thoughts,
            "accepted_thoughts": accepted_thoughts,
            "rejected_thoughts": rejected_thoughts,
            "error_thoughts": session_data["error_thoughts"],
            "acceptance_rate_percent": round(acceptance_rate, 2),
            "rejection_rate_percent": round(rejection_rate, 2),
            "consecutive_rejections_max": session_data["consecutive_rejections_max"],
            "rejection_reason_breakdown": session_data["rejection_reasons"],
            "average_similarity_score": round(session_data["average_similarity_score"], 4),
            "embedding_cache_metrics": {
                "total_operations": total_cache_operations,
                "cache_hits": self.embedding_cache_metrics["cache_hits"],
                "cache_misses": self.embedding_cache_metrics["cache_misses"],
                "cache_hit_rate_percent": round(cache_hit_rate, 2),
                "cache_size": self.embedding_cache_metrics["cache_size"]
            },
            "action_ratio_trend": session_data["action_ratio_history"][-10:] if session_data["action_ratio_history"] else []
        }
    
    def log_thought_validation(
        self,
        session_id: str,
        thought_id: str,
        thought_number: int,
        total_thoughts: int,
        validation_result: ThoughtValidationResult,
        rejection_reason: Optional[RejectionReason] = None,
        similarity_score: Optional[float] = None,
        consecutive_rejections: Optional[int] = None,
        action_ratio: Optional[float] = None,
        duration_ms: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Convenience method to log thought validation metrics"""
        status = "success" if validation_result == ThoughtValidationResult.ACCEPTED else "rejected"
        
        metric = SequentialThinkingMetric(
            action="thought_validation",
            status=status,
            duration_ms=duration_ms,
            session_id=session_id,
            thought_id=thought_id,
            thought_number=thought_number,
            total_thoughts=total_thoughts,
            validation_result=validation_result,
            rejection_reason=rejection_reason,
            similarity_score=similarity_score,
            consecutive_rejections=consecutive_rejections,
            action_ratio=action_ratio,
            metadata=metadata
        )
        
        self.log_metric(metric)
    
    def log_embedding_generation(
        self,
        session_id: str,
        cache_hit: bool,
        cache_size: int,
        duration_ms: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Convenience method to log embedding generation metrics"""
        metric_metadata = metadata or {}
        metric_metadata.update({
            "cache_hit": cache_hit,
            "cache_size": cache_size
        })
        
        metric = SequentialThinkingMetric(
            action="embedding_generation",
            status="success",
            duration_ms=duration_ms,
            session_id=session_id,
            metadata=metric_metadata
        )
        
        self.log_metric(metric)
    
    def log_session_completion(self, session_id: str) -> None:
        """Log comprehensive session completion metrics"""
        summary = self.get_session_summary(session_id)
        
        logger.info("🏁 Sequential thinking session completed", **summary)
        
        # Log ALERT level for critical issues
        if summary["rejection_rate_percent"] > 70:
            logger.error(
                "🚨 High rejection rate in sequential thinking session",
                session_id=session_id,
                rejection_rate=summary["rejection_rate_percent"],
                level="ALERT",
                type="high_rejection_rate"
            )
        
        if summary["consecutive_rejections_max"] > 5:
            logger.error(
                "🚨 High consecutive rejection streak detected",
                session_id=session_id,
                consecutive_rejections=summary["consecutive_rejections_max"],
                level="ALERT",
                type="high_consecutive_rejections"
            )
        
        # Clean up session data after logging (optional)
        # if session_id in self.session_metrics:
        #     del self.session_metrics[session_id]


# Global metrics collector instance
_sequential_thinking_collector: Optional[SequentialThinkingMetricsCollector] = None


def get_sequential_thinking_collector() -> SequentialThinkingMetricsCollector:
    """Get or create the global sequential thinking metrics collector instance"""
    global _sequential_thinking_collector
    if _sequential_thinking_collector is None:
        _sequential_thinking_collector = SequentialThinkingMetricsCollector()
    return _sequential_thinking_collector


def log_thought_validation_metric(
    session_id: str,
    thought_id: str,
    thought_number: int,
    total_thoughts: int,
    validation_result: ThoughtValidationResult,
    rejection_reason: Optional[RejectionReason] = None,
    similarity_score: Optional[float] = None,
    consecutive_rejections: Optional[int] = None,
    action_ratio: Optional[float] = None,
    duration_ms: int = 0,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to log thought validation metrics"""
    collector = get_sequential_thinking_collector()
    collector.log_thought_validation(
        session_id=session_id,
        thought_id=thought_id,
        thought_number=thought_number,
        total_thoughts=total_thoughts,
        validation_result=validation_result,
        rejection_reason=rejection_reason,
        similarity_score=similarity_score,
        consecutive_rejections=consecutive_rejections,
        action_ratio=action_ratio,
        duration_ms=duration_ms,
        metadata=metadata
    )


def log_embedding_generation_metric(
    session_id: str,
    cache_hit: bool,
    cache_size: int,
    duration_ms: int = 0,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to log embedding generation metrics"""
    collector = get_sequential_thinking_collector()
    collector.log_embedding_generation(
        session_id=session_id,
        cache_hit=cache_hit,
        cache_size=cache_size,
        duration_ms=duration_ms,
        metadata=metadata
    )


# Context manager for timing thought validation operations
class ThoughtValidationTimer:
    """Context manager for timing thought validation operations and logging metrics"""
    
    def __init__(
        self,
        session_id: str,
        thought_id: str,
        thought_number: int,
        total_thoughts: int
    ):
        self.session_id = session_id
        self.thought_id = thought_id
        self.thought_number = thought_number
        self.total_thoughts = total_thoughts
        self.start_time: Optional[float] = None
        self.validation_result: Optional[ThoughtValidationResult] = None
        self.rejection_reason: Optional[RejectionReason] = None
        self.similarity_score: Optional[float] = None
        self.consecutive_rejections: Optional[int] = None
        self.action_ratio: Optional[float] = None
        self.metadata: Optional[Dict[str, Any]] = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time is None:
            return
        
        duration_ms = int((time.time() - self.start_time) * 1000)
        
        # If validation_result wasn't set, assume error
        if self.validation_result is None:
            self.validation_result = ThoughtValidationResult.ERROR
            if exc_type:
                self.rejection_reason = RejectionReason.UNKNOWN
        
        log_thought_validation_metric(
            session_id=self.session_id,
            thought_id=self.thought_id,
            thought_number=self.thought_number,
            total_thoughts=self.total_thoughts,
            validation_result=self.validation_result,
            rejection_reason=self.rejection_reason,
            similarity_score=self.similarity_score,
            consecutive_rejections=self.consecutive_rejections,
            action_ratio=self.action_ratio,
            duration_ms=duration_ms,
            metadata=self.metadata
        )
    
    def set_validation_result(
        self,
        result: ThoughtValidationResult,
        rejection_reason: Optional[RejectionReason] = None,
        similarity_score: Optional[float] = None,
        consecutive_rejections: Optional[int] = None,
        action_ratio: Optional[float] = None
    ) -> None:
        """Set validation result and related metrics"""
        self.validation_result = result
        self.rejection_reason = rejection_reason
        self.similarity_score = similarity_score
        self.consecutive_rejections = consecutive_rejections
        self.action_ratio = action_ratio
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set additional metadata for the validation"""
        self.metadata = metadata