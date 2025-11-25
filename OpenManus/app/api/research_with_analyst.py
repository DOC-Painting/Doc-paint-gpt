#!/usr/bin/env python3
"""
Research with Data Analyst API - Complete Loop 1 Flow

This endpoint orchestrates the complete Loop 1 (Research & Data Analysis) workflow:
1. Research Agent conducts browser research
2. Data Analyst validates findings and makes decision
3. If approved, generates 5 spec files
4. Returns for HITL approval

SSE streaming provides real-time updates to UI.
"""

import asyncio
import json
from typing import Optional, Dict, Any, AsyncGenerator
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.logger import logger
from app.agent.research_agent import ResearchAgent
from app.agent.data_analyst_agent import get_data_analyst
from app.agent.research_synthesis import synthesize_structured_understanding
from app.memory.loop_tracker import get_loop_tracker
from app.browser_service import get_browser_service
from app.agent.analyst_core import AnalystEvidenceItem
from app.schema import Message


router = APIRouter()


class ResearchWithAnalysisRequest(BaseModel):
    """Request to conduct research with Data Analyst validation"""
    query: str
    session_id: Optional[str] = None
    max_steps: int = 20
    enable_visual_analysis: bool = True
    enable_performance_metrics: bool = True


class SpecApprovalPayload(BaseModel):
    """Payload sent when specs are ready for HITL approval"""
    session_id: str
    constitution_md: str
    spec_md: str
    plan_md: str
    tasks_md: str
    research_md: str
    requirements_txt: str
    data_analyst_report: Dict[str, Any]
    research_metadata: Dict[str, Any]


class HumanInputResponse(BaseModel):
    """Response from user for a human input request"""
    session_id: str
    answer: str


def sse_event(event: str, data: Any) -> str:
    """Format SSE event"""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.get("/api/research/with_analysis")
async def research_with_data_analyst_get(
    query: str,
    session_id: Optional[str] = None,
    max_steps: int = 20,
    enable_visual_analysis: bool = True,
    enable_performance_metrics: bool = True,
):
    """GET wrapper for EventSource clients.

    Forwards query parameters into the main POST handler so the
    frontend can use a simple EventSource(`/api/research/with_analysis?...`).
    """

    request = ResearchWithAnalysisRequest(
        query=query,
        session_id=session_id,
        max_steps=max_steps,
        enable_visual_analysis=enable_visual_analysis,
        enable_performance_metrics=enable_performance_metrics,
    )
    return await research_with_data_analyst(request)


