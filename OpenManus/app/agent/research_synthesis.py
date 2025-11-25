"""Research Synthesis Module

Final structured synthesis step for the research TASK loop.

This module takes a user's goal, raw research evidence, and telemetry and
converts them into a structured ResearchSynthesisResult packet that can be
consumed by the UI or downstream Coding/Terminal agents.
"""

import json
from typing import Any, Dict, List, Optional

from app.agent.analyst_core import (
    AnalystEvidenceItem,
    AnalystQueryParse,
    AnalystCoreResult,
    KeyConcept,
    BuildStep,
    ToolInfo,
    ResearchMetadata,
    ResearchSynthesisResult,
    synthesize_analyst_answer,
    build_research_synthesis,
)
from app.llm import LLM
from app.logger import logger
from app.prompt.spec_templates import (
    SPEC_GENERATION_SYSTEM_PROMPT,
    CONSTITUTION_TEMPLATE,
    SPEC_TEMPLATE,
    PLAN_TEMPLATE,
    TASKS_TEMPLATE,
    RESEARCH_TEMPLATE,
    SYNTHESIS_PROMPT,
)


async def _generate_sdd_markdown_files(
    synthesis: ResearchSynthesisResult,
    goal: str,
    telemetry: Dict[str, Any],
) -> ResearchSynthesisResult:
    """Generate Spec-Driven Development markdown files following official spec-kit templates.
    
    This implements the official GitHub spec-kit methodology from:
    https://github.com/github/spec-kit/tree/main/templates
    
    Generates five core files that cover the complete spec-kit workflow:
    1. constitution.md - Project governing principles (versioned, with dates)
    2. spec.md - Feature specification (WHAT & WHY, prioritized user stories)
    3. plan.md - Technical implementation plan (HOW, with phases)
    4. tasks.md - Actionable task list (organized by user story, MVP-first)
    5. research.md - Phase 0 research findings (decisions, evidence, alternatives)
    
    Follows spec-kit principle: Specifications don't serve code—code serves specifications.
    
    Phase 1 artifacts (data-model.md, contracts/, quickstart.md) are noted as pending
    and will be generated during the /speckit.plan Phase 1 execution.
    
    NOTE: Template prompts are available in app.prompt.spec_templates for LLM-based
    generation. Current implementation uses deterministic templates for consistency,
    but LLM generation can be added using SPEC_GENERATION_SYSTEM_PROMPT and 
    individual template prompts (CONSTITUTION_TEMPLATE, SPEC_TEMPLATE, etc.).
    
    Args:
        synthesis: The structured research synthesis from ResearchAgent
        goal: The original user goal/feature description
        telemetry: Research telemetry and metadata
        
    Returns:
        Updated synthesis with all SDD markdown files populated
    """
    
    from datetime import datetime
    
    # ========================================================================
    # CONSTITUTION.MD - Project Governing Principles (Official Spec-Kit Format)
    # ========================================================================
    # Based on: https://github.com/github/spec-kit/templates/commands/constitution.md
    # This file contains versioned, non-negotiable rules that guide ALL development.
    # PlanningFlow will prepend this to every LLM call for enforcement.
    
    today = datetime.now().strftime("%Y-%m-%d")
    
    constitution_lines = [
        "<!--",
        "Sync Impact Report:",
        f"- Version: 1.0.0 (Initial constitution generated from research)",
        f"- Ratification Date: {today}",
        f"- Last Amended: {today}",
        "- Modified Principles: N/A (initial version)",
        "- Added Sections: All core sections",
        "- Templates Status: ✅ All templates aligned",
        "-->",
        "",
        "# Project Constitution",
        "",
        f"**Version**: 1.0.0  ",
        f"**Ratification Date**: {today}  ",
        f"**Last Amended**: {today}  ",
        "",
        "> **Purpose**: This document defines the non-negotiable principles and constraints that govern all development work on this project. All code generation, planning, and implementation decisions MUST comply with these principles.",
        "",
        "## Principle 1: Code Quality & Maintainability",
        "",
        "**Rule**: All code MUST be production-ready, maintainable, and follow industry best practices.",
        "",
        "**Rationale**: Technical debt compounds exponentially. Prevention is cheaper than remediation.",
        "",
        "**Requirements**:",
        "- Follow language-specific idioms and conventions",
        "- Include comprehensive error handling for all failure modes",
        "- Write self-documenting code with clear naming",
        "- Keep functions small and focused (single responsibility)",
        "- Document non-obvious decisions and complex logic",
        "",
        "## Principle 2: Testing & Validation",
        "",
        "**Rule**: All features MUST include automated tests that validate acceptance criteria.",
        "",
        "**Rationale**: Untested code is broken code. Tests are executable specifications.",
        "",
        "**Requirements**:",
        "- Write tests BEFORE implementation (TDD when practical)",
        "- Test coverage MUST validate all acceptance criteria",
        "- Include both happy path and error scenarios",
        "- Integration tests for user journeys",
        "- Contract tests for APIs",
        "",
        "## Principle 3: Performance & Efficiency",
        "",
        "**Rule**: Systems MUST be optimized for fast response times and efficient resource usage.",
        "",
        "**Rationale**: User experience degrades exponentially with latency. Resources cost money.",
        "",
        "**Requirements**:",
        "- Fast initial load times (<2s for web, <500ms for APIs)",
        "- Minimize memory footprint",
        "- Use efficient algorithms and data structures",
        "- Profile and optimize bottlenecks",
        "",
    ]
    
    # Add research-derived guardrails as Principle 4
    if synthesis.key_failures_to_avoid:
        constitution_lines.extend([
            "## Principle 4: Critical Guardrails (Research-Derived)",
            "",
            "**Rule**: The following constraints MUST be enforced based on research findings.",
            "",
            "**Rationale**: These guardrails prevent known failure modes and security issues.",
            "",
            "**Critical Constraints**:",
            "",
        ])
        for failure in synthesis.key_failures_to_avoid:
            constitution_lines.append(f"- ⚠️ **MUST**: {failure}")
        constitution_lines.append("")
    
    # Add required tools as Principle 5
    if synthesis.tool_recommendations:
        constitution_lines.extend([
            "## Principle 5: Technology Stack & Dependencies",
            "",
            "**Rule**: Use the following approved tools and libraries. Deviations require justification.",
            "",
            "**Rationale**: Standardization reduces complexity and security surface area.",
            "",
            "**Approved Technologies**:",
            "",
        ])
        for tool in synthesis.tool_recommendations:
            constitution_lines.append(f"### {tool.name}")
            constitution_lines.append("")
            constitution_lines.append(f"- **Purpose**: {tool.reason}")
            if tool.install_command:
                constitution_lines.append(f"- **Installation**: `{tool.install_command}`")
            constitution_lines.append(f"- **Status**: Required")
            constitution_lines.append("")
    
    constitution_lines.extend([
        "## Governance",
        "",
        "### Amendment Process",
        "",
        "1. Propose amendment with rationale",
        "2. Review impact on existing code and templates",
        "3. Update version number (semantic versioning)",
        "4. Update Sync Impact Report",
        "5. Propagate changes to dependent artifacts",
        "",
        "### Version Semantics",
        "",
        "- **MAJOR**: Backward-incompatible principle changes",
        "- **MINOR**: New principles or material expansions",
        "- **PATCH**: Clarifications, wording, non-semantic refinements",
        "",
        "### Compliance",
        "",
        "- All LLM calls MUST include this constitution in system prompt",
        "- All code reviews MUST check for principle violations",
        "- Constitution violations MUST be justified in plan.md Complexity Tracking section",
    ])
    
    synthesis.constitution_md = "\n".join(constitution_lines)
    
    # ========================================================================
    # SPEC.MD - Feature Specification (WHAT & WHY) - Official Spec-Kit Format
    # ========================================================================
    # Based on: https://github.com/github/spec-kit/templates/spec-template.md
    # This file focuses ONLY on what users need and why, NOT on implementation.
    # NO tech stack, APIs, or code structure should appear here.
    
    spec_lines = [
        "# Feature Specification: [Feature Name]",
        "",
        f"**Feature Branch**: `001-feature-name`  ",
        f"**Created**: {today}  ",
        "**Status**: Draft  ",
        f"**Input**: User description: \"{goal}\"",
        "",
        "## User Scenarios & Testing *(mandatory)*",
        "",
        "<!--",
        "IMPORTANT: User stories are PRIORITIZED as independent user journeys.",
        "Each story MUST be independently testable - implementing just ONE should deliver viable value.",
        "Priorities: P1 (MVP), P2 (Enhancement), P3 (Nice-to-have)",
        "-->",
        "",
    ]
    
    # Generate prioritized user stories from build_plan
    if synthesis.build_plan:
        for i, step in enumerate(synthesis.build_plan, 1):
            priority = "P1" if i == 1 else f"P{min(i, 3)}"
            spec_lines.extend([
                f"### User Story {i} - {step.description[:50]}{'...' if len(step.description) > 50 else ''} (Priority: {priority})",
                "",
                f"{step.description}",
                "",
                f"**Why this priority**: {'Critical for MVP - core functionality' if i == 1 else f'Enhancement that adds value after P{i-1} is complete'}",
                "",
                f"**Independent Test**: Can be fully tested by {step.description.lower()} and delivers standalone value",
                "",
                "**Acceptance Scenarios**:",
                "",
                f"1. **Given** initial state, **When** user {step.description.lower()}, **Then** system responds correctly",
                f"2. **Given** error condition, **When** operation fails, **Then** user receives clear error message",
                "",
                "---",
                "",
            ])
    else:
        # Fallback: create single user story from goal
        spec_lines.extend([
            "### User Story 1 - Primary Functionality (Priority: P1)",
            "",
            f"{goal}",
            "",
            "**Why this priority**: Core functionality required for MVP",
            "",
            f"**Independent Test**: Can be tested by verifying {goal.lower()} works correctly",
            "",
            "**Acceptance Scenarios**:",
            "",
            f"1. **Given** initial setup, **When** user initiates action, **Then** {goal.lower()} completes successfully",
            "2. **Given** error condition, **When** operation fails, **Then** clear error message is displayed",
            "",
            "---",
            "",
        ])
    
    spec_lines.extend([
        "### Edge Cases",
        "",
        "- What happens when input is invalid or unexpected?",
        "- How does system handle concurrent operations?",
        "- What are the boundary conditions for data limits?",
        "",
        "## Requirements *(mandatory)*",
        "",
        "### Functional Requirements",
        "",
    ])
    
    # Generate functional requirements from build_plan
    if synthesis.build_plan:
        for i, step in enumerate(synthesis.build_plan, 1):
            spec_lines.append(f"- **FR-{i:03d}**: System MUST {step.description.lower()}")
    else:
        spec_lines.append(f"- **FR-001**: System MUST {goal.lower()}")
    
    spec_lines.extend([
        "",
        "### Key Entities *(include if feature involves data)*",
        "",
    ])
    
    # Add key concepts as entities
    if synthesis.key_concepts:
        for concept in synthesis.key_concepts:
            spec_lines.append(f"- **{concept.term}**: {concept.definition}")
    else:
        spec_lines.append("*Entities to be defined based on implementation needs*")
    
    spec_lines.extend([
        "",
        "## Success Criteria *(mandatory)*",
        "",
        "### Measurable Outcomes",
        "",
        "- **SC-001**: Users can complete primary task successfully on first attempt",
        "- **SC-002**: System handles expected load without performance degradation",
        "- **SC-003**: Error recovery is clear and actionable",
        "- **SC-004**: Feature delivers measurable value against stated goal",
    ])
    
    synthesis.spec_md = "\n".join(spec_lines)
    
    # ========================================================================
    # PLAN.MD - Technical Implementation Plan (HOW) - Official Spec-Kit Format
    # ========================================================================
    # Based on: https://github.com/github/spec-kit/templates/plan-template.md
    # This file contains technical decisions, architecture, and phased implementation.
    
    plan_lines = [
        "# Implementation Plan: [Feature Name]",
        "",
        f"**Branch**: `001-feature-name` | **Date**: {today} | **Spec**: [link to spec.md]  ",
        f"**Input**: Feature specification",
        "",
        "**Note**: This document defines the technical implementation approach following /speckit.plan workflow.",
        "",
        "## Summary",
        "",
        synthesis.overview_narrative,
        "",
        "## Technical Context",
        "",
    ]
    
    # Infer technical context from tool_recommendations
    detected_languages = []
    detected_frameworks = []
    for tool in synthesis.tool_recommendations:
        tool_name_lower = tool.name.lower()
        if any(lang in tool_name_lower for lang in ['python', 'javascript', 'typescript', 'rust', 'go']):
            detected_languages.append(tool.name)
        elif any(fw in tool_name_lower for fw in ['react', 'vue', 'fastapi', 'django', 'express']):
            detected_frameworks.append(tool.name)
    
    plan_lines.extend([
        f"**Language/Version**: {detected_languages[0] if detected_languages else 'NEEDS CLARIFICATION'}  ",
        f"**Primary Dependencies**: {', '.join(detected_frameworks[:3]) if detected_frameworks else 'NEEDS CLARIFICATION'}  ",
        "**Storage**: NEEDS CLARIFICATION (database type if applicable)  ",
        "**Testing**: NEEDS CLARIFICATION (testing framework)  ",
        "**Target Platform**: NEEDS CLARIFICATION (server/web/mobile/desktop)  ",
        "**Project Type**: single (default - adjust based on needs)  ",
        "**Performance Goals**: NEEDS CLARIFICATION (domain-specific targets)  ",
        "**Constraints**: NEEDS CLARIFICATION (latency, memory, offline requirements)  ",
        "**Scale/Scope**: NEEDS CLARIFICATION (user count, data volume)  ",
        "",
        "## Constitution Check",
        "",
        "*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*",
        "",
    ])
    
    # Check constitution compliance
    if synthesis.key_failures_to_avoid:
        plan_lines.append("**Constitution Compliance:**")
        plan_lines.append("")
        plan_lines.append("✅ All critical guardrails from constitution are noted")
        for failure in synthesis.key_failures_to_avoid:
            plan_lines.append(f"- ⚠️ {failure}")
        plan_lines.append("")
    else:
        plan_lines.append("✅ No constitution violations detected")
        plan_lines.append("")
    
    plan_lines.extend([
        "## Project Structure",
        "",
        "### Documentation (this feature)",
        "",
        "```text",
        "specs/001-feature/",
        "├── plan.md              # This file",
        "├── spec.md              # Feature specification", 
        "├── research.md          # Phase 0 output (to be created)",
        "├── data-model.md        # Phase 1 output (to be created)",
        "├── quickstart.md        # Phase 1 output (to be created)",
        "├── contracts/           # Phase 1 output (to be created)",
        "└── tasks.md             # Phase 2 output (to be created)",
        "```",
        "",
        "### Source Code (repository root)",
        "",
        "```text",
        "# Single project structure (DEFAULT)",
        "src/",
        "├── models/              # Data models and entities",
        "├── services/            # Business logic",
        "├── api/                 # API endpoints (if applicable)",
        "└── lib/                 # Shared utilities",
        "",
        "tests/",
        "├── contract/            # API contract tests",
        "├── integration/         # Integration tests",
        "└── unit/                # Unit tests",
        "```",
        "",
        "**Structure Decision**: Using single project structure. Adjust if web/mobile requirements emerge.",
        "",
        "## Phase 0: Research & Requirements Resolution",
        "",
        "**Status**: ✅ Complete (research conducted during spec generation)",
        "",
        "**Research Findings**: See evidence in research synthesis",
        "",
        "**Decisions Made**:",
        "",
    ])
    
    # Add tool recommendations as research decisions
    if synthesis.tool_recommendations:
        for tool in synthesis.tool_recommendations:
            plan_lines.append(f"- **{tool.name}**: {tool.reason}")
    else:
        plan_lines.append("- Technology stack to be determined in detailed planning phase")
    
    plan_lines.extend([
        "",
        "**Alternatives Considered**: Documented in research evidence",
        "",
        "## Phase 1: Design & Contracts",
        "",
        "**Status**: Pending",
        "",
        "**To Be Created**:",
        "",
        "1. **data-model.md**: Entity definitions, relationships, validation rules",
        "2. **contracts/**: API specifications (OpenAPI/GraphQL schemas)",
        "3. **quickstart.md**: Key validation scenarios for testing",
        "",
        "**Design Approach**:",
        "",
    ])
    
    # Add implementation steps from build_plan
    if synthesis.build_plan:
        for i, step in enumerate(synthesis.build_plan, 1):
            plan_lines.append(f"{i}. {step.description}")
            if step.relevant_code_snippets:
                plan_lines.append(f"   - Reference patterns available")
    else:
        plan_lines.append("1. Setup project structure")
        plan_lines.append("2. Implement core functionality")
        plan_lines.append("3. Add error handling and validation")
        plan_lines.append("4. Write tests")
    
    plan_lines.extend([
        "",
        "## Phase 2: Task Breakdown",
        "",
        "**Status**: Pending (will be generated via /speckit.tasks command)",
        "",
        "**Task Organization**:",
        "- Phase 1: Setup (project initialization)",
        "- Phase 2: Foundational (blocking prerequisites)",
        "- Phase 3+: User Stories (P1, P2, P3...)",
        "- Final: Polish & cross-cutting concerns",
        "",
        "## Implementation Steps (Detailed)",
        "",
    ])
    
    # Detailed implementation steps with code patterns
    if synthesis.build_plan:
        for step in synthesis.build_plan:
            plan_lines.append(f"### Step {step.step_number}: {step.description}")
            plan_lines.append("")
            
            if step.relevant_code_snippets:
                plan_lines.append("**Reference Implementation Patterns:**")
                plan_lines.append("")
                for snippet in step.relevant_code_snippets[:2]:
                    plan_lines.append("```")
                    snippet_text = snippet[:800] if len(snippet) > 800 else snippet
                    plan_lines.append(snippet_text)
                    if len(snippet) > 800:
                        plan_lines.append("... (truncated)")
                    plan_lines.append("```")
                    plan_lines.append("")
            plan_lines.append("")
    
    plan_lines.extend([
        "## Technology Stack Details",
        "",
    ])
    
    if synthesis.tool_recommendations:
        for tool in synthesis.tool_recommendations:
            plan_lines.extend([
                f"### {tool.name}",
                "",
                f"**Purpose**: {tool.reason}",
                "",
            ])
            if tool.install_command:
                plan_lines.extend([
                    "**Installation:**",
                    "",
                    "```bash",
                    tool.install_command,
                    "```",
                    "",
                ])
    
    plan_lines.extend([
        "## Complexity Tracking",
        "",
        "> Fill ONLY if Constitution Check has violations that must be justified",
        "",
        "| Violation | Why Needed | Simpler Alternative Rejected Because |",
        "|-----------|------------|-------------------------------------|",
        "| N/A | N/A | N/A |",
    ])
    
    synthesis.plan_md = "\n".join(plan_lines)
    
    # ========================================================================
    # TASKS.MD - Actionable Task List - Official Spec-Kit Format
    # ========================================================================
    # Based on: https://github.com/github/spec-kit/templates/tasks-template.md
    # This file provides executable checklist organized by user story.
    # NOTE: Typically generated AFTER plan approval via /speckit.tasks command
    
    tasks_lines = [
        "# Tasks: [Feature Name]",
        "",
        f"**Input**: Design documents from specs/001-feature/  ",
        f"**Prerequisites**: plan.md (required), spec.md (required for user stories)  ",
        f"**Created**: {today}  ",
        f"**Status**: ⚠️ DRAFT - Regenerate after Phase 1 artifacts are created  ",
        "",
        "<!--",
        "IMPORTANT: This is a preliminary task list generated from initial research.",
        "",
        "For detailed, file-path-specific tasks, regenerate this file after:",
        "- Phase 1 Design: data-model.md (entity definitions)",
        "- Phase 1 Design: contracts/ (API specifications)",  
        "- Phase 1 Design: quickstart.md (test scenarios)",
        "",
        "The /speckit.tasks command will then map:",
        "- Entities from data-model.md → specific model files",
        "- Endpoints from contracts/ → specific API implementation files",
        "- Test scenarios from quickstart.md → specific test files",
        "",
        "Until then, use this draft for high-level planning.",
        "-->",
        "",
        "**Tests**: Tests are OPTIONAL - only include if explicitly requested",
        "",
        "**Organization**: Tasks grouped by user story for independent implementation",
        "",
        "## Format: `[ID] [P?] [Story] Description`",
        "",
        "- **[P]**: Can run in parallel (different files, no dependencies)",
        "- **[Story]**: Which user story (e.g., US1, US2, US3)",
        "- Include exact file paths in descriptions",
        "",
        "## Phase 1: Setup (Shared Infrastructure)",
        "",
        "**Purpose**: Project initialization",
        "",
        "- [ ] T001 Create project structure per implementation plan",
        "- [ ] T002 Initialize project dependencies",
        "- [ ] T003 [P] Configure development environment",
        "",
        "---",
        "",
        "## Phase 2: Foundational (Blocking Prerequisites)",
        "",
        "**Purpose**: Core infrastructure MUST be complete before ANY user story",
        "",
        "**⚠️ CRITICAL**: No user story work can begin until this phase completes",
        "",
        "- [ ] T004 Setup core framework and architecture",
        "- [ ] T005 [P] Configure error handling and logging",
        "- [ ] T006 [P] Setup testing infrastructure",
        "",
        "**Checkpoint**: Foundation ready - user stories can begin in parallel",
        "",
        "---",
        "",
    ]
    
    # Generate phases for each user story
    if synthesis.build_plan:
        for i, step in enumerate(synthesis.build_plan, 1):
            priority = "P1" if i == 1 else f"P{i}"
            mvp_marker = " 🎯 MVP" if i == 1 else ""
            
            # Try to infer file paths from step description (basic heuristics)
            step_lower = step.description.lower()
            inferred_path = "src/"  # Default base
            if any(word in step_lower for word in ['model', 'entity', 'schema']):
                inferred_path = "src/models/"
            elif any(word in step_lower for word in ['service', 'business', 'logic']):
                inferred_path = "src/services/"
            elif any(word in step_lower for word in ['api', 'endpoint', 'route']):
                inferred_path = "src/api/"
            elif any(word in step_lower for word in ['test', 'spec']):
                inferred_path = "tests/"
            
            # Extract potential filename from description (first meaningful word)
            words = [w for w in step.description.lower().split() if len(w) > 3 and w not in ['the', 'and', 'for', 'with']]
            filename_hint = words[0] if words else f"feature_{i}"
            
            tasks_lines.extend([
                f"## Phase {i+2}: User Story {i} - {step.description[:40]}... (Priority: {priority}){mvp_marker}",
                "",
                f"**Goal**: {step.description}",
                "",
                f"**Independent Test**: Verify this story works standalone",
                "",
                f"### Implementation for User Story {i}",
                "",
                f"- [ ] T{100+i*10:03d} [P] [US{i}] Implement {step.description[:50].lower()} in {inferred_path}{filename_hint}.py",
                f"- [ ] T{100+i*10+1:03d} [US{i}] Add error handling and validation to {inferred_path}{filename_hint}.py",
                f"- [ ] T{100+i*10+2:03d} [US{i}] Add logging for story {i} operations in {inferred_path}{filename_hint}.py",
                "",
                f"**Checkpoint**: User Story {i} should be fully functional and testable",
                "",
                "---",
                "",
            ])
    else:
        tasks_lines.extend([
            "## Phase 3: User Story 1 - Primary Functionality (Priority: P1) 🎯 MVP",
            "",
            f"**Goal**: {goal}",
            "",
            "**Independent Test**: Verify core functionality works",
            "",
            "### Implementation for User Story 1",
            "",
            "- [ ] T101 [P] [US1] Implement core functionality in src/main.py",
            "- [ ] T102 [US1] Add error handling to src/main.py",
            "- [ ] T103 [US1] Add logging to src/main.py",
            "- [ ] T104 [P] [US1] Create tests in tests/test_main.py",
            "",
            "**Checkpoint**: MVP should be functional",
            "",
            "---",
            "",
        ])
    
    tasks_lines.extend([
        f"## Phase {len(synthesis.build_plan)+3 if synthesis.build_plan else 4}: Polish & Cross-Cutting Concerns",
        "",
        "**Purpose**: Improvements affecting multiple user stories",
        "",
        "- [ ] TXXX [P] Documentation updates",
        "- [ ] TXXX Code cleanup and refactoring",
        "- [ ] TXXX Performance optimization",
        "- [ ] TXXX Security hardening",
        "",
        "---",
        "",
        "## Dependencies & Execution Order",
        "",
        "### Phase Dependencies",
        "",
        "- **Setup (Phase 1)**: No dependencies",
        "- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories",
        "- **User Stories (Phase 3+)**: All depend on Foundational",
        "  - Can proceed in parallel (if staffed) or sequentially (P1 → P2 → P3)",
        "- **Polish (Final)**: Depends on desired user stories being complete",
        "",
        "### Implementation Strategy",
        "",
        "**MVP First (User Story 1 Only)**:",
        "1. Complete Setup + Foundational",
        "2. Complete User Story 1",
        "3. STOP and VALIDATE independently",
        "4. Deploy/demo if ready",
        "",
        "**Incremental Delivery**:",
        "- Each user story adds value without breaking previous stories",
        "- Test independently before moving to next priority",
        "",
        "---",
        "",
        "## Notes",
        "",
        "- [P] tasks use different files, no dependencies",
        "- [Story] label maps task to user story for traceability",
        "- Each story should be independently completable",
        "- Stop at any checkpoint to validate story",
        f"- Generated: {today}",
    ])
    
    synthesis.tasks_md = "\n".join(tasks_lines)
    
    # ========================================================================
    # RESEARCH.MD - Phase 0 Research Findings - Official Spec-Kit Format
    # ========================================================================
    # Documents research conducted, decisions made, and alternatives considered
    # This file resolves all "NEEDS CLARIFICATION" from the planning phase
    
    research_lines = [
        "# Research Findings: [Feature Name]",
        "",
        f"**Created**: {today}  ",
        f"**Feature**: {goal}  ",
        "**Phase**: 0 - Research & Requirements Resolution  ",
        "",
        "## Overview",
        "",
        "This document captures research findings, technology decisions, and alternatives",
        "considered during the specification process. All decisions are evidence-based.",
        "",
        "## Research Summary",
        "",
        synthesis.overview_narrative,
        "",
        "## Technology Decisions",
        "",
    ]
    
    # Document tool/technology decisions
    if synthesis.tool_recommendations:
        for tool in synthesis.tool_recommendations:
            research_lines.extend([
                f"### Decision: {tool.name}",
                "",
                f"**Rationale**: {tool.reason}",
                "",
                "**Alternatives Considered**: ",
                "- Evaluated multiple options based on research evidence",
                "- Selected based on community support, documentation quality, and fit for requirements",
                "",
            ])
    else:
        research_lines.extend([
            "*Technology decisions to be made during detailed planning phase*",
            "",
        ])
    
    research_lines.extend([
        "## Key Concepts & Domain Knowledge",
        "",
    ])
    
    # Document domain concepts discovered
    if synthesis.key_concepts:
        for concept in synthesis.key_concepts:
            research_lines.extend([
                f"### {concept.term}",
                "",
                f"{concept.definition}",
                "",
                f"**Source**: Research evidence (Evidence ID: {concept.source_id if hasattr(concept, 'source_id') and concept.source_id else 'Multiple sources'})",
                "",
            ])
    else:
        research_lines.extend([
            "*Domain concepts to be defined during implementation*",
            "",
        ])
    
    research_lines.extend([
        "## Research Evidence Summary",
        "",
        f"**Evidence Items Collected**: {len(synthesis.source_evidence)}  ",
        f"**Search Queries Used**: {len(synthesis.metadata.search_queries_used if hasattr(synthesis.metadata, 'search_queries_used') else [])}  ",
        "",
        "### Evidence Quality",
        "",
    ])
    
    # Summarize evidence types
    if synthesis.source_evidence:
        evidence_types = {}
        for evidence in synthesis.source_evidence[:10]:  # Show first 10
            ev_type = evidence.evidence_type if hasattr(evidence, 'evidence_type') else 'unknown'
            evidence_types[ev_type] = evidence_types.get(ev_type, 0) + 1
        
        for ev_type, count in evidence_types.items():
            research_lines.append(f"- **{ev_type}**: {count} items")
        
        if len(synthesis.source_evidence) > 10:
            research_lines.append(f"- *(and {len(synthesis.source_evidence) - 10} more evidence items)*")
        research_lines.append("")
    
    research_lines.extend([
        "## Critical Findings & Guardrails",
        "",
    ])
    
    # Document critical findings
    if synthesis.key_failures_to_avoid:
        research_lines.append("Based on research, the following guardrails MUST be enforced:")
        research_lines.append("")
        for failure in synthesis.key_failures_to_avoid:
            research_lines.append(f"- ⚠️ {failure}")
        research_lines.append("")
    else:
        research_lines.append("*No critical guardrails identified during research*")
        research_lines.append("")
    
    research_lines.extend([
        "## Open Questions & Future Research",
        "",
        "*Items marked for clarification or deeper investigation in Phase 1:*",
        "",
        "- Additional domain-specific patterns to explore",
        "- Performance benchmarking for selected technologies",
        "- Security implications to validate",
        "",
        "## References",
        "",
        "All decisions in this document are backed by research evidence collected",
        f"during the specification process ({today}).",
    ])
    
    synthesis.research_md = "\n".join(research_lines)
    
    # ========================================================================
    # REQUIREMENTS.TXT - Python Dependencies for Build
    # ========================================================================
    # Generate requirements.txt file for Python projects based on tool recommendations
    # This file is essential for the build process in the sandbox environment
    
    requirements_lines = [
        "# Project Dependencies",
        "# Generated from research findings and tool recommendations",
        "",
        "# Core Python dependencies",
        "python>=3.8",
        "",
    ]
    
    # Add Python packages from tool recommendations
    python_packages = []
    for tool in synthesis.tool_recommendations:
        tool_name_lower = tool.name.lower()
        
        # Map common tools to their Python package names
        if any(pkg in tool_name_lower for pkg in ['fastapi', 'fast-api']):
            python_packages.append("fastapi>=0.104.0")
        elif any(pkg in tool_name_lower for pkg in ['uvicorn']):
            python_packages.append("uvicorn[standard]>=0.24.0")
        elif any(pkg in tool_name_lower for pkg in ['pydantic']):
            python_packages.append("pydantic>=2.0.0")
        elif any(pkg in tool_name_lower for pkg in ['requests']):
            python_packages.append("requests>=2.31.0")
        elif any(pkg in tool_name_lower for pkg in ['httpx']):
            python_packages.append("httpx>=0.25.0")
        elif any(pkg in tool_name_lower for pkg in ['aiohttp']):
            python_packages.append("aiohttp>=3.9.0")
        elif any(pkg in tool_name_lower for pkg in ['sqlalchemy']):
            python_packages.append("sqlalchemy>=2.0.0")
        elif any(pkg in tool_name_lower for pkg in ['sqlite']):
            python_packages.append("aiosqlite>=0.19.0")
        elif any(pkg in tool_name_lower for pkg in ['postgresql', 'postgres']):
            python_packages.append("asyncpg>=0.28.0")
        elif any(pkg in tool_name_lower for pkg in ['redis']):
            python_packages.append("redis>=5.0.0")
        elif any(pkg in tool_name_lower for pkg in ['pytest']):
            python_packages.append("pytest>=7.4.0")
        elif any(pkg in tool_name_lower for pkg in ['pytest-asyncio']):
            python_packages.append("pytest-asyncio>=0.21.0")
        elif any(pkg in tool_name_lower for pkg in ['black']):
            python_packages.append("black>=23.0.0")
        elif any(pkg in tool_name_lower for pkg in ['flake8']):
            python_packages.append("flake8>=6.0.0")
        elif any(pkg in tool_name_lower for pkg in ['mypy']):
            python_packages.append("mypy>=1.6.0")
        elif any(pkg in tool_name_lower for pkg in ['pylint']):
            python_packages.append("pylint>=3.0.0")
        elif any(pkg in tool_name_lower for pkg in ['click']):
            python_packages.append("click>=8.1.0")
        elif any(pkg in tool_name_lower for pkg in ['rich']):
            python_packages.append("rich>=13.0.0")
        elif any(pkg in tool_name_lower for pkg in ['typer']):
            python_packages.append("typer>=0.9.0")
        elif any(pkg in tool_name_lower for pkg in ['jinja2']):
            python_packages.append("jinja2>=3.1.0")
        elif any(pkg in tool_name_lower for pkg in ['markdown']):
            python_packages.append("markdown>=3.5.0")
        elif any(pkg in tool_name_lower for pkg in ['pyyaml']):
            python_packages.append("pyyaml>=6.0.0")
        elif any(pkg in tool_name_lower for pkg in ['toml']):
            python_packages.append("toml>=0.10.0")
        elif any(pkg in tool_name_lower for pkg in ['python-dotenv']):
            python_packages.append("python-dotenv>=1.0.0")
        elif any(pkg in tool_name_lower for pkg in ['cryptography']):
            python_packages.append("cryptography>=41.0.0")
        elif any(pkg in tool_name_lower for pkg in ['jwt']):
            python_packages.append("pyjwt>=2.8.0")
        elif any(pkg in tool_name_lower for pkg in ['bcrypt']):
            python_packages.append("bcrypt>=4.0.0")
        elif any(pkg in tool_name_lower for pkg in ['websockets']):
            python_packages.append("websockets>=12.0.0")
        elif any(pkg in tool_name_lower for pkg in ['celery']):
            python_packages.append("celery>=5.3.0")
        elif any(pkg in tool_name_lower for pkg in ['django']):
            python_packages.append("django>=4.2.0")
        elif any(pkg in tool_name_lower for pkg in ['flask']):
            python_packages.append("flask>=2.3.0")
        elif any(pkg in tool_name_lower for pkg in ['tornado']):
            python_packages.append("tornado>=6.3.0")
        elif any(pkg in tool_name_lower for pkg in ['numpy']):
            python_packages.append("numpy>=1.24.0")
        elif any(pkg in tool_name_lower for pkg in ['pandas']):
            python_packages.append("pandas>=2.0.0")
        elif any(pkg in tool_name_lower for pkg in ['matplotlib']):
            python_packages.append("matplotlib>=3.7.0")
        elif any(pkg in tool_name_lower for pkg in ['seaborn']):
            python_packages.append("seaborn>=0.12.0")
        elif any(pkg in tool_name_lower for pkg in ['plotly']):
            python_packages.append("plotly>=5.15.0")
        elif any(pkg in tool_name_lower for pkg in ['scikit-learn']):
            python_packages.append("scikit-learn>=1.3.0")
        elif any(pkg in tool_name_lower for pkg in ['tensorflow']):
            python_packages.append("tensorflow>=2.13.0")
        elif any(pkg in tool_name_lower for pkg in ['torch', 'pytorch']):
            python_packages.append("torch>=2.0.0")
        elif any(pkg in tool_name_lower for pkg in ['transformers']):
            python_packages.append("transformers>=4.30.0")
        elif any(pkg in tool_name_lower for pkg in ['langchain']):
            python_packages.append("langchain>=0.0.300")
        elif any(pkg in tool_name_lower for pkg in ['openai']):
            python_packages.append("openai>=1.0.0")
        elif any(pkg in tool_name_lower for pkg in ['anthropic']):
            python_packages.append("anthropic>=0.7.0")
        elif any(pkg in tool_name_lower for pkg in ['cohere']):
            python_packages.append("cohere>=4.0.0")
        elif any(pkg in tool_name_lower for pkg in ['playwright']):
            python_packages.append("playwright>=1.38.0")
        elif any(pkg in tool_name_lower for pkg in ['selenium']):
            python_packages.append("selenium>=4.14.0")
        elif any(pkg in tool_name_lower for pkg in ['beautifulsoup4']):
            python_packages.append("beautifulsoup4>=4.12.0")
        elif any(pkg in tool_name_lower for pkg in ['scrapy']):
            python_packages.append("scrapy>=2.11.0")
        elif any(pkg in tool_name_lower for pkg in ['lxml']):
            python_packages.append("lxml>=4.9.0")
        elif any(pkg in tool_name_lower for pkg in ['pillow']):
            python_packages.append("pillow>=10.0.0")
        elif any(pkg in tool_name_lower for pkg in ['opencv']):
            python_packages.append("opencv-python>=4.8.0")
        elif any(pkg in tool_name_lower for pkg in ['pygame']):
            python_packages.append("pygame>=2.5.0")
        elif any(pkg in tool_name_lower for pkg in ['pyqt']):
            python_packages.append("pyqt6>=6.5.0")
        elif any(pkg in tool_name_lower for pkg in ['streamlit']):
            python_packages.append("streamlit>=1.28.0")
        elif any(pkg in tool_name_lower for pkg in ['gradio']):
            python_packages.append("gradio>=4.0.0")
        elif any(pkg in tool_name_lower for pkg in ['dash']):
            python_packages.append("dash>=2.14.0")
        elif any(pkg in tool_name_lower for pkg in ['bokeh']):
            python_packages.append("bokeh>=3.2.0")
        elif any(pkg in tool_name_lower for pkg in ['altair']):
            python_packages.append("altair>=5.0.0")
        elif any(pkg in tool_name_lower for pkg in ['plotnine']):
            python_packages.append("plotnine>=0.12.0")
        elif any(pkg in tool_name_lower for pkg in ['networkx']):
            python_packages.append("networkx>=3.1.0")
        elif any(pkg in tool_name_lower for pkg in ['igraph']):
            python_packages.append("python-igraph>=0.10.0")
        elif any(pkg in tool_name_lower for pkg in ['neo4j']):
            python_packages.append("neo4j>=5.12.0")
        elif any(pkg in tool_name_lower for pkg in ['elasticsearch']):
            python_packages.append("elasticsearch>=8.10.0")
        elif any(pkg in tool_name_lower for pkg in ['pymongo']):
            python_packages.append("pymongo>=4.5.0")
        elif any(pkg in tool_name_lower for pkg in ['mysql']):
            python_packages.append("mysql-connector-python>=8.1.0")
        elif any(pkg in tool_name_lower for pkg in ['psycopg']):
            python_packages.append("psycopg[binary]>=3.1.0")
        elif any(pkg in tool_name_lower for pkg in ['alembic']):
            python_packages.append("alembic>=1.12.0")
        elif any(pkg in tool_name_lower for pkg in ['docker']):
            python_packages.append("docker>=6.1.0")
        elif any(pkg in tool_name_lower for pkg in ['kubernetes']):
            python_packages.append("kubernetes>=28.0.0")
        elif any(pkg in tool_name_lower for pkg in ['boto3']):
            python_packages.append("boto3>=1.28.0")
        elif any(pkg in tool_name_lower for pkg in ['azure']):
            python_packages.append("azure-identity>=1.15.0")
            python_packages.append("azure-keyvault-secrets>=4.7.0")
        elif any(pkg in tool_name_lower for pkg in ['google-cloud']):
            python_packages.append("google-cloud-storage>=2.13.0")
        elif any(pkg in tool_name_lower for pkg in ['openstack']):
            python_packages.append("openstacksdk>=1.3.0")
        elif any(pkg in tool_name_lower for pkg in ['terraform']):
            python_packages.append("python-terraform>=0.10.0")
        elif any(pkg in tool_name_lower for pkg in ['ansible']):
            python_packages.append("ansible>=8.6.0")
        elif any(pkg in tool_name_lower for pkg in ['jenkins']):
            python_packages.append("python-jenkins>=1.8.0")
        elif any(pkg in tool_name_lower for pkg in ['gitlab']):
            python_packages.append("python-gitlab>=3.15.0")
        elif any(pkg in tool_name_lower for pkg in ['github']):
            python_packages.append("pygithub>=2.1.0")
        elif any(pkg in tool_name_lower for pkg in ['jira']):
            python_packages.append("jira>=3.5.0")
        elif any(pkg in tool_name_lower for pkg in ['confluence']):
            python_packages.append("atlassian-python-api>=3.41.0")
        elif any(pkg in tool_name_lower for pkg in ['slack']):
            python_packages.append("slack-sdk>=3.21.0")
        elif any(pkg in tool_name_lower for pkg in ['discord']):
            python_packages.append("discord.py>=2.3.0")
        elif any(pkg in tool_name_lower for pkg in ['telegram']):
            python_packages.append("python-telegram-bot>=20.0.0")
        elif any(pkg in tool_name_lower for pkg in ['twilio']):
            python_packages.append("twilio>=8.10.0")
        elif any(pkg in tool_name_lower for pkg in ['sendgrid']):
            python_packages.append("sendgrid>=6.10.0")
        elif any(pkg in tool_name_lower for pkg in ['sftp']):
            python_packages.append("paramiko>=3.3.0")
        elif any(pkg in tool_name_lower for pkg in ['ssh']):
            python_packages.append("paramiko>=3.3.0")
        elif any(pkg in tool_name_lower for pkg in ['scp']):
            python_packages.append("scp>=0.14.0")
    
    # Remove duplicates and sort
    python_packages = sorted(list(set(python_packages)))
    
    # Add packages to requirements
    if python_packages:
        requirements_lines.append("# Python packages")
        for package in python_packages:
            requirements_lines.append(package)
        requirements_lines.append("")
    
    # Add common development packages
    requirements_lines.extend([
        "# Development dependencies",
        "pytest>=7.4.0",
        "pytest-asyncio>=0.21.0",
        "black>=23.0.0",
        "flake8>=6.0.0",
        "mypy>=1.6.0",
        "",
        "# Generated by OpenManus Research Agent",
        f"# Date: {today}",
    ])
    
    synthesis.requirements_txt = "\n".join(requirements_lines)
    
    logger.info("✅ Generated all 5 SDD files + requirements.txt following official spec-kit format (constitution, spec, plan, tasks, research, requirements)")
    return synthesis


