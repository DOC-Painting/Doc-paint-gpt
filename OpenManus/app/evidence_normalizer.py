"""
Evidence Normalizer - Manus-Style Research & Action Loop (Pillar 1)
Normalizes evidence from multiple sources into canonical structure for consistent processing.
Implements content normalization, quality scoring, and metadata enrichment.
"""

import re
import html
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from app.logger import logger


_normalizer: Optional["EvidenceNormalizer"] = None


class ContentQuality(Enum):
    """Quality assessment for evidence content"""
    EXCELLENT = "excellent"  # Comprehensive, well-structured, authoritative
    GOOD = "good"           # Useful content with some structure
    FAIR = "fair"           # Limited but relevant content
    POOR = "poor"           # Minimal, unstructured, or low-relevance content
    INVALID = "invalid"     # Empty, corrupted, or irrelevant content


@dataclass
class NormalizedEvidence:
    """Canonical normalized evidence structure"""
    # Core identifiers
    evidence_id: str
    original_evidence_type: str
    normalized_type: str
    
    # Content fields (normalized)
    title: str
    summary: str
    content: str
    content_quality: ContentQuality
    content_score: float  # 0.0 - 1.0
    
    # Source metadata
    source_url: str
    domain: str
    author: Optional[str]
    published_date: Optional[datetime]
    
    # Technical metadata
    original_size_bytes: int
    normalized_size_bytes: int
    compression_ratio: float
    language: str
    encoding: str
    
    # Quality indicators
    word_count: int
    sentence_count: int
    paragraph_count: int
    readability_score: float
    spam_score: float
    
    # Enrichment fields
    key_phrases: List[str]
    entities: List[str]
    topics: List[str]
    
    # Processing metadata
    normalized_at: datetime
    processing_duration_ms: int
    normalization_notes: List[str]


