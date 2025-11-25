"""Analyst Core - Data Analyst & Insights orchestrator.

This module implements the Data Analyst & Insights Core. It is responsible
for parsing analyst queries, retrieving internal knowledge, and synthesizing
user-facing answers. The design keeps the interface job-shaped so it can be
lifted behind a Redis/event-bus worker in the future without changing the
API surface.
"""

from typing import Any, AsyncGenerator, Dict, List, Optional
import json
from pathlib import Path

from pydantic import BaseModel

from app.logger import logger
from app.llm import LLM
from app.memory.graphiti_integration import get_graphiti_client
from app.evidence_store import EvidenceQuery, get_evidence_store


class AnalystQueryParse(BaseModel):
    """Structured representation of an analyst query.

    This mirrors the AnalystQueryParse model described in the PRD and will
    be extended as we implement full parsing and routing.
    """

    raw_query: str
    target_type: str = "session"  # "task" | "topic" | "session" | "global"
    target_identifier: Optional[str] = None
    lens: List[str] = []  # e.g. ["failures", "timeline", "lessons"]
    output_format: str = "markdown_summary"  # e.g. "markdown_summary", "bullet_list"


class AnalystEvidenceItem(BaseModel):
    """Normalized internal evidence item used by the analyst core."""

    id: str
    source: str  # "graphiti" | "evidence_store" | "qdrant" | "telemetry"
    type: str  # "knowledge" | "evidence" | "failure" | "lesson" | "strategy"
    summary: str
    created_at: Optional[str] = None
    quality_score: Optional[float] = None
    metadata: Dict[str, Any] = {}


class ResearchMetadata(BaseModel):
    """Statistics about the research/analysis process.

    This is primarily used for UI display and logging, but is also useful
    for agents to reason about sufficiency and coverage.
    """

    is_sufficient: bool
    evidence_count: int
    search_queries_used: List[str] = []
    tasks_completed: List[str] = []  # e.g., ["web_search", "dom_scrape"]


class KeyConcept(BaseModel):
    """A key term or concept discovered during analysis.

    Intended for both human UI (glossary) and agent prompts.
    """

    term: str
    definition: str
    # ID of a supporting item in source_evidence (if any)
    source_id: Optional[str] = None


class BuildStep(BaseModel):
    """A single step in a how-to style plan derived from the research.

    This is the primary execution unit for a coding/terminal agent.
    """

    step_number: int
    description: str
    relevant_code_snippets: List[str] = []
    # ID of a supporting item in source_evidence (if any)
    source_id: Optional[str] = None


class ToolInfo(BaseModel):
    """Information about a required tool, library, or package."""

    name: str
    reason: str
    install_command: Optional[str] = None
    # ID of a supporting item in source_evidence (if any)
    source_id: Optional[str] = None


class ResearchSynthesisResult(BaseModel):
    """Structured "data understanding" packet for UI and agents.

    This aggregates narrative summary, key concepts, build steps, tools,
    guardrails, and the underlying evidence plus telemetry.
    
    Now includes Spec-Driven Development (SDD) markdown files following the
    spec-kit philosophy for professional, HITL-editable specifications.
    """

    # 1. For the Human UI (and agent's high-level context)
    overview_narrative: str

    # 2. For UI + Agent (the "what")
    key_concepts: List[KeyConcept] = []

    # 3. For the Coding Agent (the "how-to")
    build_plan: List[BuildStep] = []

    # 4. For the Coding Agent (the "with-what")
    tool_recommendations: List[ToolInfo] = []

    # 5. For the Coding Agent (the "guardrails")
    key_failures_to_avoid: List[str] = []

    # 6. For UI + Agent (the "show your work")
    source_evidence: List[AnalystEvidenceItem] = []

    # 7. For UI (the "stats")
    metadata: ResearchMetadata
    
    # 8. Spec-Driven Development Files (SDD Philosophy - Official Spec-Kit Format)
    # These four markdown files represent the professional, editable spec
    # that will be handed to the PlanningFlow (Coding Agent) after HITL approval.
    # Based on: https://github.com/github/spec-kit/tree/main/templates
    
    constitution_md: str = ""  # The "Rules" - versioned, non-negotiable project constraints
    spec_md: str = ""          # The "What & Why" - prioritized user stories, acceptance criteria
    plan_md: str = ""          # The "How" - technical context, phases, implementation steps
    tasks_md: str = ""         # The "Execution" - actionable checklist organized by user story
    research_md: str = ""      # The "Research" - Phase 0 findings, decisions, alternatives
    requirements_txt: str = ""  # The "Dependencies" - Python package requirements for build