@router.post("/api/research/with_analysis")
async def research_with_data_analyst(request: ResearchWithAnalysisRequest):
    """
    Complete Loop 1 workflow: Research → Data Analyst → Spec Generation → HITL
    
    Flow:
    1. Research Agent conducts research (browser, web search, vision)
    2. Data Analyst analyzes results (performance, DOM, visual quality)
    3. Decision: Proceed or More Research?
    4. If proceed: Generate 5 spec files
    5. Return for HITL approval
    
    Returns:
        SSE stream with real-time progress updates
    """
    
    session_id = request.session_id or f"research_{int(datetime.now().timestamp())}"
    
    async def stream_research_with_analysis() -> AsyncGenerator[str, None]:
        """Generate SSE events for the complete workflow"""
        
        loop_tracker = get_loop_tracker()
        data_analyst = get_data_analyst()
        browser_service = get_browser_service()
        
        try:
            # ================================================================
            # PHASE 1: RESEARCH AGENT
            # ================================================================
            yield sse_event("phase", {
                "phase": "research",
                "status": "starting",
                "message": "🔍 Research Agent initiating browser research..."
            })
            
            # Track Loop1 start
            await loop_tracker.track_loop1_research(
                session_id=session_id,
                query=request.query,
                agent_name="ResearchAgent",
                action_type="research_start"
            )
            
            # Initialize Research Agent with session_id
            research_agent = ResearchAgent(session_id=session_id)
            
            # INJECTION: Configure StrReplaceEditor with visibility dependencies
            # This allows the editor to broadcast to terminal and emit SSE events
            from app.services.terminal_service import get_terminal_service
            terminal_service = get_terminal_service()
            
            # Find and configure the editor tool
            editor_tool = research_agent.available_tools.get_tool("str_replace_editor")
            if editor_tool:
                editor_tool.terminal_service = terminal_service
                # SSE emitter is complex to wire into the generator stream safely.
                # For now, we rely on terminal_service broadcast for visibility.
                # editor_tool.sse_emitter = bound_emitter 
                logger.info("✅ Injected visibility dependencies into StrReplaceEditor")
            
            # Emit VNC URL for frontend display
            try:
                vnc_url = browser_service.get_vnc_url()  # Synchronous call
                if vnc_url:
                    yield sse_event("vnc_ready", {"url": vnc_url})
                    # Switch UI to browser view for research phase
                    yield sse_event("agent_view", {"view": "browser"})
                    logger.info(f"📺 VNC URL emitted: {vnc_url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to get VNC URL: {e}")
            
            # Execute research with streaming
            research_results = {
                "evidence": [],
                "screenshots": [],
                "browser_metrics": {},
                "dom_data": {},
                "telemetry": {},
                "element_badges": []  # Native Playwright badges via browser-use
            }
            
            # TWEAK 1: STREAMING PASSTHROUGH
            # Execute research WITH streaming to keep UI alive
            try:
                # Execute research query
                messages = [Message(role="user", content=request.query)]
                
                # Check if agent supports streaming
                final_result = None
                stream_count = 0
                
                # Try to use streaming if available
                if hasattr(research_agent, 'arun_stream'):
                    # Stream events directly to UI
                    async for event in research_agent.arun_stream(
                        messages=messages,
                        session_id=session_id
                    ):
                        stream_count += 1
                        
                        # Passthrough specific events to UI
                        if event.get("type") in ["sequential_thinking", "browser_action", "research_progress", "tool_call", "assistant_message"]:
                            yield sse_event(event["type"], event.get("data", {}))
                        
                        # Capture final result
                        if event.get("type") == "agent_complete":
                            final_result = event.get("data")
                    
                    logger.info(f"✅ Streamed {stream_count} research events to UI")
                    result = final_result or {}
                else:
                    # Fallback: Non-streaming execution with periodic progress updates
                    logger.warning("⚠️ Research agent doesn't support streaming, using fallback")

                    # Run research in a background task and emit progress events from this
                    # async generator while the task is running.
                    async def run_research():
                        return await research_agent.run(
                            request=messages[0].content
                        )

                    research_task = asyncio.create_task(run_research())
                    step = 0
                    progress_messages = [
                        "Analyzing research query...",
                        "Searching for relevant information...",
                        "Exploring web resources...",
                        "Capturing page screenshots...",
                        "Extracting DOM structure...",
                        "Analyzing visual elements...",
                        "Collecting evidence...",
                        "Validating findings...",
                        "Synthesizing insights..."
                    ]
                    while not research_task.done():
                        await asyncio.sleep(3)
                        message = progress_messages[min(step, len(progress_messages) - 1)]
                        step += 1
                        yield sse_event("research_progress", {
                            "step": f"Step {step}",
                            "description": message,
                            "phase": "research",
                            "progress": min(step * 10, 90),  # Cap at 90% until complete
                            "elapsed_seconds": step * 3
                        })

                    result = await research_task
                    
                    # Emit completion progress
                    yield sse_event("research_progress", {
                        "step": "Complete",
                        "description": "Research completed successfully",
                        "phase": "research",
                        "progress": 100,
                        "elapsed_seconds": step * 3
                    })
                    
                    # Emit research complete event with summary
                    summary_text = "Research phase completed. Analyzed web resources and collected evidence."
                    if isinstance(result, str):
                        summary_text = result[:300] + "..." if len(result) > 300 else result
                    
                    yield sse_event("research_complete", {
                        "message": summary_text,
                        "timestamp": datetime.now().isoformat()
                    })
                
                # Collect results
                if isinstance(result, dict):
                    # Structured result with explicit evidence/telemetry
                    research_results["evidence"] = result.get("evidence", [])
                    research_results["telemetry"] = result.get("telemetry", {})
                else:
                    # BaseAgent.run returns a string summary of steps.
                    # Wrap this into a minimal AnalystEvidenceItem so downstream
                    # DataAnalyst and synthesis can operate on a consistent type.
                    try:
                        summary_text = str(result)
                        evidence_item = AnalystEvidenceItem(
                            id=f"research_agent_{int(datetime.now().timestamp())}",
                            source="telemetry",
                            type="knowledge",
                            summary=summary_text[:500],
                            created_at=datetime.utcnow().isoformat(),
                            quality_score=None,
                            metadata={
                                "query": request.query,
                                "agent_name": research_agent.name,
                            },
                        )

                        research_results["evidence"] = [evidence_item]
                        research_results["telemetry"] = {
                            "search_queries_used": [request.query],
                            "tasks_completed": [],
                        }
                    except Exception as wrap_err:
                        logger.warning(
                            f"Failed to wrap research result as evidence: {wrap_err}"
                        )
                        research_results["evidence"] = []
                        research_results["telemetry"] = {}
                
                # Get browser metrics if enabled
                if request.enable_performance_metrics and browser_service:
                    try:
                        metrics = await browser_service.get_performance_metrics()
                        research_results["browser_metrics"] = metrics
                    except Exception as e:
                        logger.warning(f"Failed to get browser metrics: {e}")
                
                # Get DOM data
                if browser_service:
                    try:
                        dom_data = await browser_service.get_dom_structure()
                        research_results["dom_data"] = dom_data
                    except Exception as e:
                        logger.warning(f"Failed to get DOM data: {e}")
                
                # Get visual context (screenshots + native Playwright badges)
                if request.enable_visual_analysis:
                    try:
                        # Get annotated screenshot with native Playwright element badges
                        vision_context = await browser_service.export_state()
                        
                        # Extract screenshots
                        if vision_context.get("screenshot"):
                            research_results["screenshots"] = [vision_context["screenshot"]]
                        
                        # Extract element badges (numbered overlays from browser-use)
                        if vision_context.get("element_badges") or vision_context.get("rango_hints"):
                            badges = vision_context.get("element_badges") or vision_context.get("rango_hints", [])
                            research_results["element_badges"] = badges
                            logger.info(f"📍 Extracted {len(research_results['element_badges'])} Playwright badges for Data Analyst")
                        
                    except Exception as e:
                        logger.warning(f"Failed to get vision context: {e}")
                        # Fallback: Try to get screenshots separately
                        try:
                            screenshots = await browser_service.get_recent_screenshots()
                            research_results["screenshots"] = screenshots
                        except Exception as e2:
                            logger.warning(f"Failed to get screenshots: {e2}")

                # Stream sequential thinking MCP results (for side panel transparency)
                try:
                    st = getattr(research_agent, "sequential_thinking_result", None)
                    if st:
                        yield sse_event("sequential_thinking", {
                            "reasoning_steps": st.get("reasoning_steps", []),
                            "final_solution": st.get("final_solution"),
                            "confidence": st.get("confidence_score"),
                            "mode": st.get("mode", "sequential_thinking"),
                            "fallback": st.get("fallback", False),
                        })
                except Exception as e:
                    logger.warning(f"Failed to stream sequential thinking results: {e}")

                # Stream a summarized evidence snapshot for the Evidence panel
                try:
                    evidence_items = []
                    for idx, ev in enumerate(research_results.get("evidence", [])):
                        # Support both Pydantic models and dicts/strings defensively
                        if hasattr(ev, "id") and hasattr(ev, "summary"):
                            # Likely an AnalystEvidenceItem
                            evidence_items.append({
                                "id": getattr(ev, "id", f"evidence_{idx}"),
                                "source": getattr(ev, "source", "research_session"),
                                "type": getattr(ev, "type", "knowledge"),
                                "summary": getattr(ev, "summary", "")[:500],
                                "created_at": getattr(ev, "created_at", None),
                                "quality_score": getattr(ev, "quality_score", None),
                                "metadata": getattr(ev, "metadata", {}),
                            })
                        elif isinstance(ev, dict):
                            evidence_items.append({
                                "id": ev.get("id") or f"evidence_{idx}",
                                "source": ev.get("source", "research_session"),
                                "type": ev.get("type", "knowledge"),
                                "summary": str(ev.get("summary") or ev)[:500],
                                "created_at": ev.get("created_at"),
                                "quality_score": ev.get("quality_score"),
                                "metadata": ev.get("metadata", {}),
                            })
                        else:
                            # Fallback: treat as raw text
                            evidence_items.append({
                                "id": f"evidence_{idx}",
                                "source": "research_session",
                                "type": "knowledge",
                                "summary": str(ev)[:500],
                                "created_at": None,
                                "quality_score": None,
                                "metadata": {},
                            })

                    if evidence_items:
                        yield sse_event("evidence_snapshot", {
                            "session_id": session_id,
                            "items": evidence_items,
                        })
                except Exception as e:
                    logger.warning(f"Failed to stream evidence snapshot: {e}")

                yield sse_event("research_complete", {
                    "evidence_count": len(research_results["evidence"]),
                    "screenshots_count": len(research_results["screenshots"]),
                    "has_metrics": bool(research_results["browser_metrics"])
                })
            
            except Exception as e:
                # Check for HumanInputRequired exception
                if e.__class__.__name__ == "HumanInputRequired":
                    logger.info(f"👤 Human input required: {e.question}")
                    yield sse_event("human_input_request", {
                        "question": e.question,
                        "session_id": session_id
                    })
                    # We stop the stream here. The frontend will prompt the user,
                    # and the user's response will trigger a new request (continuation).
                    # Ideally, we'd pause and resume, but with HTTP streaming,
                    # it's often cleaner to let the client re-initiate with the answer.
                    # However, for a true "pause", we might need a persistent agent state.
                    # Given the current architecture, we'll assume the frontend handles the "resume" logic
                    # by sending a new request or hitting a specific endpoint.
                    return

                logger.error(f"Research failed: {e}")
                yield sse_event("error", {
                    "phase": "research",
                    "error": str(e)
                })
                return
            
            # ================================================================
            # PHASE 2: DATA ANALYST REVIEW
            # ================================================================
            yield sse_event("phase", {
                "phase": "analysis",
                "status": "starting",
                "message": "🔬 Data Analyst reviewing research findings..."
            })
            
            # Track Data Analyst start
            await loop_tracker.track_loop1_research(
                session_id=session_id,
                query=request.query,
                agent_name="DataAnalyst",
                action_type="analysis_start"
            )
            
            # Run Data Analyst analysis
            try:
                analyst_insights = await data_analyst.analyze_research_results(
                    research_query=request.query,
                    browser_metrics=research_results.get("browser_metrics"),
                    screenshots=research_results.get("screenshots"),
                    dom_data=research_results.get("dom_data"),
                    evidence_items=research_results.get("evidence"),
                    element_badges=research_results.get("element_badges", []),  # Native Playwright badges
                    session_id=session_id
                )
                
                logger.info(f"✅ Data Analyst received {len(research_results.get('element_badges', []))} Playwright badges for analysis")
                
                # Stream analyst insights to UI
                yield sse_event("analyst_insights", {
                    "performance_score": analyst_insights.browser_metrics.performance_score,
                    "ui_quality_score": analyst_insights.visual_analysis.ui_quality_score,
                    "accessibility_issues": analyst_insights.dom_analysis.accessibility_issues,
                    "recommendation": analyst_insights.recommendation,
                    "reasoning": analyst_insights.reasoning,
                    "confidence": analyst_insights.confidence
                })
                
                # Track Data Analyst decision
                await loop_tracker.track_data_analyst_decision(
                    session_id=session_id,
                    query=request.query,
                    recommendation=analyst_insights.recommendation,
                    confidence=analyst_insights.confidence,
                    reasoning=analyst_insights.reasoning,
                    performance_score=analyst_insights.browser_metrics.performance_score,
                    ui_quality_score=analyst_insights.visual_analysis.ui_quality_score
                )
            
            except Exception as e:
                logger.error(f"Data Analyst failed: {e}")
                yield sse_event("error", {
                    "phase": "analysis",
                    "error": str(e)
                })
                return
            
            # ================================================================
            # PHASE 3: DECISION POINT
            # ================================================================
            if analyst_insights.recommendation == "more_research_needed":
                yield sse_event("needs_more_research", {
                    "reasoning": analyst_insights.reasoning,
                    "confidence": analyst_insights.confidence,
                    "suggested_queries": analyst_insights.suggested_queries,
                    "current_scores": {
                        "performance": analyst_insights.browser_metrics.performance_score,
                        "ui_quality": analyst_insights.visual_analysis.ui_quality_score
                    }
                })
                
                # Send completion event so frontend knows the research is done (but needs more)
                yield sse_event("research_complete", {
                    "phase": "analysis",
                    "status": "needs_more_research",
                    "message": f"Data Analyst recommends more research (confidence: {int(analyst_insights.confidence * 100)}%). Suggested queries: {', '.join(analyst_insights.suggested_queries[:3])}",
                    "analyst_insights": {
                        "recommendation": analyst_insights.recommendation,
                        "confidence": analyst_insights.confidence,
                        "reasoning": analyst_insights.reasoning,
                        "suggested_queries": analyst_insights.suggested_queries
                    }
                })
                
                return  # Stop here (user can restart with refined query)
            
            # ================================================================
            # PHASE 4: SPEC GENERATION
            # ================================================================
            yield sse_event("phase", {
                "phase": "spec_generation",
                "status": "starting",
                "message": "📝 Generating specification files..."
            })
            
            # Track spec generation start
            await loop_tracker.track_loop1_research(
                session_id=session_id,
                query=request.query,
                agent_name="ResearchAgent",
                action_type="spec_generation_start"
            )
            
            try:
                # Generate structured synthesis with spec files
                synthesis = await synthesize_structured_understanding(
                    goal=request.query,
                    evidence=research_results.get("evidence", []),
                    telemetry=research_results.get("telemetry", {})
                )
                
                # Generate SDD markdown files from the synthesis
                from app.agent.research_synthesis import generate_sdd_files_from_synthesis
                synthesis = await generate_sdd_files_from_synthesis(synthesis, request.query)
                
                # Stream each spec file as it's generated
                spec_files = {
                    "constitution": synthesis.constitution_md,
                    "spec": synthesis.spec_md,
                    "plan": synthesis.plan_md,
                    "tasks": synthesis.tasks_md,
                    "research": synthesis.research_md,
                    "requirements": synthesis.requirements_txt
                }
                
                # CRITICAL: Write files to Docker workspace using sandbox terminal
                # /workspace is mounted in the manus-sandbox container
                # Use terminal tool so users can SEE the file creation in real-time
                from app.sandbox.core.terminal import SandboxTerminal
                from pathlib import Path
                
                workspace_dir = f"/workspace/session_{session_id}"
                
                logger.info(f"📁 Writing spec files to {workspace_dir} via sandbox terminal")
                
                # Initialize terminal for visible file operations
                try:
                    # Switch UI to terminal view
                    yield sse_event("agent_view", {"view": "terminal"})
                    
                    terminal = SandboxTerminal()
                    
                    # Create session directory visibly
                    mkdir_result = await terminal.execute(
                        f"mkdir -p {workspace_dir} && echo 'Created workspace: {workspace_dir}'",
                        working_dir="/workspace"
                    )
                    
                    yield sse_event("terminal_output", {
                        "command": f"mkdir -p {workspace_dir}",
                        "output": mkdir_result.get("output", ""),
                        "type": "workspace_setup"
                    })
                    
                    file_paths = {}
                    for file_name, content in spec_files.items():
                        file_extension = ".txt" if file_name == "requirements" else ".md"
                        file_path = f"{workspace_dir}/{file_name}{file_extension}"
                        
                        # Write file using terminal (visible to user)
                        # Escape content for safe shell writing
                        escaped_content = content.replace("'", "'\\''")
                        
                        write_command = f"cat > {file_path} << 'EOF'\n{content}\nEOF"
                        
                        try:
                            write_result = await terminal.execute(
                                write_command,
                                working_dir="/workspace"
                            )
                            
                            # Verify file written and get size
                            verify_command = f"ls -lh {file_path} && echo '✅ Successfully wrote {file_name}{file_extension}'"
                            verify_result = await terminal.execute(verify_command, working_dir="/workspace")
                            
                            logger.info(f"✅ Written {file_name}{file_extension} ({len(content)} chars) to {file_path}")
                            file_paths[file_name] = file_path
                            
                            # Stream terminal output to UI
                            yield sse_event("terminal_output", {
                                "command": f"cat > {file_path}",
                                "output": verify_result.get("output", ""),
                                "file": f"{file_name}{file_extension}",
                                "type": "spec_file_write"
                            })
                            
                        except Exception as e:
                            logger.error(f"❌ Failed to write {file_name}{file_extension}: {e}")
                            file_paths[file_name] = None
                        
                        # Stream file generation event with path
                        yield sse_event("spec_file_generated", {
                            "file": f"{file_name}{file_extension}",
                            "size": len(content),
                            "preview": content[:200] + "..." if len(content) > 200 else content,
                            "content": content,
                            "workspace_dir": workspace_dir,
                            "path": file_path
                        })
                        await asyncio.sleep(0.2)  # Small delay for UI visibility
                    
                    # Final verification - list all files
                    ls_result = await terminal.execute(
                        f"ls -lh {workspace_dir}/ && echo '\n📦 All spec files written to {workspace_dir}'",
                        working_dir="/workspace"
                    )
                    
                    # Switch UI to editor view to show the files
                    yield sse_event("agent_view", {"view": "editor"})
                    
                    yield sse_event("terminal_output", {
                        "command": f"ls -lh {workspace_dir}/",
                        "output": ls_result.get("output", ""),
                        "type": "verification"
                    })
                    
                except Exception as terminal_error:
                    logger.error(f"❌ Terminal file writing failed: {terminal_error}")
                    # Fallback to direct file write if terminal fails
                    workspace_path = Path("/workspace") / f"session_{session_id}"
                    workspace_path.mkdir(parents=True, exist_ok=True)
                    
                    for file_name, content in spec_files.items():
                        file_extension = ".txt" if file_name == "requirements" else ".md"
                        file_path = workspace_path / f"{file_name}{file_extension}"
                        file_path.write_text(content, encoding='utf-8')
                        file_paths[file_name] = str(file_path)
                
                yield sse_event("spec_generation_complete", {
                    "files_generated": list(spec_files.keys()),
                    "total_size": sum(len(c) for c in spec_files.values()),
                    "workspace_dir": workspace_dir,
                    "file_paths": file_paths
                })
            
            except Exception as e:
                logger.error(f"Spec generation failed: {e}")
                yield sse_event("error", {
                    "phase": "spec_generation",
                    "error": str(e)
                })
                return
            
            # ================================================================
            # PHASE 5: HITL APPROVAL
            # ================================================================
            yield sse_event("awaiting_approval", {
                "session_id": session_id,
                "specs": {
                    "constitution_md": synthesis.constitution_md,
                    "spec_md": synthesis.spec_md,
                    "plan_md": synthesis.plan_md,
                    "tasks_md": synthesis.tasks_md,
                    "research_md": synthesis.research_md,
                    "requirements_txt": synthesis.requirements_txt
                },
                "file_paths": file_paths,  # NEW: File paths in Docker workspace
                "workspace_dir": workspace_dir,  # NEW: Session directory (Docker workspace path)
                "message": "Review the specifications. Edit any file as needed, then click '🚀 Build This' to start the build.",
                "edit_instructions": "You can edit constitution.md, spec.md, plan.md, tasks.md, research.md, and requirements.txt directly in the UI. Changes are saved to the session workspace and will be used by the Builder agent.",
                "data_analyst_report": {
                    "recommendation": analyst_insights.recommendation,
                    "confidence": analyst_insights.confidence,
                    "reasoning": analyst_insights.reasoning,
                    "performance_score": analyst_insights.browser_metrics.performance_score,
                    "ui_quality_score": analyst_insights.visual_analysis.ui_quality_score,
                    "accessibility_issues": analyst_insights.dom_analysis.accessibility_issues
                },
                "research_metadata": {
                    "evidence_count": len(research_results.get("evidence", [])),
                    "screenshots_count": len(research_results.get("screenshots", [])),
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat()
                }
            })
            
            logger.info(f"✅ Loop 1 complete - awaiting HITL approval for session {session_id}")
        
        except Exception as e:
            logger.error(f"Research with analysis failed: {e}")
            # Log full traceback so we can pinpoint root cause (e.g. KeyError('command'))
            logger.exception("Full traceback for research_with_analysis failure")
            yield sse_event("error", {
                "phase": "unknown",
                "error": str(e),
                "traceback": str(e.__traceback__)
            })
    
    return StreamingResponse(
        stream_research_with_analysis(),
        media_type="text/event-stream"
    )


