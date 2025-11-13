import asyncio
import json
import time
import uuid
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Union, AsyncGenerator

from pydantic import Field

from app.agent.base import BaseAgent
from app.flow.base import BaseFlow
from app.llm import LLM
from app.logger import logger
from app.schema import AgentState, Message, ToolChoice
from app.tool import PlanningTool
from app.todo_file_manager import todo_manager


class PlanStepStatus(str, Enum):
    """Enum class defining possible statuses of a plan step"""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"

    @classmethod
    def get_all_statuses(cls) -> list[str]:
        """Return a list of all possible step status values"""
        return [status.value for status in cls]

    @classmethod
    def get_active_statuses(cls) -> list[str]:
        """Return a list of values representing active statuses (not started or in progress)"""
        return [cls.NOT_STARTED.value, cls.IN_PROGRESS.value]

    @classmethod
    def get_status_marks(cls) -> Dict[str, str]:
        """Return a mapping of statuses to their marker symbols"""
        return {
            cls.COMPLETED.value: "[✓]",
            cls.IN_PROGRESS.value: "[→]",
            cls.BLOCKED.value: "[!]",
            cls.NOT_STARTED.value: "[ ]",
        }


class PlanningFlow(BaseFlow):
    """A flow that manages planning and execution of tasks using agents."""

    llm: LLM = Field(default_factory=lambda: LLM(config_name="planner"))
    planning_tool: PlanningTool = Field(default_factory=PlanningTool)
    executor_keys: List[str] = Field(default_factory=list)
    active_plan_id: str = Field(default_factory=lambda: f"plan_{int(time.time())}")
    current_step_index: Optional[int] = None
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    todo_path: Optional[str] = None

    def __init__(
        self, agents: Union[BaseAgent, List[BaseAgent], Dict[str, BaseAgent]], **data
    ):
        # Set executor keys before super().__init__
        if "executors" in data:
            data["executor_keys"] = data.pop("executors")

        # Set plan ID if provided
        if "plan_id" in data:
            data["active_plan_id"] = data.pop("plan_id")

        # Initialize the planning tool if not provided
        if "planning_tool" not in data:
            planning_tool = PlanningTool()
            data["planning_tool"] = planning_tool

        # Set session_id if not provided
        if "session_id" not in data:
            data["session_id"] = str(uuid.uuid4())

        # Call parent's init with the processed data
        super().__init__(agents, **data)

        # Set executor_keys to all agent keys if not specified
        if not self.executor_keys:
            self.executor_keys = list(self.agents.keys())

        # Initialize todo file path
        self.todo_path = None

    def get_executor(self, step_type: Optional[str] = None) -> BaseAgent:
        """
        Get an appropriate executor agent for the current step.
        Enhanced to select agents based on step tags and requirements.
        """
        logger.info(f"Selecting executor for step type: {step_type}")
        
        # If step type is provided and matches an agent key, use that agent
        if step_type and step_type in self.agents:
            logger.info(f"Using specific agent: {step_type}")
            return self.agents[step_type]

        # Try to map common step types to available agents
        if step_type:
            # Map browser-related tasks
            if any(tag in step_type.lower() for tag in ['browser', 'web', 'navigate', 'click']):
                for agent_key in ['browser', 'research']:
                    if agent_key in self.agents:
                        logger.info(f"Browser task mapped to agent: {agent_key}")
                        return self.agents[agent_key]
            
            # Map data analysis tasks
            if any(tag in step_type.lower() for tag in ['data', 'analysis', 'visualization', 'chart', 'graph']):
                for agent_key in ['data_analyst', 'analyst']:
                    if agent_key in self.agents:
                        logger.info(f"Data task mapped to agent: {agent_key}")
                        return self.agents[agent_key]
            
            # Map code/editor tasks
            if any(tag in step_type.lower() for tag in ['code', 'editor', 'write', 'modify', 'create']):
                for agent_key in ['editor', 'code']:
                    if agent_key in self.agents:
                        logger.info(f"Code task mapped to agent: {agent_key}")
                        return self.agents[agent_key]

        # Otherwise use the first available executor or fall back to primary agent
        for key in self.executor_keys:
            if key in self.agents:
                logger.info(f"Using executor key: {key}")
                return self.agents[key]

        # Fallback to primary agent
        logger.info("Falling back to primary agent")
        return self.primary_agent

    def _extract_agent_tag(self, step_text: str) -> str:
        """
        Extract agent tag from step text to determine which agent should execute this step.
        Expected formats: [BROWSER], [EDITOR], [TERMINAL], [ANALYST], [RESEARCH], etc.
        """
        import re
        
        # Look for agent tags in brackets
        tag_match = re.search(r'\[([A-Z_]+)\]', step_text)
        if tag_match:
            tag = tag_match.group(1).upper()
            
            # Map common tags to agent keys
            tag_mapping = {
                'BROWSER': 'browser',
                'EDITOR': 'editor',
                'TERMINAL': 'terminal',
                'ANALYST': 'data_analyst',
                'RESEARCH': 'research',
                'SEARCH': 'search',
                'CODE': 'editor',
                'DATA': 'data_analyst',
                'VISUALIZATION': 'data_analyst'
            }
            
            return tag_mapping.get(tag, tag.lower())
        
        # Default to primary agent if no tag found
        return self.executor_keys[0] if self.executor_keys else 'primary'

    async def execute(self, input_text: str) -> str:
        """Execute the planning flow with agents."""
        try:
            if not self.primary_agent:
                raise ValueError("No primary agent available")

            # Create initial plan if input provided
            if input_text:
                await self._create_initial_plan(input_text)

                # Verify plan was created successfully
                if self.active_plan_id not in self.planning_tool.plans:
                    logger.error(
                        f"Plan creation failed. Plan ID {self.active_plan_id} not found in planning tool."
                    )
                    return f"Failed to create plan for: {input_text}"

            result = ""
            while True:
                # Get current step to execute
                self.current_step_index, step_info = await self._get_current_step_info()

                # Exit if no more steps or plan completed
                if self.current_step_index is None:
                    result += await self._finalize_plan()
                    break

                # Execute current step with appropriate agent
                step_type = step_info.get("type") if step_info else None
                executor = self.get_executor(step_type)
                step_result = await self._execute_step(executor, step_info)
                result += step_result + "\n"

                # Check if agent wants to terminate
                if hasattr(executor, "state") and executor.state == AgentState.FINISHED:
                    break

            return result
        except Exception as e:
            logger.error(f"Error in PlanningFlow: {str(e)}")
            return f"Execution failed: {str(e)}"

    async def _create_initial_plan(self, request: str) -> None:
        """Create an initial plan based on the request using sequential thinking."""
        logger.info(f"Creating initial plan with ID: {self.active_plan_id}")

        # Try to use sequential thinking for complex planning
        sequential_plan = await self._create_plan_with_sequential_thinking(request)
        if sequential_plan:
            logger.info("Using sequential thinking for plan creation")
            await self.planning_tool.execute(**sequential_plan)
            
            # Create todo file with plan steps
            plan_data = self.planning_tool.plans.get(self.active_plan_id, {})
            steps = plan_data.get("steps", [])
            if steps:
                # Convert string steps to step dictionaries for todo manager
                step_dicts = []
                for i, step in enumerate(steps):
                    step_id = f"step_{i}"
                    step_dicts.append({
                        "id": step_id,
                        "description": step,
                        "status": "TODO",
                        "agent_tag": self._extract_agent_tag(step)
                    })
                
                # Create todo file
                self.todo_path = await todo_manager.ensure_todo(
                    self.session_id,
                    self.active_plan_id,
                    step_dicts
                )
                
                # Update plan metadata with todo path
                await self.planning_tool.execute(
                    command="update_plan_metadata",
                    plan_id=self.active_plan_id,
                    metadata={"todo_path": self.todo_path}
                )
            return

        # Fallback to traditional planning
        logger.info("Using traditional planning (sequential thinking not available)")

        system_message_content = (
            "You are a planning assistant. Create a concise, actionable plan with clear steps. "
            "Focus on key milestones rather than detailed sub-steps. "
            "Optimize for clarity and efficiency."
        )
        agents_description = []
        for key in self.executor_keys:
            if key in self.agents:
                agents_description.append(
                    {
                        "name": key.upper(),
                        "description": self.agents[key].description,
                    }
                )
        if len(agents_description) > 1:
            # Add description of agents to select
            system_message_content += (
                f"\nNow we have {agents_description} agents. "
                f"The infomation of them are below: {json.dumps(agents_description)}\n"
                "When creating steps in the planning tool, please specify the agent names using the format '[agent_name]'."
            )

        # Create a system message for plan creation
        system_message = Message.system_message(system_message_content)

        # Create a user message with the request
        user_message = Message.user_message(
            f"Create a reasonable plan with clear steps to accomplish the task: {request}"
        )

        # Call LLM with PlanningTool
        response = await self.llm.ask_tool(
            messages=[user_message],
            system_msgs=[system_message],
            tools=[self.planning_tool.to_param()],
            tool_choice=ToolChoice.AUTO,
        )

        # Process tool calls if present
        if response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call.function.name == "planning":
                    # Parse the arguments
                    args = tool_call.function.arguments
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            logger.error(f"Failed to parse tool arguments: {args}")
                            continue

                    # Ensure plan_id is set correctly and execute the tool
                    args["plan_id"] = self.active_plan_id

                    # Execute the tool via ToolCollection instead of directly
                    result = await self.planning_tool.execute(**args)

                    logger.info(f"Plan creation result: {str(result)}")
                    
                    # Create todo file for traditional planning too
                    plan_data = self.planning_tool.plans.get(self.active_plan_id, {})
                    steps = plan_data.get("steps", [])
                    if steps:
                        step_dicts = []
                        for i, step in enumerate(steps):
                            step_id = f"step_{i}"
                            step_dicts.append({
                                "id": step_id,
                                "description": step,
                                "status": "TODO",
                                "agent_tag": self._extract_agent_tag(step)
                            })
                        
                        self.todo_path = await todo_manager.ensure_todo(
                            self.session_id,
                            self.active_plan_id,
                            step_dicts
                        )
                        
                        # Update plan metadata with todo path
                        await self.planning_tool.execute(
                            command="update_plan_metadata",
                            plan_id=self.active_plan_id,
                            metadata={"todo_path": self.todo_path}
                        )
                    return

        # If execution reached here, create a default plan
        logger.warning("Creating default plan")

        # Create default plan using the ToolCollection
        await self.planning_tool.execute(
            **{
                "command": "create",
                "plan_id": self.active_plan_id,
                "title": f"Plan for: {request[:50]}{'...' if len(request) > 50 else ''}",
                "steps": ["Analyze request", "Execute task", "Verify results"],
            }
        )
        
        # Create todo file for default plan
        step_dicts = [
            {"id": "step_0", "description": "Analyze request", "status": "TODO", "agent_tag": "[ANALYST]"},
            {"id": "step_1", "description": "Execute task", "status": "TODO", "agent_tag": "[EXECUTOR]"},
            {"id": "step_2", "description": "Verify results", "status": "TODO", "agent_tag": "[VALIDATOR]"}
        ]
        
        self.todo_path = await todo_manager.ensure_todo(
            self.session_id,
            self.active_plan_id,
            step_dicts
        )
        
        # Update plan metadata with todo path
        await self.planning_tool.execute(
            command="update_plan_metadata",
            plan_id=self.active_plan_id,
            metadata={"todo_path": self.todo_path}
        )

    async def _create_plan_with_sequential_thinking(self, request: str) -> Optional[Dict]:
        """Create a plan using sequential thinking MCP integration."""
        try:
            # Import sequential thinking integration
            from app.agent.sequential_thinking_integration import SequentialThinkingIntegration
            
            # Create sequential thinking instance
            sequential_thinking = await SequentialThinkingIntegration.create()
            
            # Generate plan using sequential thinking
            plan_result = await sequential_thinking.think_complex_research(request)
            
            if plan_result and "steps" in plan_result:
                logger.info(f"Sequential thinking generated {len(plan_result['steps'])} steps")
                
                # Convert sequential thinking output to PlanningTool format
                planning_steps = []
                for step in plan_result["steps"]:
                    if isinstance(step, dict):
                        step_text = step.get("description", step.get("action", "Unknown step"))
                        # Add agent assignment if available
                        if "agent" in step:
                            step_text = f"[{step['agent'].upper()}] {step_text}"
                        planning_steps.append(step_text)
                    else:
                        planning_steps.append(str(step))
                
                return {
                    "command": "create",
                    "plan_id": self.active_plan_id,
                    "title": f"Sequential Plan: {request[:40]}{'...' if len(request) > 40 else ''}",
                    "steps": planning_steps,
                    "metadata": {
                        "created_with": "sequential_thinking",
                        "complexity": plan_result.get("complexity", "medium"),
                        "estimated_duration": plan_result.get("estimated_duration", "unknown")
                    }
                }
            
        except ImportError as e:
            logger.warning(f"Sequential thinking integration not available: {e}")
        except Exception as e:
            logger.error(f"Error using sequential thinking for planning: {e}")
        
        return None

    async def _get_current_step_info(self) -> tuple[Optional[int], Optional[dict]]:
        """
        Parse the current plan to identify the first non-completed step's index and info.
        Returns (None, None) if no active step is found.
        """
        if (
            not self.active_plan_id
            or self.active_plan_id not in self.planning_tool.plans
        ):
            logger.error(f"Plan with ID {self.active_plan_id} not found")
            return None, None

        try:
            # Direct access to plan data from planning tool storage
            plan_data = self.planning_tool.plans[self.active_plan_id]
            steps = plan_data.get("steps", [])
            step_statuses = plan_data.get("step_statuses", [])

            # Find first non-completed step
            for i, step in enumerate(steps):
                if i >= len(step_statuses):
                    status = PlanStepStatus.NOT_STARTED.value
                else:
                    status = step_statuses[i]

                if status in PlanStepStatus.get_active_statuses():
                    # Extract step type/category if available
                    step_info = {"text": step}

                    # Try to extract step type from the text (e.g., [SEARCH] or [CODE])
                    import re

                    type_match = re.search(r"\[([A-Z_]+)\]", step)
                    if type_match:
                        step_info["type"] = type_match.group(1).lower()

                    # Mark current step as in_progress
                    try:
                        await self.planning_tool.execute(
                            command="mark_step",
                            plan_id=self.active_plan_id,
                            step_index=i,
                            step_status=PlanStepStatus.IN_PROGRESS.value,
                        )
                    except Exception as e:
                        logger.warning(f"Error marking step as in_progress: {e}")
                        # Update step status directly if needed
                        if i < len(step_statuses):
                            step_statuses[i] = PlanStepStatus.IN_PROGRESS.value
                        else:
                            while len(step_statuses) < i:
                                step_statuses.append(PlanStepStatus.NOT_STARTED.value)
                            step_statuses.append(PlanStepStatus.IN_PROGRESS.value)

                        plan_data["step_statuses"] = step_statuses

                    return i, step_info

            return None, None  # No active step found

        except Exception as e:
            logger.warning(f"Error finding current step index: {e}")
            return None, None

    async def _execute_step(self, executor: BaseAgent, step_info: dict) -> str:
        """Execute the current step with the specified agent using agent.run()."""
        # Prepare context for the agent with current plan status
        plan_status = await self._get_plan_text()
        step_text = step_info.get("text", f"Step {self.current_step_index}")

        # Create a prompt for the agent to execute the current step
        step_prompt = f"""
        CURRENT PLAN STATUS:
        {plan_status}

        YOUR CURRENT TASK:
        You are now working on step {self.current_step_index}: "{step_text}"

        Please only execute this current step using the appropriate tools. When you're done, provide a summary of what you accomplished.
        """

        # Use agent.run() to execute the step
        try:
            step_result = await executor.run(step_prompt)

            # Mark the step as completed after successful execution
            await self._mark_step_completed()

            return step_result
        except Exception as e:
            logger.error(f"Error executing step {self.current_step_index}: {e}")
            return f"Error executing step {self.current_step_index}: {str(e)}"

    async def _mark_step_completed(self) -> None:
        """Mark the current step as completed."""
        if self.current_step_index is None:
            return

        try:
            # Mark the step as completed
            await self.planning_tool.execute(
                command="mark_step",
                plan_id=self.active_plan_id,
                step_index=self.current_step_index,
                step_status=PlanStepStatus.COMPLETED.value,
            )
            logger.info(
                f"Marked step {self.current_step_index} as completed in plan {self.active_plan_id}"
            )
        except Exception as e:
            logger.warning(f"Failed to update plan status: {e}")
            # Update step status directly in planning tool storage
            if self.active_plan_id in self.planning_tool.plans:
                plan_data = self.planning_tool.plans[self.active_plan_id]
                step_statuses = plan_data.get("step_statuses", [])

                # Ensure the step_statuses list is long enough
                while len(step_statuses) <= self.current_step_index:
                    step_statuses.append(PlanStepStatus.NOT_STARTED.value)

                # Update the status
                step_statuses[self.current_step_index] = PlanStepStatus.COMPLETED.value
                plan_data["step_statuses"] = step_statuses

    async def _get_plan_text(self) -> str:
        """Get the current plan as formatted text."""
        try:
            result = await self.planning_tool.execute(
                command="get", plan_id=self.active_plan_id
            )
            return result.output if hasattr(result, "output") else str(result)
        except Exception as e:
            logger.error(f"Error getting plan: {e}")
            return self._generate_plan_text_from_storage()

    def _generate_plan_text_from_storage(self) -> str:
        """Generate plan text directly from storage if the planning tool fails."""
        try:
            if self.active_plan_id not in self.planning_tool.plans:
                return f"Error: Plan with ID {self.active_plan_id} not found"

            plan_data = self.planning_tool.plans[self.active_plan_id]
            title = plan_data.get("title", "Untitled Plan")
            steps = plan_data.get("steps", [])
            step_statuses = plan_data.get("step_statuses", [])
            step_notes = plan_data.get("step_notes", [])

            # Ensure step_statuses and step_notes match the number of steps
            while len(step_statuses) < len(steps):
                step_statuses.append(PlanStepStatus.NOT_STARTED.value)
            while len(step_notes) < len(steps):
                step_notes.append("")

            # Count steps by status
            status_counts = {status: 0 for status in PlanStepStatus.get_all_statuses()}

            for status in step_statuses:
                if status in status_counts:
                    status_counts[status] += 1

            completed = status_counts[PlanStepStatus.COMPLETED.value]
            total = len(steps)
            progress = (completed / total) * 100 if total > 0 else 0

            plan_text = f"Plan: {title} (ID: {self.active_plan_id})\n"
            plan_text += "=" * len(plan_text) + "\n\n"

            plan_text += (
                f"Progress: {completed}/{total} steps completed ({progress:.1f}%)\n"
            )
            plan_text += f"Status: {status_counts[PlanStepStatus.COMPLETED.value]} completed, {status_counts[PlanStepStatus.IN_PROGRESS.value]} in progress, "
            plan_text += f"{status_counts[PlanStepStatus.BLOCKED.value]} blocked, {status_counts[PlanStepStatus.NOT_STARTED.value]} not started\n\n"
            plan_text += "Steps:\n"

            status_marks = PlanStepStatus.get_status_marks()

            for i, (step, status, notes) in enumerate(
                zip(steps, step_statuses, step_notes)
            ):
                # Use status marks to indicate step status
                status_mark = status_marks.get(
                    status, status_marks[PlanStepStatus.NOT_STARTED.value]
                )

                plan_text += f"{i}. {status_mark} {step}\n"
                if notes:
                    plan_text += f"   Notes: {notes}\n"

            return plan_text
        except Exception as e:
            logger.error(f"Error generating plan text from storage: {e}")
            return f"Error: Unable to retrieve plan with ID {self.active_plan_id}"

    async def _finalize_plan(self) -> str:
        """Finalize the plan and provide a summary using the flow's LLM directly."""
        plan_text = await self._get_plan_text()

        # Create a summary using the flow's LLM directly
        try:
            system_message = Message.system_message(
                "You are a planning assistant. Your task is to summarize the completed plan."
            )

            user_message = Message.user_message(
                f"The plan has been completed. Here is the final plan status:\n\n{plan_text}\n\nPlease provide a summary of what was accomplished and any final thoughts."
            )

            response = await self.llm.ask(
                messages=[user_message], system_msgs=[system_message]
            )

            return f"Plan completed:\n\n{response}"
        except Exception as e:
            logger.error(f"Error finalizing plan with LLM: {e}")

            # Fallback to using an agent for the summary
            try:
                agent = self.primary_agent
                summary_prompt = f"""
                The plan has been completed. Here is the final plan status:

                {plan_text}

                Please provide a summary of what was accomplished and any final thoughts.
                """
                summary = await agent.run(summary_prompt)
                return f"Plan completed:\n\n{summary}"
            except Exception as e2:
                logger.error(f"Error finalizing plan with agent: {e2}")
                return "Plan completed. Error generating summary."

    async def execute_stream(self, input_text: str) -> AsyncGenerator[str, None]:
        """Execute the planning flow with streaming updates for real-time feedback."""
        try:
            if not self.primary_agent:
                raise ValueError("No primary agent available")

            # Create initial plan if input provided
            if input_text:
                yield json.dumps({
                    "type": "phase_update",
                    "data": {"phase": "plan", "status": "started", "goal": input_text}
                })
                
                await self._create_initial_plan(input_text)

                # Verify plan was created successfully
                if self.active_plan_id not in self.planning_tool.plans:
                    logger.error(f"Plan creation failed. Plan ID {self.active_plan_id} not found in planning tool.")
                    yield json.dumps({
                        "type": "error",
                        "data": {"error": f"Failed to create plan for: {input_text}"}
                    })
                    return

                yield json.dumps({
                    "type": "phase_update",
                    "data": {"phase": "plan", "status": "completed", "plan_id": self.active_plan_id}
                })

            # Stream execution steps
            while True:
                # Get current step to execute
                self.current_step_index, step_info = await self._get_current_step_info()

                # Exit if no more steps or plan completed
                if self.current_step_index is None:
                    yield json.dumps({
                        "type": "phase_update",
                        "data": {"phase": "finalize", "status": "started"}
                    })
                    
                    final_result = await self._finalize_plan()
                    
                    yield json.dumps({
                        "type": "phase_update",
                        "data": {"phase": "finalize", "status": "completed", "result": final_result}
                    })
                    
                    yield json.dumps({
                        "type": "final_result",
                        "data": {"summary": final_result}
                    })
                    break

                # Stream step start
                yield json.dumps({
                    "type": "step_progress",
                    "data": {
                        "step_id": f"step_{self.current_step_index}",
                        "status": "started",
                        "objective": step_info.get("text", f"Step {self.current_step_index}")
                    }
                })

                # Execute current step with appropriate agent
                step_type = step_info.get("type") if step_info else None
                executor = self.get_executor(step_type)
                
                # Stream agent assignment
                yield json.dumps({
                    "type": "agent_assignment",
                    "data": {
                        "step_id": f"step_{self.current_step_index}",
                        "agent_type": step_type or "primary",
                        "executor_key": getattr(executor, 'description', 'unknown')
                    }
                })
                
                step_result = await self._execute_step(executor, step_info)
                
                # Stream step completion
                yield json.dumps({
                    "type": "step_progress",
                    "data": {
                        "step_id": f"step_{self.current_step_index}",
                        "status": "completed",
                        "result": step_result
                    }
                })

                # Update todo file with step completion
                if self.todo_path and self.current_step_index is not None:
                    try:
                        await todo_manager.update_step_status(
                            self.todo_path,
                            f"step_{self.current_step_index}",
                            "DONE"
                        )
                        yield json.dumps({
                            "type": "todo_update",
                            "data": {
                                "todo_file": self.todo_path,
                                "action": "step_completed",
                                "step_id": f"step_{self.current_step_index}"
                            }
                        })
                    except Exception as e:
                        logger.warning(f"Failed to update todo file: {e}")

                # Check if agent wants to terminate
                if hasattr(executor, "state") and executor.state == AgentState.FINISHED:
                    yield json.dumps({
                        "type": "early_termination",
                        "data": {"reason": "Agent finished execution"}
                    })
                    break

        except Exception as e:
            logger.error(f"Error in PlanningFlow stream: {str(e)}")
            yield json.dumps({
                "type": "error",
                "data": {"error": f"Execution failed: {str(e)}"}
            })

    async def get_plan_status_stream(self) -> AsyncGenerator[str, None]:
        """Stream real-time plan status updates."""
        try:
            while True:
                plan_text = await self._get_plan_text()
                
                yield json.dumps({
                    "type": "plan_status",
                    "data": {
                        "plan_id": self.active_plan_id,
                        "status_text": plan_text,
                        "current_step": self.current_step_index,
                        "timestamp": time.time()
                    }
                })
                
                # Wait before next update
                await asyncio.sleep(5)  # Update every 5 seconds
                
        except Exception as e:
            logger.error(f"Error in plan status stream: {e}")
            yield json.dumps({
                "type": "error",
                "data": {"error": f"Plan status stream failed: {str(e)}"}
            })