class AnalystCoreResult(BaseModel):
    """Result of running an analyst query over internal memory."""

    final_answer: str
    evidence_used: List[AnalystEvidenceItem] = []
    stats: Dict[str, Any] = {}
    # Optional structured synthesis for richer UI/agent consumption.
    synthesis: Optional[ResearchSynthesisResult] = None


_PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
_PARSE_PROMPT_PATH = _PROMPTS_DIR / "analyst_core_parse_system_prompt.md"
_SYNTH_PROMPT_PATH = _PROMPTS_DIR / "analyst_core_synthesis_system_prompt.md"


def _load_prompt(path: Path, fallback: str) -> str:
    """Load a prompt file from disk with a safe fallback."""

    try:
        return path.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning(f"⚠️ Analyst Core prompt load failed for {path}: {e}")
        return fallback


async def parse_analyst_query(
    message: str,
    stats: Optional[Dict[str, Any]] = None,
) -> AnalystQueryParse:
    """Parse a natural language analyst query into structured fields."""

    if stats is not None and "used_parser_fallback" not in stats:
        stats["used_parser_fallback"] = False

    llm = LLM(config_name="chat")
    system_prompt = _load_prompt(
        _PARSE_PROMPT_PATH,
        "You are a query parser. Convert the user's request into an "
        "AnalystQueryParse JSON object.",
    )

    try:
        response = await llm.ask(
            messages=[{"role": "user", "content": message}],
            system_msgs=[{"role": "system", "content": system_prompt}],
        )
        data = json.loads(response)
    except Exception as e:
        logger.warning(f"⚠️ Analyst Core parse failed, using fallback: {e}")
        if stats is not None:
            stats["used_parser_fallback"] = True
        return AnalystQueryParse(
            raw_query=message,
            target_type="session",
            target_identifier="latest",
            lens=["overview"],
            output_format="markdown_summary",
        )

    if not isinstance(data, dict):
        logger.warning("⚠️ Analyst Core parse returned non-object JSON, using fallback")
        if stats is not None:
            stats["used_parser_fallback"] = True
        return AnalystQueryParse(
            raw_query=message,
            target_type="session",
            target_identifier="latest",
            lens=["overview"],
            output_format="markdown_summary",
        )

    if not data.get("raw_query"):
        data["raw_query"] = message

    try:
        return AnalystQueryParse(**data)
    except Exception as e:
        logger.warning(f"⚠️ Analyst Core parse mapping failed, using fallback: {e}")
        if stats is not None:
            stats["used_parser_fallback"] = True
        return AnalystQueryParse(
            raw_query=message,
            target_type="session",
            target_identifier="latest",
            lens=["overview"],
            output_format="markdown_summary",
        )


