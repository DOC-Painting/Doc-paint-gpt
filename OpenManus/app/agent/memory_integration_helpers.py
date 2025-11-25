    async def _ensure_memory_client(self):
        """Initialize and connect to Memory MCP server if not already connected."""
        if self._memory_initialized and self.memory_client:
            return
        
        try:
            logger.info("🧠 Connecting to Memory MCP server...")
            
            # Get or create memory client
            self.memory_client = await get_memory_client()
            
            if self.memory_client._connected:
                logger.info(f"✅ Memory MCP connected successfully")
                self._memory_initialized = True
            else:
                logger.warning("⚠️ Memory MCP connection failed, continuing without memory persistence")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize Memory MCP client: {e}")
            logger.exception(e)
            # Don't fail the whole agent, just continue without memory persistence
    
    async def _store_research_finding_in_memory(self, topic: str, findings: List[str], source_url: Optional[str] = None):
        """Store research findings in the knowledge graph."""
        if not self.memory_client or not self._memory_initialized:
            return
        
        try:
            await self.memory_client.store_research_finding(
                topic=topic,
                findings=findings,
                source_url=source_url
            )
            logger.info(f"📝 Stored research finding in memory: {topic}")
        except Exception as e:
            logger.error(f"Failed to store research finding: {e}")
    
    async def _store_failure_in_memory(self, failure_name: str, reason: str):
        """Store a failure in the knowledge graph for learning."""
        if not self.memory_client or not self._memory_initialized:
            return
        
        try:
            await self.memory_client.create_entity(
                name=failure_name,
                entity_type="failure",
                observations=[reason, f"Session: {self.session_id or 'unknown'}"]
            )
            logger.info(f"📝 Stored failure in memory: {failure_name}")
        except Exception as e:
            logger.error(f"Failed to store failure: {e}")
