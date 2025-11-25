#!/usr/bin/env python3
"""
Memory MCP Integration

Provides a high-level interface to the Memory MCP server for knowledge graph operations.
Enables agents to store entities, relations, and observations to prevent context window overflow.
"""

import json
from typing import Dict, List, Optional, Any
from app.logger import logger
from app.tool.mcp import MCPClients


class MemoryMCPClient:
    """
    High-level wrapper around Memory MCP server for knowledge graph operations.
    
    Capabilities:
    - Create entities (people, organizations, concepts, findings)
    - Create relations between entities
    - Add observations to entities
    - Search and retrieve knowledge
    """
    
    def __init__(self):
        self.mcp_client: Optional[MCPClients] = None
        self._connected = False
        self.server_id = "memory"
    
    async def connect(self, server_url: str = "http://localhost:8004/sse") -> bool:
        """Connect to the Memory MCP server running in Docker"""
        try:
            logger.info(f"🧠 Connecting to Memory MCP server at {server_url}...")
            
            self.mcp_client = MCPClients()
            await self.mcp_client.connect_sse(server_url=server_url, server_id=self.server_id)
            
            self._connected = True
            logger.info(f"✅ Memory MCP connected with {len(self.mcp_client.tools)} tools")
            
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect to Memory MCP server: {e}")
            self._connected = False
            return False
    
    async def create_entity(
        self, 
        name: str, 
        entity_type: str, 
        observations: List[str]
    ) -> bool:
        """
        Create a new entity in the knowledge graph.
        
        Args:
            name: Unique entity identifier
            entity_type: Type classification (e.g., "research_finding", "failure", "lesson")
            observations: List of facts about this entity
        """
        if not self._connected or not self.mcp_client:
            logger.warning("Memory MCP not connected, skipping entity creation")
            return False
        
        try:
            tool_name = f"mcp_{self.server_id}_create_entities"
            result = await self.mcp_client.execute_tool(
                tool_name,
                entities=[{
                    "name": name,
                    "entityType": entity_type,
                    "observations": observations
                }]
            )
            
            logger.info(f"📝 Created entity: {name} ({entity_type})")
            return True
        except Exception as e:
            logger.error(f"Failed to create entity {name}: {e}")
            return False
    
    async def create_relation(
        self,
        from_entity: str,
        to_entity: str,
        relation_type: str
    ) -> bool:
        """
        Create a relation between two entities.
        
        Args:
            from_entity: Source entity name
            to_entity: Target entity name
            relation_type: Relationship type (in active voice, e.g., "LEARNED_FROM", "FOUNDED_AT")
        """
        if not self._connected or not self.mcp_client:
            logger.warning("Memory MCP not connected, skipping relation creation")
            return False
        
        try:
            tool_name = f"mcp_{self.server_id}_create_relations"
            result = await self.mcp_client.execute_tool(
                tool_name,
                relations=[{
                    "from": from_entity,
                    "to": to_entity,
                    "relationType": relation_type
                }]
            )
            
            logger.info(f"🔗 Created relation: {from_entity} -{relation_type}-> {to_entity}")
            return True
        except Exception as e:
            logger.error(f"Failed to create relation {from_entity}->{to_entity}: {e}")
            return False
    
    async def add_observations(
        self,
        entity_name: str,
        observations: List[str]
    ) -> bool:
        """
        Add observations to an existing entity.
        
        Args:
            entity_name: Name of the entity to add observations to
            observations: List of new observations
        """
        if not self._connected or not self.mcp_client:
            logger.warning("Memory MCP not connected, skipping observation addition")
            return False
        
        try:
            tool_name = f"mcp_{self.server_id}_add_observations"
            result = await self.mcp_client.execute_tool(
                tool_name,
                observations=[{
                    "entityName": entity_name,
                    "contents": observations
                }]
            )
            
            logger.info(f"📊 Added {len(observations)} observations to {entity_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add observations to {entity_name}: {e}")
            return False
    
    async def search_nodes(self, query: str) -> Dict[str, Any]:
        """
        Search the knowledge graph for relevant entities.
        
        Args:
            query: Search query string
            
        Returns:
            Knowledge graph subset with matching entities and relations
        """
        if not self._connected or not self.mcp_client:
            logger.warning("Memory MCP not connected, returning empty search results")
            return {"entities": [], "relations": []}
        
        try:
            tool_name = f"mcp_{self.server_id}_search_nodes"
            result = await self.mcp_client.execute_tool(tool_name, query=query)
            
            # Parse JSON result
            if hasattr(result, 'output'):
                graph_data = json.loads(result.output)
                logger.info(f"🔍 Search for '{query}' found {len(graph_data.get('entities', []))} entities")
                return graph_data
            else:
                return {"entities": [], "relations": []}
        except Exception as e:
            logger.error(f"Failed to search nodes for '{query}': {e}")
            return {"entities": [], "relations": []}
    
    async def read_graph(self) -> Dict[str, Any]:
        """
        Read the entire knowledge graph.
        
        Returns:
            Full knowledge graph with all entities and relations
        """
        if not self._connected or not self.mcp_client:
            logger.warning("Memory MCP not connected, returning empty graph")
            return {"entities": [], "relations": []}
        
        try:
            tool_name = f"mcp_{self.server_id}_read_graph"
            result = await self.mcp_client.execute_tool(tool_name)
            
            if hasattr(result, 'output'):
                graph_data = json.loads(result.output)
                logger.info(f"📖 Read full graph: {len(graph_data.get('entities', []))} entities")
                return graph_data
            else:
                return {"entities": [], "relations": []}
        except Exception as e:
            logger.error(f"Failed to read graph: {e}")
            return {"entities": [], "relations": []}
    
    async def store_research_finding(
        self,
        topic: str,
        findings: List[str],
        source_url: Optional[str] = None
    ) -> bool:
        """
        Convenience method to store a research finding.
        
        Args:
            topic: Topic or entity name
            findings: List of key findings/observations
            source_url: Optional URL source
        """
        observations = findings.copy()
        if source_url:
            observations.append(f"Source: {source_url}")
        
        return await self.create_entity(
            name=topic,
            entity_type="research_finding",
            observations=observations
        )
    
    async def store_failure_and_lesson(
        self,
        failure_name: str,
        failure_reason: str,
        lesson_learned: str,
        strategy_name: Optional[str] = None
    ) -> bool:
        """
        Convenience method to implement the learning loop: Failure -> Lesson -> Strategy.
        
        Args:
            failure_name: Unique identifier for the failure
            failure_reason: What went wrong
            lesson_learned: What was learned
            strategy_name: Optional new strategy name
        """
        # Create Failure entity
        await self.create_entity(
            name=failure_name,
            entity_type="failure",
            observations=[failure_reason]
        )
        
        # Create Lesson entity
        lesson_name = f"Lesson: {lesson_learned[:50]}"
        await self.create_entity(
            name=lesson_name,
            entity_type="lesson",
            observations=[lesson_learned]
        )
        
        # Link Lesson to Failure
        await self.create_relation(
            from_entity=lesson_name,
            to_entity=failure_name,
            relation_type="LEARNED_FROM"
        )
        
        # If strategy provided, create and link it
        if strategy_name:
            await self.create_entity(
                name=strategy_name,
                entity_type="strategy",
                observations=[f"Informed by: {lesson_learned}"]
            )
            
            await self.create_relation(
                from_entity=strategy_name,
                to_entity=lesson_name,
                relation_type="INFORMED_BY"
            )
        
        logger.info(f"🧠 Stored learning loop: {failure_name} -> {lesson_name} -> {strategy_name or 'No strategy'}")
        return True


# Global singleton instance
_memory_client: Optional[MemoryMCPClient] = None


async def get_memory_client() -> MemoryMCPClient:
    """Get or create the global Memory MCP client instance"""
    global _memory_client
    if _memory_client is None:
        _memory_client = MemoryMCPClient()
        await _memory_client.connect()
    return _memory_client