async def fetch_internal_evidence(
    parsed: AnalystQueryParse,
    session_id: Optional[str] = None,
) -> List[AnalystEvidenceItem]:
    """Fetch internal evidence from the evidence store.

    For now this uses the EvidenceStore as the primary source of truth,
    filtered by session and coarse search terms. Graphiti/Qdrant integration
    can be layered on later without changing the return type.
    """

    store = get_evidence_store()

    search_terms: List[str] = []
    if parsed.target_identifier:
        search_terms.append(parsed.target_identifier)
    else:
        # Fall back to using the raw query as a coarse search term.
        search_terms.append(parsed.raw_query)

    query = EvidenceQuery(
        session_id=session_id if parsed.target_type == "session" and session_id else None,
        search_terms=search_terms or None,
        limit=50,
    )

    try:
        normalized_evidence = await store.query_evidence(query)
    except Exception as e:
        logger.warning(f"⚠️ Analyst Core evidence retrieval failed: {e}")
        return []

    evidence_items: List[AnalystEvidenceItem] = []
    for ev in normalized_evidence:
        try:
            created_at = getattr(ev, "normalized_at", None)
            created_at_str = created_at.isoformat() if created_at is not None else None

            evidence_items.append(
                AnalystEvidenceItem(
                    id=ev.evidence_id,
                    source="evidence_store",
                    type=getattr(ev, "normalized_type", "evidence"),
                    summary=ev.summary or ev.title,
                    created_at=created_at_str,
                    quality_score=getattr(ev, "content_score", None),
                    metadata={
                        "title": ev.title,
                        "domain": ev.domain,
                        "source_url": ev.source_url,
                        "original_evidence_type": ev.original_evidence_type,
                        "session_id": session_id,
                        "topics": getattr(ev, "topics", []),
                        "entities": getattr(ev, "entities", []),
                    },
                )
            )
        except Exception as e:
            logger.debug(
                f"⚠️ Analyst Core failed to map evidence item "
                f"{getattr(ev, 'evidence_id', '?')}: {e}"
            )

    return evidence_items


async def synthesize_analyst_answer(
    original_query: str,
    parsed: AnalystQueryParse,
    evidence: List[AnalystEvidenceItem],
    extra_analysis: Optional[Dict[str, Any]] = None,
) -> str:
    """Synthesize a human-readable answer from parsed query and evidence."""

    if extra_analysis is None:
        extra_analysis = {}

    stats: Optional[Dict[str, Any]]
    # extra_analysis may already carry stats in some future extension; for now,
    # we only update stats if explicitly provided by the caller.
    if isinstance(extra_analysis, dict) and "_analyst_stats" in extra_analysis:
        stats = extra_analysis.get("_analyst_stats")
    else:
        stats = None

    if stats is not None and "used_synthesis_fallback" not in stats:
        stats["used_synthesis_fallback"] = False

    llm = LLM(config_name="chat")
    system_prompt = _load_prompt(
        _SYNTH_PROMPT_PATH,
        "You are a Lead Data Analyst. Using the provided parsed_query and "
        "retrieved_evidence JSON, generate a concise markdown report.",
    )

    payload = {
        "original_query": original_query,
        "parsed_query": parsed.dict(),
        "retrieved_evidence": [item.dict() for item in evidence],
        "extra_analysis": extra_analysis or {},
    }

    try:
        response = await llm.ask(
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(payload, ensure_ascii=False),
                }
            ],
            system_msgs=[{"role": "system", "content": system_prompt}],
        )
        return response
    except Exception as e:
        logger.error(f"❌ Analyst Core synthesis failed, using fallback summary: {e}")

        if stats is not None:
            stats["used_synthesis_fallback"] = True

        if not evidence:
            return (
                "I could not find any internal evidence relevant to your question yet. "
                "You may need to run a new research task first."
            )

        bullet_lines = [f"- {item.summary}" for item in evidence[:10]]
        return "Internal evidence summary (fallback):\n\n" + "\n".join(bullet_lines)


def build_research_synthesis(core_result: "AnalystCoreResult") -> ResearchSynthesisResult:
    """Build a minimal ResearchSynthesisResult from an AnalystCoreResult.

    This provides a structured "data understanding" packet while remaining
    backwards compatible with existing AnalystCoreResult callers.
    """

    metadata = ResearchMetadata(
        is_sufficient=bool(core_result.stats.get("is_sufficient", False)),
        evidence_count=core_result.stats.get(
            "evidence_count", len(core_result.evidence_used)
        ),
        search_queries_used=core_result.stats.get("search_queries_used", []),
        tasks_completed=core_result.stats.get("tasks_completed", []),
    )

    return ResearchSynthesisResult(
        overview_narrative=core_result.final_answer,
        key_concepts=[],
        build_plan=[],
        tool_recommendations=[],
        key_failures_to_avoid=[],
        source_evidence=core_result.evidence_used,
        metadata=metadata,
    )


