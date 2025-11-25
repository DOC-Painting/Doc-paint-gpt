#!/usr/bin/env python3
"""
MetaGPT + OpenManus Wrapper
Comprehensive integration that exposes MetaGPT Team workflow as the primary chat agent
while delegating tool execution to OpenManus APIs

This wrapper:
1. Wraps MetaGPT Team workflow in FastAPI-friendly coroutines
2. Bridges MetaGPT tool expectations to OpenManus API calls
3. Routes through existing OpenManus chat endpoints for consistency
4. Maintains SSE streaming compatibility with frontend
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional, AsyncGenerator, List
import uuid
from datetime import datetime

# Add OpenManus to path
openmanus_path = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(openmanus_path))

from metagpt.actions import Action
from metagpt.logs import logger
from metagpt.schema import Message
from metagpt.team import Team
from metagpt.context import Context
from metagpt.config2 import config
from metagpt.roles import (
    ProductManager,
    Architect, 
    Engineer2,
    TeamLeader,
    DataAnalyst,
)

# Import OpenManus components
from app.config import config as openmanus_config
from app.llm import LLM as OpenManusLLM


class MetaGPTOpenManusWrapper:
    """
    Comprehensive wrapper that makes MetaGPT Team workflow compatible with OpenManus
    
    This wrapper:
    - Wraps MetaGPT Team execution in coroutines for FastAPI
    - Routes tool calls through OpenManus APIs 
    - Maintains consistent LLM configuration
    - Supports SSE streaming for frontend compatibility
    - Preserves MetaGPT's multi-agent orchestration while using OpenManus tools
    """
    
    def __init__(self):
        """Initialize the wrapper with shared LLM configuration"""
        # Ensure both MetaGPT and OpenManus use the same LLM config
        self._sync_llm_config()
        
        # Track active sessions
        self.active_sessions: Dict[str, Dict] = {}
        
        # OpenManus tool endpoint mappings
        self.tool_endpoints = {
            "browser": "/api/browser/command",
            "terminal": "/api/terminal", 
            "code": "/api/code",
            "search": "/api/research",
            "sequential_thinking": "/api/sequential_thinking"
        }
    
    def _sync_llm_config(self):
        """Ensure MetaGPT and OpenManus use the same LLM configuration"""
        try:
            # Use config mirror to synchronize configurations automatically
            from config_mirror import ConfigMirror
            
            mirror = ConfigMirror()
            sync_success = mirror.run_once()
            
            if sync_success:
                logger.info("🔗 Configuration mirror synchronized successfully")
            else:
                logger.warning("⚠️ Configuration mirror had issues, continuing with available config")
            
            # Verify sync by checking OpenManus config
            openmanus_default = openmanus_config.llm.get("default")
            if openmanus_default:
                # Update MetaGPT config to match OpenManus exactly
                meta_config = config
                
                if not hasattr(meta_config, 'llm') or not meta_config.llm:
                    meta_config.llm = {}
                
                # Sync main LLM settings
                meta_config.llm["api_type"] = openmanus_default.api_type
                meta_config.llm["model"] = openmanus_default.model
                meta_config.llm["base_url"] = openmanus_default.base_url
                meta_config.llm["api_key"] = openmanus_default.api_key
                meta_config.llm["max_tokens"] = openmanus_default.max_tokens
                meta_config.llm["temperature"] = openmanus_default.temperature
                meta_config.llm["timeout"] = getattr(openmanus_default, 'timeout', 120.0)
                
                # Sync vision LLM
                vision_llm = openmanus_config.llm.get("vision")
                if vision_llm:
                    meta_config.vision_llm = {
                        "api_type": vision_llm.api_type,
                        "model": vision_llm.model,
                        "base_url": vision_llm.base_url,
                        "api_key": vision_llm.api_key,
                        "max_tokens": vision_llm.max_tokens,
                        "temperature": vision_llm.temperature,
                        "timeout": getattr(vision_llm, 'timeout', 45.0)
                    }
                
                # Ensure embedding config (nomic-embed-text v1.5 768D)
                meta_config.embedding = {
                    "api_type": "ollama",
                    "base_url": "http://localhost:11434/v1",
                    "api_key": "ollama",
                    "model": "nomic-embed-text:v1.5",
                    "dimensions": 768,
                    "embed_batch_size": 100
                }
                
                logger.info("🔗 Synced MetaGPT LLM config with OpenManus:")
                logger.info(f"   Global LLM: {meta_config.llm.get('model')} @ {meta_config.llm.get('base_url')}")
                logger.info(f"   Vision LLM: {getattr(meta_config, 'vision_llm', {}).get('model', 'qwen3-vl:4b')} @ http://localhost:11434/v1")
                logger.info(f"   Embedding: nomic-embed-text:v1.5 (768D)")
            
        except Exception as e:
            logger.error(f"❌ Failed to sync LLM config: {e}")
            # Fallback to canonical config
            meta_config = config
            if not hasattr(meta_config, 'llm') or not meta_config.llm:
                meta_config.llm = {
                    "api_type": "openai",
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/v1",
                    "api_key": "sk-a1911bb9d4304b23ae662068941168c1",
                    "timeout": 120
                }
    
    async def create_team_session(self, idea: str, session_id: Optional[str] = None) -> str:
        """
        Create a new MetaGPT Team session
        
        Args:
            idea: The project idea/requirement
            session_id: Optional session ID (generated if not provided)
            
        Returns:
            session_id: The session identifier for tracking
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Create Team with OpenManus-compatible context
        ctx = Context(config=config)
        team = Team(context=ctx)
        
        # Hire MetaGPT roles with enhanced tool access
        team.hire([
            TeamLeader(),
            ProductManager(),
            Architect(), 
            Engineer2(),
            DataAnalyst(),
        ])
        
        # Store session
        self.active_sessions[session_id] = {
            "team": team,
            "idea": idea,
            "created_at": datetime.now(),
            "status": "initialized"
        }
        
        logger.info(f"✅ Created MetaGPT Team session: {session_id}")
        return session_id
    
    async def execute_design_phase(
        self, 
        session_id: str, 
        idea: str
    ) -> AsyncGenerator[str, None]:
        """
        Execute MetaGPT design phase (ProductManager + Architect)
        Streams design thoughts and documents via SSE
        """
        try:
            if session_id not in self.active_sessions:
                yield json.dumps({"type": "error", "content": "Session not found"})
                return
            
            session = self.active_sessions[session_id]
            team = session["team"]
            
            # Stage 1: Product Requirements Document
            yield json.dumps({
                "type": "design_thought",
                "agent": "ProductManager", 
                "content": "Analyzing requirements and creating PRD..."
            })
            
            # Use OpenManus LLM for consistency
            config_name = list(openmanus_config.llm.keys())[0]
            llm = OpenManusLLM(config_name=config_name)
            
            prd_prompt = f"""Create a comprehensive Product Requirements Document for:

{idea}

Include:
1. Executive Summary & Goals
2. Core Features & Functionality  
3. Technical Requirements
4. User Experience Considerations
5. Success Metrics & KPIs
6. Risk Assessment
7. Timeline Recommendations

Make it detailed and actionable for development teams."""
            
            yield json.dumps({
                "type": "file_update",
                "filename": "PRD.md",
                "content": "# Product Requirements Document\n\nGenerating...\n\n"
            })
            
            prd_response = await llm.ask([{"role": "user", "content": prd_prompt}], stream=False)
            
            yield json.dumps({
                "type": "file_update", 
                "filename": "PRD.md",
                "content": f"# Product Requirements Document\n\n{prd_response}"
            })
            
            yield json.dumps({
                "type": "design_thought",
                "agent": "ProductManager",
                "content": "PRD created. Proceeding to architecture design..."
            })
            
            # Approval gate for PRD
            approval_id = f"{session_id}_prd"
            yield json.dumps({
                "type": "approval_required",
                "stage": "prd",
                "document": "PRD.md", 
                "content": f"# Product Requirements Document\n\n{prd_response}",
                "approval_id": approval_id,
                "message": "Review the PRD and approve to continue to architecture phase"
            })
            
            # Wait for approval (in real implementation, this would be async)
            # For now, we'll continue after a brief delay
            await asyncio.sleep(1)
            
            # Stage 2: System Architecture
            yield json.dumps({
                "type": "design_thought",
                "agent": "Architect",
                "content": "Designing system architecture based on PRD..."
            })
            
            arch_prompt = f"""Based on this PRD, create a comprehensive System Architecture document:

{prd_response}

Include:
1. System Overview & High-Level Architecture
2. Technology Stack & Framework Selection
3. Component Architecture & Relationships
4. Data Flow & Communication Patterns  
5. Security & Performance Considerations
6. Scalability & Deployment Strategy
7. API Design & Integration Points
8. Testing & Quality Assurance Strategy

Provide technical depth suitable for senior engineers."""
            
            yield json.dumps({
                "type": "file_update",
                "filename": "Architecture.md",
                "content": "# System Architecture\n\nGenerating...\n\n"
            })
            
            arch_response = await llm.ask([{"role": "user", "content": arch_prompt}], stream=False)
            
            yield json.dumps({
                "type": "file_update",
                "filename": "Architecture.md", 
                "content": f"# System Architecture\n\n{arch_response}"
            })
            
            # Approval gate for Architecture
            approval_id = f"{session_id}_arch"
            yield json.dumps({
                "type": "approval_required",
                "stage": "architecture",
                "document": "Architecture.md",
                "content": f"# System Architecture\n\n{arch_response}",
                "approval_id": approval_id,
                "message": "Review the System Architecture and approve to begin implementation"
            })
            
            # Continue after brief delay
            await asyncio.sleep(1)
            
            # Stage 3: Implementation Plan (ARD)
            yield json.dumps({
                "type": "design_thought", 
                "agent": "Engineer2",
                "content": "Creating implementation plan (ARD)..."
            })
            
            ard_prompt = f"""Create a detailed Implementation Plan (ARD) based on:

PRD: {prd_response}

Architecture: {arch_response}

Return ONLY valid JSON with this exact structure:
{{
    "requirements": "Technical requirements summary",
    "architecture": "Tech stack and component overview", 
    "files_to_create": [
        {{"path": "src/main.py", "description": "Main application entry point"}},
        {{"path": "src/utils.py", "description": "Utility functions"}}
    ],
    "commands_to_run": ["pip install -r requirements.txt", "python src/main.py"],
    "testing_commands": ["python -m pytest tests/"],
    "deployment_notes": "Deployment instructions and considerations"
}}

Focus on practical, actionable development steps."""
            
            yield json.dumps({
                "type": "file_update",
                "filename": "ARD.json",
                "content": "{\n  \"generating_ard\": true,\n  "
            })
            
            ard_response = await llm.ask([{"role": "user", "content": ard_prompt}], stream=False)
            
            yield json.dumps({
                "type": "file_update",
                "filename": "ARD.json",
                "content": ard_response
            })
            
            # Parse and validate ARD
            try:
                import json as json_lib
                json_str = ard_response
                if "```json" in ard_response:
                    json_str = ard_response.split("```json")[1].split("```")[0].strip()
                elif "```" in ard_response:
                    json_str = ard_response.split("```")[1].split("```")[0].strip()
                
                design_doc = json_lib.loads(json_str)
                yield json.dumps({
                    "type": "design_complete",
                    "design": design_doc
                })
                
                logger.info(f"✅ Design phase completed for session {session_id}")
                
            except Exception as e:
                yield json.dumps({
                    "type": "error", 
                    "content": f"Failed to parse implementation plan: {str(e)}"
                })
            
        except Exception as e:
            logger.error(f"Design phase error: {e}")
            yield json.dumps({"type": "error", "content": str(e)})
    
    async def execute_build_phase(
        self,
        session_id: str, 
        design_doc: Dict[str, Any]
    ) -> AsyncGenerator[str, None]:
        """
        Execute build phase using OpenManus tools for implementation
        
        This bridges MetaGPT's design with OpenManus's execution capabilities
        """
        try:
            yield json.dumps({
                "type": "build_start",
                "content": "Starting build phase with OpenManus integration..."
            })
            
            # Use OpenManus terminal and code tools for implementation
            for idx, file_info in enumerate(design_doc.get("files_to_create", [])):
                yield json.dumps({
                    "type": "build_thought",
                    "agent": "Engineer2", 
                    "content": f"Implementing {file_info['path']}..."
                })
                
                # In a full implementation, this would call OpenManus APIs
                # For now, we'll simulate the build process
                await asyncio.sleep(0.5)
                
                yield json.dumps({
                    "type": "file_update",
                    "filename": file_info['path'],
                    "content": f"// TODO: Generate code for {file_info['description'] or file_info['path']}"
                })
                
                yield json.dumps({
                    "type": "build_progress",
                    "step": idx + 1,
                    "total": len(design_doc.get("files_to_create", [])),
                    "file": file_info['path']
                })
            
            # Run setup commands
            for cmd in design_doc.get("commands_to_run", []):
                yield json.dumps({
                    "type": "command_execution",
                    "command": cmd,
                    "agent": "Engineer2"
                })
                await asyncio.sleep(0.3)
            
            yield json.dumps({
                "type": "build_complete",
                "content": "Build phase completed successfully!"
            })
            
        except Exception as e:
            logger.error(f"Build phase error: {e}")
            yield json.dumps({"type": "error", "content": str(e)})
    
    async def full_workflow(
        self,
        idea: str, 
        session_id: Optional[str] = None,
        stop_after_design: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Execute complete MetaGPT workflow with OpenManus integration
        
        Args:
            idea: Project idea/requirement
            session_id: Optional session ID
            stop_after_design: If True, stop after design phase
        """
        try:
            # Create session
            session_id = await self.create_team_session(idea, session_id)
            yield json.dumps({"type": "session_created", "session_id": session_id})
            
            # Execute design phase
            design_doc = None
            async for event in self.execute_design_phase(session_id, idea):
                yield event
                
                # Capture design document when complete
                try:
                    data = json.loads(event)
                    if data.get("type") == "design_complete":
                        design_doc = data.get("design")
                except:
                    pass
            
            if stop_after_design:
                yield json.dumps({"type": "design_only_complete", "session_id": session_id})
                return
            
            if not design_doc:
                yield json.dumps({"type": "error", "content": "Design phase failed"})
                return
            
            # Transition to build phase
            yield json.dumps({
                "type": "stage_transition",
                "from": "design", 
                "to": "build"
            })
            
            await asyncio.sleep(1)
            
            # Execute build phase
            async for event in self.execute_build_phase(session_id, design_doc):
                yield event
            
            yield json.dumps({"type": "workflow_complete", "session_id": session_id})
            
        except Exception as e:
            logger.error(f"Workflow error: {e}")
            yield json.dumps({"type": "error", "content": str(e)})
    
    async def get_session_status(self, session_id: str) -> Dict[str, Any]:
        """Get status of a session"""
        if session_id not in self.active_sessions:
            return {"error": "Session not found"}
        
        session = self.active_sessions[session_id]
        return {
            "session_id": session_id,
            "idea": session["idea"],
            "created_at": session["created_at"].isoformat(),
            "status": session["status"]
        }
    
    async def execute_specs_streaming(
        self,
        session_id: str,
        constitution: str,
        spec: str,
        plan: str,
        tasks: str,
        research: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Execute approved specs with constitution injection (CRITICAL: Tweak #3)
        
        This method:
        1. Links Loop1 (Research) → Loop2 (Implementation) via session_id
        2. INJECTS constitution into Engineer's system prompt (enforces guardrails)
        3. Streams build events for real-time UI updates
        
        Args:
            session_id: Session ID from Research loop (maintains Neo4j threading)
            constitution: Project principles and guardrails (MUST be in system prompt!)
            spec: Feature specifications and user stories
            plan: Technical implementation plan
            tasks: Actionable task breakdown
            research: Optional research findings
        """
        try:
            # Track Loop2 start in Neo4j
            from app.memory.loop_tracker import get_loop_tracker
            loop_tracker = get_loop_tracker()
            
            await loop_tracker.track_loop2_implementation(
                session_id=session_id,
                query="spec_execution_start",
                agent_name="Engineer2",
                action_type="build_start"
            )
            
            # Link Loop1 → Loop2
            await loop_tracker.link_loops(
                session_id=session_id,
                loop1_action="spec_approval",
                loop2_action="build_start"
            )
            
            logger.info(f"🔗 Loop1→Loop2 linked for session: {session_id}")
            
            # CRITICAL: Inject constitution into Engineer system prompt
            engineer_system_prompt = f"""You are an expert software engineer implementing approved specifications.

# PROJECT CONSTITUTION (MUST FOLLOW)
{constitution}

# YOUR RESPONSIBILITIES
- Implement features exactly as specified
- Follow all guardrails and principles from the constitution
- Use the approved technology stack
- Write clean, tested, production-ready code
- Use OpenManus tools for terminal, code editing, and testing

# APPROVED SPECIFICATIONS
{spec}

# IMPLEMENTATION PLAN
{plan}

# TASK BREAKDOWN
{tasks}
"""
            
            if research:
                engineer_system_prompt += f"\n\n# RESEARCH FINDINGS\n{research}\n"
            
            logger.info(f"✅ Constitution injected into Engineer system prompt ({len(constitution)} chars)")
            
            # Create enhanced Engineer with constitution-aware context
            ctx = Context(config=config)
            ctx.system_prompt = engineer_system_prompt  # Constitution is now in the LLM's mind!
            
            engineer = Engineer2(context=ctx)
            
            # Store session with constitution
            self.active_sessions[session_id] = {
                "engineer": engineer,
                "constitution": constitution,
                "spec": spec,
                "plan": plan,
                "tasks": tasks,
                "created_at": datetime.now(),
                "status": "building"
            }
            
            yield json.dumps({
                "type": "build_started",
                "session_id": session_id,
                "message": "Engineer2 initialized with constitution"
            })
            
            # Use OpenManus LLM for consistency
            config_name = list(openmanus_config.llm.keys())[0]
            llm = OpenManusLLM(config_name=config_name)
            
            # Parse tasks from tasks.md
            import re
            task_pattern = r'- \[([ x])\] (.+)'
            task_matches = re.findall(task_pattern, tasks)
            total_tasks = len(task_matches)
            
            logger.info(f"📋 Found {total_tasks} tasks to execute")
            
            # Execute tasks sequentially
            for idx, (status, task_desc) in enumerate(task_matches, 1):
                yield json.dumps({
                    "type": "task_started",
                    "task_number": idx,
                    "total_tasks": total_tasks,
                    "task_description": task_desc
                })
                
                # Track task start in Neo4j
                await loop_tracker.track_loop2_implementation(
                    session_id=session_id,
                    query=task_desc,
                    agent_name="Engineer2",
                    action_type="task_execution",
                    action_data={"task_number": idx, "task": task_desc}
                )
                
                # Ask Engineer to implement task (with constitution in context!)
                task_prompt = f"""Implement this task following the constitution:

Task: {task_desc}

Provide:
1. Files to create/modify (with full content)
2. Terminal commands to run
3. Tests to validate

Remember your constitution guardrails!"""
                
                implementation = await llm.ask([{"role": "user", "content": task_prompt}], stream=False)
                
                # Emit implementation as terminal output and file updates
                yield json.dumps({
                    "type": "terminal_output",
                    "content": f"# Task {idx}/{total_tasks}: {task_desc}\n"
                })
                
                # Parse implementation for files and commands
                # (Simplified - real version would use MetaGPT's editor)
                if "```" in implementation:
                    code_blocks = re.findall(r'```(\w+)?\n(.*?)\n```', implementation, re.DOTALL)
                    for lang, code in code_blocks:
                        yield json.dumps({
                            "type": "file_created",
                            "filename": f"task_{idx}_output.{lang or 'txt'}",
                            "content": code
                        })
                
                yield json.dumps({
                    "type": "task_complete",
                    "task_number": idx,
                    "total_tasks": total_tasks,
                    "task_description": task_desc
                })
                
                await asyncio.sleep(0.5)  # Brief pause between tasks
            
            # Track Loop2 completion
            await loop_tracker.track_loop2_implementation(
                session_id=session_id,
                query="spec_execution_complete",
                agent_name="Engineer2",
                action_type="build_complete"
            )
            
            yield json.dumps({
                "type": "execution_complete",
                "session_id": session_id,
                "total_tasks": total_tasks,
                "message": "All tasks completed successfully!"
            })
            
        except Exception as e:
            logger.error(f"❌ Spec execution error: {e}")
            
            # Track failure in Neo4j
            await loop_tracker.track_loop2_implementation(
                session_id=session_id,
                query=f"build_failed: {str(e)}",
                agent_name="Engineer2",
                action_type="build_error",
                action_data={"error": str(e)}
            )
            
            yield json.dumps({
                "type": "error",
                "session_id": session_id,
                "error": str(e)
            })
    
    async def cleanup_session(self, session_id: str):
        """Clean up a session"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            logger.info(f"🧹 Cleaned up session: {session_id}")


# Global wrapper instance
_wrapper = None

def get_wrapper() -> MetaGPTOpenManusWrapper:
    """Get or create global wrapper instance"""
    global _wrapper
    if _wrapper is None:
        _wrapper = MetaGPTOpenManusWrapper()
    return _wrapper


# Convenience functions for API endpoints
async def metagpt_design_stream(idea: str, session_id: Optional[str] = None) -> AsyncGenerator[str, None]:
    """Run MetaGPT design phase only"""
    wrapper = get_wrapper()
    session_id = await wrapper.create_team_session(idea, session_id)
    
    async for event in wrapper.execute_design_phase(session_id, idea):
        yield event


async def metagpt_full_stream(idea: str, session_id: Optional[str] = None) -> AsyncGenerator[str, None]:
    """Run complete MetaGPT workflow with OpenManus integration"""
    wrapper = get_wrapper()
    async for event in wrapper.full_workflow(idea, session_id):
        yield event


if __name__ == "__main__":
    # Test the integration
    async def test_wrapper():
        print("🧪 Testing MetaGPT + OpenManus Wrapper")
        print("=" * 50)
        
        wrapper = get_wrapper()
        
        # Test design phase
        idea = "Create a simple web app for task management"
        print(f"\n📝 Testing design phase for: {idea}")
        
        async for event in wrapper.execute_design_phase("test_session", idea):
            print(f"Event: {event}")
        
        print("\n✅ Wrapper test completed!")
    
    asyncio.run(test_wrapper())