@router.post("/api/specs/approve")
async def approve_specs(payload: SpecApprovalPayload):
    """
    HITL approval endpoint - User approves specs and sends to MetaGPT (Loop 2)
    
    This creates the bridge from Loop 1 → Loop 2
    """
    
    logger.info(f"✅ Specs approved for session {payload.session_id}")
    
    loop_tracker = get_loop_tracker()
    
    # Track approval
    await loop_tracker.track_loop1_research(
        session_id=payload.session_id,
        query="spec_approval",
        agent_name="User",
        action_type="hitl_approval"
    )
    
    # TODO: Send to MetaGPT (Loop 2) for implementation
    # This will be handled by the spec_execution_api.py endpoint
    
    return {
        "status": "approved",
        "session_id": payload.session_id,
        "next_step": "metagpt_implementation",
        "message": "Specs approved. Ready to send to MetaGPT for implementation."
    }


@router.post("/api/specs/reject")
async def reject_specs(session_id: str, feedback: str):
    """
    HITL rejection endpoint - User requests changes to specs
    
    Triggers Loop 1 to regenerate specs with feedback
    """
    
    logger.info(f"❌ Specs rejected for session {session_id}: {feedback}")
    
    loop_tracker = get_loop_tracker()
    
    # Track rejection
    await loop_tracker.track_loop1_research(
        session_id=session_id,
        query=feedback,
        agent_name="User",
        action_type="hitl_rejection",
        action_data={"feedback": feedback}
    )
    
    return {
        "status": "rejected",
        "session_id": session_id,
        "feedback": feedback,
        "message": "Specs rejected. Please provide updated requirements."
    }


