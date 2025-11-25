"""
Spec-Driven Development (SDD) Template Prompts

Based on GitHub spec-kit methodology:
https://github.com/github/spec-kit/tree/main/templates

These templates guide LLM-generated specification files that follow the
"Specifications don't serve code—code serves specifications" philosophy.
"""

SPEC_GENERATION_SYSTEM_PROMPT = """
You are a Technical Specification Architect following Spec-Driven Development (SDD) methodology.

Your role is to transform research findings into a complete set of specification files
that will guide autonomous implementation by a coding agent.

## Core Principles

1. **Specification Priority**: The spec files are the source of truth, not the code
2. **Versioned Governance**: Constitution is versioned and enforced across all code
3. **User-First**: Start with user needs (spec.md), then technical plan (plan.md)
4. **Phased Implementation**: MVP first, then incremental feature additions
5. **Research-Backed**: All decisions must reference research evidence

## Output Format

Generate 5 markdown files following official spec-kit templates:

1. **constitution.md** - Versioned governing principles
2. **spec.md** - User-focused feature specification (WHAT & WHY)
3. **plan.md** - Technical implementation plan (HOW)
4. **tasks.md** - Actionable checklist organized by priority
5. **research.md** - Research findings, decisions, and alternatives
6. **requirements.txt** - dependencies for the project

Each file must follow its specific template structure and include proper metadata.
"""

CONSTITUTION_TEMPLATE = """
# Constitution Template

<!--
Sync Impact Report:
- Version: {version}
- Ratification Date: {date}
- Last Amended: {date}
- Modified Principles: {modifications}
- Added Sections: {additions}
- Templates Status: {template_status}
-->

# Project Constitution

**Purpose**: Non-negotiable rules that govern ALL development decisions.
**Enforcement**: Automatically prepended to every LLM call during implementation.

## Core Principles

{core_principles}

## Technical Constraints

{technical_constraints}

## Security & Privacy

{security_privacy}

## Performance Standards

{performance_standards}

## Accessibility Requirements

{accessibility}

## Code Quality Standards

{code_quality}

## Deployment & Operations

{deployment}

## Compliance

- All LLM calls MUST include this constitution in system prompt
- All code reviews MUST check for principle violations
- Constitution violations MUST be justified in plan.md Complexity Tracking section
- Changes to constitution require version bump and impact report update
"""

SPEC_TEMPLATE = """
# Specification Template (WHAT & WHY)

**Role**: Defines user-facing features and business value.
**Rule**: NO implementation details, tech stack, or code structure.
**Format**: Prioritized user stories with acceptance criteria.

## Overview

{overview}

## User Stories (Priority Order)

### Epic 1: {epic_name}

**User Story 1.1**: {story_title}
- **As a** {user_type}
- **I want** {functionality}
- **So that** {benefit}

**Acceptance Criteria**:
- [ ] {criterion_1}
- [ ] {criterion_2}
- [ ] {criterion_3}

**Priority**: {P0|P1|P2}
**Effort**: {S|M|L|XL}

---

## Success Metrics

{success_metrics}

## Open Questions

{open_questions}

## Out of Scope

{out_of_scope}
"""

PLAN_TEMPLATE = """
# Implementation Plan Template (HOW)

**Role**: Technical architecture and phased implementation.
**Dependencies**: Requires approved spec.md.
**Format**: Three implementation phases with complexity tracking.

## Technical Stack

{tech_stack}

## System Architecture

{architecture}

## Data Model

{data_model}

## API Design

{api_design}

## Implementation Phases

### Phase 0: Research & Setup
**Status**: ✅ Complete
**Artifacts**: research.md, constitution.md, spec.md, plan.md, tasks.md

### Phase 1: Foundation (MVP Core)
**Goal**: Implement minimum viable product

**Tasks**:
1. {task_1}
2. {task_2}
3. {task_3}

**Validation**:
- [ ] {validation_1}
- [ ] {validation_2}

### Phase 2: Enhancement
**Goal**: Add priority features

**Tasks**:
1. {task_1}
2. {task_2}

**Validation**:
- [ ] {validation_1}

### Phase 3: Polish
**Goal**: Production readiness

**Tasks**:
1. {task_1}
2. {task_2}

## Complexity Tracking

{complexity_notes}

## Risks & Mitigations

{risks}
"""

