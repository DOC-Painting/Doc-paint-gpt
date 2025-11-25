"""
Evidence Collector Service - Manus-Style Research & Action Loop (Pillar 1)
Aggregates evidence from multiple sources (DOM, vision, SERP, YouTube, tool outputs)
and normalizes to canonical structure for synthesis and planning.
"""

import uuid
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, asdict
from enum import Enum

from app.logger import logger


class EvidenceType(Enum):
    """Types of evidence that can be collected"""
    DOM_CAPTURE = "dom_capture"
    VISION_ANALYSIS = "vision_analysis"
    SERP_METADATA = "serp_metadata"
    YOUTUBE_TRANSCRIPT = "youtube_transcript"
    YOUTUBE_SEARCH_RESULT = "youtube_search_result"
    TOOL_OUTPUT = "tool_output"
    BROWSER_ACTION = "browser_action"
    PERFORMANCE_REPORT = "performance_report"
    SECURITY_REPORT = "security_report"


@dataclass
class Evidence:
    """Canonical evidence structure as defined in PRD"""
    evidence_id: str
    evidence_type: EvidenceType
    source_url: str
    title: str
    summary: str
    snippet_or_transcript: str
    screenshot_path: Optional[str]
    captured_at: str
    tool_metadata: Dict[str, Any]
    domain: str
    size_bytes: int
    truncated: bool = False


