"""
Research Flow Telemetry - Structured logging for research flow enforcement
Implements ARD Section 7 requirements for observability & metrics
"""

import time
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass, asdict

from app.utils.logger import logger


class ErrorCategory(Enum):
    """Error categories for structured logging"""
    SERP_PARSING = "serp_parsing"
    DOM_CAPTURE = "dom_capture"
    NAVIGATION = "navigation"
    CLICK = "click"
    SEARCH = "search"
    YOUTUBE_TRANSCRIPT = "youtube_transcript"
    YOUTUBE_SEARCH = "youtube_search"
    EVIDENCE_STORAGE = "evidence_storage"
    SYNTHESIS = "synthesis"
    SESSION = "session"
    NETWORK = "network"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


class ResearchPhase(Enum):
    """Research flow phases for telemetry"""
    PLANNING = "planning"
    SEARCH = "search"
    EXPLORATION = "exploration"
    SYNTHESIS = "synthesis"
    COMPLETE = "complete"


@dataclass
class ResearchMetric:
    """Base research metric structure"""
    action: str
    status: str  # "success", "error", "warning"
    duration_ms: int
    payload_size: Optional[int] = None
    error_category: Optional[ErrorCategory] = None
    session_id: Optional[str] = None
    domain: Optional[str] = None
    url: Optional[str] = None
    component: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging"""
        result = asdict(self)
        if self.error_category:
            result["error_category"] = self.error_category.value
        if self.timestamp is None:
            result["timestamp"] = datetime.now().isoformat()
        return result


class ResearchMetricsCollector:
    """
    Collects and logs research flow metrics with structured format
    """
    
    def __init__(self):
        self.metrics_buffer: List[ResearchMetric] = []
        self.session_metrics: Dict[str, Dict[str, Any]] = {}
    
    def log_metric(self, metric: ResearchMetric) -> None:
        """Log a research metric with structured format"""
        metric_dict = metric.to_dict()
        
        # Use appropriate log level based on status
        if metric.status == "success":
            logger.info("📊 Research metric", **metric_dict)
        elif metric.status == "warning":
            logger.warning("⚠️ Research metric", **metric_dict)
        elif metric.status == "error":
            logger.error("❌ Research metric", **metric_dict)
        
        # Buffer for batch processing if needed
        self.metrics_buffer.append(metric)
        
        # Update session metrics
        if metric.session_id:
            self._update_session_metrics(metric)
    
    def _update_session_metrics(self, metric: ResearchMetric) -> None:
        """Update session-level metrics aggregation"""
        session_id = metric.session_id
        if session_id not in self.session_metrics:
            self.session_metrics[session_id] = {
                "session_id": session_id,
                "start_time": datetime.now().isoformat(),
                "actions": {},
                "error_counts": {},
                "total_duration_ms": 0,
                "successful_domains": set(),
                "failed_domains": set()
            }
        
        session_data = self.session_metrics[session_id]
        
        # Update action counts
        action = metric.action
        if action not in session_data["actions"]:
            session_data["actions"][action] = {"count": 0, "total_duration": 0, "errors": 0}
        
        session_data["actions"][action]["count"] += 1
        session_data["actions"][action]["total_duration"] += metric.duration_ms
        session_data["total_duration_ms"] += metric.duration_ms
        
        # Update error counts
        if metric.status == "error" and metric.error_category:
            error_cat = metric.error_category.value
            session_data["error_counts"][error_cat] = session_data["error_counts"].get(error_cat, 0) + 1
            session_data["actions"][action]["errors"] += 1
        
        # Update domain tracking
        if metric.domain:
            if metric.status == "success":
                session_data["successful_domains"].add(metric.domain)
            elif metric.status == "error":
                session_data["failed_domains"].add(metric.domain)
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get comprehensive session metrics summary"""
        if session_id not in self.session_metrics:
            return {"error": f"No metrics found for session {session_id}"}
        
        session_data = self.session_metrics[session_id]
        
        # Calculate derived metrics
        total_actions = sum(action_data["count"] for action_data in session_data["actions"].values())
        total_errors = sum(action_data["errors"] for action_data in session_data["actions"].values())
        error_rate = (total_errors / total_actions * 100) if total_actions > 0 else 0
        
        # Calculate success rates for key actions
        serp_success_rate = self._calculate_success_rate(session_data, "serp_parsing")
        dom_capture_success_rate = self._calculate_success_rate(session_data, "dom_capture")
        navigation_success_rate = self._calculate_success_rate(session_data, "navigation")
        
        return {
            "session_id": session_id,
            "start_time": session_data["start_time"],
            "end_time": datetime.now().isoformat(),
            "total_actions": total_actions,
            "total_errors": total_errors,
            "error_rate_percent": round(error_rate, 2),
            "total_duration_seconds": round(session_data["total_duration_ms"] / 1000, 2),
            "successful_domains": list(session_data["successful_domains"]),
            "failed_domains": list(session_data["failed_domains"]),
            "domain_count": len(session_data["successful_domains"]),
            "error_breakdown": session_data["error_counts"],
            "action_breakdown": {
                action: {
                    "count": data["count"],
                    "avg_duration_ms": round(data["total_duration"] / data["count"], 2),
                    "error_count": data["errors"],
                    "success_rate_percent": round((data["count"] - data["errors"]) / data["count"] * 100, 2)
                }
                for action, data in session_data["actions"].items()
            },
            "derived_metrics": {
                "serp_parse_success_rate": serp_success_rate,
                "dom_capture_success_rate": dom_capture_success_rate,
                "navigation_success_rate": navigation_success_rate,
                "average_loop_iterations": self._calculate_avg_loop_iterations(session_data),
                "override_count": session_data["error_counts"].get("override", 0)
            }
        }
    
    def _calculate_success_rate(self, session_data: Dict[str, Any], action: str) -> float:
        """Calculate success rate for a specific action"""
        if action not in session_data["actions"]:
            return 0.0
        
        action_data = session_data["actions"][action]
        if action_data["count"] == 0:
            return 0.0
        
        return round((action_data["count"] - action_data["errors"]) / action_data["count"] * 100, 2)
    
    def _calculate_avg_loop_iterations(self, session_data: Dict[str, Any]) -> float:
        """Calculate average research loop iterations"""
        exploration_actions = ["dom_capture", "navigation", "click_element"]
        exploration_count = sum(
            session_data["actions"].get(action, {"count": 0})["count"]
            for action in exploration_actions
        )
        
        search_count = session_data["actions"].get("web_search", {"count": 0})["count"]
        if search_count == 0:
            return 0.0
        
        return round(exploration_count / search_count, 2)
    
    def log_session_completion(self, session_id: str) -> None:
        """Log comprehensive session completion metrics"""
        summary = self.get_session_summary(session_id)
        
        logger.info("🏁 Research session completed", **summary)
        
        # Log ALERT level for critical issues
        if summary["error_rate_percent"] > 50:
            logger.error(
                "🚨 High error rate in research session",
                session_id=session_id,
                error_rate=summary["error_rate_percent"],
                level="ALERT",
                type="high_error_rate"
            )
        
        if summary["domain_count"] == 0 and summary["total_actions"] > 5:
            logger.error(
                "🚨 No successful domain captures despite multiple attempts",
                session_id=session_id,
                total_actions=summary["total_actions"],
                level="ALERT", 
                type="no_successful_captures"
            )
        
        # Clean up session data after logging
        if session_id in self.session_metrics:
            del self.session_metrics[session_id]