async def run_analyst_query(
    message: str,
    session_id: Optional[str] = None,
) -> AnalystCoreResult:
    """Run the Analyst Core pipeline without streaming.

    This is used by non-streaming callers; the streaming wrapper below
    performs the same steps but emits progress and evidence events.
    """

    try:
        _ = get_graphiti_client()
    except Exception as e:
        logger.warning(f"⚠️ Graphiti client initialization failed in Analyst Core: {e}")
    stats: Dict[str, Any] = {
        "stub": False,
        "used_parser_fallback": False,
        "used_synthesis_fallback": False,
    }

    logger.info(
        "📊 analyst_core.start | session_id=%s message_preview=%s",
        session_id,
        message[:120],
    )

    parsed = await parse_analyst_query(message, stats=stats)
    evidence = await fetch_internal_evidence(parsed, session_id=session_id)
    final_answer = await synthesize_analyst_answer(
        original_query=message,
        parsed=parsed,
        evidence=evidence,
        extra_analysis={"_analyst_stats": stats},
    )

    stats.update(
        {
            "evidence_count": len(evidence),
            "target_type": parsed.target_type,
            "lens": parsed.lens,
        }
    )

    logger.info(
        "📊 analyst_core.end | session_id=%s target_type=%s lens=%s evidence_count=%d "
        "parser_fallback=%s synthesis_fallback=%s",
        session_id,
        parsed.target_type,
        ",".join(parsed.lens),
        len(evidence),
        stats.get("used_parser_fallback"),
        stats.get("used_synthesis_fallback"),
    )
    core_result = AnalystCoreResult(
        final_answer=final_answer,
        evidence_used=evidence,
        stats=stats,
    )

    try:
        core_result.synthesis = build_research_synthesis(core_result)
    except Exception as e:
        logger.debug(f"⚠️ Failed to build ResearchSynthesisResult: {e}")

    return core_result


async def run_internal_review(
    goal: str,
    session_id: Optional[str] = None,
) -> AnalystCoreResult:
    message = (
        f"Internal review for the following goal:\n{goal}\n\n"
        "Summarize existing internal evidence, failures, lessons, and strategies "
        "that are relevant to this goal."
    )
    return await run_analyst_query(message, session_id=session_id)


async def run_analyst_query_stream(
    message: str,
    history: List[Dict[str, Any]],
    session_id: Optional[str] = None,
) -> AsyncGenerator[Dict[str, Any], None]:
    """Streaming wrapper for the Analyst Core.

    Yields events that are compatible with the existing SSE event format
    used by conversational_chat. Emits progress and evidence events as the
    pipeline runs, then streams the final answer.
    """

    # Phase 1: parse query
    yield {
        "type": "research_progress",
        "phase": "analyst_parse",
        "message": "Analyzing analyst query",
        "session_id": session_id,
    }
    parsed = await parse_analyst_query(message)

    # Phase 2: fetch evidence
    yield {
        "type": "research_progress",
        "phase": "analyst_fetch",
        "message": "Fetching internal evidence for analyst query",
        "session_id": session_id,
    }
    evidence = await fetch_internal_evidence(parsed, session_id=session_id)

    for item in evidence:
        yield {
            "type": "evidence_collected",
            "evidence_type": item.type,
            "domain": item.metadata.get("domain"),
            "quality_score": item.quality_score or 0.0,
            "content": item.summary,
        }

    # Phase 3: synthesis
    yield {
        "type": "research_progress",
        "phase": "analyst_synthesis",
        "message": "Synthesizing internal evidence into analyst report",
        "session_id": session_id,
    }

    final_answer = await synthesize_analyst_answer(
        original_query=message,
        parsed=parsed,
        evidence=evidence,
    )

    yield {
        "type": "message_chunk",
        "content": final_answer,
    }

    yield {
        "type": "message_complete",
        "content": final_answer,
        "session_id": session_id,
    }
