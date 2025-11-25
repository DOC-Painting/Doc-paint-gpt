# Memory MCP Integration for DataAnalystAgent

This file contains helper methods to integrate Memory MCP into the Data Analyst Agent.

```python
# Add to data_analyst_agent.py imports:
from app.memory.memory_mcp_integration import get_memory_client, MemoryMCPClient

# Add to __init__:
self.memory_client: Optional[MemoryMCPClient] = None
self._memory_initialized = False

# Add method to connect to memory:
async def _ensure_memory(self):
    if self._memory_initialized:
        return
    
    try:
        self.memory_client = await get_memory_client()
        self._memory_initialized = True
        logger.info("✅ Data Analyst connected to Memory MCP")
    except Exception as e:
        logger.error(f"Memory connection failed: {e}")

# Store analysis insights in memory:
async def _store_analysis_insights(self, query: str, insights: DataAnalystInsights):
    if not self.memory_client:
        return
    
    # Create entity for this analysis
    await self.memory_client.create_entity(
        name=f"Analysis_{query[:30]}",
        entity_type="analysis_result",
        observations=[
            f"Recommendation: {insights.recommendation}",
            f"Confidence: {insights.confidence}",
            f"Performance Score: {insights.browser_metrics.performance_score}",
            f"UI Quality: {insights.visual_analysis.ui_quality_score}"
        ]
    )
    
    # Store decision
    await self.memory_client.create_entity(
        name=f"Decision_{query[:30]}",
        entity_type="decision",
        observations=[
            insights.reasoning,
            f"Evidence count: {len(insights.visual_analysis.element_badges)}"
       ]
    )
    
    # Link decision to analysis
    await self.memory_client.create_relation(
        from_entity=f"Decision_{query[:30]}",
        to_entity=f"Analysis_{query[:30]}",
        relation_type="BASED_ON"
    )
```

## Integration Points:

1. **During analysis initialization** - call `await self._ensure_memory()`
2. **After making recommendation** - call `await self._store_analysis_insights(query, insights)`
3. **When identifying knowledge gaps** - store them: 
   ```python
   await self.memory_client.create_entity(
       name="Gap_" + topic,
       entity_type="knowledge_gap",
       observations=[description]
   )
   ```

This prevents context window overflow by storing analysis results in the knowledge graph instead of chat history.
