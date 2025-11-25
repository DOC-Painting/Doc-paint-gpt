"""
Synthesis Guard - Manus-Style Research & Action Loop (Pillar 1)
Enforces domain diversity, evidence quality, and citation requirements before synthesis.
Implements research flow gating and synthesis triggering logic.
"""

import os
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from app.logger import logger
from app.evidence_collector import EvidenceCollector, get_evidence_collector
from app.evidence_normalizer import NormalizedEvidence, ContentQuality, get_evidence_normalizer
from app.evidence_store import EvidenceStore, EvidenceQuery, get_evidence_store


class SynthesisStatus(Enum):
    """Status of synthesis readiness check"""
    READY = "ready"                    # Meets all requirements
    INSUFFICIENT_DOMAINS = "insufficient_domains"  # Need more distinct domains
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"  # Need more evidence items
    LOW_QUALITY_EVIDENCE = "low_quality_evidence"  # Evidence quality below threshold
    MISSING_CITATIONS = "missing_citations"  # Citations not properly formatted
    BLOCKED_BY_QUOTA = "blocked_by_quota"  # User quota exceeded
    ERROR = "error"                    # System error


@dataclass
class SynthesisRequirements:
    """Configuration for synthesis requirements"""
    min_domains: int = 1                    # Minimum distinct domains required (relaxed from 2 to prevent Google loop)
    min_evidence_items: int = 3             # Minimum total evidence items
    min_quality_score: float = 0.4          # Minimum content quality score
    min_good_quality_items: int = 1         # Minimum items with GOOD or EXCELLENT quality
    require_performance_evidence: bool = False  # Require recent performance audit before synthesis
    performance_freshness_minutes: int = 10     # How recent (in minutes) performance evidence must be
    require_citations: bool = True          # Whether citations are required
    max_quota_override: bool = False        # Allow quota override
    domain_blacklist: List[str] = None      # Domains to exclude from count
    allow_single_domain: bool = False       # Allow synthesis with single domain
    single_domain_evidence_threshold: int = 5  # Additional evidence required for single domain
    
    def __post_init__(self):
        if self.domain_blacklist is None:
            self.domain_blacklist = []  # No domain blacklist - allow all sites for research


@dataclass
class SynthesisCheckResult:
    """Result of synthesis readiness check"""
    status: SynthesisStatus
    session_id: str
    requirements: SynthesisRequirements
    current_state: Dict[str, Any]
    missing_requirements: List[str]
    recommendations: List[str]
    estimated_completion_time: Optional[str] = None


