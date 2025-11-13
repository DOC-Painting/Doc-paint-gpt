"""
Report Generator - Manus-Style Research & Action Loop (Pillar 1)
Generates structured research reports with Timeline/Responsibility/Skill/Narrative format:
1. Timeline, 2. Responsibility, 3. Skill, 4. Narrative
"""

import re
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from app.logger import logger
from app.evidence_collector import EvidenceCollector, get_evidence_collector
from app.evidence_normalizer import NormalizedEvidence, ContentQuality, get_evidence_normalizer
from app.evidence_store import EvidenceStore, get_evidence_store
from app.citation_engine import CitationEngine, get_citation_engine
from app.synthesis_guard import SynthesisGuard, get_synthesis_guard


class ReportSection(Enum):
    """Timeline/Responsibility/Skill/Narrative report structure"""
    TIMELINE = "timeline"
    RESPONSIBILITY = "responsibility"
    SKILL = "skill"
    NARRATIVE = "narrative"


class ReportFormat(Enum):
    """Supported report formats"""
    MARKDOWN = "markdown"
    HTML = "html"
    PLAIN_TEXT = "plain_text"
    JSON = "json"


@dataclass
class ReportSectionData:
    """Data for a single report section"""
    section_type: ReportSection
    title: str
    content: str
    word_count: int
    evidence_citations: List[str]
    quality_score: float
    completeness_score: float


@dataclass
class GeneratedReport:
    """Complete generated report"""
    report_id: str
    session_id: str
    title: str
    generated_at: str
    format: ReportFormat
    sections: Dict[ReportSection, ReportSectionData]
    metadata: Dict[str, Any]
    overall_confidence: float
    evidence_coverage: float
    citation_count: int


