import asyncio
import argparse
from pathlib import Path
from metagpt.config2 import config
from metagpt.context import Context
from metagpt.roles import Architect, Engineer2
from metagpt.team import Team
from metagpt.logs import logger

async def main():
    parser = argparse.ArgumentParser(description="MetaGPT Build Runner")
    parser.add_argument("--session-id", required=True, help="Session ID")
    parser.add_argument("--workspace", required=True, help="Workspace path")
    args = parser.parse_args()

    workspace_path = Path(args.workspace)
    if not workspace_path.exists():
        logger.error(f"Workspace path does not exist: {workspace_path}")
        return

    # 1. Configure MetaGPT Workspace
    # This binds all File/Repo operations to the session workspace
    config.update_via_cli(
        project_path=str(workspace_path),
        project_name=f"session_{args.session_id}",
        inc=True, # Incremental mode to respect existing files
        reqa_file="",
        max_auto_summarize_code=0
    )
    
    # 2. Load Spec Files
    # We read these to construct the initial "Idea" / Context
    try:
        constitution = (workspace_path / "constitution.md").read_text(encoding="utf-8")
        spec_md = (workspace_path / "spec.md").read_text(encoding="utf-8")
        plan_md = (workspace_path / "plan.md").read_text(encoding="utf-8")
        tasks_md = (workspace_path / "tasks.md").read_text(encoding="utf-8")
        # research_md is optional context
        research_path = workspace_path / "research.md"
        research_md = research_path.read_text(encoding="utf-8") if research_path.exists() else ""
    except Exception as e:
        logger.error(f"Failed to read spec files: {e}")
        return

    # 3. Construct Build Context / Idea
    # We explicitly instruct the team to follow the specs and NOT do research
    build_instruction = f"""
    # Build Instruction
    You are a pure build team. Research is complete.
    Your goal is to implement the software exactly as described in the specifications.
    
    ## Constraints
    - Do NOT perform any web search or external research.
    - Use ONLY the provided specifications and local environment.
    - Write code to {workspace_path}/project (or appropriate subfolder).
    - You have access to Terminal and Editor tools. Use them to create files and run tests.
    
    ## Specifications
    
    ### Constitution
    {constitution}
    
    ### Requirements & Spec
    {spec_md}
    
    ### Implementation Plan
    {plan_md}
    
    ### Task Checklist
    {tasks_md}
    """

    # 4. Initialize Team
    ctx = Context(config=config)
    team = Team(context=ctx)
    
    # Hire Roles
    # Architect to interpret the plan and decompose tasks
    # Engineer2 to write code, run terminal commands, and use the editor
    team.hire([
        Architect(),
        Engineer2() 
    ])
    
    team.invest(investment=10.0)
    
    # 5. Run Project
    logger.info(f"🚀 Starting MetaGPT build for session {args.session_id} in {workspace_path}")
    await team.run(idea=build_instruction, n_round=20) # Increased round limit for build tasks

if __name__ == "__main__":
    asyncio.run(main())
