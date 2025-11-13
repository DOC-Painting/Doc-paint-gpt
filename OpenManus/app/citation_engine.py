"""
Citation Engine - Manus-Style Research & Action Loop (Pillar 1)
Manages evidence_id mapping, citation formatting, and reference resolution.
Provides human-readable citation keys and evidence metadata lookup.
"""

import re
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from app.logger import logger
from app.evidence_collector import EvidenceCollector, get_evidence_collector, Evidence
from app.evidence_normalizer import NormalizedEvidence, ContentQuality, get_evidence_normalizer
from app.evidence_store import EvidenceStore, get_evidence_store


class CitationFormat(Enum):
    """Supported citation formats"""
    BRACKET_SOURCE = "bracket_source"      # [source: evidence_id]
    PAREN_SOURCE = "paren_source"          # (source: evidence_id)
    BRACKET_REF = "bracket_ref"            # [ref: evidence_id]
    EVIDENCE_ID = "evidence_id"            # evidence_id: uuid
    SHORT_KEY = "short_key"                # [source: short_key]
    AUTHOR_DATE = "author_date"            # (Author, Year)


@dataclass
class Citation:
    """Structured citation data"""
    citation_id: str
    evidence_id: str
    citation_key: str
    format: CitationFormat
    context: str
    position: Tuple[int, int]  # (start, end) in text
    resolved: bool = False
    metadata: Dict[str, Any] = None


@dataclass
class CitationResolution:
    """Result of citation resolution"""
    citation: Citation
    evidence: Optional[NormalizedEvidence]
    resolution_status: str  # "resolved", "not_found", "ambiguous", "error"
    confidence: float
    alternate_suggestions: List[str]