# Global metrics collector instance
_metrics_collector: Optional[ResearchMetricsCollector] = None


def get_metrics_collector() -> ResearchMetricsCollector:
    """Get or create the global metrics collector instance"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = ResearchMetricsCollector()
    return _metrics_collector


def log_research_metric(
    action: str,
    status: str,
    duration_ms: int,
    payload_size: Optional[int] = None,
    error_category: Optional[ErrorCategory] = None,
    session_id: Optional[str] = None,
    domain: Optional[str] = None,
    url: Optional[str] = None,
    component: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to log research metrics"""
    collector = get_metrics_collector()
    metric = ResearchMetric(
        action=action,
        status=status,
        duration_ms=duration_ms,
        payload_size=payload_size,
        error_category=error_category,
        session_id=session_id,
        domain=domain,
        url=url,
        component=component,
        metadata=metadata
    )
    collector.log_metric(metric)


def log_research_alert(
    session_id: str,
    alert_type: str,
    message: str,
    details: Dict[str, Any]
) -> None:
    """Log research flow alerts for external monitoring"""
    logger.error(
        f"🚨 Research Alert: {message}",
        session_id=session_id,
        level="ALERT",
        type=alert_type,
        details=details,
        timestamp=datetime.now().isoformat()
    )


# Context manager for timing operations
class Timer:
    """Context manager for timing operations and logging metrics"""
    
    def __init__(
        self,
        action: str,
        session_id: Optional[str] = None,
        domain: Optional[str] = None,
        url: Optional[str] = None,
        component: Optional[str] = None
    ):
        self.action = action
        self.session_id = session_id
        self.domain = domain
        self.url = url
        self.component = component
        self.start_time: Optional[float] = None
        self.success = True
        self.error_category: Optional[ErrorCategory] = None
        self.payload_size: Optional[int] = None
        self.metadata: Optional[Dict[str, Any]] = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time is None:
            return
        
        duration_ms = int((time.time() - self.start_time) * 1000)
        status = "success" if self.success and not exc_type else "error"
        
        if exc_type:
            self.error_category = ErrorCategory.UNKNOWN
        
        log_research_metric(
            action=self.action,
            status=status,
            duration_ms=duration_ms,
            payload_size=self.payload_size,
            error_category=self.error_category,
            session_id=self.session_id,
            domain=self.domain,
            url=self.url,
            component=self.component,
            metadata=self.metadata
        )
    
    def set_error_category(self, category: ErrorCategory) -> None:
        """Set error category for the operation"""
        self.error_category = category
        self.success = False
    
    def set_payload_size(self, size: int) -> None:
        """Set payload size for the operation"""
        self.payload_size = size
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set additional metadata for the operation"""
        self.metadata = metadata