class ReportGenerator:
    """
    Generates structured research reports with four-section format.
    Integrates evidence analysis, citation resolution, and confidence scoring.
    """
    
    def __init__(self):
        self.evidence_collector = get_evidence_collector()
        self.evidence_normalizer = get_evidence_normalizer()
        self.evidence_store = get_evidence_store()
        self.citation_engine = get_citation_engine()
        self.synthesis_guard = get_synthesis_guard()
        
        # Report templates
        self.section_templates = {
            ReportSection.TIMELINE: {
                "title": "Timeline",
                "prompt": "Provide a chronological timeline of key events, developments, and milestones discovered during the research.",
                "min_words": 150,
                "max_words": 500
            },
            ReportSection.RESPONSIBILITY: {
                "title": "Responsibility",
                "prompt": "Analyze the roles, responsibilities, and accountability structures identified in the research evidence.",
                "min_words": 200,
                "max_words": 600
            },
            ReportSection.SKILL: {
                "title": "Skill",
                "prompt": "Evaluate the skills, competencies, and expertise requirements revealed by the research evidence.",
                "min_words": 180,
                "max_words": 550
            },
            ReportSection.NARRATIVE: {
                "title": "Narrative",
                "prompt": "Construct a coherent narrative that synthesizes the key findings and tells the complete story discovered through research.",
                "min_words": 250,
                "max_words": 700
            }
        }
        
        logger.info("📋 Report Generator initialized")
    
    async def generate_report(self, session_id: str, synthesis_text: str, format_type: ReportFormat = ReportFormat.MARKDOWN) -> GeneratedReport:
        """
        Generate a complete research report from synthesis text and session evidence.
        """
        try:
            # Validate synthesis readiness
            synthesis_check = await self.synthesis_guard.check_synthesis_readiness(session_id, synthesis_text)
            if synthesis_check.status.value != "ready":
                logger.warning(f"⚠️ Generating report despite synthesis guard status: {synthesis_check.status.value}")
            
            # Extract and validate citations
            citation_validation = await self.citation_engine.validate_citation_coverage(synthesis_text, session_id)
            
            # Parse synthesis text into sections
            sections = await self._parse_synthesis_into_sections(synthesis_text, session_id)
            
            # Generate report metadata
            metadata = await self._generate_report_metadata(session_id, citation_validation, synthesis_check)
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(sections, citation_validation, synthesis_check)
            
            # Create report object
            report = GeneratedReport(
                report_id=f"report_{session_id}_{int(datetime.now().timestamp())}",
                session_id=session_id,
                title=await self._generate_report_title(session_id, synthesis_text),
                generated_at=datetime.now().isoformat(),
                format=format_type,
                sections=sections,
                metadata=metadata,
                overall_confidence=overall_confidence,
                evidence_coverage=citation_validation.get("coverage_ratio", 0.0),
                citation_count=citation_validation.get("citation_count", 0)
            )
            
            logger.info(f"📋 Generated report {report.report_id} with {len(sections)} sections")
            return report
            
        except Exception as e:
            logger.error(f"❌ Failed to generate report for session {session_id}: {e}")
            raise
    
    async def _parse_synthesis_into_sections(self, synthesis_text: str, session_id: str) -> Dict[ReportSection, ReportSectionData]:
        """Parse synthesis text into the four standard sections"""
        sections = {}
        
        # Try to extract existing sections from synthesis text
        extracted_sections = self._extract_existing_sections(synthesis_text)
        
        # Generate missing sections or enhance existing ones
        for section_type, template in self.section_templates.items():
            if section_type in extracted_sections:
                # Use existing section content
                section_content = extracted_sections[section_type]
            else:
                # Generate section content based on evidence
                section_content = await self._generate_section_content(section_type, session_id, synthesis_text)
            
            # Analyze section content
            citations = await self.citation_engine.extract_citations(section_content, session_id)
            citation_ids = [citation.evidence_id for citation in citations if citation.resolved]
            
            section_data = ReportSectionData(
                section_type=section_type,
                title=template["title"],
                content=section_content,
                word_count=len(section_content.split()),
                evidence_citations=citation_ids,
                quality_score=self._assess_section_quality(section_content, citation_ids),
                completeness_score=self._assess_section_completeness(section_content, template)
            )
            
            sections[section_type] = section_data
        
        return sections
    
    def _extract_existing_sections(self, synthesis_text: str) -> Dict[ReportSection, str]:
        """Extract existing sections from synthesis text using pattern matching"""
        sections = {}
        
        # Common section heading patterns for new format
        section_patterns = {
            ReportSection.TIMELINE: [
                r'(?:timeline|chronology|key events|milestones|developments)[:\s]*\n*(.*?)(?=\n#|\n##|\n###|\n####|\n#####|\n######|\n*[A-Z][^a-z]|\Z)',
                r'(?i)(?:timeline|chronology)[\s\S]*?(?=\n\s*\n|\Z)'
            ],
            ReportSection.RESPONSIBILITY: [
                r'(?:responsibility|roles?|accountability|duties|responsibilities)[:\s]*\n*(.*?)(?=\n#|\n##|\n###|\n####|\n#####|\n######|\n*[A-Z][^a-z]|\Z)',
                r'(?i)(?:responsibility|roles?)[\s\S]*?(?=\n\s*\n|\Z)'
            ],
            ReportSection.SKILL: [
                r'(?:skill|competencies?|expertise|capabilities|abilities)[:\s]*\n*(.*?)(?=\n#|\n##|\n###|\n####|\n#####|\n######|\n*[A-Z][^a-z]|\Z)',
                r'(?i)(?:skill|competencies?)[\s\S]*?(?=\n\s*\n|\Z)'
            ],
            ReportSection.NARRATIVE: [
                r'(?:narrative|story|synthesis|overall picture|complete story)[:\s]*\n*(.*?)(?=\n#|\n##|\n###|\n####|\n#####|\n######|\n*[A-Z][^a-z]|\Z)',
                r'(?i)(?:narrative|story)[\s\S]*?(?=\n\s*\n|\Z)'
            ]
        }
        
        for section_type, patterns in section_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, synthesis_text, re.IGNORECASE | re.DOTALL)
                if match:
                    section_content = match.group(1) if match.groups() else match.group(0)
                    sections[section_type] = section_content.strip()
                    break
        
        return sections
    
    async def _generate_section_content(self, section_type: ReportSection, session_id: str, context_text: str = "") -> str:
        """Generate content for a missing section based on evidence"""
        # Get session evidence
        session_evidence = self.evidence_collector.get_session_evidence(session_id)
        evidence_summary = self.evidence_collector.get_evidence_summary(session_id)
        
        template = self.section_templates[section_type]
        
        if section_type == ReportSection.TIMELINE:
            return await self._generate_timeline(session_evidence, evidence_summary, context_text)
        elif section_type == ReportSection.RESPONSIBILITY:
            return await self._generate_responsibility(session_evidence, evidence_summary)
        elif section_type == ReportSection.SKILL:
            return await self._generate_skill(session_evidence, evidence_summary)
        elif section_type == ReportSection.NARRATIVE:
            return await self._generate_narrative(session_evidence, evidence_summary)
        else:
            return f"Section content for {template['title']} could not be automatically generated."
    
    async def _generate_timeline(self, session_evidence: List[Any], evidence_summary: Dict[str, Any], context_text: str) -> str:
        """Generate timeline section"""
        if not session_evidence:
            return "No evidence available for timeline analysis."
        
        # Extract chronological information from evidence
        chronological_events = self._extract_chronological_events(session_evidence)
        
        # Calculate evidence statistics
        total_evidence = evidence_summary["total_evidence"]
        domain_count = evidence_summary["distinct_domains"]
        
        timeline = f"""Based on analysis of {total_evidence} evidence sources from {domain_count} distinct domains, the following timeline of key events and developments emerges:

## Chronological Timeline
"""
        
        # Add chronological events
        if chronological_events:
            for i, event in enumerate(chronological_events[:5], 1):
                timeline += f"{i}. {event}\n"
        else:
            timeline += "No specific chronological events were identified in the available evidence.\n"
        
        # Add temporal patterns
        temporal_patterns = self._identify_temporal_patterns(session_evidence)
        if temporal_patterns:
            timeline += "\n## Temporal Patterns\n"
            for pattern in temporal_patterns[:3]:
                timeline += f"- {pattern}\n"
        
        timeline += "\n*Note: This timeline represents the key developments and milestones identified through research.*"
        
        return timeline
    
    async def _generate_responsibility(self, session_evidence: List[Any], evidence_summary: Dict[str, Any]) -> str:
        """Generate responsibility section"""
        if not session_evidence:
            return "No evidence available for responsibility analysis."
        
        responsibility = "## Responsibility Analysis\n\n"
        
        # Extract roles and responsibilities from evidence
        roles_responsibilities = self._extract_roles_responsibilities(session_evidence)
        accountability_structures = self._identify_accountability_structures(session_evidence)
        
        if roles_responsibilities:
            responsibility += "### Key Roles and Responsibilities\n"
            for role, description in list(roles_responsibilities.items())[:4]:
                responsibility += f"- **{role}**: {description}\n"
            responsibility += "\n"
        
        if accountability_structures:
            responsibility += "### Accountability Structures\n"
            for structure in accountability_structures[:3]:
                responsibility += f"- {structure}\n"
            responsibility += "\n"
        
        # Identify responsibility gaps
        responsibility_gaps = self._identify_responsibility_gaps(session_evidence)
        if responsibility_gaps:
            responsibility += "### Identified Responsibility Gaps\n"
            for gap in responsibility_gaps[:2]:
                responsibility += f"- {gap}\n"
        
        return responsibility
    
    async def _generate_skill(self, session_evidence: List[Any], evidence_summary: Dict[str, Any]) -> str:
        """Generate skill section"""
        if not session_evidence:
            return "No evidence available for skill analysis."
        
        skill = "## Skill and Competency Analysis\n\n"
        
        # Extract skills and competencies from evidence
        skills_competencies = self._extract_skills_competencies(session_evidence)
        expertise_requirements = self._identify_expertise_requirements(session_evidence)
        capability_gaps = self._identify_capability_gaps(session_evidence)
        
        if skills_competencies:
            skill += "### Key Skills and Competencies\n"
            for skill_category, competencies in list(skills_competencies.items())[:3]:
                skill += f"- **{skill_category}**: {', '.join(competencies[:3])}\n"
            skill += "\n"
        
        if expertise_requirements:
            skill += "### Expertise Requirements\n"
            for requirement in expertise_requirements[:3]:
                skill += f"- {requirement}\n"
            skill += "\n"
        
        if capability_gaps:
            skill += "### Identified Capability Gaps\n"
            for gap in capability_gaps[:2]:
                skill += f"- {gap}\n"
        
        return skill
    
    async def _generate_narrative(self, session_evidence: List[Any], evidence_summary: Dict[str, Any]) -> str:
        """Generate narrative section"""
        if not session_evidence:
            return "No evidence available for narrative synthesis."
        
        narrative = "## Research Narrative\n\n"
        
        # Construct coherent narrative from evidence
        key_story_elements = self._extract_story_elements(session_evidence)
        narrative_arc = self._construct_narrative_arc(session_evidence)
        key_insights = self._extract_narrative_insights(session_evidence)
        
        if narrative_arc:
            narrative += "### Story Arc\n"
            for element in narrative_arc:
                narrative += f"- {element}\n"
            narrative += "\n"
        
        if key_story_elements:
            narrative += "### Key Story Elements\n"
            for element in key_story_elements[:4]:
                narrative += f"- {element}\n"
            narrative += "\n"
        
        if key_insights:
            narrative += "### Key Insights\n"
            for insight in key_insights[:3]:
                narrative += f"- {insight}\n"
        
        narrative += "\n*This narrative synthesizes the complete story discovered through comprehensive research.*"
        
        return narrative
    
    def _extract_chronological_events(self, session_evidence: List[Any]) -> List[str]:
        """Extract chronological events from evidence"""
        events = []
        
        # Extract events from evidence titles and summaries
        for evidence in session_evidence:
            if hasattr(evidence, 'title') and evidence.title:
                title = evidence.title
                # Look for temporal indicators
                temporal_indicators = ['202', '2023', '2024', '2025', 'recent', 'new', 'announced', 'launched', 'released']
                if any(indicator in title.lower() for indicator in temporal_indicators):
                    events.append(title)
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary
                # Extract first sentence as potential event
                first_sentence = summary.split('.')[0]
                if len(first_sentence.split()) <= 15 and len(first_sentence) > 20:
                    events.append(first_sentence)
        
        return list(set(events))[:8]  # Deduplicate and limit
    
    def _identify_temporal_patterns(self, session_evidence: List[Any]) -> List[str]:
        """Identify temporal patterns in evidence"""
        patterns = []
        
        # Analyze evidence by recency and frequency
        recent_count = 0
        historical_count = 0
        
        for evidence in session_evidence:
            if hasattr(evidence, 'captured_at'):
                # Simple recency analysis
                recent_count += 1
            else:
                historical_count += 1
        
        if recent_count > historical_count:
            patterns.append("Recent developments dominate the evidence")
        elif historical_count > recent_count:
            patterns.append("Historical context provides foundation")
        
        # Check for development phases
        development_terms = ['phase', 'stage', 'iteration', 'version', 'release']
        phase_count = 0
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                if any(term in summary for term in development_terms):
                    phase_count += 1
        
        if phase_count >= 2:
            patterns.append("Multiple development phases identified")
        
        return patterns
    
    def _extract_roles_responsibilities(self, session_evidence: List[Any]) -> Dict[str, str]:
        """Extract roles and responsibilities from evidence"""
        roles = {}
        
        # Common role patterns
        role_patterns = {
            'developer': ['developer', 'programmer', 'engineer', 'coder'],
            'manager': ['manager', 'lead', 'director', 'supervisor'],
            'designer': ['designer', 'ux', 'ui', 'creative'],
            'analyst': ['analyst', 'researcher', 'investigator'],
            'administrator': ['administrator', 'admin', 'coordinator']
        }
        
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                for role, keywords in role_patterns.items():
                    if any(keyword in summary for keyword in keywords):
                        if role not in roles:
                            roles[role] = f"Responsibilities include {', '.join(keywords[:2])}"
        
        return roles
    
    def _identify_accountability_structures(self, session_evidence: List[Any]) -> List[str]:
        """Identify accountability structures from evidence"""
        structures = []
        
        accountability_terms = ['responsible', 'accountable', 'oversight', 'authority', 'decision']
        
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                if any(term in summary for term in accountability_terms):
                    # Extract accountability context
                    sentences = summary.split('.')
                    for sentence in sentences:
                        if any(term in sentence for term in accountability_terms):
                            structures.append(sentence.strip())
                            break
        
        return list(set(structures))[:4]
    
    def _identify_responsibility_gaps(self, session_evidence: List[Any]) -> List[str]:
        """Identify responsibility gaps from evidence"""
        gaps = []
        
        # Check for role coverage
        roles_found = set()
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                if 'developer' in summary:
                    roles_found.add('developer')
                if 'manager' in summary:
                    roles_found.add('manager')
                if 'designer' in summary:
                    roles_found.add('designer')
        
        expected_roles = {'developer', 'manager', 'designer'}
        missing_roles = expected_roles - roles_found
        
        for role in missing_roles:
            gaps.append(f"Limited information about {role} responsibilities")
        
        return gaps
    
    def _extract_skills_competencies(self, session_evidence: List[Any]) -> Dict[str, List[str]]:
        """Extract skills and competencies from evidence"""
        skills = {}
        
        # Skill categories
        skill_categories = {
            'technical': ['python', 'javascript', 'java', 'sql', 'api', 'database'],
            'design': ['design', 'ux', 'ui', 'creative', 'visual'],
            'management': ['manage', 'lead', 'coordinate', 'organize'],
            'analytical': ['analyze', 'research', 'investigate', 'evaluate']
        }
        
        for category, keywords in skill_categories.items():
            category_skills = []
            for evidence in session_evidence:
                if hasattr(evidence, 'summary') and evidence.summary:
                    summary = evidence.summary.lower()
                    for keyword in keywords:
                        if keyword in summary and keyword not in category_skills:
                            category_skills.append(keyword)
            if category_skills:
                skills[category] = category_skills
        
        return skills
    
    def _identify_expertise_requirements(self, session_evidence: List[Any]) -> List[str]:
        """Identify expertise requirements from evidence"""
        requirements = []
        
        expertise_terms = ['expert', 'senior', 'advanced', 'specialist', 'experienced']
        
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                if any(term in summary for term in expertise_terms):
                    # Extract requirement context
                    sentences = summary.split('.')
                    for sentence in sentences:
                        if any(term in sentence for term in expertise_terms):
                            requirements.append(sentence.strip())
                            break
        
        return list(set(requirements))[:3]
    
    def _identify_capability_gaps(self, session_evidence: List[Any]) -> List[str]:
        """Identify capability gaps from evidence"""
        gaps = []
        
        # Check for skill coverage
        skill_categories_found = set()
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary.lower()
                if any(term in summary for term in ['python', 'javascript', 'java']):
                    skill_categories_found.add('technical')
                if any(term in summary for term in ['design', 'ux', 'ui']):
                    skill_categories_found.add('design')
                if any(term in summary for term in ['manage', 'lead', 'coordinate']):
                    skill_categories_found.add('management')
        
        expected_categories = {'technical', 'management'}
        missing_categories = expected_categories - skill_categories_found
        
        for category in missing_categories:
            gaps.append(f"Limited information about {category} capabilities")
        
        return gaps
    
    def _extract_story_elements(self, session_evidence: List[Any]) -> List[str]:
        """Extract story elements from evidence"""
        elements = []
        
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary
                # Extract key sentences as story elements
                sentences = summary.split('.')
                for sentence in sentences[:2]:  # First two sentences
                    if len(sentence.strip()) > 20 and len(sentence.strip()) < 100:
                        elements.append(sentence.strip())
        
        return list(set(elements))[:6]
    
    def _construct_narrative_arc(self, session_evidence: List[Any]) -> List[str]:
        """Construct narrative arc from evidence"""
        arc = []
        
        # Basic narrative structure
        arc_elements = [
            "Initial context and background",
            "Key developments and events",
            "Challenges and obstacles encountered",
            "Resolution and outcomes",
            "Current status and future implications"
        ]
        
        # Check which elements are supported by evidence
        for element in arc_elements:
            supporting_evidence = 0
            for evidence in session_evidence:
                if hasattr(evidence, 'summary') and evidence.summary:
                    summary = evidence.summary.lower()
                    # Simple keyword matching for narrative elements
                    if 'background' in element.lower() and any(term in summary for term in ['background', 'context', 'history']):
                        supporting_evidence += 1
                    elif 'development' in element.lower() and any(term in summary for term in ['development', 'event', 'milestone']):
                        supporting_evidence += 1
                    elif 'challenge' in element.lower() and any(term in summary for term in ['challenge', 'obstacle', 'problem']):
                        supporting_evidence += 1
                    elif 'resolution' in element.lower() and any(term in summary for term in ['resolution', 'outcome', 'result']):
                        supporting_evidence += 1
                    elif 'future' in element.lower() and any(term in summary for term in ['future', 'implication', 'next']):
                        supporting_evidence += 1
            
            if supporting_evidence >= 1:
                arc.append(element)
        
        return arc
    
    def _extract_narrative_insights(self, session_evidence: List[Any]) -> List[str]:
        """Extract narrative insights from evidence"""
        insights = []
        
        for evidence in session_evidence:
            if hasattr(evidence, 'summary') and evidence.summary:
                summary = evidence.summary
                # Look for insight indicators
                insight_indicators = ['reveals', 'shows', 'demonstrates', 'indicates', 'suggests']
                sentences = summary.split('.')
                for sentence in sentences:
                    if any(indicator in sentence.lower() for indicator in insight_indicators):
                        insights.append(sentence.strip())
                        break
        
        return list(set(insights))[:4]
    
    def _get_quality_breakdown(self, session_evidence: List[Any]) -> Dict[str, int]:
        """Break down evidence by quality level"""
        breakdown = {quality.value: 0 for quality in ContentQuality}
        
        for evidence in session_evidence:
            if hasattr(evidence, 'content_quality'):
                quality_value = evidence.content_quality.value
                breakdown[quality_value] = breakdown.get(quality_value, 0) + 1
        
        return breakdown
    
    def _assess_section_quality(self, section_content: str, citation_ids: List[str]) -> float:
        """Assess the quality of a report section"""
        if not section_content:
            return 0.0
        
        quality_factors = []
        
        # Word count factor
        word_count = len(section_content.split())
        if word_count >= 200:
            quality_factors.append(1.0)
        elif word_count >= 100:
            quality_factors.append(0.7)
        elif word_count >= 50:
            quality_factors.append(0.4)
        else:
            quality_factors.append(0.2)
        
        # Citation factor
        if citation_ids:
            citation_factor = min(1.0, len(citation_ids) / 3.0)  # Cap at 3 citations
            quality_factors.append(citation_factor)
        else:
            quality_factors.append(0.2)
        
        # Structure factor (presence of headings, lists, etc.)
        if re.search(r'#+\s+', section_content):  # Markdown headings
            quality_factors.append(0.8)
        elif re.search(r'\n\s*[-*]\s+', section_content):  # Lists
            quality_factors.append(0.6)
        else:
            quality_factors.append(0.4)
        
        return sum(quality_factors) / len(quality_factors)
    
    def _assess_section_completeness(self, section_content: str, template: Dict[str, Any]) -> float:
        """Assess how complete a section is compared to its template"""
        word_count = len(section_content.split())
        min_words = template.get("min_words", 50)
        max_words = template.get("max_words", 500)
        
        if word_count >= min_words:
            return 1.0
        elif word_count >= min_words * 0.7:
            return 0.7
        elif word_count >= min_words * 0.4:
            return 0.4
        else:
            return 0.2
    
    def _calculate_overall_confidence(self, sections: Dict[ReportSection, ReportSectionData], 
                                   citation_validation: Dict[str, Any], 
                                   synthesis_check: Any) -> float:
        """Calculate overall confidence score for the report"""
        confidence_factors = []
        
        # Section quality factor
        section_qualities = [section.quality_score for section in sections.values()]
        if section_qualities:
            confidence_factors.append(sum(section_qualities) / len(section_qualities))
        
        # Evidence coverage factor
        coverage_ratio = citation_validation.get("coverage_ratio", 0.0)
        confidence_factors.append(coverage_ratio)
        
        # Section completeness factor
        section_completeness = [section.completeness_score for section in sections.values()]
        if section_completeness:
            confidence_factors.append(sum(section_completeness) / len(section_completeness))
        
        # Citation count factor
        citation_count = citation_validation.get("citation_count", 0)
        citation_factor = min(1.0, citation_count / 5.0)  # Cap at 5 citations
        confidence_factors.append(citation_factor)
        
        return sum(confidence_factors) / len(confidence_factors)
    
    async def _generate_report_title(self, session_id: str, synthesis_text: str) -> str:
        """Generate an appropriate title for the report"""
        # Extract potential title from synthesis text
        first_line = synthesis_text.split('\n')[0].strip()
        if len(first_line) <= 100 and not first_line.startswith('#') and len(first_line.split()) >= 3:
            return first_line
        
        # Fallback: generate title from evidence
        session_evidence = self.evidence_collector.get_session_evidence(session_id)
        if session_evidence:
            domains = set()
            for evidence in session_evidence:
                if hasattr(evidence, 'domain'):
                    domains.add(evidence.domain)
            
            domain_list = list(domains)[:2]
            if domain_list:
                return f"Research Analysis: {', '.join(domain_list)}"
        
        return f"Research Report - Session {session_id}"
    
    async def _generate_report_metadata(self, session_id: str, citation_validation: Dict[str, Any], 
                                      synthesis_check: Any) -> Dict[str, Any]:
        """Generate comprehensive report metadata"""
        evidence_summary = self.evidence_collector.get_evidence_summary(session_id)
        session_evidence = self.evidence_collector.get_session_evidence(session_id)
        
        return {
            "evidence_statistics": evidence_summary,
            "citation_validation": citation_validation,
            "synthesis_check": asdict(synthesis_check) if hasattr(synthesis_check, '__dict__') else synthesis_check,
            "quality_breakdown": self._get_quality_breakdown(session_evidence),
            "domain_distribution": evidence_summary.get("domain_list", []),
            "generation_parameters": {
                "timestamp": datetime.now().isoformat(),
                "session_id": session_id
            }
        }
    
    async def format_report(self, report: GeneratedReport, format_type: ReportFormat = None) -> str:
        """Format the report in the specified output format"""
        format_type = format_type or report.format
        
        if format_type == ReportFormat.MARKDOWN:
            return self._format_markdown(report)
        elif format_type == ReportFormat.HTML:
            return self._format_html(report)
        elif format_type == ReportFormat.PLAIN_TEXT:
            return self._format_plain_text(report)
        elif format_type == ReportFormat.JSON:
            return self._format_json(report)
        else:
            return self._format_markdown(report)
    
    def _format_markdown(self, report: GeneratedReport) -> str:
        """Format report as Markdown"""
        md = f"# {report.title}\n\n"
        md += f"*Generated: {report.generated_at}*  \n"
        md += f"*Overall Confidence: {report.overall_confidence:.0%}*  \n"
        md += f"*Evidence Coverage: {report.evidence_coverage:.0%}*  \n\n"
        
        # Add each section
        for section_type in ReportSection:
            if section_type in report.sections:
                section = report.sections[section_type]
                md += f"## {section.title}\n\n"
                md += f"{section.content}\n\n"
                
                # Add section metadata
                md += f"*Section Quality: {section.quality_score:.0%}*  \n"
                md += f"*Citations: {len(section.evidence_citations)}*  \n\n"
        
        return md
    
    def _format_html(self, report: GeneratedReport) -> str:
        """Format report as HTML"""
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>{report.title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 40px; }}
        h1 {{ color: #333; border-bottom: 2px solid #333; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .metadata {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
        .confidence {{ font-weight: bold; color: #2c5aa0; }}
    </style>
</head>
<body>
    <h1>{report.title}</h1>
    
    <div class="metadata">
        <p><strong>Generated:</strong> {report.generated_at}</p>
        <p><strong>Overall Confidence:</strong> <span class="confidence">{report.overall_confidence:.0%}</span></p>
        <p><strong>Evidence Coverage:</strong> {report.evidence_coverage:.0%}</p>
        <p><strong>Total Citations:</strong> {report.citation_count}</p>
    </div>
"""
        
        # Add each section
        for section_type in ReportSection:
            if section_type in report.sections:
                section = report.sections[section_type]
                html += f"""
    <h2>{section.title}</h2>
    <div>{section.content.replace(chr(10), '<br>')}</div>
    <p><em>Section Quality: {section.quality_score:.0%} | Citations: {len(section.evidence_citations)}</em></p>
"""
        
        html += """
</body>
</html>"""
        
        return html
    
    def _format_plain_text(self, report: GeneratedReport) -> str:
        """Format report as plain text"""
        text = f"{report.title}\n"
        text += "=" * len(report.title) + "\n\n"
        text += f"Generated: {report.generated_at}\n"
        text += f"Overall Confidence: {report.overall_confidence:.0%}\n"
        text += f"Evidence Coverage: {report.evidence_coverage:.0%}\n"
        text += f"Total Citations: {report.citation_count}\n\n"
        
        # Add each section
        for section_type in ReportSection:
            if section_type in report.sections:
                section = report.sections[section_type]
                text += f"{section.title}\n"
                text += "-" * len(section.title) + "\n\n"
                text += f"{section.content}\n\n"
                text += f"[Section Quality: {section.quality_score:.0%}, Citations: {len(section.evidence_citations)}]\n\n"
        
        return text
    
    def _format_json(self, report: GeneratedReport) -> str:
        """Format report as JSON"""
        report_dict = asdict(report)
        return json.dumps(report_dict, indent=2, ensure_ascii=False)
    
    async def get_report_statistics(self, session_id: str) -> Dict[str, Any]:
        """Get statistics about report generation for a session"""
        # This would typically query a report database
        # For now, return basic session statistics
        evidence_summary = self.evidence_collector.get_evidence_summary(session_id)
        
        return {
            "session_id": session_id,
            "evidence_count": evidence_summary.get("total_evidence", 0),
            "domain_count": evidence_summary.get("distinct_domains", 0),
            "total_size_bytes": evidence_summary.get("total_size_bytes", 0),
            "ready_for_synthesis": await self.synthesis_guard.check_synthesis_readiness(session_id)
        }


# Global report generator instance
_report_generator: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """Get or create the global report generator instance"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator


async def initialize_report_generator():
    """Initialize the report generator system"""
    generator = get_report_generator()
    logger.info("📋 Report generator system initialized")
    return generator