class SynthesisGuard:
    """
    Guards the synthesis phase by enforcing research quality standards.
    Implements domain diversity, evidence quality, and citation requirements.
    """
    
    def __init__(self, requirements: Optional[SynthesisRequirements] = None):
        self.requirements = requirements or SynthesisRequirements()
        self.evidence_collector = get_evidence_collector()
        self.evidence_normalizer = get_evidence_normalizer()
        self.evidence_store = get_evidence_store()
        
        # Track synthesis attempts and overrides
        self.synthesis_attempts: Dict[str, int] = {}  # session_id -> attempt count
        self.override_grants: Dict[str, bool] = {}    # session_id -> override granted
        
        # Citation pattern for validation
        self.citation_patterns = [
            r'\[source:\s*[^\]]+\]',           # [source: evidence_id]
            r'\[citation:\s*[^\]]+\]',         # [citation: evidence_id]
            r'\[ref:\s*[^\]]+\]',              # [ref: evidence_id]
            r'\[evidence:\s*[^\]]+\]',         # [evidence: evidence_id]
            r'\(\s*source:\s*[^)]+\)',         # (source: evidence_id)
            r'evidence_id:\s*[a-f0-9-]+',     # evidence_id: uuid
        ]
        
        logger.info("🛡️ Synthesis Guard initialized")
    
    async def check_synthesis_readiness(self, session_id: str, user_message: str = "") -> SynthesisCheckResult:
        """
        Check if synthesis can proceed based on evidence collected.
        Returns detailed result with recommendations.
        """
        try:
            # Get current evidence state - use evidence store for normalized evidence with quality scores
            evidence_summary = self.evidence_collector.get_evidence_summary(session_id)
            session_evidence = await self.evidence_store.query_evidence(EvidenceQuery(session_id=session_id))
            
            # DIAGNOSTIC: Log detailed evidence state
            logger.info(f"🔍 DIAGNOSTIC - Synthesis check for {session_id}:")
            logger.info(f"   - Total evidence: {evidence_summary['total_evidence']}")
            logger.info(f"   - Distinct domains: {evidence_summary['distinct_domains']}")
            logger.info(f"   - Domain list: {evidence_summary['domain_list']}")
            logger.info(f"   - Evidence types: {evidence_summary['evidence_by_type']}")
            logger.info(f"   - Required domains: {self.requirements.min_domains}")
            logger.info(f"   - Required evidence items: {self.requirements.min_evidence_items}")
            
            # Check individual requirements
            checks = await self._run_synthesis_checks(session_id, evidence_summary, session_evidence, user_message)
            
            # DIAGNOSTIC: Log individual check results
            logger.info(f"🔍 DIAGNOSTIC - Individual checks for {session_id}:")
            for check_name, (passed, message) in checks.items():
                logger.info(f"   - {check_name}: {passed} - {message}")
            
            # Determine overall status
            status, missing_reqs, recommendations = self._evaluate_checks(checks)
            
            # DIAGNOSTIC: Log final status determination
            logger.info(f"🔍 DIAGNOSTIC - Final status for {session_id}: {status.value}")
            logger.info(f"   - Missing requirements: {missing_reqs}")
            logger.info(f"   - Recommendations: {recommendations}")
            
            # Build result
            result = SynthesisCheckResult(
                status=status,
                session_id=session_id,
                requirements=self.requirements,
                current_state={
                    "total_evidence": evidence_summary["total_evidence"],
                    "distinct_domains": evidence_summary["distinct_domains"],
                    "domain_list": evidence_summary["domain_list"],
                    "evidence_by_type": evidence_summary["evidence_by_type"],
                    "quality_breakdown": self._get_quality_breakdown(session_evidence),
                    "synthesis_attempts": self.synthesis_attempts.get(session_id, 0)
                },
                missing_requirements=missing_reqs,
                recommendations=recommendations
            )
            
            # Add estimated completion time if not ready
            if status != SynthesisStatus.READY:
                result.estimated_completion_time = self._estimate_completion_time(missing_reqs)
            
            logger.info(f"🛡️ Synthesis check for {session_id}: {status.value}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Synthesis check failed for {session_id}: {e}")
            return SynthesisCheckResult(
                status=SynthesisStatus.ERROR,
                session_id=session_id,
                requirements=self.requirements,
                current_state={},
                missing_requirements=[f"System error: {str(e)}"],
                recommendations=["Wait for system recovery or try again later"]
            )
    
    async def _run_synthesis_checks(
        self, 
        session_id: str, 
        evidence_summary: Dict[str, Any], 
        session_evidence: List[Any],
        user_message: str
    ) -> Dict[str, Tuple[bool, str]]:
        """Run individual synthesis requirement checks"""
        checks = {}
        
        # Check domain diversity with flexible requirements
        valid_domains = self._get_valid_domains(evidence_summary["domain_list"])
        domain_count = len(valid_domains)
        
        # Check if single domain research is allowed and conditions are met
        if (self.requirements.allow_single_domain and
            domain_count == 1 and
            evidence_summary["total_evidence"] >= self.requirements.single_domain_evidence_threshold):
            checks["domain_diversity"] = (
                True,
                f"Single domain research allowed with {evidence_summary['total_evidence']} evidence items"
            )
        else:
            checks["domain_diversity"] = (
                domain_count >= self.requirements.min_domains,
                f"Need at least {self.requirements.min_domains} distinct domains (have {domain_count})"
            )
        
        # Check evidence quantity
        checks["evidence_quantity"] = (
            evidence_summary["total_evidence"] >= self.requirements.min_evidence_items,
            f"Need at least {self.requirements.min_evidence_items} evidence items (have {evidence_summary['total_evidence']})"
        )
        
        # Check evidence quality
        quality_breakdown = self._get_quality_breakdown(session_evidence)
        good_quality_count = quality_breakdown.get("good", 0) + quality_breakdown.get("excellent", 0)
        checks["evidence_quality"] = (
            good_quality_count >= self.requirements.min_good_quality_items,
            f"Need at least {self.requirements.min_good_quality_items} high-quality evidence items (have {good_quality_count})"
        )
        
        # Check average quality score
        avg_score = self._calculate_average_quality_score(session_evidence)
        checks["quality_threshold"] = (
            avg_score >= self.requirements.min_quality_score,
            f"Average evidence quality score {avg_score:.2f} below threshold {self.requirements.min_quality_score}"
        )
        
        # Check citation format (if user provided message)
        if user_message and self.requirements.require_citations:
            citation_check = self._check_citation_format(user_message, session_evidence)
            checks["citation_format"] = citation_check

        # Check that performance evidence is present and fresh when required
        if self.requirements.require_performance_evidence:
            performance_check = self._check_performance_evidence(session_id, session_evidence)
            checks["performance_evidence"] = performance_check

        # Check quota and overrides
        checks["quota_status"] = self._check_quota_status(session_id)

        return checks
    
    def _evaluate_checks(self, checks: Dict[str, Tuple[bool, str]]) -> Tuple[SynthesisStatus, List[str], List[str]]:
        """Evaluate check results and determine overall status"""
        missing_requirements = []
        recommendations = []
        
        for check_name, (passed, message) in checks.items():
            if not passed:
                missing_requirements.append(message)
                
                # Add specific recommendations
                if check_name == "domain_diversity":
                    recommendations.append("Explore more websites from different domains")
                    recommendations.append("Try searching for alternative sources")
                elif check_name == "evidence_quantity":
                    recommendations.append("Collect more evidence from current sources")
                    recommendations.append("Expand search to related topics")
                elif check_name == "evidence_quality":
                    recommendations.append("Focus on authoritative sources")
                    recommendations.append("Look for comprehensive content")
                elif check_name == "quality_threshold":
                    recommendations.append("Seek out higher-quality sources")
                    recommendations.append("Avoid low-content or spammy websites")
                elif check_name == "citation_format":
                    recommendations.append("Format citations as [source: evidence_id]")
                    recommendations.append("Reference specific evidence items")
                elif check_name == "performance_evidence":
                    recommendations.append("Run Chrome DevTools performance audit before synthesizing")
                    recommendations.append("Use get_performance_metrics to capture Core Web Vitals")
                elif check_name == "quota_status":
                    if self.requirements.max_quota_override:
                        recommendations.append("Request quota override from administrator")
                    else:
                        recommendations.append("Wait for quota reset or reduce evidence collection")
        
        # Determine overall status
        if not missing_requirements:
            status = SynthesisStatus.READY
        elif any("domain" in req.lower() for req in missing_requirements):
            status = SynthesisStatus.INSUFFICIENT_DOMAINS
        elif any("evidence" in req.lower() and "quality" not in req.lower() for req in missing_requirements):
            status = SynthesisStatus.INSUFFICIENT_EVIDENCE
        elif any("quality" in req.lower() for req in missing_requirements):
            status = SynthesisStatus.LOW_QUALITY_EVIDENCE
        elif any("citation" in req.lower() for req in missing_requirements):
            status = SynthesisStatus.MISSING_CITATIONS
        elif any("performance" in req.lower() for req in missing_requirements):
            status = SynthesisStatus.INSUFFICIENT_EVIDENCE
        elif any("quota" in req.lower() for req in missing_requirements):
            status = SynthesisStatus.BLOCKED_BY_QUOTA
        else:
            status = SynthesisStatus.ERROR
        
        return status, missing_requirements, recommendations
    
    def _get_valid_domains(self, domain_list: List[str]) -> List[str]:
        """Get domains that count toward diversity (exclude blacklisted)"""
        return [domain for domain in domain_list if domain not in self.requirements.domain_blacklist]
    
    def _get_quality_breakdown(self, session_evidence: List[Any]) -> Dict[str, int]:
        """Break down evidence by quality level"""
        breakdown = {quality.value: 0 for quality in ContentQuality}
        
        for evidence in session_evidence:
            if hasattr(evidence, 'content_quality'):
                quality_value = evidence.content_quality.value
                breakdown[quality_value] = breakdown.get(quality_value, 0) + 1
        
        return breakdown
    
    def _calculate_average_quality_score(self, session_evidence: List[Any]) -> float:
        """Calculate average content quality score"""
        if not session_evidence:
            return 0.0
        
        total_score = 0.0
        count = 0
        
        for evidence in session_evidence:
            if hasattr(evidence, 'content_score'):
                total_score += evidence.content_score
                count += 1
        
        return total_score / count if count > 0 else 0.0
    
    def _check_citation_format(self, user_message: str, session_evidence: List[Any]) -> Tuple[bool, str]:
        """Check if user message contains proper citation format"""
        # Extract evidence IDs from session
        evidence_ids = []
        for evidence in session_evidence:
            if hasattr(evidence, 'evidence_id'):
                evidence_ids.append(evidence.evidence_id)
        
        # Check for citation patterns
        found_citations = False
        for pattern in self.citation_patterns:
            if re.search(pattern, user_message, re.IGNORECASE):
                found_citations = True
                break
        
        # Check if cited evidence IDs exist in session
        valid_citations = False
        for evidence_id in evidence_ids:
            if evidence_id in user_message:
                valid_citations = True
                break
        
        if not found_citations and not valid_citations:
            return False, "No proper citations found in message"
        elif found_citations and not valid_citations:
            return False, "Citation format used but no valid evidence IDs referenced"
        else:
            return True, "Citations properly formatted"
    
    def _check_quota_status(self, session_id: str) -> Tuple[bool, str]:
        """Check if user has exceeded synthesis quotas"""
        attempt_count = self.synthesis_attempts.get(session_id, 0)
        
        # Basic quota: max 5 synthesis attempts per session
        if attempt_count >= 5 and not self.override_grants.get(session_id, False):
            return False, f"Synthesis quota exceeded ({attempt_count}/5 attempts)"
        
        return True, "Within synthesis quota"

    def _check_performance_evidence(self, session_id: str, session_evidence: List[Any]) -> Tuple[bool, str]:
        """Ensure performance report exists within freshness window"""
        if not session_evidence:
            return False, "No performance evidence collected yet"

        performance_items = [
            evidence for evidence in session_evidence
            if getattr(evidence, "original_evidence_type", getattr(evidence, "evidence_type", "")) in ("performance_report", "performance_metrics")
        ]

        if not performance_items:
            return False, "Missing Chrome DevTools performance report"

        freshness_minutes = self.requirements.performance_freshness_minutes
        if freshness_minutes is None or freshness_minutes <= 0:
            return True, "Performance evidence present"

        now = datetime.utcnow()
        for item in performance_items:
            captured_at = getattr(item, "normalized_at", None) or getattr(item, "captured_at", None)
            if not captured_at:
                continue
            try:
                if isinstance(captured_at, str):
                    # Attempt common timestamp formats
                    from dateutil import parser  # type: ignore
                    captured_time = parser.isoparse(captured_at)
                else:
                    captured_time = captured_at

                delta_minutes = (now - captured_time.replace(tzinfo=None)).total_seconds() / 60
                if delta_minutes <= freshness_minutes:
                    return True, "Recent performance report found"
            except Exception as parse_error:
                logger.warning(f"⚠️ Unable to parse performance evidence timestamp: {parse_error}")

        return False, f"Performance report older than {freshness_minutes} minutes"

    def _estimate_completion_time(self, missing_requirements: List[str]) -> str:
        """Estimate time needed to meet missing requirements"""
        time_estimates = {
            "domain": "5-10 minutes",
            "evidence": "3-5 minutes", 
            "quality": "5-15 minutes",
            "citation": "1-2 minutes",
            "quota": "Until next session"
        }
        
        # Find the longest estimated time
        max_time = "5 minutes"  # default
        for req in missing_requirements:
            for key, time_est in time_estimates.items():
                if key in req.lower():
                    # Simple comparison - in real implementation, use proper time logic
                    if "10" in time_est or "15" in time_est:
                        max_time = time_est
                    elif "5" in time_est and "10" not in max_time and "15" not in max_time:
                        max_time = time_est
        
        return max_time
    
    async def trigger_synthesis(self, session_id: str, user_message: str = "") -> bool:
        """
        Attempt to trigger synthesis if requirements are met.
        Returns True if synthesis is allowed, False otherwise.
        """
        check_result = await self.check_synthesis_readiness(session_id, user_message)
        
        if check_result.status == SynthesisStatus.READY:
            # Increment attempt counter
            self.synthesis_attempts[session_id] = self.synthesis_attempts.get(session_id, 0) + 1
            
            logger.info(f"✅ Synthesis triggered for {session_id} (attempt {self.synthesis_attempts[session_id]})")
            return True
        else:
            logger.warning(f"⏸️ Synthesis blocked for {session_id}: {check_result.status.value}")
            
            # Log the blocking reasons
            for missing_req in check_result.missing_requirements:
                logger.info(f"   - {missing_req}")
            
            return False
    
    async def grant_override(self, session_id: str, reason: str = "") -> bool:
        """
        Grant synthesis override for special cases.
        Typically used for administrative purposes or testing.
        """
        self.override_grants[session_id] = True
        logger.info(f"🔓 Synthesis override granted for {session_id}: {reason}")
        return True
    
    async def get_synthesis_prompt(self, session_id: str) -> str:
        """
        Generate synthesis prompt with evidence context and citation requirements.
        """
        try:
            # Get session evidence from evidence store (normalized with quality scores)
            session_evidence = await self.evidence_store.query_evidence(EvidenceQuery(session_id=session_id))
            evidence_summary = self.evidence_collector.get_evidence_summary(session_id)
            
            # Build evidence context
            evidence_context = self._build_evidence_context(session_evidence)
            
            # Generate synthesis prompt
            prompt = f"""
Based on the research evidence collected, please synthesize a comprehensive response.

## Evidence Summary
- Total evidence items: {evidence_summary['total_evidence']}
- Distinct domains: {evidence_summary['distinct_domains']}
- Evidence types: {', '.join(evidence_summary['evidence_by_type'].keys())}

## Available Evidence
{evidence_context}

## Synthesis Requirements
1. **Cite your sources** using the format: [source: evidence_id]
2. **Compare and contrast** information from different sources
3. **Identify consensus and disagreements** across sources
4. **Note evidence quality** - higher quality evidence should carry more weight
5. **Acknowledge limitations** in the available evidence

## Output Format
Structure your response with:
1. **Executive Summary** - Key findings and conclusions
2. **Evidence Analysis** - Detailed analysis with citations
3. **Comparative Assessment** - How sources agree/disagree
4. **Confidence Assessment** - Reliability of conclusions based on evidence quality

Begin your synthesis:
"""
            return prompt
            
        except Exception as e:
            logger.error(f"❌ Failed to generate synthesis prompt: {e}")
            return "Please synthesize the available research evidence with proper citations."
    
    def _build_evidence_context(self, session_evidence: List[Any]) -> str:
        """Build formatted evidence context for synthesis prompt"""
        context_parts = []
        
        for i, evidence in enumerate(session_evidence, 1):
            if hasattr(evidence, 'evidence_id') and hasattr(evidence, 'title'):
                context_part = f"{i}. **{evidence.title}**\n"
                context_part += f"   - Evidence ID: {evidence.evidence_id}\n"
                
                if hasattr(evidence, 'domain'):
                    context_part += f"   - Domain: {evidence.domain}\n"
                
                if hasattr(evidence, 'content_quality'):
                    context_part += f"   - Quality: {evidence.content_quality.value}\n"
                
                if hasattr(evidence, 'content_score'):
                    context_part += f"   - Score: {evidence.content_score:.2f}\n"
                
                if hasattr(evidence, 'summary') and evidence.summary:
                    # Truncate long summaries
                    summary = evidence.summary
                    if len(summary) > 200:
                        summary = summary[:197] + "..."
                    context_part += f"   - Summary: {summary}\n"
                
                context_parts.append(context_part)
        
        return "\n".join(context_parts) if context_parts else "No evidence available for synthesis."
    
    async def validate_synthesis_output(self, session_id: str, synthesis_text: str) -> Dict[str, Any]:
        """
        Validate synthesis output for citation compliance and evidence usage.
        """
        validation_result = {
            "valid": True,
            "citations_found": 0,
            "evidence_used": set(),
            "missing_citations": [],
            "citation_errors": [],
            "quality_assessment": "pending"
        }
        
        try:
            # Extract evidence IDs from session (use evidence store for normalized evidence)
            session_evidence = await self.evidence_store.query_evidence(EvidenceQuery(session_id=session_id))
            available_evidence_ids = {evidence.evidence_id for evidence in session_evidence
                                    if hasattr(evidence, 'evidence_id')}
            
            # Check for citation patterns
            found_evidence_ids = set()
            for pattern in self.citation_patterns:
                matches = re.findall(pattern, synthesis_text, re.IGNORECASE)
                for match in matches:
                    # Extract evidence ID from citation
                    evidence_id_match = re.search(r'[a-f0-9-]{36}', match)
                    if evidence_id_match:
                        evidence_id = evidence_id_match.group(0)
                        found_evidence_ids.add(evidence_id)
                        
                        # Validate evidence ID exists
                        if evidence_id not in available_evidence_ids:
                            validation_result["citation_errors"].append(
                                f"Invalid evidence ID referenced: {evidence_id}"
                            )
            
            validation_result["citations_found"] = len(found_evidence_ids)
            validation_result["evidence_used"] = list(found_evidence_ids)
            
            # Check if synthesis used available evidence
            if not found_evidence_ids and available_evidence_ids:
                validation_result["missing_citations"].append(
                    "No citations found in synthesis output"
                )
                validation_result["valid"] = False
            
            # Quality assessment based on evidence usage
            if found_evidence_ids:
                evidence_usage_ratio = len(found_evidence_ids) / len(available_evidence_ids)
                if evidence_usage_ratio >= 0.7:
                    validation_result["quality_assessment"] = "excellent"
                elif evidence_usage_ratio >= 0.5:
                    validation_result["quality_assessment"] = "good"
                elif evidence_usage_ratio >= 0.3:
                    validation_result["quality_assessment"] = "fair"
                else:
                    validation_result["quality_assessment"] = "poor"
                    validation_result["valid"] = False
            
            return validation_result
            
        except Exception as e:
            logger.error(f"❌ Synthesis validation failed: {e}")
            validation_result["valid"] = False
            validation_result["quality_assessment"] = "error"
            return validation_result
    
    def get_synthesis_stats(self, session_id: str) -> Dict[str, Any]:
        """Get synthesis statistics for the session"""
        return {
            "session_id": session_id,
            "synthesis_attempts": self.synthesis_attempts.get(session_id, 0),
            "override_granted": self.override_grants.get(session_id, False),
            "requirements": asdict(self.requirements)
        }


# Global synthesis guard instance
_synthesis_guard: Optional[SynthesisGuard] = None


def get_synthesis_guard() -> SynthesisGuard:
    """Get or create the global synthesis guard instance"""
    global _synthesis_guard
    if _synthesis_guard is None:
        _synthesis_guard = SynthesisGuard()
    return _synthesis_guard


def get_synthesis_guard_with_flexible_domains() -> SynthesisGuard:
    """Get synthesis guard instance with flexible domain requirements for single-domain research"""
    # Create with flexible requirements - don't use singleton for flexible guard
    requirements = SynthesisRequirements(
        min_domains=1,  # Allow single domain
        allow_single_domain=True,
        single_domain_evidence_threshold=3  # Require 3 evidence items for single domain
    )
    return SynthesisGuard(requirements)


async def initialize_synthesis_guard():
    """Initialize the synthesis guard system"""
    guard = get_synthesis_guard()
    logger.info("🛡️ Synthesis guard system initialized")
    return guard