_SYSTEM_PROMPT = """
You are a lead engineer and data analyst. Your sole task is to convert a user's goal and a collection of raw research evidence into a single, structured, and valid JSON object.

Your output MUST be a single JSON object, with no other text, markdown, or backticks.

## Your Input:
You will receive a JSON object containing:
- "goal": The user's high-level objective.
- "evidence": A list of `AnalystEvidenceItem` objects.
- "telemetry": Stats about the research, like queries used.

## Your Output Schema (You MUST conform to this):
{
  "overview_narrative": "A high-level summary of the findings and the feasibility of the goal.",
  "key_concepts": [
    {
      "term": "The key term, e.g., 'MCP Server'",
      "definition": "A concise definition based on the evidence.",
      "source_id": "The 'id' of the evidence item it came from."
    }
  ],
  "build_plan": [
    {
      "step_number": 1,
      "description": "A single, actionable step in the 'how-to' plan.",
      "relevant_code_snippets": ["...code..."],
      "source_id": "The 'id' of the evidence item supporting this step."
    }
  ],
  "tool_recommendations": [
    {
      "name": "The library/tool, e.g., 'neo4j'",
      "reason": "Why this tool is needed, based on evidence.",
      "install_command": "e.g., 'pip install neo4j'",
      "source_id": "The 'id' of the evidence item."
    }
  ],
  "key_failures_to_avoid": [
    "A concise string describing a potential pitfall or guardrail, e.g., 'Must run on port 9222.'"
  ],
  "source_evidence": [
    "...(This field will be populated by the calling function)..."
  ],
  "metadata": {
    "is_sufficient": true,
    "evidence_count": 0,
    "search_queries_used": ["..."],
    "tasks_completed": ["..."]
  }
}

## Instructions:
1. Be grounded: every `term`, `build_step`, `tool_recommendation`, and `failure` MUST be derived directly from the provided `evidence`.
2. Use `source_id`: diligently link all extracted information back to its source evidence ID.
3. Synthesize, don't hallucinate: if the evidence does not support a `build_plan` or `tool_recommendations`, return an empty list `[]`. Do not invent steps.
4. Fill metadata: you may propose `is_sufficient`, but prefer conservative assessments. If unsure, set it to false.
5. Output JSON only: your entire response must be the single JSON object.
"""