class EvidenceCollector:
    """
    Collects and normalizes evidence from multiple sources for the Manus research loop.
    Implements Pillar 1: Evidence Aggregation & Synthesis.
    """
    
    def __init__(self):
        self.evidence_store: Dict[str, Evidence] = {}
        self.session_evidence: Dict[str, Set[str]] = {}  # session_id -> set of evidence_ids
        self.domain_counts: Dict[str, int] = {}  # domain -> count of evidence items
        
    def generate_evidence_id(self, source_url: str, timestamp: str, evidence_type: str) -> str:
        """
        Generate deterministic UUIDv5 (hash of source + timestamp) as per PRD.
        Ensures consistent evidence IDs across systems.
        """
        namespace = uuid.NAMESPACE_URL
        input_string = f"{source_url}|{timestamp}|{evidence_type}"
        return str(uuid.uuid5(namespace, input_string))
    
    def _extract_domain(self, url: str) -> str:
        """Extract normalized domain from URL for tracking distinct sources"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            # Remove www. prefix if present
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            # Fallback: simple extraction
            if '://' in url:
                domain = url.split('://')[1].split('/')[0]
                if domain.startswith('www.'):
                    domain = domain[4:]
                return domain
            return url.split('/')[0] if '/' in url else url
    
    async def collect_dom_capture(
        self,
        session_id: str,
        url: str,
        dom_result: Dict[str, Any],
        screenshot_path: Optional[str] = None
    ) -> Evidence:
        """Collect DOM capture evidence from BrowserService"""
        try:
            evidence_id = self.generate_evidence_id(url, datetime.now().isoformat(), "dom_capture")
            domain = self._extract_domain(url)
            
            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.DOM_CAPTURE,
                source_url=url,
                title=dom_result.get("title", f"DOM Capture from {domain}"),
                summary=f"DOM capture from {domain} with {dom_result.get('size_bytes', 0)} bytes",
                snippet_or_transcript=dom_result.get("text_excerpt", ""),
                screenshot_path=screenshot_path,
                captured_at=datetime.now().isoformat(),
                tool_metadata={
                    "size_bytes": dom_result.get("size_bytes", 0),
                    "truncated": dom_result.get("truncated", False),
                    "capture_method": "browser_automation",
                    "element_count": dom_result.get("element_count", 0)
                },
                domain=domain,
                size_bytes=dom_result.get("size_bytes", 0),
                truncated=dom_result.get("truncated", False)
            )
            
            await self._store_evidence(session_id, evidence)
            logger.info(f"📄 Collected DOM capture evidence: {evidence_id} from {domain}")
            return evidence
            
        except Exception as e:
            logger.error(f"❌ Failed to collect DOM capture evidence: {e}")
            raise
    
    async def collect_vision_analysis(
        self,
        session_id: str,
        url: str,
        vision_result: Dict[str, Any],
        screenshot_path: str
    ) -> Evidence:
        """Collect vision analysis evidence from qwen3-vl"""
        try:
            evidence_id = self.generate_evidence_id(url, datetime.now().isoformat(), "vision_analysis")
            domain = self._extract_domain(url)
            
            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.VISION_ANALYSIS,
                source_url=url,
                title=f"Vision Analysis from {domain}",
                summary="Visual analysis of webpage layout and interactive elements",
                snippet_or_transcript=vision_result.get("analysis", ""),
                screenshot_path=screenshot_path,
                captured_at=datetime.now().isoformat(),
                tool_metadata={
                    "vision_model": "qwen3-vl",
                    "analysis_type": "webpage_layout",
                    "interactive_elements": vision_result.get("interactive_elements", []),
                    "rango_hints_count": len(vision_result.get("rango_hints", []))
                },
                domain=domain,
                size_bytes=len(vision_result.get("analysis", ""))
            )
            
            await self._store_evidence(session_id, evidence)
            logger.info(f"👁️ Collected vision analysis evidence: {evidence_id} from {domain}")
            return evidence
            
        except Exception as e:
            logger.error(f"❌ Failed to collect vision analysis evidence: {e}")
            raise
    
    async def collect_serp_metadata(
        self,
        session_id: str,
        query: str,
        serp_results: Dict[str, Any]
    ) -> List[Evidence]:
        """Collect SERP metadata evidence from Google search results"""
        try:
            evidence_items = []
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            
            for i, result in enumerate(serp_results.get("results", [])[:5]):  # Top 5 results
                evidence_id = self.generate_evidence_id(
                    result.get("url", url), 
                    datetime.now().isoformat(), 
                    f"serp_result_{i}"
                )
                domain = self._extract_domain(result.get("url", ""))
                
                evidence = Evidence(
                    evidence_id=evidence_id,
                    evidence_type=EvidenceType.SERP_METADATA,
                    source_url=result.get("url", ""),
                    title=result.get("title", f"SERP Result {i+1}"),
                    summary=f"SERP result for '{query}' with relevance score {result.get('relevance_score', 'N/A')}",
                    snippet_or_transcript=result.get("snippet", ""),
                    screenshot_path=None,
                    captured_at=datetime.now().isoformat(),
                    tool_metadata={
                        "query": query,
                        "position": i + 1,
                        "relevance_score": result.get("relevance_score", 0),
                        "serp_engine": "google",
                        "organic_result": True
                    },
                    domain=domain,
                    size_bytes=len(result.get("snippet", ""))
                )
                
                await self._store_evidence(session_id, evidence)
                evidence_items.append(evidence)
                logger.info(f"🔍 Collected SERP evidence: {evidence_id} for '{query}'")
            
            return evidence_items
            
        except Exception as e:
            logger.error(f"❌ Failed to collect SERP metadata evidence: {e}")
            raise
    
    async def collect_youtube_transcript(
        self,
        session_id: str,
        video_url: str,
        transcript_result: Dict[str, Any]
    ) -> Evidence:
        """Collect YouTube transcript evidence"""
        try:
            evidence_id = self.generate_evidence_id(video_url, datetime.now().isoformat(), "youtube_transcript")
            domain = "youtube.com"
            
            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.YOUTUBE_TRANSCRIPT,
                source_url=video_url,
                title=transcript_result.get("title", f"YouTube Video {transcript_result.get('video_id', '')}"),
                summary=transcript_result.get("summary", "YouTube video transcript"),
                snippet_or_transcript=transcript_result.get("transcript", ""),
                screenshot_path=None,
                captured_at=transcript_result.get("captured_at", datetime.now().isoformat()),
                tool_metadata={
                    "video_id": transcript_result.get("video_id", ""),
                    "language": transcript_result.get("language", "en"),
                    "duration_seconds": transcript_result.get("duration_seconds", 0),
                    "segment_count": transcript_result.get("segment_count", 0),
                    "transcript_source": "youtube_transcript_api"
                },
                domain=domain,
                size_bytes=len(transcript_result.get("transcript", ""))
            )
            
            await self._store_evidence(session_id, evidence)
            logger.info(f"🎬 Collected YouTube transcript evidence: {evidence_id} for video {transcript_result.get('video_id', '')}")
            return evidence
            
        except Exception as e:
            logger.error(f"❌ Failed to collect YouTube transcript evidence: {e}")
            raise
    
    async def collect_youtube_search_result(
        self,
        session_id: str,
        query: str,
        search_result: Dict[str, Any]
    ) -> List[Evidence]:
        """Collect YouTube search result evidence"""
        try:
            evidence_items = []
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            
            for i, result in enumerate(search_result.get("results", [])[:5]):  # Top 5 results
                evidence_id = self.generate_evidence_id(
                    result.get("url", url), 
                    datetime.now().isoformat(), 
                    f"youtube_search_result_{i}"
                )
                domain = "youtube.com"
                
                evidence = Evidence(
                    evidence_id=evidence_id,
                    evidence_type=EvidenceType.YOUTUBE_SEARCH_RESULT,
                    source_url=result.get("url", ""),
                    title=result.get("title", f"YouTube Video {i+1}"),
                    summary=f"YouTube search result for '{query}' - {result.get('channel', 'Unknown channel')}",
                    snippet_or_transcript=result.get("description", ""),
                    screenshot_path=None,
                    captured_at=datetime.now().isoformat(),
                    tool_metadata={
                        "query": query,
                        "position": i + 1,
                        "channel": result.get("channel", ""),
                        "duration": result.get("duration", ""),
                        "view_count": result.get("view_count", ""),
                        "search_type": search_result.get("search_type", "unknown")
                    },
                    domain=domain,
                    size_bytes=len(result.get("description", ""))
                )
                
                await self._store_evidence(session_id, evidence)
                evidence_items.append(evidence)
                logger.info(f"🎬 Collected YouTube search evidence: {evidence_id} for '{query}'")
            
            return evidence_items
            
        except Exception as e:
            logger.error(f"❌ Failed to collect YouTube search evidence: {e}")
            raise
    
    async def collect_tool_output(
        self,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        output: Dict[str, Any],
        execution_context: Dict[str, Any]
    ) -> Evidence:
        """Collect tool execution output evidence (terminal, Git, code edit, HTTP requests)"""
        try:
            evidence_id = self.generate_evidence_id(
                tool_name, 
                datetime.now().isoformat(), 
                "tool_output"
            )
            
            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.TOOL_OUTPUT,
                source_url=f"tool://{tool_name}",
                title=f"Tool Execution: {tool_name}",
                summary=f"Execution of {tool_name} with {len(parameters)} parameters",
                snippet_or_transcript=json.dumps(output, indent=2),
                screenshot_path=None,
                captured_at=datetime.now().isoformat(),
                tool_metadata={
                    "tool_name": tool_name,
                    "parameters": parameters,
                    "execution_success": output.get("success", False),
                    "execution_time": execution_context.get("execution_time", 0),
                    "execution_context": execution_context
                },
                domain="tool_execution",
                size_bytes=len(json.dumps(output))
            )
            
            await self._store_evidence(session_id, evidence)
            logger.info(f"🛠️ Collected tool output evidence: {evidence_id} for {tool_name}")
            return evidence
            
        except Exception as e:
            logger.error(f"❌ Failed to collect tool output evidence: {e}")
            raise
    
    async def collect_browser_action(
        self,
        session_id: str,
        action: str,
        url: str,
        result: Dict[str, Any]
    ) -> Evidence:
        """Collect browser action evidence for audit trail"""
        try:
            evidence_id = self.generate_evidence_id(url, datetime.now().isoformat(), f"browser_action_{action}")
            domain = self._extract_domain(url)
            
            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.BROWSER_ACTION,
                source_url=url,
                title=f"Browser Action: {action}",
                summary=f"Browser {action} action on {domain} - {'Success' if result.get('success') else 'Failed'}",
                snippet_or_transcript=json.dumps({
                    "action": action,
                    "success": result.get("success"),
                    "result_summary": result.get("message", ""),
                    "error": result.get("error")
                }, indent=2),
                screenshot_path=result.get("screenshot_path"),
                captured_at=datetime.now().isoformat(),
                tool_metadata={
                    "browser_action": action,
                    "success": result.get("success", False),
                    "rango_hints_count": len(result.get("rango_hints", [])),
                    "page_metrics": result.get("page_metrics", {}),
                    "dom_capture_success": result.get("dom_capture", {}).get("success", False)
                },
                domain=domain,
                size_bytes=len(json.dumps(result))
            )
            
            await self._store_evidence(session_id, evidence)
            logger.info(f"🌐 Collected browser action evidence: {evidence_id} for {action} on {domain}")
            return evidence
            
        except Exception as e:
            logger.error(f"❌ Failed to collect browser action evidence: {e}")
            raise

    async def collect_performance_report(
        self,
        session_id: str,
        url: str,
        metrics: Dict[str, Any]
    ) -> Evidence:
        """Collect Chrome DevTools performance metrics as evidence."""
        try:
            timestamp = datetime.now().isoformat()
            evidence_id = self.generate_evidence_id(url or "performance://report", timestamp, "performance_report")
            domain = self._extract_domain(url) if url else "devtools"

            navigation = metrics.get("navigation", {})
            paints = metrics.get("paints", [])
            summary_parts = []
            if navigation:
                fcp = navigation.get("domContentLoadedEventEnd") or navigation.get("domContentLoadedEventStart")
                load = navigation.get("loadEventEnd")
                if fcp is not None:
                    summary_parts.append(f"DOM Content Loaded at {fcp}ms")
                if load is not None:
                    summary_parts.append(f"Load event at {load}ms")
            if paints:
                summary_parts.append(f"Paint events: {', '.join(p['name'] for p in paints[:3])}")

            resource_summary = metrics.get("resourceSummary", {})
            top_transfer = resource_summary.get("totalTransferSize")
            if top_transfer:
                summary_parts.append(f"Total transfer {int(top_transfer)} bytes")

            summary = "; ".join(summary_parts) if summary_parts else "Chrome DevTools performance capture"

            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.PERFORMANCE_REPORT,
                source_url=url or "chrome-devtools://performance",
                title=f"Performance audit for {domain}",
                summary=summary,
                snippet_or_transcript=json.dumps(metrics, indent=2)[:10000],
                screenshot_path=None,
                captured_at=timestamp,
                tool_metadata={
                    "metrics": metrics,
                    "navigation_entry": navigation,
                    "paint_events": paints,
                    "resource_summary": resource_summary
                },
                domain=domain,
                size_bytes=len(json.dumps(metrics))
            )

            await self._store_evidence(session_id, evidence)
            logger.info(f"📊 Collected performance report evidence: {evidence_id} for {domain}")
            return evidence

        except Exception as e:
            logger.error(f"❌ Failed to collect performance report evidence: {e}")
            raise

    async def collect_security_report(
        self,
        session_id: str,
        url: str,
        report: Dict[str, Any]
    ) -> Evidence:
        """Collect Chrome DevTools security audit results as evidence."""
        try:
            timestamp = datetime.now().isoformat()
            evidence_id = self.generate_evidence_id(url or "security://report", timestamp, "security_report")
            domain = self._extract_domain(url) if url else "devtools"

            security_state = (
                report.get("securityState")
                or report.get("overallSecurityState")
                or report.get("state")
            )
            is_secure = report.get("secure") or report.get("isSecure")
            issues = report.get("issues") or report.get("findings") or []

            severity_counts: Dict[str, int] = {}
            top_issue_summaries: List[str] = []

            if isinstance(issues, list):
                for issue in issues:
                    severity = issue.get("severity") or issue.get("level") or "unknown"
                    severity_str = str(severity).lower()
                    severity_counts[severity_str] = severity_counts.get(severity_str, 0) + 1

                    description = (
                        issue.get("description")
                        or issue.get("summary")
                        or issue.get("message")
                    )
                    if description:
                        prefix = severity_str.upper() if severity_str != "unknown" else "ISSUE"
                        top_issue_summaries.append(f"[{prefix}] {description}")
            else:
                # If issues data is not a list, include a simple representation.
                severity_counts["unknown"] = 1
                top_issue_summaries.append(str(issues))

            summary_parts: List[str] = []
            if security_state:
                summary_parts.append(f"Security state: {security_state}")
            if is_secure is not None:
                summary_parts.append("Site secure" if is_secure else "Site insecure")
            if severity_counts:
                summary_parts.append(
                    "Issues by severity: "
                    + ", ".join(f"{key}={value}" for key, value in severity_counts.items())
                )

            summary = (
                "; ".join(summary_parts)
                if summary_parts
                else "Chrome DevTools security audit"
            )

            snippet_lines = top_issue_summaries[:5]
            snippet = "\n".join(snippet_lines) if snippet_lines else json.dumps(report, indent=2)[:10000]

            evidence = Evidence(
                evidence_id=evidence_id,
                evidence_type=EvidenceType.SECURITY_REPORT,
                source_url=url or "chrome-devtools://security",
                title=f"Security audit for {domain}",
                summary=summary,
                snippet_or_transcript=snippet,
                screenshot_path=None,
                captured_at=timestamp,
                tool_metadata={
                    "security_report": report,
                    "issues": issues,
                    "severity_counts": severity_counts,
                    "security_state": security_state,
                    "is_secure": is_secure,
                },
                domain=domain,
                size_bytes=len(json.dumps(report))
            )

            await self._store_evidence(session_id, evidence)
            logger.info(f"🔐 Collected security report evidence: {evidence_id} for {domain}")
            return evidence

        except Exception as e:
            logger.error(f"❌ Failed to collect security report evidence: {e}")
            raise
    
    async def _store_evidence(self, session_id: str, evidence: Evidence):
        """Store evidence in session and update domain counts"""
        # Initialize session if needed
        if session_id not in self.session_evidence:
            self.session_evidence[session_id] = set()
        
        # Store evidence
        self.evidence_store[evidence.evidence_id] = evidence
        self.session_evidence[session_id].add(evidence.evidence_id)
        
        # Update domain counts
        domain = evidence.domain
        self.domain_counts[domain] = self.domain_counts.get(domain, 0) + 1
    
    def get_session_evidence(self, session_id: str) -> List[Evidence]:
        """Get all evidence for a session"""
        if session_id not in self.session_evidence:
            return []
        
        evidence_ids = self.session_evidence[session_id]
        return [self.evidence_store[evidence_id] for evidence_id in evidence_ids 
                if evidence_id in self.evidence_store]
    
    def get_evidence_by_type(self, session_id: str, evidence_type: EvidenceType) -> List[Evidence]:
        """Get evidence of specific type for a session"""
        session_evidence = self.get_session_evidence(session_id)
        return [evidence for evidence in session_evidence 
                if evidence.evidence_type == evidence_type]
    
    def get_distinct_domains(self, session_id: str) -> Set[str]:
        """Get distinct domains from session evidence"""
        session_evidence = self.get_session_evidence(session_id)
        return {evidence.domain for evidence in session_evidence}
    
    def get_evidence_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of evidence collected for a session"""
        session_evidence = self.get_session_evidence(session_id)
        distinct_domains = self.get_distinct_domains(session_id)
        
        type_counts = {}
        for evidence_type in EvidenceType:
            type_counts[evidence_type.value] = len(
                self.get_evidence_by_type(session_id, evidence_type)
            )
        
        return {
            "session_id": session_id,
            "total_evidence": len(session_evidence),
            "distinct_domains": len(distinct_domains),
            "domain_list": list(distinct_domains),
            "evidence_by_type": type_counts,
            "total_size_bytes": sum(evidence.size_bytes for evidence in session_evidence)
        }


# Global evidence collector instance
_evidence_collector: Optional[EvidenceCollector] = None


def get_evidence_collector() -> EvidenceCollector:
    """Get or create the global evidence collector instance"""
    global _evidence_collector
    if _evidence_collector is None:
        _evidence_collector = EvidenceCollector()
    return _evidence_collector


async def initialize_evidence_collector():
    """Initialize the evidence collection system"""
    logger.info("📚 Evidence collector system initialized")
    return get_evidence_collector()