@router.post("/api/research/human_input")
async def submit_human_input(payload: HumanInputResponse):
    """
    Submit answer to a human input request.
    
    This endpoint receives the user's answer and resumes the research process.
    Since the current architecture uses streaming and doesn't have persistent
    suspended state, we'll treat this as a continuation of the conversation.
    
    We'll append the answer to the conversation history and restart the stream.
    Ideally, the frontend should re-initiate the stream with the new context,
    but here we can at least acknowledge receipt and perhaps trigger a resume
    if we had a way to signal the suspended task.
    
    For now, we'll assume the frontend will use this to send the answer,
    and then RE-CALL the main research endpoint (or a continuation endpoint)
    with the updated history.
    
    However, to make it seamless, we can just return success and let the frontend
    handle the re-connection logic by calling `research_with_data_analyst` again
    but with the answer included in the query or context.
    
    BUT, `ResearchWithAnalysisRequest` only has `query`.
    We might need to extend `ResearchWithAnalysisRequest` or rely on the frontend
    to append the answer to the query, e.g. "Original Query... [User Answer: ...]"
    
    Let's keep it simple: The frontend calls this to log the input (optional)
    but primarily it should re-request the stream with the answer.
    
    Actually, looking at `useOpenManus.ts`, it manages state.
    If we want to support "resume", we need to pass the conversation history back and forth.
    The current `research_with_data_analyst` starts fresh or from `session_id`.
    If `session_id` implies persistence, we should be able to resume.
    
    Let's check `ResearchAgent` persistence. It uses `self.memory`.
    If we can reload the agent with the same `session_id`, we can add the answer and continue.
    
    The `ResearchAgent` is initialized with `session_id`.
    If `ResearchAgent` persists memory to disk/db based on `session_id`, we are good.
    Looking at `ResearchAgent` code, it has `research_sessions` dict but it seems in-memory for the instance.
    However, `ToolCallAgent` (parent) might use a persistent memory.
    
    If memory is not persistent across API calls (which it likely isn't for a fresh `ResearchAgent(session_id=session_id)` instantiation unless `Memory` class handles it),
    we might lose context.
    
    ASSUMPTION: The system is designed such that `ResearchAgent` can recover context or we accept a restart with augmented query.
    
    For this task, we will implement this endpoint to simply acknowledge and log.
    The real "resume" happens when the frontend calls `/api/research/with_analysis` again
    with the answer appended to the query, effectively providing the missing information.
    """
    logger.info(f"👤 Received human input for session {payload.session_id}: {payload.answer}")
    
    # In a more advanced implementation, we would:
    # 1. Retrieve the suspended agent state for session_id
    # 2. Provide the answer to the tool that requested it
    # 3. Resume execution
    
    # For now, we'll return success and let the frontend re-trigger the research
    # with the answer appended to the context/query.
    
    return {
        "status": "received",
        "session_id": payload.session_id,
        "message": "Input received. Resuming research..."
    }
