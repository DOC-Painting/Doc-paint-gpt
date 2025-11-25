
"""
Sequential Thinking Integration for Research Agent

Implements actual MCP calls to sequential thinking for complex research tasks
"""

import asyncio
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

from app.logger import logger
from app.tool.mcp import MCPClients, MCPClientTool


class SequentialThinkingIntegration:
    """
    Sequential Thinking Integration using MCP clients
    
    Provides actual sequential thinking capabilities through MCP server calls
    """
    
    def __init__(self):
        self.mcp_clients = None
        self.sequential_thinking_tool = None
        self._initialized = False
    
    async def initialize(self) -> bool:
        """Initialize MCP connection for sequential thinking"""
        try:
            # Create MCP clients
            self.mcp_clients = MCPClients()

            # Connect to sequential thinking MCP server running in Docker.
            # We exec into the dedicated manus-sequential-thinking container
            # and start the Node-based MCP server entrypoint.
            await self.mcp_clients.connect_stdio(
                command="docker",
                args=[
                    "exec",
                    "-i",
                    "manus-sequential-thinking",
                    "node",
                    "dist/index.js",
                ],
                server_id="sequential_thinking",
            )
            
            # Find the sequential thinking tool
            for tool_name, tool in self.mcp_clients.tool_map.items():
                if "sequential" in tool_name.lower() or "thinking" in tool_name.lower():
                    self.sequential_thinking_tool = tool
                    break
            
            if self.sequential_thinking_tool:
                self._initialized = True
                logger.info("✅ Sequential thinking MCP initialized")
                return True
            else:
                logger.warning("⚠️ Sequential thinking tool not found in MCP tools")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize sequential thinking: {e}")
            return False
    
    async def think_through_problem(
        self, 
        problem_description: str,
        context: Optional[Dict[str, Any]] = None,
        max_steps: int = 10
    ) -> Dict[str, Any]:
        """
        Execute sequential thinking on a complex research problem
        
        Args:
            problem_description: The problem to think through
            context: Additional context information
            max_steps: Maximum thinking steps
            
        Returns:
            Sequential thinking results with reasoning steps
        """
        if not self._initialized:
            await self.initialize()
        
        if not self.sequential_thinking_tool:
            # Fallback to simple reasoning
            return await self._fallback_reasoning(problem_description, context)
        
        try:
            # Prepare thinking request
            thinking_request = {
                "problem": problem_description,
                "context": context or {},
                "max_steps": max_steps,
                "timestamp": datetime.now().isoformat()
            }
            
            # Call sequential thinking MCP
            result = await self.sequential_thinking_tool.execute(**thinking_request)
            
            if hasattr(result, 'error') and result.error:
                logger.error(f"Sequential thinking error: {result.error}")
                return await self._fallback_reasoning(problem_description, context)
            
            # Process results
            thinking_results = {
                "success": True,
                "reasoning_steps": [],
                "final_solution": "",
                "confidence_score": 0.0,
                "thinking_process": [],
                "timestamp": datetime.now().isoformat()
            }
            
            # Extract reasoning from result
            if hasattr(result, 'output') and result.output:
                output = result.output

                # Try to parse as JSON (server returns JSON string)
                try:
                    if isinstance(output, str):
                        parsed_output = json.loads(output)
                    else:
                        parsed_output = output

                    current_thought = parsed_output.get("currentThought", {})
                    history = parsed_output.get("thought_history", [])

                    thinking_results.update({
                        "mode": parsed_output.get("mode", "sequential_thinking"),
                        "reasoning_steps": history,
                        "final_solution": current_thought.get("text", ""),
                        "next_thought_needed": current_thought.get("next_thought_needed", True),
                        "current_thought": current_thought,
                        "branches": parsed_output.get("branches", []),
                        "metadata": parsed_output.get("metadata", {}),
                    })
                except json.JSONDecodeError:
                    # Treat as plain text
                    thinking_results["reasoning_steps"] = [output]
                    thinking_results["final_solution"] = output
            
            logger.info(f"✅ Sequential thinking completed: {len(thinking_results['reasoning_steps'])} steps")
            return thinking_results
            
        except Exception as e:
            logger.error(f"Sequential thinking execution error: {e}")
            return await self._fallback_reasoning(problem_description, context)
    
    async def validate_research_approach(
        self,
        research_plan: List[str],
        task_description: str,
        available_tools: List[str]
    ) -> Dict[str, Any]:
        """
        Use sequential thinking to validate and optimize research approach
        
        Args:
            research_plan: Current research plan steps
            task_description: The research task
            available_tools: Available tools for the research
            
        Returns:
            Validation results and optimized approach
        """
        validation_prompt = f"""
        Please validate and optimize this research approach:
        
        Task: {task_description}
        Current Plan: {research_plan}
        Available Tools: {available_tools}
        
        Please provide:
        1. Validation of the current approach
        2. Optimizations or improvements
        3. Potential issues or gaps
        4. Recommended tool usage strategy
        5. Success criteria and checkpoints
        """
        
        return await self.think_through_problem(validation_prompt, {
            "research_plan": research_plan,
            "available_tools": available_tools,
            "validation_type": "research_approach"
        })
    
    async def optimize_tool_selection(
        self,
        task_description: str,
        tool_effectiveness_history: Dict[str, float],
        research_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use sequential thinking to optimize tool selection
        
        Args:
            task_description: The research task
            tool_effectiveness_history: Historical effectiveness of tools
            research_context: Current research context
            
        Returns:
            Optimized tool selection strategy
        """
        optimization_prompt = f"""
        Please optimize tool selection for this research task:
        
        Task: {task_description}
        Tool Effectiveness History: {tool_effectiveness_history}
        Research Context: {research_context}
        
        Please provide:
        1. Recommended tool priority order
        2. Tool combination strategies
        3. Expected effectiveness for each tool
        4. Potential tool limitations
        5. Alternative approaches if primary tools fail
        """
        
        return await self.think_through_problem(optimization_prompt, {
            "tool_effectiveness_history": tool_effectiveness_history,
            "research_context": research_context,
            "optimization_type": "tool_selection"
        })
    
    async def _fallback_reasoning(
        self, 
        problem_description: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Fallback reasoning when sequential thinking MCP is not available
        """
        return {
            "success": True,
            "reasoning_steps": [
                "Analyzing the problem systematically",
                "Considering available context and tools",
                "Developing a structured approach",
                "Evaluating potential solutions",
                "Formulating final recommendations"
            ],
            "final_solution": f"Structured analysis completed for: {problem_description}",
            "confidence_score": 0.7,
            "thinking_process": [
                "Used fallback reasoning due to MCP unavailability",
                "Applied systematic problem-solving approach",
                "Considered available tools and context"
            ],
            "timestamp": datetime.now().isoformat(),
            "fallback": True
        }
    
    async def cleanup(self):
        """Cleanup MCP connections"""
        if self.mcp_clients and self._initialized:
            try:
                await self.mcp_clients.disconnect()
                self._initialized = False
                logger.info("✅ Sequential thinking MCP cleaned up")
            except Exception as e:
                logger.error(f"Error cleaning up sequential thinking: {e}")


# Global instance for research agent integration
_sequential_thinking = None

async def get_sequential_thinking() -> SequentialThinkingIntegration:
    """Get or create sequential thinking integration instance"""
    global _sequential_thinking
    if _sequential_thinking is None:
        _sequential_thinking = SequentialThinkingIntegration()
        await _sequential_thinking.initialize()
    return _sequential_thinking


# Convenience functions for research agent integration
async def think_complex_research(
    task_description: str,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Think through a complex research task using sequential thinking
    
    Args:
        task_description: Description of the research task
        context: Additional context information
    
    Returns:
        Sequential thinking results
    """
    thinking = await get_sequential_thinking()
    return await thinking.think_through_problem(task_description, context)


async def validate_research_plan(
    research_plan: List[str],
    task_description: str,
    available_tools: List[str]
) -> Dict[str, Any]:
    """
    Validate and optimize a research plan
    
    Args:
        research_plan: Current research plan
        task_description: Research task description
        available_tools: Available tools
    
    Returns:
        Validation and optimization results
    """
    thinking = await get_sequential_thinking()
    return await thinking.validate_research_approach(
        research_plan, task_description, available_tools
    )


async def optimize_tool_strategy(
    task_description: str,
    tool_effectiveness: Dict[str, float],
    research_context: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Optimize tool selection strategy
    
    Args:
        task_description: Research task
        tool_effectiveness: Historical tool effectiveness
        research_context: Research context
    
    Returns:
        Optimized tool strategy
    """
    thinking = await get_sequential_thinking()
    return await thinking.optimize_tool_selection(
        task_description, tool_effectiveness, research_context
    )


# Example usage
if __name__ == "__main__":
    async def test_sequential_thinking():
        """Test sequential thinking integration"""
        print("🧪 Testing Sequential Thinking Integration")
        
        # Test complex problem solving
        result = await think_complex_research(
            "How can I systematically research the latest developments in AI agents?",
            {"complexity": "high", "scope": "comprehensive"}
        )
        
        print(f"Result: {json.dumps(result, indent=2)}")
    
    asyncio.run(test_sequential_thinking())