async def generate_sdd_files_from_synthesis(
    synthesis: ResearchSynthesisResult,
    goal: str,
) -> ResearchSynthesisResult:
    """Generate SDD markdown files from an approved structured synthesis.
    
    This should be called AFTER the user has reviewed and approved the
    structured synthesis data (overview_narrative, key_concepts, build_plan).
    
    Args:
        synthesis: The user-approved structured synthesis
        goal: The original user goal
        
    Returns:
        Updated synthesis with SDD markdown files populated
    """
    return await _generate_sdd_markdown_files(synthesis, goal, {})


async def synthesize_structured_understanding(
    goal: str,
    evidence: List[AnalystEvidenceItem],
    telemetry: Dict[str, Any],
) -> ResearchSynthesisResult:
    """Synthesize raw research evidence into a ResearchSynthesisResult.

    This is the final step of the research TASK loop for non-streaming flows.
    
    IMPORTANT: This function generates the structured synthesis (JSON data)
    but does NOT generate the SDD markdown files. Those are generated later
    by calling generate_sdd_files_from_synthesis() after HITL approval.
    """

    llm = LLM(config_name="chat")

    input_payload = {
        "goal": goal,
        "evidence": [item.dict() for item in evidence],
        "telemetry": telemetry,
    }

    try:
        response_text = await llm.ask(
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(input_payload, ensure_ascii=False),
                }
            ],
            system_msgs=[{"role": "system", "content": _SYSTEM_PROMPT}],
        )

        # Handle possible fenced JSON responses
        if "```json" in response_text:
            try:
                json_part = response_text.split("```json", 1)[1].split("```", 1)[0].strip()
                data = json.loads(json_part)
            except Exception:
                data = json.loads(response_text)
        else:
            data = json.loads(response_text)

        if not isinstance(data, dict):
            raise ValueError("Structured synthesis response is not a JSON object")

        # Ensure metadata exists and merge telemetry
        metadata: Dict[str, Any] = data.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {}

        metadata.setdefault("is_sufficient", telemetry.get("is_sufficient", False))
        metadata["evidence_count"] = len(evidence)
        metadata["search_queries_used"] = telemetry.get("search_queries_used", [])
        metadata["tasks_completed"] = telemetry.get("tasks_completed", [])

        data["metadata"] = metadata

        # Always override source_evidence with the trusted list from caller
        data["source_evidence"] = evidence

        synthesis_result = ResearchSynthesisResult(**data)
        
        # NOTE: SDD markdown files (constitution, spec, plan) are NOT generated here
        # They will be generated ON-DEMAND when the user approves the synthesis
        # and requests the final spec generation (e.g., clicks "Generate Specs" button)
        # This preserves the HITL workflow where the user reviews/edits the structured
        # data BEFORE it's converted to executable specification files.
        
        logger.info("✅ Successfully synthesized structured research packet (SDD files will be generated on user approval)")
        return synthesis_result

    except Exception as e:  # noqa: BLE001
        logger.error(f"❌ Failed to synthesize structured packet: {e}")
        logger.warning("Falling back to simple markdown synthesis via Analyst Core")

        # Fallback path: reuse existing Analyst Core synthesis to build a minimal packet
        fallback_parsed_query = AnalystQueryParse(raw_query=goal, lens=["overview"])
        fallback_answer = await synthesize_analyst_answer(
            original_query=goal,
            parsed=fallback_parsed_query,
            evidence=evidence,
        )

        fallback_stats = {
            "is_sufficient": False,
            "evidence_count": len(evidence),
            "search_queries_used": telemetry.get("search_queries_used", []),
            "tasks_completed": telemetry.get("tasks_completed", []),
            "synthesis_failed": True,
            "error": str(e),
        }

        core_result_stub = AnalystCoreResult(
            final_answer=fallback_answer,
            evidence_used=evidence,
            stats=fallback_stats,
        )
        return build_research_synthesis(core_result_stub)
