"""
Curiosity Metrics - Metrics collection and dashboard for Curiosity Controller
Tracks gap discovery, resolution, and learning performance
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from app.logger import logger
from app.curiosity_controller import get_curiosity_controller


@dataclass
class GapMetrics:
    """Metrics for a single knowledge gap"""
    gap_id: str
    topic: str
    discovered_at: float
    resolved_at: Optional[float] = None
    source_drive: str = ""
    priority: int = 5
    resolution_time: Optional[float] = None


@dataclass
class CuriosityMetricsSnapshot:
    """Snapshot of curiosity metrics at a point in time"""
    timestamp: float
    gaps_discovered: int = 0
    gaps_resolved: int = 0
    active_gaps: int = 0
    average_resolution_time: float = 0.0
    boredom_triggers: int = 0
    knowledge_created: int = 0
    strategies_evolved: int = 0
    gap_topics: List[str] = field(default_factory=list)


class CuriosityMetrics:
    """
    Metrics collection and analysis for Curiosity Controller
    Provides real-time metrics and historical tracking
    """
    
    def __init__(self):
        self.gaps: Dict[str, GapMetrics] = {}
        self.snapshots: List[CuriosityMetricsSnapshot] = []
        self._last_snapshot_time = 0
        self._snapshot_interval = 300  # 5 minutes
        self._curiosity = get_curiosity_controller()
    
    async def record_gap_discovered(self, gap_id: str, topic: str, 
                                   source_drive: str = "Curiosity", priority: int = 5):
        """Record a newly discovered knowledge gap"""
        self.gaps[gap_id] = GapMetrics(
            gap_id=gap_id,
            topic=topic,
            discovered_at=time.time(),
            source_drive=source_drive,
            priority=priority
        )
        logger.info(f"📊 Metrics: Gap discovered - {topic} (priority: {priority})")
    
    async def record_gap_resolved(self, gap_id: str):
        """Record a resolved knowledge gap"""
        if gap_id in self.gaps:
            gap = self.gaps[gap_id]
            gap.resolved_at = time.time()
            gap.resolution_time = gap.resolved_at - gap.discovered_at
            
            logger.info(f"📊 Metrics: Gap resolved - {gap.topic} "
                       f"(time: {gap.resolution_time:.1f}s)")
        else:
            logger.warning(f"⚠️ Metrics: Resolved gap {gap_id} not found in tracking")
    
    async def record_boredom_trigger(self):
        """Record a boredom-driven learning trigger"""
        logger.info("📊 Metrics: Boredom trigger recorded")
    
    async def record_knowledge_created(self, topic: str):
        """Record newly created knowledge"""
        logger.info(f"📊 Metrics: Knowledge created - {topic}")
    
    async def record_strategy_evolved(self, strategy_name: str):
        """Record an evolved strategy"""
        logger.info(f"📊 Metrics: Strategy evolved - {strategy_name}")
    
    async def get_current_metrics(self) -> CuriosityMetricsSnapshot:
        """Get current metrics snapshot"""
        controller_metrics = await self._curiosity.get_metrics()
        
        # Calculate active gaps
        active_gaps = len([g for g in self.gaps.values() if g.resolved_at is None])
        
        # Calculate average resolution time
        resolved_gaps = [g for g in self.gaps.values() if g.resolution_time is not None]
        avg_resolution_time = (
            sum(g.resolution_time for g in resolved_gaps) / len(resolved_gaps)
            if resolved_gaps else 0
        )
        
        # Get unique gap topics
        gap_topics = list(set(g.topic for g in self.gaps.values()))
        
        snapshot = CuriosityMetricsSnapshot(
            timestamp=time.time(),
            gaps_discovered=controller_metrics['gaps_discovered'],
            gaps_resolved=controller_metrics['gaps_resolved'],
            active_gaps=active_gaps,
            average_resolution_time=avg_resolution_time,
            boredom_triggers=controller_metrics['boredom_triggers'],
            knowledge_created=controller_metrics.get('knowledge_created', 0),
            strategies_evolved=controller_metrics.get('strategies_evolved', 0),
            gap_topics=gap_topics
        )
        
        return snapshot
    
    async def take_snapshot(self):
        """Take a metrics snapshot"""
        snapshot = await self.get_current_metrics()
        self.snapshots.append(snapshot)
        self._last_snapshot_time = time.time()
        
        # Keep only last 24 hours of snapshots
        cutoff_time = time.time() - 86400
        self.snapshots = [s for s in self.snapshots if s.timestamp > cutoff_time]
        
        logger.info(f"📸 Metrics snapshot taken: {snapshot.gaps_discovered} gaps discovered, "
                   f"{snapshot.gaps_resolved} resolved")
    
    async def get_trending_topics(self, hours: int = 24) -> List[tuple[str, int]]:
        """
        Get trending gap topics over the last N hours
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            List of (topic, count) tuples sorted by frequency
        """
        cutoff_time = time.time() - (hours * 3600)
        
        # Count topics from gaps discovered in the time window
        topic_counts = {}
        for gap in self.gaps.values():
            if gap.discovered_at > cutoff_time:
                topic_counts[gap.topic] = topic_counts.get(gap.topic, 0) + 1
        
        # Sort by frequency
        return sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)
    
    async def get_resolution_rate(self, hours: int = 24) -> float:
        """
        Calculate gap resolution rate over the last N hours
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            Resolution rate as a percentage (0-100)
        """
        cutoff_time = time.time() - (hours * 3600)
        
        # Count gaps discovered in the window
        discovered_in_window = sum(
            1 for gap in self.gaps.values()
            if gap.discovered_at > cutoff_time
        )
        
        # Count gaps resolved in the window
        resolved_in_window = sum(
            1 for gap in self.gaps.values()
            if gap.resolved_at and gap.resolved_at > cutoff_time
        )
        
        if discovered_in_window == 0:
            return 0.0
        
        return (resolved_in_window / discovered_in_window) * 100
    
    async def get_learning_velocity(self, hours: int = 6) -> float:
        """
        Calculate learning velocity (gaps resolved per hour)
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            Gaps resolved per hour
        """
        cutoff_time = time.time() - (hours * 3600)
        
        resolved_in_window = sum(
            1 for gap in self.gaps.values()
            if gap.resolved_at and gap.resolved_at > cutoff_time
        )
        
        return resolved_in_window / hours
    
    async def generate_dashboard(self) -> Dict[str, Any]:
        """
        Generate a comprehensive metrics dashboard
        
        Returns:
            Dictionary with dashboard data
        """
        current = await self.get_current_metrics()
        
        # Calculate trends
        if len(self.snapshots) >= 2:
            previous = self.snapshots[-2]
            gaps_trend = current.gaps_discovered - previous.gaps_discovered
            resolution_trend = current.gaps_resolved - previous.gaps_resolved
        else:
            gaps_trend = 0
            resolution_trend = 0
        
        # Get trending topics
        trending_topics = await self.get_trending_topics(hours=24)
        
        # Calculate resolution rate
        resolution_rate = await self.get_resolution_rate(hours=24)
        
        # Calculate learning velocity
        learning_velocity = await self.get_learning_velocity(hours=6)
        
        # Get topic distribution
        topic_distribution = {}
        for gap in self.gaps.values():
            topic_distribution[gap.topic] = topic_distribution.get(gap.topic, 0) + 1
        
        dashboard = {
            'timestamp': current.timestamp,
            'summary': {
                'gaps_discovered': current.gaps_discovered,
                'gaps_resolved': current.gaps_resolved,
                'active_gaps': current.active_gaps,
                'resolution_rate': round(resolution_rate, 1),
                'learning_velocity': round(learning_velocity, 2),
                'boredom_triggers': current.boredom_triggers,
                'knowledge_created': current.knowledge_created,
                'strategies_evolved': current.strategies_evolved
            },
            'trends': {
                'gaps_trend': gaps_trend,
                'resolution_trend': resolution_trend,
                'trend_direction': 'up' if gaps_trend > 0 else 'down' if gaps_trend < 0 else 'stable'
            },
            'topics': {
                'trending': trending_topics[:10],  # Top 10 trending topics
                'distribution': dict(sorted(topic_distribution.items(), 
                                          key=lambda x: x[1], reverse=True)[:10])
            },
            'performance': {
                'average_resolution_time': round(current.average_resolution_time, 1),
                'active_gaps': current.active_gaps,
                'resolution_rate': round(resolution_rate, 1)
            },
            'alerts': await self._generate_alerts()
        }
        
        return dashboard
    
    async def _generate_alerts(self) -> List[Dict[str, Any]]:
        """Generate alerts based on metrics"""
        alerts = []
        current = await self.get_current_metrics()
        
        # Alert: High number of active gaps
        if current.active_gaps > 10:
            alerts.append({
                'level': 'warning',
                'type': 'active_gaps_high',
                'message': f"High number of active knowledge gaps: {current.active_gaps}",
                'suggestion': "Consider prioritizing gap investigations"
            })
        
        # Alert: Low resolution rate
        resolution_rate = await self.get_resolution_rate(hours=24)
        if resolution_rate < 30:
            alerts.append({
                'level': 'warning',
                'type': 'low_resolution_rate',
                'message': f"Low gap resolution rate: {resolution_rate:.1f}%",
                'suggestion': "Investigation strategies may need adjustment"
            })
        
        # Alert: Slow resolution time
        if current.average_resolution_time > 3600:  # > 1 hour
            alerts.append({
                'level': 'info',
                'type': 'slow_resolution',
                'message': f"Average resolution time is high: {current.average_resolution_time:.0f}s",
                'suggestion': "Consider simplifying investigation plans"
            })
        
        # Alert: High boredom triggers
        if current.boredom_triggers > 5:
            alerts.append({
                'level': 'info',
                'type': 'high_boredom',
                'message': f"Many boredom triggers: {current.boredom_triggers}",
                'suggestion': "Agent may need more engaging tasks"
            })
        
        # Alert: Successful learning streak
        resolved_gaps = [g for g in self.gaps.values() if g.resolved_at]
        recent_resolutions = sum(
            1 for g in resolved_gaps
            if g.resolved_at and g.resolved_at > time.time() - 3600  # Last hour
        )
        if recent_resolutions >= 3:
            alerts.append({
                'level': 'success',
                'type': 'learning_streak',
                'message': f"Great learning streak! {recent_resolutions} gaps resolved in the last hour",
                'suggestion': "Keep up the good work!"
            })
        
        return alerts
    
    async def start_metrics_collection(self):
        """Start automatic metrics collection"""
        asyncio.create_task(self._metrics_collection_loop())
        logger.info("📊 Curiosity metrics collection started")
    
    async def _metrics_collection_loop(self):
        """Background loop for metrics collection"""
        while True:
            try:
                await asyncio.sleep(self._snapshot_interval)
                await self.take_snapshot()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Metrics collection error: {e}")


# Global metrics instance
_metrics: Optional[CuriosityMetrics] = None


def get_curiosity_metrics() -> CuriosityMetrics:
    """Get or create the global CuriosityMetrics instance"""
    global _metrics
    if _metrics is None:
        _metrics = CuriosityMetrics()
    return _metrics