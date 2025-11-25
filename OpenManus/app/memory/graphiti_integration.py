"""
Graphiti Integration Adapter
Lightweight adapter that wraps the existing Graphiti connection and provides async interface for CuriosityController
"""

from typing import Optional, Dict, Any, List
from app.api.graphiti_api import get_graphiti
from app.logger import logger


class GraphitiClient:
    """
    Async adapter for Graphiti that wraps the synchronous Graphiti API
    Provides the interface expected by CuriosityController
    """
    
    def __init__(self, graphiti_instance=None):
        self._graphiti = graphiti_instance or get_graphiti()
    
    async def run_cypher(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Run a Cypher query against the Graphiti/Neo4j database
        
        Args:
            query: Cypher query string
            params: Optional parameters for the query
            
        Returns:
            List of dictionaries containing query results
            
        Raises:
            Exception: If query execution fails (exception propagates to caller)
        """
        try:
            # Graphiti is configured with Neo4j's async driver (see graphiti_api.health_check),
            # so we should use an async session instead of a sync context manager.
            session = self._graphiti.driver.session()
            try:
                result = await session.run(query, params or {})
                # Collect all records into a list of dicts
                records = [dict(record) async for record in result]
                return records
            finally:
                # Ensure the session is closed properly
                await session.close()

        except Exception as e:
            logger.error(f"❌ Cypher query failed: {e}")
            raise
    
    @property
    def driver(self):
        """Access to the underlying Neo4j driver"""
        return self._graphiti.driver


# Global GraphitiClient instance
_client: Optional[GraphitiClient] = None


def get_graphiti_client() -> GraphitiClient:
    """Get or create the global GraphitiClient instance"""
    global _client
    if _client is None:
        _client = GraphitiClient()
    return _client