class CitationEngine:
    """
    Manages evidence citation mapping and resolution.
    Provides human-readable citation keys and evidence metadata lookup.
    """
    
    def __init__(self):
        self.evidence_collector = get_evidence_collector()
        self.evidence_normalizer = get_evidence_normalizer()
        self.evidence_store = get_evidence_store()
        
        # Citation mapping tables
        self.evidence_to_citation: Dict[str, str] = {}  # evidence_id -> citation_key
        self.citation_to_evidence: Dict[str, str] = {}  # citation_key -> evidence_id
        self.session_citations: Dict[str, Set[str]] = {}  # session_id -> set of citation_keys
        
        # Citation key generation
        self.key_generators = {
            "sequential": self._generate_sequential_key,
            "domain_based": self._generate_domain_key,
            "type_based": self._generate_type_key,
            "author_based": self._generate_author_key
        }
        
        # Default citation format
        self.default_format = CitationFormat.BRACKET_SOURCE
        
        logger.info("📚 Citation Engine initialized")
    
    async def register_evidence(self, session_id: str, evidence: Evidence) -> str:
        """
        Register evidence and generate citation key.
        Returns the citation key for the evidence.
        """
        try:
            evidence_id = evidence.evidence_id
            
            # Generate citation key
            citation_key = await self._generate_citation_key(session_id, evidence)
            
            # Store mapping
            self.evidence_to_citation[evidence_id] = citation_key
            self.citation_to_evidence[citation_key] = evidence_id
            
            # Track session citations
            if session_id not in self.session_citations:
                self.session_citations[session_id] = set()
            self.session_citations[session_id].add(citation_key)
            
            logger.info(f"🔗 Registered citation: {citation_key} -> {evidence_id}")
            return citation_key
            
        except Exception as e:
            logger.error(f"❌ Failed to register evidence citation: {e}")
            # Fallback: use evidence_id as citation key
            return evidence_id
    
    async def _generate_citation_key(self, session_id: str, evidence: Evidence) -> str:
        """Generate human-readable citation key for evidence"""
        # Try different key generation strategies
        strategies = ["domain_based", "type_based", "author_based", "sequential"]
        
        for strategy in strategies:
            try:
                key = self.key_generators[strategy](session_id, evidence)
                if key and await self._is_key_unique(session_id, key):
                    return key
            except Exception as e:
                logger.debug(f"Key generation strategy {strategy} failed: {e}")
                continue
        
        # Fallback: use UUID-based key
        return f"source_{evidence.evidence_id[:8]}"
    
    def _generate_sequential_key(self, session_id: str, evidence: Evidence) -> str:
        """Generate sequential citation key (Source1, Source2, etc.)"""
        if session_id not in self.session_citations:
            return "Source1"
        
        count = len(self.session_citations[session_id]) + 1
        return f"Source{count}"
    
    def _generate_domain_key(self, session_id: str, evidence: Evidence) -> str:
        """Generate domain-based citation key"""
        domain = getattr(evidence, 'domain', 'unknown')
        
        # Clean domain for citation key
        domain_clean = re.sub(r'[^a-zA-Z0-9]', '', domain.split('.')[0].title())
        if not domain_clean:
            domain_clean = "Website"
        
        # Add sequential suffix if domain already used
        domain_keys = [key for key in self.session_citations.get(session_id, []) 
                      if key.startswith(domain_clean)]
        
        if not domain_keys:
            return domain_clean
        
        # Find next available number
        used_numbers = []
        for key in domain_keys:
            match = re.search(r'(\d+)$', key)
            if match:
                used_numbers.append(int(match.group(1)))
        
        next_num = max(used_numbers) + 1 if used_numbers else 2
        return f"{domain_clean}{next_num}"
    
    def _generate_type_key(self, session_id: str, evidence: Evidence) -> str:
        """Generate type-based citation key"""
        evidence_type = getattr(evidence, 'evidence_type', 'unknown')
        
        # Map evidence types to readable names
        type_map = {
            "dom_capture": "Webpage",
            "vision_analysis": "Visual",
            "serp_metadata": "SearchResult", 
            "youtube_transcript": "Video",
            "youtube_search_result": "VideoResult",
            "tool_output": "Tool",
            "browser_action": "Browser"
        }
        
        base_key = type_map.get(evidence_type, "Source")
        
        # Add sequential suffix
        type_keys = [key for key in self.session_citations.get(session_id, []) 
                    if key.startswith(base_key)]
        
        if not type_keys:
            return base_key
        
        next_num = len(type_keys) + 1
        return f"{base_key}{next_num}"
    
    def _generate_author_key(self, session_id: str, evidence: Evidence) -> str:
        """Generate author-based citation key"""
        author = getattr(evidence, 'author', None)
        if not author:
            return None
        
        # Extract surname or first word
        author_clean = re.sub(r'[^a-zA-Z0-9]', '', author.split()[0].title())
        if not author_clean:
            return None
        
        # Check if author key already exists
        author_keys = [key for key in self.session_citations.get(session_id, []) 
                      if key.startswith(author_clean)]
        
        if not author_keys:
            return author_clean
        
        # Add year if available
        published_date = getattr(evidence, 'published_date', None)
        if published_date:
            try:
                year = published_date[:4]  # Extract year from ISO date
                return f"{author_clean}{year}"
            except:
                pass
        
        # Fallback: add sequential number
        next_num = len(author_keys) + 1
        return f"{author_clean}{next_num}"
    
    async def _is_key_unique(self, session_id: str, key: str) -> bool:
        """Check if citation key is unique within session"""
        if session_id not in self.session_citations:
            return True
        return key not in self.session_citations[session_id]
    
    def format_citation(self, evidence_id: str, format_type: CitationFormat = None) -> str:
        """
        Format citation for evidence using specified format.
        Returns formatted citation string.
        """
        format_type = format_type or self.default_format
        
        # Get citation key
        citation_key = self.evidence_to_citation.get(evidence_id, evidence_id)
        
        # Apply formatting
        if format_type == CitationFormat.BRACKET_SOURCE:
            return f"[source: {citation_key}]"
        elif format_type == CitationFormat.PAREN_SOURCE:
            return f"(source: {citation_key})"
        elif format_type == CitationFormat.BRACKET_REF:
            return f"[ref: {citation_key}]"
        elif format_type == CitationFormat.EVIDENCE_ID:
            return f"evidence_id: {evidence_id}"
        elif format_type == CitationFormat.SHORT_KEY:
            return f"[{citation_key}]"
        elif format_type == CitationFormat.AUTHOR_DATE:
            # This would require additional metadata lookup
            return f"[{citation_key}]"
        else:
            return f"[source: {citation_key}]"
    
    async def extract_citations(self, text: str, session_id: str = None) -> List[Citation]:
        """
        Extract citations from text and resolve them to evidence.
        Returns list of structured citation objects.
        """
        citations = []
        
        # Define citation patterns with their formats
        citation_patterns = [
            (r'\[source:\s*([^\]]+)\]', CitationFormat.BRACKET_SOURCE),
            (r'\(source:\s*([^)]+)\)', CitationFormat.PAREN_SOURCE),
            (r'\[ref:\s*([^\]]+)\]', CitationFormat.BRACKET_REF),
            (r'evidence_id:\s*([a-f0-9-]+)', CitationFormat.EVIDENCE_ID),
            (r'\[([a-zA-Z0-9]+)\]', CitationFormat.SHORT_KEY),
        ]
        
        for pattern, format_type in citation_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                citation_key = match.group(1).strip()
                
                # Create citation object
                citation = Citation(
                    citation_id=str(uuid.uuid4()),
                    evidence_id="",  # Will be resolved
                    citation_key=citation_key,
                    format=format_type,
                    context=self._extract_citation_context(text, match.start(), match.end()),
                    position=(match.start(), match.end())
                )
                
                # Try to resolve citation
                await self._resolve_citation(citation, session_id)
                citations.append(citation)
        
        logger.info(f"🔍 Extracted {len(citations)} citations from text")
        return citations
    
    def _extract_citation_context(self, text: str, start: int, end: int, context_words: int = 10) -> str:
        """Extract context around citation for better understanding"""
        words = text.split()
        
        # Find word indices for citation position
        char_pos = 0
        start_word_idx = 0
        end_word_idx = len(words)
        
        for i, word in enumerate(words):
            char_pos += len(word) + 1  # +1 for space
            if char_pos >= start and start_word_idx == 0:
                start_word_idx = max(0, i - context_words)
            if char_pos >= end and end_word_idx == len(words):
                end_word_idx = min(len(words), i + context_words + 1)
                break
        
        return " ".join(words[start_word_idx:end_word_idx])
    
    async def _resolve_citation(self, citation: Citation, session_id: str = None):
        """Resolve citation to evidence"""
        try:
            # Try different resolution strategies based on format
            if citation.format in [CitationFormat.BRACKET_SOURCE, CitationFormat.PAREN_SOURCE, 
                                 CitationFormat.BRACKET_REF, CitationFormat.SHORT_KEY]:
                # Resolve by citation key
                evidence_id = self.citation_to_evidence.get(citation.citation_key)
                if evidence_id:
                    citation.evidence_id = evidence_id
                    citation.resolved = True
            
            elif citation.format == CitationFormat.EVIDENCE_ID:
                # Direct evidence_id reference
                if await self._validate_evidence_id(citation.citation_key):
                    citation.evidence_id = citation.citation_key
                    citation.resolved = True
            
            # If session_id provided, try session-specific resolution
            if not citation.resolved and session_id:
                await self._resolve_session_citation(citation, session_id)
            
            # Add metadata if resolved
            if citation.resolved:
                citation.metadata = await self._get_citation_metadata(citation.evidence_id)
            
        except Exception as e:
            logger.error(f"❌ Failed to resolve citation {citation.citation_key}: {e}")
    
    async def _validate_evidence_id(self, evidence_id: str) -> bool:
        """Validate that evidence_id exists"""
        try:
            evidence = await self.evidence_store.get_evidence(evidence_id)
            return evidence is not None
        except:
            return False
    
    async def _resolve_session_citation(self, citation: Citation, session_id: str):
        """Try to resolve citation within session context"""
        if session_id not in self.session_citations:
            return
        
        # Check if citation key matches any session citations
        session_keys = self.session_citations[session_id]
        matching_keys = [key for key in session_keys if citation.citation_key.lower() in key.lower()]
        
        if len(matching_keys) == 1:
            # Exact or close match found
            citation.evidence_id = self.citation_to_evidence[matching_keys[0]]
            citation.resolved = True
        elif len(matching_keys) > 1:
            # Multiple matches - use the first one but note ambiguity
            citation.evidence_id = self.citation_to_evidence[matching_keys[0]]
            citation.resolved = True
            citation.metadata = {"ambiguous_match": True, "alternatives": matching_keys[1:]}
    
    async def _get_citation_metadata(self, evidence_id: str) -> Dict[str, Any]:
        """Get metadata for citation display"""
        try:
            evidence = await self.evidence_store.get_evidence(evidence_id)
            if not evidence:
                return {"error": "Evidence not found"}
            
            return {
                "title": getattr(evidence, 'title', 'Unknown'),
                "domain": getattr(evidence, 'domain', 'Unknown'),
                "author": getattr(evidence, 'author', None),
                "published_date": getattr(evidence, 'published_date', None),
                "content_quality": getattr(evidence, 'content_quality', ContentQuality.UNKNOWN).value,
                "content_score": getattr(evidence, 'content_score', 0.0),
                "source_url": getattr(evidence, 'source_url', ''),
                "evidence_type": getattr(evidence, 'normalized_type', 'unknown')
            }
        except Exception as e:
            logger.error(f"❌ Failed to get citation metadata: {e}")
            return {"error": str(e)}
    
    async def resolve_citations(self, text: str, session_id: str = None) -> List[CitationResolution]:
        """
        Resolve all citations in text and return detailed resolution results.
        """
        citations = await self.extract_citations(text, session_id)
        resolutions = []
        
        for citation in citations:
            resolution = CitationResolution(
                citation=citation,
                evidence=None,
                resolution_status="not_found",
                confidence=0.0,
                alternate_suggestions=[]
            )
            
            if citation.resolved:
                try:
                    evidence = await self.evidence_store.get_evidence(citation.evidence_id)
                    if evidence:
                        resolution.evidence = evidence
                        resolution.resolution_status = "resolved"
                        resolution.confidence = self._calculate_resolution_confidence(citation, evidence)
                    else:
                        resolution.resolution_status = "not_found"
                except Exception as e:
                    resolution.resolution_status = "error"
                    logger.error(f"❌ Citation resolution error: {e}")
            else:
                # Try to suggest alternatives
                resolution.alternate_suggestions = await self._suggest_alternatives(citation, session_id)
                if resolution.alternate_suggestions:
                    resolution.resolution_status = "ambiguous"
                    resolution.confidence = 0.5
                else:
                    resolution.resolution_status = "not_found"
            
            resolutions.append(resolution)
        
        return resolutions
    
    def _calculate_resolution_confidence(self, citation: Citation, evidence: NormalizedEvidence) -> float:
        """Calculate confidence score for citation resolution"""
        confidence = 1.0
        
        # Penalize ambiguous matches
        if citation.metadata and citation.metadata.get("ambiguous_match"):
            confidence *= 0.7
        
        # Consider evidence quality
        if hasattr(evidence, 'content_score'):
            confidence *= (0.5 + evidence.content_score * 0.5)  # Scale 0.5-1.0 based on quality
        
        return confidence
    
    async def _suggest_alternatives(self, citation: Citation, session_id: str) -> List[str]:
        """Suggest alternative citation keys for unresolved citations"""
        suggestions = []
        
        if not session_id or session_id not in self.session_citations:
            return suggestions
        
        session_keys = list(self.session_citations[session_id])
        
        # Simple string similarity (in real implementation, use proper similarity metrics)
        citation_lower = citation.citation_key.lower()
        for key in session_keys:
            key_lower = key.lower()
            if citation_lower in key_lower or key_lower in citation_lower:
                suggestions.append(key)
            elif self._calculate_similarity(citation_lower, key_lower) > 0.7:
                suggestions.append(key)
        
        return suggestions[:5]  # Limit to top 5 suggestions
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate simple string similarity (0.0 to 1.0)"""
        # Simple implementation - in production, use Levenshtein or other metrics
        if not str1 or not str2:
            return 0.0
        
        set1 = set(str1)
        set2 = set(str2)
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    async def generate_citation_report(self, session_id: str) -> Dict[str, Any]:
        """
        Generate comprehensive citation report for a session.
        """
        if session_id not in self.session_citations:
            return {"session_id": session_id, "citation_count": 0}
        
        citation_keys = self.session_citations[session_id]
        citations_data = []
        
        for key in citation_keys:
            evidence_id = self.citation_to_evidence.get(key)
            if evidence_id:
                metadata = await self._get_citation_metadata(evidence_id)
                citations_data.append({
                    "citation_key": key,
                    "evidence_id": evidence_id,
                    "metadata": metadata
                })
        
        # Calculate statistics
        total_citations = len(citations_data)
        resolved_citations = len([c for c in citations_data if c["metadata"].get("error") is None])
        
        quality_breakdown = {}
        for citation in citations_data:
            quality = citation["metadata"].get("content_quality", "unknown")
            quality_breakdown[quality] = quality_breakdown.get(quality, 0) + 1
        
        return {
            "session_id": session_id,
            "citation_count": total_citations,
            "resolved_count": resolved_citations,
            "resolution_rate": resolved_citations / total_citations if total_citations > 0 else 0,
            "quality_breakdown": quality_breakdown,
            "citations": citations_data,
            "generated_at": datetime.now().isoformat()
        }
    
    async def validate_citation_coverage(self, text: str, session_id: str) -> Dict[str, Any]:
        """
        Validate citation coverage in synthesis text.
        Checks if available evidence is properly cited.
        """
        # Get session evidence
        session_evidence = self.evidence_collector.get_session_evidence(session_id)
        available_evidence_ids = {evidence.evidence_id for evidence in session_evidence 
                                if hasattr(evidence, 'evidence_id')}
        
        # Extract citations from text
        citations = await self.extract_citations(text, session_id)
        cited_evidence_ids = {citation.evidence_id for citation in citations if citation.resolved}
        
        # Calculate coverage metrics
        total_evidence = len(available_evidence_ids)
        cited_evidence = len(cited_evidence_ids)
        coverage_ratio = cited_evidence / total_evidence if total_evidence > 0 else 0
        
        # Identify uncited evidence
        uncited_evidence_ids = available_evidence_ids - cited_evidence_ids
        uncited_evidence = []
        for evidence_id in uncited_evidence_ids:
            citation_key = self.evidence_to_citation.get(evidence_id, evidence_id)
            uncited_evidence.append({
                "evidence_id": evidence_id,
                "citation_key": citation_key,
                "suggested_citation": self.format_citation(evidence_id)
            })
        
        return {
            "total_evidence": total_evidence,
            "cited_evidence": cited_evidence,
            "coverage_ratio": coverage_ratio,
            "citation_count": len(citations),
            "uncited_evidence": uncited_evidence,
            "coverage_assessment": self._assess_coverage(coverage_ratio)
        }
    
    def _assess_coverage(self, coverage_ratio: float) -> str:
        """Assess citation coverage quality"""
        if coverage_ratio >= 0.8:
            return "excellent"
        elif coverage_ratio >= 0.6:
            return "good"
        elif coverage_ratio >= 0.4:
            return "fair"
        elif coverage_ratio >= 0.2:
            return "poor"
        else:
            return "inadequate"
    
    def get_session_citations(self, session_id: str) -> Dict[str, str]:
        """Get all citation mappings for a session"""
        if session_id not in self.session_citations:
            return {}
        
        citation_mappings = {}
        for citation_key in self.session_citations[session_id]:
            evidence_id = self.citation_to_evidence.get(citation_key)
            if evidence_id:
                citation_mappings[citation_key] = evidence_id
        
        return citation_mappings
    
    async def cleanup_session(self, session_id: str) -> bool:
        """Clean up citation data for a session"""
        try:
            if session_id in self.session_citations:
                # Remove citation mappings
                for citation_key in self.session_citations[session_id]:
                    evidence_id = self.citation_to_evidence.get(citation_key)
                    if evidence_id:
                        del self.evidence_to_citation[evidence_id]
                    del self.citation_to_evidence[citation_key]
                
                # Remove session entry
                del self.session_citations[session_id]
            
            logger.info(f"🧹 Cleaned up citations for session {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to cleanup session citations: {e}")
            return False


# Global citation engine instance
_citation_engine: Optional[CitationEngine] = None


def get_citation_engine() -> CitationEngine:
    """Get or create the global citation engine instance"""
    global _citation_engine
    if _citation_engine is None:
        _citation_engine = CitationEngine()
    return _citation_engine


async def initialize_citation_engine():
    """Initialize the citation engine system"""
    engine = get_citation_engine()
    logger.info("📚 Citation engine system initialized")
    return engine