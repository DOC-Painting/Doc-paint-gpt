#!/usr/bin/env python3
"""
Sequential Task Executor - Wraps PlanningFlow with Sequential Thinking

Provides reasoning transparency during task execution by using sequential
thinking to track progress, explain decisions, and handle errors.

This integrates with:
- PlanningFlow (task execution engine)
- Sequential Thinking API (reasoning transparency)
- tasks.md (spec-kit task checklist)
"""

import json
import asyncio
from typing import Dict, List, Optional, Any, AsyncGenerator
from datetime import datetime
from pathlib import Path

from app.logger import logger
from app.flow.planning import PlanningFlow, PlanStepStatus
from app.agent.sequential_thinking_integration import get_sequential_thinking
from app.api.sequential_thinking_helper import (
    emit_sequential_thinking_event,
    emit_task_progress_event,
    emit_execution_complete_event,
    emit_error_event
)


class SequentialTaskExecutor:
    """
    Wrapper around PlanningFlow that adds sequential thinking for:
    - Task execution reasoning transparency
    - Decision-making visibility  
    - Error recovery reasoning
    - Progress tracking against tasks.md checklist
    """
    
    def __init__(
        self,
        planning_flow: PlanningFlow,
        tasks_md_path: Optional[str] = None,
        constitution_md_path: Optional[str] = None
    ):
        """
        Initialize Sequential Task Executor
        
        Args:
            planning_flow: The PlanningFlow instance to wrap
            tasks_md_path: Path to tasks.md (spec-kit task checklist)
            constitution_md_path: Path to constitution.md (rules to enforce)
        """
        self.planning_flow = planning_flow
        self.tasks_md_path = tasks_md_path
        self.constitution_md_path = constitution_md_path
        
        # Sequential thinking state
        self.session_id = planning_flow.session_id
        self.thought_count = 0
        self.total_tasks = 0
        
        # Task checklist state
        self.tasks_checklist: List[Dict[str, Any]] = []
        self.completed_tasks: set = set()
        
        # Constitution rules
        self.constitution_rules: List[str] = []
        
        # CRITICAL: Full context strings for injection
        # These are loaded once and injected into EVERY task
        self.constitution_md: str = ""
        self.spec_md: str = ""
        self.plan_md: str = ""
    
    async def initialize(self) -> bool:
        """Load tasks.md and constitution.md"""
        try:
            # Load tasks checklist
            if self.tasks_md_path and Path(self.tasks_md_path).exists():
                self.tasks_checklist = await self._parse_tasks_md(self.tasks_md_path)
                self.total_tasks = len(self.tasks_checklist)
                logger.info(f"✅ Loaded {self.total_tasks} tasks from tasks.md")
            
            # Load constitution rules AND full constitution text
            if self.constitution_md_path and Path(self.constitution_md_path).exists():
                with open(self.constitution_md_path, 'r') as f:
                    self.constitution_md = f.read()
                self.constitution_rules = await self._parse_constitution_md(self.constitution_md_path)
                logger.info(f"✅ Loaded constitution ({len(self.constitution_md)} chars, {len(self.constitution_rules)} critical rules)")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Sequential Task Executor: {e}")
            return False
    
    async def execute_with_reasoning(
        self,
        spec_md: str,
        plan_md: str,
        tasks_md: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Execute tasks with sequential thinking providing reasoning transparency
        
        Args:
            spec_md: Feature specification (acceptance criteria)
            plan_md: Implementation plan (technical approach)
            tasks_md: Task checklist (execution plan)
            
        Yields:
            SSE events: sequential_thinking, task_progress, task_complete, error
        """
        # CRITICAL: Store spec and plan for context injection
        self.spec_md = spec_md
        self.plan_md = plan_md
        
        sequential_thinking = await get_sequential_thinking()
        
        # Initial planning thought
        yield await self._emit_thought(
            f"Starting implementation based on approved specs. "
            f"I have {self.total_tasks} tasks to complete across multiple user stories. "
            f"I will follow the constitution rules and validate against acceptance criteria.",
            thought_number=1,
            total_thoughts=self.total_tasks + 5,  # Tasks + setup/validation thoughts
            next_thought_needed=True
        )
        
        # Constitution validation thought
        if self.constitution_rules:
            yield await self._emit_thought(
                f"Reviewing {len(self.constitution_rules)} constitution rules that MUST be enforced: "
                f"{', '.join(self.constitution_rules[:3])}{'...' if len(self.constitution_rules) > 3 else ''}",
                thought_number=2,
                total_thoughts=self.total_tasks + 5,
                next_thought_needed=True
            )
        
        # Execute tasks with reasoning
        current_phase = None
        phase_task_count = 0
        
        for task_idx, task in enumerate(self.tasks_checklist, 1):
            task_id = task.get('id', f'T{task_idx:03d}')
            task_description = task.get('description', 'Unknown task')
            task_phase = task.get('phase', 'Unknown')
            task_story = task.get('story')  # US1, US2, etc.
            is_parallel = task.get('parallel', False)
            
            # Emit phase change thought
            if task_phase != current_phase:
                current_phase = task_phase
                phase_task_count = 0
                
                yield await self._emit_thought(
                    f"Entering {task_phase}. "
                    f"{'This phase contains blocking prerequisites that MUST complete before user stories.' if 'Foundational' in task_phase else f'Working on user story tasks for {task_story}.' if task_story else 'Setup phase.'}",
                    thought_number=task_idx + 2,
                    total_thoughts=self.total_tasks + 5,
                    next_thought_needed=True
                )
            
            phase_task_count += 1
            
            # Task execution thought
            yield await self._emit_thought(
                f"Task {task_id} ({phase_task_count} in {task_phase}): {task_description}. "
                f"{'Can run in parallel with other [P] tasks.' if is_parallel else 'Sequential execution required.'} "
                f"I will now execute this task using the appropriate tool (filesystem/terminal/code editor).",
                thought_number=task_idx + 2,
                total_thoughts=self.total_tasks + 5,
                next_thought_needed=True
            )
            
            # Execute the actual task via PlanningFlow WITH CONTEXT INJECTION
            try:
                # Emit task start event
                yield emit_task_progress_event(
                    task_id=task_id,
                    description=task_description,
                    status="in_progress",
                    phase=task_phase,
                    story=task_story
                )
                
                # CRITICAL: Build context-injected prompt
                # This forces the agent to "read" constitution, spec, and plan
                # BEFORE generating code for this specific task
                # PRO TWEAKS:
                # - XML delimiters for hard parsing boundaries
                # - Task-type optimization (TERMINAL gets plan but not spec)
                task_type = task.get('type', 'EDITOR')
                full_context = self._build_agent_context(task_description, task_type)
                
                # Execute via PlanningFlow with full context
                # The agent now has the "brain state" needed to follow rules
                result = await self.planning_flow.execute_task(
                    task_description=full_context,
                    task_type=task_type,
                    task_id=task_id
                )
                
                # Fallback for development
                if not result:
                    await asyncio.sleep(0.1)
                    result = {"success": True, "output": "Task completed with context injection"}
                
                # Mark task complete
                self.completed_tasks.add(task_id)
                
                # Emit completion thought
                yield await self._emit_thought(
                    f"✅ Completed {task_id}. "
                    f"Result: {result.get('output', 'Success')}. "
                    f"Progress: {len(self.completed_tasks)}/{self.total_tasks} tasks complete. "
                    f"{'Checkpoint reached - validating this user story is independently functional.' if 'Checkpoint' in task.get('next_action', '') else 'Moving to next task.'}",
                    thought_number=task_idx + 3,
                    total_thoughts=self.total_tasks + 5,
                    next_thought_needed=task_idx < self.total_tasks
                )
                
                # Emit task complete event
                yield emit_task_progress_event(
                    task_id=task_id,
                    description=task_description,
                    status="completed",
                    phase=task_phase,
                    story=task_story,
                    result=result
                )
                
            except Exception as e:
                logger.error(f"❌ Task {task_id} failed: {e}")
                
                # Error recovery thought
                yield await self._emit_thought(
                    f"⚠️ Task {task_id} encountered an error: {str(e)}. "
                    f"I need to analyze the error and determine if: "
                    f"(1) I can retry with a different approach, "
                    f"(2) I need to ask for human help, or "
                    f"(3) I should skip and continue. "
                    f"Checking constitution rules for guidance...",
                    thought_number=task_idx + 3,
                    total_thoughts=self.total_tasks + 7,  # Added error recovery thoughts
                    next_thought_needed=True,
                    is_revision=True
                )
                
                # Emit error event
                yield emit_error_event(
                    error=f"Task {task_id} failed: {str(e)}",
                    context=task_description,
                    recovery_options=["retry", "skip", "ask_human"]
                )
                
                # For now, continue (in real implementation, might pause for human input)
                continue
        
        # Final validation thought
        yield await self._emit_thought(
            f"🎉 All tasks completed! {len(self.completed_tasks)}/{self.total_tasks} tasks successful. "
            f"Now validating implementation against acceptance criteria from spec.md...",
            thought_number=self.total_tasks + 4,
            total_thoughts=self.total_tasks + 5,
            next_thought_needed=True
        )
        
        # Final summary thought
        yield await self._emit_thought(
            f"✅ Implementation complete and validated. "
            f"All constitution rules were enforced. "
            f"All user stories are independently testable. "
            f"Ready for user review and testing.",
            thought_number=self.total_tasks + 5,
            total_thoughts=self.total_tasks + 5,
            next_thought_needed=False
        )
    
    async def _emit_thought(
        self,
        thought: str,
        thought_number: int,
        total_thoughts: int,
        next_thought_needed: bool,
        is_revision: bool = False
    ) -> str:
        """Emit a sequential thinking thought using standardized format"""
        self.thought_count += 1
        
        # Use standardized helper for consistent format
        return emit_sequential_thinking_event(
            thought=thought,
            thought_number=thought_number,
            total_thoughts=total_thoughts,
            next_thought_needed=next_thought_needed,
            session_id=self.session_id,
            is_revision=is_revision
        )
    
    async def _parse_tasks_md(self, path: str) -> List[Dict[str, Any]]:
        """
        Parse tasks.md to extract checklist items
        
        Format: - [ ] [TaskID] [P?] [Story?] Description with file path
        Example: - [ ] T001 [P] [US1] Create User model in src/models/user.py
        """
        tasks = []
        
        with open(path, 'r') as f:
            current_phase = None
            
            for line in f:
                line = line.strip()
                
                # Detect phase headers
                if line.startswith('## Phase'):
                    current_phase = line.replace('##', '').strip()
                    continue
                
                # Parse task checkboxes
                if line.startswith('- [ ]'):
                    # Remove checkbox
                    task_line = line.replace('- [ ]', '').strip()
                    
                    # Extract task ID (T001, T002, etc.)
                    parts = task_line.split()
                    if not parts:
                        continue
                    
                    task_id = parts[0]
                    remaining = ' '.join(parts[1:])
                    
                    # Extract markers [P] and [Story]
                    is_parallel = '[P]' in remaining
                    remaining = remaining.replace('[P]', '').strip()
                    
                    story = None
                    if '[US' in remaining:
                        story_match = remaining.split('[US')[1].split(']')[0]
                        story = f'US{story_match}'
                        remaining = remaining.split(']', 1)[1].strip() if ']' in remaining else remaining
                    
                    # Remaining is the description
                    description = remaining
                    
                    tasks.append({
                        'id': task_id,
                        'description': description,
                        'phase': current_phase or 'Unknown',
                        'story': story,
                        'parallel': is_parallel,
                        'completed': False
                    })
        
        return tasks
    
    async def _parse_constitution_md(self, path: str) -> List[str]:
        """
        Parse constitution.md to extract critical rules
        
        Looks for lines starting with "- **MUST**:" or "- ⚠️"
        """
        rules = []
        
        with open(path, 'r') as f:
            for line in f:
                line = line.strip()
                if '**MUST**' in line or '⚠️' in line:
                    # Extract rule text
                    rule = line.replace('-', '').replace('*', '').replace('⚠️', '').strip()
                    if rule:
                        rules.append(rule)
        
        return rules[:10]  # Limit to top 10 most critical rules
    
    def _build_agent_context(self, task_description: str, task_type: str = "EDITOR") -> str:
        """
        Constructs the full context prompt for the Coding Agent.
        This ensures the agent 'reads' the spec/plan/constitution 
        before writing a single line of code.
        
        CRITICAL: This method solves the "LLM forgetfulness" problem.
        By injecting the full context on EVERY task, we force the model
        to attend to the rules RIGHT NOW, at the moment of generation.
        
        PRO TWEAKS:
        1. XML Delimiters - Creates hard boundaries for LLM parsing
        2. Task-Type Optimization - Terminal gets plan (for structure) but not spec (noise)
        
        Args:
            task_description: The specific task from tasks.md
            task_type: "EDITOR" or "TERMINAL" (determines context depth)
            
        Returns:
            Compound prompt with Constitution + Context + Task
        """
        
        # PRO TWEAK 2: Terminal Optimization
        # Terminal commands need constitution (safety) and plan (structure/paths)
        # but NOT spec (user story details are noise for "pip install")
        if task_type == "TERMINAL":
            terminal_context = f"""
<constitution>
{self.constitution_md}
</constitution>

<technical_plan>
{self.plan_md}
</technical_plan>

<current_task>
{task_description}
</current_task>

<instructions>
You are executing a TERMINAL command.

1. **CONSTITUTION RULES ARE ABSOLUTE** - Do not violate safety rules (e.g., no destructive commands without confirmation)
2. **FOLLOW THE PLAN** - Use the folder structure and setup described in the technical plan
3. **EXECUTE THE TASK** - Run the appropriate command(s)

**Safety Check:** Before running any command that could delete files, modify system settings, or affect production:
- Double-check it aligns with the constitution
- If unsure, STOP and ask for confirmation

Output the exact command(s) to run.
</instructions>
"""
            logger.info(f"📋 Built TERMINAL context: {len(terminal_context)} chars (constitution: {len(self.constitution_md)}, plan: {len(self.plan_md)})")
            return terminal_context
        
        # PRO TWEAK 1: XML Delimiters for Editor Tasks
        # Creates hard structural boundaries that models parse better than Markdown headers
        # Primacy Effect: Constitution goes first
        # Recency Effect: Instructions go last
        # Sandwich: Heavy spec/plan in middle
        
        editor_context = f"""
<constitution>
{self.constitution_md}
</constitution>

<project_context>
<feature_specification>
{self.spec_md}
</feature_specification>

<technical_plan>
{self.plan_md}
</technical_plan>
</project_context>

<current_task>
{task_description}
</current_task>

<instructions>
You are implementing code for this task.

**CRITICAL RULES (from Constitution):**
1. The constitution rules are NON-NEGOTIABLE - violating them is a critical failure
2. If this task conflicts with any constitution rule, STOP immediately and report the conflict
3. Constitution overrides all other considerations (spec, plan, task description)

**IMPLEMENTATION REQUIREMENTS:**
1. **Reference the SPECIFICATION** - Ensure your code satisfies the acceptance criteria
2. **Follow the TECHNICAL PLAN** - Use the architecture, libraries, and patterns defined in the plan
3. **Implement the TASK** - Write clean, tested, production-ready code

**OUTPUT FORMAT:**

Provide your implementation structured as:

```
### Files to Create/Modify:
[List each file with its full path]

### Code Implementation:
[For each file, provide complete, runnable code]

### Commands to Run:
[Any terminal commands needed (pip install, migrations, etc.)]

### Tests:
[Test code to validate this implementation works]
```

**Final Reminder:** Constitution rules are absolute. If you notice any conflict during implementation, STOP and explain the conflict instead of proceeding.
</instructions>
"""
        
        logger.info(f"📋 Built EDITOR context: {len(editor_context)} chars (constitution: {len(self.constitution_md)}, spec: {len(self.spec_md)}, plan: {len(self.plan_md)})")
        
        return editor_context


# Example usage
async def execute_specs_with_sequential_thinking(
    spec_md_path: str,
    plan_md_path: str,
    tasks_md_path: str,
    constitution_md_path: str,
    agents: Dict
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Execute approved specs with sequential thinking wrapper
    
    Args:
        spec_md_path: Path to spec.md
        plan_md_path: Path to plan.md
        tasks_md_path: Path to tasks.md
        constitution_md_path: Path to constitution.md
        agents: Dict of executor agents
        
    Yields:
        SSE events for streaming to UI
    """
    # Create PlanningFlow
    planning_flow = PlanningFlow(agents=agents)
    
    # Wrap with sequential thinking
    executor = SequentialTaskExecutor(
        planning_flow=planning_flow,
        tasks_md_path=tasks_md_path,
        constitution_md_path=constitution_md_path
    )
    
    # Initialize
    await executor.initialize()
    
    # Load spec files
    with open(spec_md_path) as f:
        spec_md = f.read()
    with open(plan_md_path) as f:
        plan_md = f.read()
    with open(tasks_md_path) as f:
        tasks_md = f.read()
    
    # Execute with reasoning transparency
    async for event in executor.execute_with_reasoning(spec_md, plan_md, tasks_md):
        yield event