class EvidenceNormalizer:
    """
    Normalizes evidence from multiple sources into canonical structure.
    Implements content cleaning, quality assessment, and metadata enrichment.
    """
    
    def __init__(self):
        self.quality_thresholds = {
            "excellent": 0.8,
            "good": 0.6,
            "fair": 0.4,
            "poor": 0.2
        }
        
        # Common spam indicators
        self.spam_patterns = [
            r'\b(?:buy|cheap|discount|offer|limited time)\b',
            r'\$\d+',
            r'\b(?:click here|learn more|sign up now)\b',
            r'\!{2,}',  # Multiple exclamation marks
            r'\b(?:guaranteed|risk-free|money back)\b'
        ]
        
        # Common entity patterns
        self.entity_patterns = {
            'person': r'\b[A-Z][a-z]+ [A-Z][a-z]+\b',
            'organization': r'\b[A-Z][a-z]+ (?:Inc|Corp|LLC|Ltd|Company)\b',
            'location': r'\b(?:New York|London|San Francisco|Tokyo|Paris)\b',
            'date': r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2},? \d{4}\b',
            'url': r'https?://[^\s]+'
        }
    
    async def normalize_evidence(self, raw_evidence: Dict[str, Any]) -> NormalizedEvidence:
        """
        Normalize raw evidence into canonical structure.
        Returns NormalizedEvidence with quality scoring and enrichment.
        """
        start_time = datetime.now()
        
        try:
            evidence_type_raw = raw_evidence.get("evidence_type", "")
            if isinstance(evidence_type_raw, Enum):
                evidence_type_value = evidence_type_raw.value
            else:
                evidence_type_value = str(evidence_type_raw)
            normalized_type_value = self._determine_normalized_type(raw_evidence)
            if isinstance(normalized_type_value, Enum):
                normalized_type_value = normalized_type_value.value

            # Extract and clean content
            cleaned_content = await self._clean_content(raw_evidence)
            
            # Calculate quality metrics
            quality_metrics = await self._calculate_quality_metrics(cleaned_content, raw_evidence)
            
            # Extract metadata and entities
            enrichment_data = await self._enrich_content(cleaned_content, raw_evidence)
            
            # Calculate overall quality score
            content_score = self._calculate_content_score(quality_metrics, enrichment_data)
            content_quality = self._assess_content_quality(content_score)
            
            # Parse optional published_date into datetime if present
            parsed_date = self._extract_published_date(raw_evidence)

            normalized_at_timestamp = datetime.now()

            # Build normalized evidence
            normalized = NormalizedEvidence(
                # Core identifiers
                evidence_id=raw_evidence.get("evidence_id", ""),
                original_evidence_type=evidence_type_value,
                normalized_type=normalized_type_value,
                
                # Content fields
                title=self._normalize_title(raw_evidence.get("title", "")),
                summary=self._normalize_summary(raw_evidence.get("summary", ""), cleaned_content),
                content=cleaned_content,
                content_quality=content_quality,
                content_score=content_score,
                
                # Source metadata
                source_url=raw_evidence.get("source_url", ""),
                domain=raw_evidence.get("domain", ""),
                author=self._extract_author(raw_evidence),
                published_date=parsed_date,
                
                # Technical metadata
                original_size_bytes=raw_evidence.get("size_bytes", 0),
                normalized_size_bytes=len(cleaned_content),
                compression_ratio=self._calculate_compression_ratio(raw_evidence, cleaned_content),
                language=self._detect_language(cleaned_content),
                encoding="utf-8",
                
                # Quality indicators
                word_count=quality_metrics["word_count"],
                sentence_count=quality_metrics["sentence_count"],
                paragraph_count=quality_metrics["paragraph_count"],
                readability_score=quality_metrics["readability_score"],
                spam_score=quality_metrics["spam_score"],
                
                # Enrichment fields
                key_phrases=enrichment_data["key_phrases"],
                entities=enrichment_data["entities"],
                topics=enrichment_data["topics"],
                
                # Processing metadata
                normalized_at=normalized_at_timestamp,
                processing_duration_ms=int((normalized_at_timestamp - start_time).total_seconds() * 1000),
                normalization_notes=quality_metrics["notes"]
            )
            
            logger.info(f"🔧 Normalized evidence {normalized.evidence_id}: "
                       f"quality={content_quality.value}, score={content_score:.2f}, "
                       f"compression={normalized.compression_ratio:.2f}")
            
            return normalized
            
        except Exception as e:
            logger.error(f"❌ Failed to normalize evidence: {e}")
            # Return minimal normalized evidence with error indication
            return await self._create_error_normalized_evidence(raw_evidence, str(e))
    
    async def _clean_content(self, raw_evidence: Dict[str, Any]) -> str:
        """Extract and clean content from raw evidence"""
        content = ""
        
        # Extract content based on evidence type
        evidence_type = raw_evidence.get("evidence_type", "")
        
        if evidence_type in ["dom_capture", "vision_analysis"]:
            content = raw_evidence.get("snippet_or_transcript", "")
        elif evidence_type == "youtube_transcript":
            content = raw_evidence.get("snippet_or_transcript", "")
        elif evidence_type == "serp_metadata":
            content = raw_evidence.get("snippet_or_transcript", "") or raw_evidence.get("title", "")
        elif evidence_type == "tool_output":
            content = json.dumps(raw_evidence.get("tool_metadata", {}), indent=2)
        elif evidence_type == "performance_report":
            metrics = raw_evidence.get("tool_metadata", {}).get("metrics")
            if not metrics and isinstance(raw_evidence.get("snippet_or_transcript"), str):
                try:
                    metrics = json.loads(raw_evidence.get("snippet_or_transcript"))
                except json.JSONDecodeError:
                    metrics = None
            if metrics:
                content = json.dumps(metrics, indent=2)
            else:
                content = raw_evidence.get("snippet_or_transcript", "")
        elif evidence_type == "security_report":
            report_payload = raw_evidence.get("tool_metadata", {}).get("security_report")
            if not report_payload and isinstance(raw_evidence.get("snippet_or_transcript"), str):
                try:
                    report_payload = json.loads(raw_evidence.get("snippet_or_transcript"))
                except json.JSONDecodeError:
                    report_payload = None
            if report_payload:
                content = json.dumps(report_payload, indent=2)
            else:
                content = raw_evidence.get("snippet_or_transcript", "")
        else:
            content = str(raw_evidence)
        
        # Apply cleaning pipeline
        content = self._remove_html_tags(content)
        content = self._normalize_whitespace(content)
        content = self._fix_encoding(content)
        content = self._remove_boilerplate(content)
        content = self._truncate_content(content)
        
        return content
    
    def _remove_html_tags(self, text: str) -> str:
        """Remove HTML tags while preserving content"""
        # First unescape HTML entities
        text = html.unescape(text)
        
        # Remove HTML tags
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text)
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace and line breaks"""
        # Replace multiple whitespace with single space
        text = re.sub(r'\s+', ' ', text)
        # Normalize line breaks
        text = re.sub(r'\n+', '\n', text)
        # Strip leading/trailing whitespace
        return text.strip()
    
    def _fix_encoding(self, text: str) -> str:
        """Fix common encoding issues"""
        # Replace common encoding problems
        replacements = {
            'â€œ': '"',  # Left double quote
            'â€': '"',   # Right double quote
            'â€˜': "'",  # Left single quote
            'â€™': "'",  # Right single quote
            'â€"': '—',  # Em dash
            'â€"': '–',  # En dash
            'â€¢': '•',  # Bullet
            'â„¢': '™',  # Trademark
            'Â': '',     # Common encoding artifact
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    def _remove_boilerplate(self, text: str) -> str:
        """Remove common boilerplate text"""
        boilerplate_patterns = [
            r'cookie policy.*?privacy policy',
            r'terms of service.*?conditions',
            r'all rights reserved',
            r'copyright \d{4}',
            r'click here to learn more',
            r'sign up for our newsletter',
            r'follow us on',
        ]
        
        for pattern in boilerplate_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
        
        return text
    
    def _truncate_content(self, text: str, max_length: int = 50000) -> str:
        """Truncate content to reasonable length while preserving structure"""
        if len(text) <= max_length:
            return text
        
        # Try to truncate at paragraph boundary
        paragraphs = text.split('\n\n')
        truncated = []
        current_length = 0
        
        for para in paragraphs:
            if current_length + len(para) <= max_length:
                truncated.append(para)
                current_length += len(para) + 2  # +2 for \n\n
            else:
                break
        
        result = '\n\n'.join(truncated)
        if len(result) < len(text):
            result += f"\n\n[Content truncated from {len(text)} to {len(result)} characters]"
        
        return result
    
    async def _calculate_quality_metrics(self, content: str, raw_evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate various quality metrics for the content"""
        notes = []
        
        # Basic text statistics
        word_count = len(content.split())
        sentence_count = len(re.findall(r'[.!?]+', content))
        paragraph_count = len([p for p in content.split('\n\n') if p.strip()])
        
        # Readability score (simplified)
        readability_score = self._calculate_readability(content, word_count, sentence_count)
        
        # Spam detection
        spam_score = self._calculate_spam_score(content)
        
        # Content structure assessment
        structure_score = self._assess_structure(content, paragraph_count)
        
        # Evidence type specific checks
        evidence_type = raw_evidence.get("evidence_type", "")
        if evidence_type == "dom_capture":
            if raw_evidence.get("truncated", False):
                notes.append("DOM content was truncated during capture")
            if raw_evidence.get("size_bytes", 0) > 100000:
                notes.append("Large DOM capture, potential performance impact")
        
        elif evidence_type == "youtube_transcript":
            if "transcript not available" in content.lower():
                notes.append("YouTube transcript not available")
            elif len(content) < 100:
                notes.append("Very short YouTube transcript")
        
        elif evidence_type == "serp_metadata":
            if len(content) < 50:
                notes.append("Very short SERP snippet")
        
        # Quality warnings
        if word_count < 10:
            notes.append("Very low word count")
        if spam_score > 0.7:
            notes.append("High spam likelihood detected")
        if readability_score < 0.3:
            notes.append("Low readability score")
        
        return {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "readability_score": readability_score,
            "spam_score": spam_score,
            "structure_score": structure_score,
            "notes": notes
        }
    
    def _calculate_readability(self, content: str, word_count: int, sentence_count: int) -> float:
        """Calculate simplified readability score (0.0 - 1.0)"""
        if word_count == 0 or sentence_count == 0:
            return 0.0
        
        # Average sentence length (words per sentence)
        avg_sentence_length = word_count / sentence_count
        
        # Average word length (characters per word)
        avg_word_length = len(content.replace(' ', '')) / word_count if word_count > 0 else 0
        
        # Normalize scores (ideal: sentence length 15-20, word length 4-6)
        sentence_score = max(0, 1 - abs(avg_sentence_length - 17.5) / 17.5)  # Centered at 17.5
        word_score = max(0, 1 - abs(avg_word_length - 5) / 5)  # Centered at 5
        
        # Combine scores
        return (sentence_score * 0.6 + word_score * 0.4)
    
    def _calculate_spam_score(self, content: str) -> float:
        """Calculate spam likelihood score (0.0 - 1.0)"""
        if not content:
            return 0.0
        
        content_lower = content.lower()
        spam_indicators = 0
        
        for pattern in self.spam_patterns:
            matches = re.findall(pattern, content_lower)
            spam_indicators += len(matches)
        
        # Normalize by content length
        word_count = len(content.split())
        if word_count == 0:
            return 0.0
        
        spam_density = spam_indicators / word_count
        
        # Apply sigmoid-like function to get 0-1 score
        return min(1.0, spam_density * 10)
    
    def _assess_structure(self, content: str, paragraph_count: int) -> float:
        """Assess content structure quality"""
        if not content:
            return 0.0
        
        lines = content.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        
        if len(non_empty_lines) == 0:
            return 0.0
        
        # Score based on paragraph structure and line length variation
        avg_line_length = sum(len(line) for line in non_empty_lines) / len(non_empty_lines)
        line_length_variance = sum(abs(len(line) - avg_line_length) for line in non_empty_lines) / len(non_empty_lines)
        
        # Good structure: moderate paragraph count, reasonable line length variation
        paragraph_score = min(1.0, paragraph_count / 10)  # Cap at 10 paragraphs
        structure_variance = max(0, 1 - (line_length_variance / 100))  # Normalize variance
        
        return (paragraph_score * 0.4 + structure_variance * 0.6)
    
    async def _enrich_content(self, content: str, raw_evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Extract key phrases, entities, and topics from content"""
        key_phrases = self._extract_key_phrases(content)
        entities = self._extract_entities(content)
        topics = self._infer_topics(content, raw_evidence)
        
        return {
            "key_phrases": key_phrases,
            "entities": entities,
            "topics": topics
        }
    
    def _extract_key_phrases(self, content: str, max_phrases: int = 10) -> List[str]:
        """Extract key phrases using simple frequency and position analysis"""
        if not content:
            return []
        
        # Simple approach: take nouns and noun phrases
        words = re.findall(r'\b[a-zA-Z]{3,}\b', content.lower())
        word_freq = {}
        
        for word in words:
            if len(word) > 2:  # Ignore very short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and take top phrases
        sorted_phrases = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [phrase for phrase, freq in sorted_phrases[:max_phrases]]
    
    def _extract_entities(self, content: str) -> List[str]:
        """Extract named entities using pattern matching"""
        entities = []
        
        for entity_type, pattern in self.entity_patterns.items():
            matches = re.findall(pattern, content)
            entities.extend(matches)
        
        return list(set(entities))  # Remove duplicates
    
    def _infer_topics(self, content: str, raw_evidence: Dict[str, Any]) -> List[str]:
        """Infer topics from content and metadata"""
        topics = []
        
        # Add evidence type as topic, normalizing Enums to primitives
        evidence_type = raw_evidence.get("evidence_type", "")
        if isinstance(evidence_type, Enum):
            evidence_type = evidence_type.value
        elif evidence_type is not None:
            evidence_type = str(evidence_type)

        if evidence_type:
            topics.append(evidence_type)
        
        # Simple topic inference from common patterns
        content_lower = content.lower()
        
        topic_patterns = {
            "technology": r'\b(?:ai|machine learning|programming|software|hardware|cloud)\b',
            "business": r'\b(?:startup|company|enterprise|market|revenue|profit)\b',
            "science": r'\b(?:research|study|experiment|scientific|data analysis)\b',
            "education": r'\b(?:learning|teaching|course|university|student)\b',
            "health": r'\b(?:medical|healthcare|medicine|treatment|patient)\b'
        }
        
        for topic, pattern in topic_patterns.items():
            if re.search(pattern, content_lower):
                topics.append(topic)
        
        return list(set(topics))
    
    def _calculate_content_score(self, quality_metrics: Dict[str, Any], enrichment_data: Dict[str, Any]) -> float:
        """Calculate overall content quality score (0.0 - 1.0)"""
        weights = {
            "readability_score": 0.3,
            "spam_score": 0.2,  # Negative weight
            "structure_score": 0.2,
            "enrichment_density": 0.3
        }
        
        # Calculate enrichment density
        word_count = quality_metrics["word_count"]
        if word_count == 0:
            enrichment_density = 0.0
        else:
            total_enrichment = (len(enrichment_data["key_phrases"]) + 
                              len(enrichment_data["entities"]) + 
                              len(enrichment_data["topics"]))
            enrichment_density = min(1.0, total_enrichment / (word_count / 100))  # Normalize per 100 words
        
        # Calculate weighted score
        base_score = (quality_metrics["readability_score"] * weights["readability_score"] +
                     (1 - quality_metrics["spam_score"]) * weights["spam_score"] +  # Invert spam score
                     quality_metrics["structure_score"] * weights["structure_score"] +
                     enrichment_density * weights["enrichment_density"])
        
        # Apply word count penalty for very short content
        if quality_metrics["word_count"] < 50:
            base_score *= 0.7
        elif quality_metrics["word_count"] < 100:
            base_score *= 0.9
        
        return max(0.0, min(1.0, base_score))
    
    def _assess_content_quality(self, content_score: float) -> ContentQuality:
        """Convert numeric score to quality enum"""
        if content_score >= self.quality_thresholds["excellent"]:
            return ContentQuality.EXCELLENT
        elif content_score >= self.quality_thresholds["good"]:
            return ContentQuality.GOOD
        elif content_score >= self.quality_thresholds["fair"]:
            return ContentQuality.FAIR
        elif content_score >= self.quality_thresholds["poor"]:
            return ContentQuality.POOR
        else:
            return ContentQuality.INVALID
    
    def _determine_normalized_type(self, raw_evidence: Dict[str, Any]) -> str:
        """Determine normalized evidence type category"""
        evidence_type = raw_evidence.get("evidence_type", "")
        
        type_mapping = {
            "dom_capture": "web_content",
            "vision_analysis": "visual_analysis", 
            "serp_metadata": "search_result",
            "youtube_transcript": "video_content",
            "youtube_search_result": "video_search_result",
            "tool_output": "execution_result",
            "browser_action": "interaction_log",
            "performance_report": "performance_metrics",
            "security_report": "security_findings"
        }
        
        return type_mapping.get(evidence_type, "unknown")
    
    def _normalize_title(self, title: str) -> str:
        """Normalize and clean title"""
        if not title:
            return "Untitled"
        
        # Remove extra whitespace and truncate
        title = re.sub(r'\s+', ' ', title).strip()
        if len(title) > 200:
            title = title[:197] + "..."
        
        return title
    
    def _normalize_summary(self, original_summary: str, content: str) -> str:
        """Normalize summary, generating one if missing"""
        if original_summary and len(original_summary) > 10:
            return original_summary[:500]  # Truncate long summaries
        
        # Generate simple summary from content
        if len(content) > 100:
            return content[:497] + "..."
        else:
            return content
    
    def _extract_author(self, raw_evidence: Dict[str, Any]) -> Optional[str]:
        """Extract author information from evidence"""
        # Check tool metadata first
        tool_metadata = raw_evidence.get("tool_metadata", {})
        
        if "author" in tool_metadata:
            return tool_metadata["author"]
        elif "channel" in tool_metadata:  # YouTube
            return tool_metadata["channel"]
        
        return None
    
    def _extract_published_date(self, raw_evidence: Dict[str, Any]) -> Optional[str]:
        """Extract published date from evidence"""
        tool_metadata = raw_evidence.get("tool_metadata", {})
        
        # Check various date fields
        for date_field in ["published_date", "date", "captured_at", "created_at"]:
            if date_field in tool_metadata:
                return tool_metadata[date_field]
        
        return None
    
    def _calculate_compression_ratio(self, raw_evidence: Dict[str, Any], cleaned_content: str) -> float:
        """Calculate compression ratio from original to normalized content"""
        original_size = raw_evidence.get("size_bytes", 0)
        if original_size == 0:
            return 1.0
        
        normalized_size = len(cleaned_content)
        return normalized_size / original_size
    
    def _detect_language(self, content: str) -> str:
        """Simple language detection (basic English check)"""
        if not content:
            return "unknown"
        
        # Simple English character ratio check
        english_chars = re.findall(r'[a-zA-Z]', content)
        total_chars = len(re.findall(r'[a-zA-Z0-9]', content))
        
        if total_chars == 0:
            return "unknown"
        
        english_ratio = len(english_chars) / total_chars
        
        if english_ratio > 0.8:
            return "en"
        else:
            return "multilingual"
    async def _create_error_normalized_evidence(self, raw_evidence: Dict[str, Any], error: str) -> NormalizedEvidence:
        """Create a normalized evidence instance for error cases"""
        return NormalizedEvidence(
            evidence_id=raw_evidence.get("evidence_id", "error"),
            original_evidence_type=str(raw_evidence.get("evidence_type", "unknown")),
            normalized_type="error",
            title="Normalization Error",
            summary=f"Failed to normalize evidence: {error}",
            content=str(raw_evidence)[:500],
            content_quality=ContentQuality.INVALID,
            content_score=0.0,
            source_url=raw_evidence.get("source_url", ""),
            domain=raw_evidence.get("domain", ""),
            author=None,
            published_date=None,
            original_size_bytes=len(str(raw_evidence)),
            normalized_size_bytes=len(str(raw_evidence)[:500]),
            compression_ratio=1.0,
            language="unknown",
            encoding="utf-8",
            word_count=0,
            sentence_count=0,
            paragraph_count=0,
            readability_score=0.0,
            spam_score=0.0,
            key_phrases=[],
            entities=[],
            topics=[],
            normalized_at=datetime.now(),
            processing_duration_ms=0,
            normalization_notes=[error]
        )

    def _extract_published_date(self, raw_evidence: Dict[str, Any]) -> Optional[datetime]:
        """Extract published date from evidence"""
        candidates = []

        # Check top-level fields
        for key in ["published_date", "date", "captured_at", "created_at"]:
            value = raw_evidence.get(key)
            if value:
                candidates.append(value)

        # Check tool metadata as fallback
        tool_metadata = raw_evidence.get("tool_metadata", {}) or {}
        for key in ["published_date", "date", "captured_at", "created_at"]:
            value = tool_metadata.get(key)
            if value:
                candidates.append(value)

        for value in candidates:
            parsed = self._parse_iso_datetime(value)
            if parsed:
                return parsed

        return None

    @staticmethod
    def _parse_iso_datetime(value: Any) -> Optional[datetime]:
        """Parse ISO 8601 formatted datetime strings into datetime objects."""
        if isinstance(value, datetime):
            return value
        if not isinstance(value, str):
            return None

        tried_variants = [value, value.replace("Z", "+00:00")] if value.endswith("Z") else [value]

        for variant in tried_variants:
            try:
                return datetime.fromisoformat(variant)
            except ValueError:
                continue

        # Try parsing date-only strings
        try:
            return datetime.fromisoformat(f"{value}T00:00:00")
        except ValueError:
            return None

# ... (rest of the code remains the same)

def get_evidence_normalizer() -> EvidenceNormalizer:
    """Get or create the global evidence normalizer instance"""
    global _normalizer
    if _normalizer is None:
        _normalizer = EvidenceNormalizer()
    return _normalizer


async def initialize_evidence_normalizer():
    """Initialize the evidence normalization system"""
    logger.info("🔧 Evidence normalizer system initialized")
    return get_evidence_normalizer()