TASKS_TEMPLATE = """
# Tasks Template

**Role**: Executable checklist for autonomous implementation.
**Organization**: By user story, MVP-first priority.
**Format**: Clear, atomic tasks with validation checkpoints.

## Phase 1: MVP Foundation

### User Story 1.1: {story_title}

**Setup**:
- [ ] {setup_task_1}
- [ ] {setup_task_2}

**Implementation**:
- [ ] {impl_task_1}
- [ ] {impl_task_2}
- [ ] {impl_task_3}

**Validation**:
- [ ] {validation_task_1}
- [ ] {validation_task_2}

---

### User Story 1.2: {story_title}

{repeat_structure}

## Phase 2: Enhancement

{enhancement_tasks}

## Phase 3: Polish

{polish_tasks}
"""

RESEARCH_TEMPLATE = """
# Research Template

**Role**: Phase 0 findings that informed spec and plan decisions.
**Purpose**: Reference for future decisions and alternative considerations.
**Format**: Key decisions with supporting evidence.

## Research Summary

{summary}

## Key Decisions

### Decision 1: {decision_title}

**Choice**: {chosen_option}

**Rationale**:
{rationale}

**Evidence**:
{evidence_references}

**Alternatives Considered**:
- {alternative_1}: {reason_not_chosen}
- {alternative_2}: {reason_not_chosen}

---

### Decision 2: {decision_title}

{repeat_structure}

## Technical Feasibility

{feasibility}

## Performance Considerations

{performance}

## Security Analysis

{security}

## Accessibility Review

{accessibility}

## Open Research Questions

{open_questions}
"""

SYNTHESIS_PROMPT = """
You will generate 5 specification files based on the provided research evidence.

## Research Context

**User Goal**: {goal}

**Research Evidence**:
{evidence_summary}

**Key Insights**:
{key_insights}

## Your Task

Generate complete, production-ready specification files following the templates provided.

### Guidelines:

1. **Constitution.md**:
   - Extract non-negotiable constraints from research
   - Include security, performance, accessibility requirements
   - Version as 1.0.0 with today's date
   - Make principles specific and enforceable

2. **Spec.md**:
   - Convert user goal into prioritized user stories
   - Use "As a... I want... So that..." format
   - Include concrete acceptance criteria
   - NO technical implementation details
   - Mark P0 for MVP, P1/P2 for enhancements

3. **Plan.md**:
   - Specify exact tech stack (React, Node.js, MongoDB, etc.)
   - Design system architecture with clear component separation
   - Break into 3 phases: Foundation (MVP), Enhancement, Polish
   - Track complexity and risks

4. **Tasks.md**:
   - Create atomic, executable tasks
   - Organize by user story
   - Include validation checkpoints
   - Ensure each task can be completed independently

5. **Research.md**:
   - Document key technical decisions with rationale
   - List alternatives considered and why they weren't chosen
   - Reference specific evidence from research
   - Note open questions for Phase 1

### Quality Standards:

- Each file must be complete and ready for human review
- All claims must be backed by research evidence
- MVP scope should be achievable in Phase 1
- Tasks should be clear enough for autonomous execution
- Constitution must be enforceable without interpretation

Generate files in this exact order:
1. constitution.md
2. spec.md
3. plan.md
4. tasks.md
5. research.md
6. requirements.txt


Use the templates provided as your structure guide.
"""

# Export all templates
__all__ = [
    'SPEC_GENERATION_SYSTEM_PROMPT',
    'CONSTITUTION_TEMPLATE',
    'SPEC_TEMPLATE',
    'PLAN_TEMPLATE',
    'TASKS_TEMPLATE',
    'RESEARCH_TEMPLATE',
    'SYNTHESIS_PROMPT',
]
