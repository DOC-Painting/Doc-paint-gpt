"""
Exploration Tracker - Session state management for research flow enforcement
Maintains successful DOM captures, distinct domains, failure counts, and override flags
"""

import time
from typing import Dict, Any, List, Set, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import json
from app.utils.logger import logger
from app.telemetry.research_metrics import log_research_metric, ErrorCategory


@dataclass
class ExplorationMetrics:
    """Metrics for a single exploration session"""
    successful_domains: Set[str]
    failed_domains: Dict[str, int]  # domain -> failure count
    total_dom_captures: int
    total_failures: int
    override_used: bool
    override_reason: Optional[str]
    session_start: datetime
    last_activity: datetime
    current_phase: str  # 'planning', 'searching', 'exploring', 'synthesizing'


class ExplorationTracker:
    """Track research exploration progress and enforce quotas"""
    
    def __init__(self, min_sources_required: int = 2):
        self.min_sources_required = min_sources_required
        self.sessions: Dict[str, ExplorationMetrics] = {}
        self.current_session_id: Optional[str] = None
        self.max_session_age_hours = 24
    
    def create_session(self, session_id: str) -> ExplorationMetrics:
        """Create a new exploration session"""
        start_time = time.time()
        metrics = ExplorationMetrics(
            successful_domains=set(),
            failed_domains={},
            total_dom_captures=0,
            total_failures=0,
            override_used=False,
            override_reason=None,
            session_start=datetime.now(),
            last_activity=datetime.now(),
            current_phase='planning'
        )
        self.sessions[session_id] = metrics
        self.current_session_id = session_id
        
        duration_ms = int((time.time() - start_time) * 1000)
        log_research_metric(
            action="exploration_session_create",
            status="success",
            duration_ms=duration_ms,
            session_id=session_id,
            component="exploration_tracker",
            metadata={
                "min_sources_required": self.min_sources_required,
                "total_sessions": len(self.sessions)
            }
        )
        
        logger.info(f"🔍 Created exploration session: {session_id}")
        return metrics
    
    def get_current_session(self) -> Optional[ExplorationMetrics]:
        """Get current session metrics"""
        if not self.current_session_id:
            return None
        return self.sessions.get(self.current_session_id)
    
    def record_successful_capture(self, url: str, domain: str) -> bool:
        """Record successful DOM capture and return if quota met"""
        start_time = time.time()
        session = self.get_current_session()
        if not session:
            log_research_metric(
                action="exploration_successful_capture",
                status="error",
                duration_ms=int((time.time() - start_time) * 1000),
                error_category=ErrorCategory.SESSION_MANAGEMENT,
                session_id=self.current_session_id,
                component="exploration_tracker",
                metadata={"error": "No active session", "domain": domain, "url": url}
            )
            logger.warning("⚠️ No active exploration session")
            return False
        
        session.successful_domains.add(domain)
        session.total_dom_captures += 1
        session.last_activity = datetime.now()
        session.current_phase = 'exploring'
        
        quota_met = len(session.successful_domains) >= self.min_sources_required
        duration_ms = int((time.time() - start_time) * 1000)
        
        log_research_metric(
            action="exploration_successful_capture",
            status="success",
            duration_ms=duration_ms,
            session_id=self.current_session_id,
            component="exploration_tracker",
            metadata={
                "domain": domain,
                "successful_domains_count": len(session.successful_domains),
                "total_dom_captures": session.total_dom_captures,
                "quota_met": quota_met,
                "min_sources_required": self.min_sources_required
            }
        )
        
        logger.info(f"✅ DOM capture successful for {domain} (total: {len(session.successful_domains)})")
        
        # Check if minimum sources requirement is met
        return quota_met
    
    def record_failed_capture(self, url: str, domain: str, error: str = "Unknown error") -> bool:
        """Record failed DOM capture and return if domain should be blocked"""
        start_time = time.time()
        session = self.get_current_session()
        if not session:
            log_research_metric(
                action="exploration_failed_capture",
                status="error",
                duration_ms=int((time.time() - start_time) * 1000),
                error_category=ErrorCategory.SESSION_MANAGEMENT,
                session_id=self.current_session_id,
                component="exploration_tracker",
                metadata={"error": "No active session", "domain": domain, "url": url, "capture_error": error}
            )
            logger.warning("⚠️ No active exploration session")
            return False
        
        # Update failure counts
        session.failed_domains[domain] = session.failed_domains.get(domain, 0) + 1
        session.total_failures += 1
        session.last_activity = datetime.now()
        
        failure_count = session.failed_domains[domain]
        domain_blocked = failure_count >= 3
        duration_ms = int((time.time() - start_time) * 1000)
        
        log_research_metric(
            action="exploration_failed_capture",
            status="success",
            duration_ms=duration_ms,
            session_id=self.current_session_id,
            component="exploration_tracker",
            metadata={
                "domain": domain,
                "failure_count": failure_count,
                "domain_blocked": domain_blocked,
                "total_failures": session.total_failures,
                "capture_error": error
            }
        )
        
        logger.warning(f"❌ DOM capture failed for {domain} (failures: {failure_count}): {error}")
        
        # Block domain after 3 consecutive failures
        return domain_blocked
    
    def is_domain_blocked(self, domain: str) -> bool:
        """Check if a domain is blocked due to repeated failures"""
        session = self.get_current_session()
        if not session:
            return False
        
        failure_count = session.failed_domains.get(domain, 0)
        return failure_count >= 3
    
    def get_blocked_domains(self) -> List[str]:
        """Get list of currently blocked domains"""
        session = self.get_current_session()
        if not session:
            return []
        
        return [domain for domain, count in session.failed_domains.items() if count >= 3]
    
    def should_trigger_synthesis(self) -> bool:
        """Check if synthesis should be triggered based on exploration progress"""
        session = self.get_current_session()
        if not session:
            return False
        
        # Trigger synthesis if:
        # 1. Minimum sources requirement met, OR
        # 2. Override used, OR  
        # 3. Too many failures (fallback to available data)
        min_sources_met = len(session.successful_domains) >= self.min_sources_required
        too_many_failures = session.total_failures >= 5
        
        return min_sources_met or session.override_used or too_many_failures
    
    def use_override(self, reason: str = "User override") -> None:
        """Use quota override to proceed with synthesis"""
        start_time = time.time()
        session = self.get_current_session()
        if not session:
            log_research_metric(
                action="exploration_override",
                status="error",
                duration_ms=int((time.time() - start_time) * 1000),
                error_category=ErrorCategory.SESSION_MANAGEMENT,
                session_id=self.current_session_id,
                component="exploration_tracker",
                metadata={"error": "No active session", "override_reason": reason}
            )
            return
        
        session.override_used = True
        session.override_reason = reason
        session.current_phase = 'synthesizing'
        
        duration_ms = int((time.time() - start_time) * 1000)
        log_research_metric(
            action="exploration_override",
            status="success",
            duration_ms=duration_ms,
            session_id=self.current_session_id,
            component="exploration_tracker",
            metadata={
                "override_reason": reason,
                "successful_domains_count": len(session.successful_domains),
                "total_failures": session.total_failures
            }
        )
        
        logger.warning(f"⚠️ Exploration quota override used: {reason}")
    
    def update_phase(self, phase: str) -> None:
        """Update current exploration phase"""
        session = self.get_current_session()
        if not session:
            return
        
        valid_phases = ['planning', 'searching', 'exploring', 'synthesizing']
        if phase not in valid_phases:
            logger.warning(f"⚠️ Invalid phase: {phase}")
            return
        
        session.current_phase = phase
        session.last_activity = datetime.now()
    
    def get_progress_summary(self) -> Dict[str, Any]:
        """Get current exploration progress summary"""
        session = self.get_current_session()
        if not session:
            return {"error": "No active session"}
        
        return {
            "session_id": self.current_session_id,
            "successful_domains": list(session.successful_domains),
            "successful_count": len(session.successful_domains),
            "failed_domains": session.failed_domains,
            "total_failures": session.total_failures,
            "min_sources_required": self.min_sources_required,
            "quota_met": len(session.successful_domains) >= self.min_sources_required,
            "override_used": session.override_used,
            "override_reason": session.override_reason,
            "current_phase": session.current_phase,
            "session_duration": (datetime.now() - session.session_start).total_seconds(),
            "blocked_domains": self.get_blocked_domains(),
            "should_synthesize": self.should_trigger_synthesis()
        }
    
    def get_synthesis_prompt_context(self) -> Dict[str, Any]:
        """Get context for synthesis phase prompting"""
        session = self.get_current_session()
        if not session:
            return {}
        
        summary = self.get_progress_summary()
        
        # Build comparison template for LLM
        sources_context = {
            "successful_sources": list(session.successful_domains),
            "source_count": len(session.successful_domains),
            "failed_sources": list(session.failed_domains.keys()),
            "exploration_complete": summary["quota_met"] or session.override_used,
            "override_used": session.override_used,
            "comparison_template": self._build_comparison_template()
        }
        
        return sources_context
    
    def _build_comparison_template(self) -> str:
        """Build template for source comparison in synthesis"""
        return """
Please synthesize the research findings from the explored sources. For each key finding, please:

1. **Identify the main claims or facts** from each source
2. **Compare and contrast** different perspectives or information
3. **Note any contradictions or consensus** between sources
4. **Cite specific sources** when presenting information

Use this format for key findings:
- **Finding**: [Brief description]
  - Source A: [Specific information from first source]
  - Source B: [Specific information from second source]
  - Analysis: [Comparison and synthesis of the information]

Ensure you reference sources by their domain names when presenting information.
"""
    
    def end_session(self) -> Dict[str, Any]:
        """End current session and return final metrics"""
        start_time = time.time()
        session = self.get_current_session()
        if not session:
            log_research_metric(
                action="exploration_session_end",
                status="error",
                duration_ms=int((time.time() - start_time) * 1000),
                error_category=ErrorCategory.SESSION_MANAGEMENT,
                session_id=self.current_session_id,
                component="exploration_tracker",
                metadata={"error": "No active session"}
            )
            return {"error": "No active session"}
        
        final_metrics = self.get_progress_summary()
        final_metrics["session_end"] = datetime.now().isoformat()
        final_metrics["total_duration"] = (datetime.now() - session.session_start).total_seconds()
        
        session_id_to_remove = self.current_session_id
        duration_ms = int((time.time() - start_time) * 1000)
        
        log_research_metric(
            action="exploration_session_end",
            status="success",
            duration_ms=duration_ms,
            session_id=session_id_to_remove,
            component="exploration_tracker",
            metadata={
                "successful_domains_count": len(session.successful_domains),
                "total_failures": session.total_failures,
                "override_used": session.override_used,
                "total_duration": final_metrics["total_duration"],
                "quota_met": final_metrics["quota_met"]
            }
        )
        
        # Log session completion
        logger.info(f"🔍 Exploration session ended: {self.current_session_id}")
        logger.info(f"   Sources: {len(session.successful_domains)}/{self.min_sources_required}")
        logger.info(f"   Failures: {session.total_failures}")
        logger.info(f"   Override: {session.override_used}")
        
        # Clear current session
        self.current_session_id = None
        
        # Remove session from storage after a short delay to allow final operations
        if session_id_to_remove in self.sessions:
            del self.sessions[session_id_to_remove]
        
        return final_metrics
    
    def end_session_if_complete(self) -> bool:
        """Automatically end session if research flow is complete"""
        if not self.should_trigger_synthesis():
            return False
            
        session = self.get_current_session()
        if not session:
            return False
            
        # Only end session if we're in synthesizing phase and have sufficient data
        if (session.current_phase == 'synthesizing' and
            (len(session.successful_domains) >= self.min_sources_required or session.override_used)):
            self.end_session()
            return True
            
        return False
    
    def cleanup_old_sessions(self, max_age_hours: int = 24) -> None:
        """Clean up old exploration sessions"""
        now = datetime.now()
        expired_sessions = []
        
        for session_id, metrics in self.sessions.items():
            session_age = now - metrics.last_activity
            if session_age > timedelta(hours=max_age_hours):
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
            logger.info(f"🧹 Cleaned up expired exploration session: {session_id}")


# Global tracker instance
_exploration_tracker: Optional[ExplorationTracker] = None

def get_exploration_tracker(min_sources: int = 2) -> ExplorationTracker:
    """Get or create the global exploration tracker instance"""
    global _exploration_tracker
    if _exploration_tracker is None:
        _exploration_tracker = ExplorationTracker(min_sources_required=min_sources)
    return _exploration_tracker