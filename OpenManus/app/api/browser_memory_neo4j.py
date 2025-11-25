"""
Neo4j Long-Term Memory for Browser Sessions.
Stores reasoning graphs, action patterns, and learned strategies.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import uuid

from fastapi import APIRouter, HTTPException

try:
    from neo4j import AsyncGraphDatabase
except ImportError:
    AsyncGraphDatabase = None

from app.logger import logger


class BrowserMemoryGraph:
    """
    Stores browser automation sessions in Neo4j as a reasoning graph.
    Enables:
    - Pattern learning across sessions
    - Strategy retrieval (what worked before)
    - Failure analysis (why did it fail)
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "password"
    ):
        self.driver = None
        self.enabled = AsyncGraphDatabase is not None
        
        if self.enabled:
            try:
                self.driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
                logger.info(f"✅ Connected to Neo4j at {uri}")
            except Exception as e:
                logger.warning(f"⚠️ Neo4j connection failed: {e}")
                self.enabled = False
    
    async def close(self):
        """Close Neo4j connection."""
        if self.driver:
            await self.driver.close()

    async def start_new_chat_session(self, user_name: str, summary: Optional[str] = None) -> str:
        """Create a new ChatSession node, relate it to the user, and attach a time-tree."""
        if not self.enabled or not self.driver:
            return "neo4j-disabled-session"

        session_id = str(uuid.uuid4())
        placeholder = summary or "New session..."

        async with self.driver.session() as neo4j_session:
            await neo4j_session.run(
                """
                MERGE (u:User {name: $user_name})
                WITH u, datetime() AS start_dt, date() AS start_day
                CREATE (s:ChatSession {
                    uuid: $session_id,
                    startTime: start_dt,
                    startDate: start_day,
                    summary: $placeholder
                })
                MERGE (u)-[:STARTED]->(s)
                MERGE (y:Year {value: start_day.year})
                MERGE (y)-[:HAS_MONTH]->(m:Month {value: start_day.month, year: y.value})
                MERGE (m)-[:HAS_DAY]->(d:Day {value: start_day})
                MERGE (s)-[:OCCURRED_ON]->(d)
                """,
                user_name=user_name,
                session_id=session_id,
                placeholder=placeholder
            )

        logger.info(f"💾 Created new ChatSession: {session_id}")
        return session_id

    async def link_experience_to_chat(
        self,
        session_id: str,
        experience_node_label: str,
        experience_node_id: str
    ):
        """Link an experience node (Lesson/Failure/Strategy) back to its chat session."""
        if not self.enabled or not self.driver:
            return

        allowed_labels = {"Lesson", "Failure", "Strategy"}
        if experience_node_label not in allowed_labels:
            logger.warning(
                "⚠️ Attempted to link unsupported experience label '%s'", experience_node_label
            )
            return

        query = f"""
            MATCH (s:ChatSession {{uuid: $session_id}})
            MATCH (e:{experience_node_label} {{uuid: $experience_node_id}})
            MERGE (s)-[:CONTAINS_EXPERIENCE]->(e)
        """

        async with self.driver.session() as neo4j_session:
            await neo4j_session.run(
                query,
                session_id=session_id,
                experience_node_id=experience_node_id
            )

    async def end_chat_session_with_summary(
        self,
        session_id: str,
        final_summary: str
    ):
        """Finalize a chat session with an AI generated summary and end timestamp."""
        if not self.enabled or not self.driver:
            return

        async with self.driver.session() as neo4j_session:
            await neo4j_session.run(
                """
                MATCH (s:ChatSession {uuid: $session_id})
                SET s.summary = $summary,
                    s.endTime = datetime()
                """,
                session_id=session_id,
                summary=final_summary
            )

        logger.info(f"✅ Finalized ChatSession: {session_id}")

    async def get_chat_sessions_by_timeframe(
        self,
        user_name: str,
        limit_per_bucket: int = 10
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Return chat sessions grouped into time buckets for the sidebar."""
        buckets = {
            "today": [],
            "yesterday": [],
            "last_week": [],
            "last_month": [],
            "older": []
        }

        if not self.enabled or not self.driver:
            return buckets

        query = """
            MATCH (u:User {name: $user_name})-[:STARTED]->(s:ChatSession)
            WITH s, date(coalesce(s.startDate, date(s.startTime))) AS day
            WITH s, day,
                 CASE
                     WHEN day = date() THEN 'today'
                     WHEN day = date() - duration('P1D') THEN 'yesterday'
                     WHEN day >= date() - duration('P7D') THEN 'last_week'
                     WHEN day >= date() - duration('P1M') THEN 'last_month'
                     ELSE 'older'
                 END AS bucket
            WITH bucket, s
            ORDER BY s.startTime DESC
            WITH bucket, collect({
                uuid: s.uuid,
                summary: coalesce(s.summary, 'Session'),
                startTime: s.startTime,
                endTime: s.endTime
            })[0..$limit] AS sessions
            RETURN bucket, sessions
        """

        async with self.driver.session() as neo4j_session:
            result = await neo4j_session.run(
                query,
                user_name=user_name,
                limit=limit_per_bucket
            )

            async for record in result:
                bucket = record.get("bucket") or "older"
                sessions = record.get("sessions") or []
                if bucket in buckets:
                    buckets[bucket] = sessions
                else:
                    buckets["older"].extend(sessions)

        return buckets

    async def store_session(
        self,
        session_id: str,
        goal: str,
        thoughts: List[Dict[str, Any]],
        actions: List[Dict[str, Any]],
        outcome: str = "in_progress"
    ):
        """
        Store a browser session as a graph.
        
        Graph structure:
        (Session)-[:HAS_GOAL]->(Goal)
        (Session)-[:HAD_THOUGHT]->(Thought)-[:LED_TO]->(Action)
        (Action)-[:CHANGED]->(PageState)
        (Action)-[:RESULTED_IN]->(Outcome)
        """
        if not self.enabled or not self.driver:
            return
        
        async with self.driver.session() as neo4j_session:
            # Create session node
            await neo4j_session.run(
                """
                MERGE (s:BrowserSession {session_id: $session_id})
                SET s.goal = $goal,
                    s.created_at = datetime($created_at),
                    s.outcome = $outcome
                """,
                session_id=session_id,
                goal=goal,
                created_at=datetime.now().isoformat(),
                outcome=outcome
            )
            
            # Store thought chain
            for i, thought in enumerate(thoughts):
                await neo4j_session.run(
                    """
                    MATCH (s:BrowserSession {session_id: $session_id})
                    CREATE (t:Thought {
                        number: $number,
                        content: $content,
                        timestamp: datetime($timestamp)
                    })
                    CREATE (s)-[:HAD_THOUGHT]->(t)
                    """,
                    session_id=session_id,
                    number=thought.get("number", i),
                    content=thought.get("thought", ""),
                    timestamp=thought.get("timestamp", datetime.now().isoformat())
                )
            
            # Store action chain
            for i, action in enumerate(actions):
                await neo4j_session.run(
                    """
                    MATCH (s:BrowserSession {session_id: $session_id})
                    CREATE (a:Action {
                        sequence: $sequence,
                        tool: $tool,
                        parameters: $parameters,
                        timestamp: datetime($timestamp),
                        success: $success
                    })
                    CREATE (s)-[:TOOK_ACTION]->(a)
                    """,
                    session_id=session_id,
                    sequence=i,
                    tool=action.get("tool", ""),
                    parameters=json.dumps(action.get("parameters", {})),
                    timestamp=action.get("timestamp", datetime.now().isoformat()),
                    success=action.get("result", {}).get("success", True)
                )
            
            logger.info(f"💾 Stored session {session_id} in Neo4j graph")
    
    async def find_similar_goals(self, goal: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Find sessions with similar goals that succeeded.
        Useful for retrieving proven strategies.
        """
        if not self.enabled or not self.driver:
            return []
        
        async with self.driver.session() as neo4j_session:
            result = await neo4j_session.run(
                """
                MATCH (s:BrowserSession)
                WHERE s.outcome = 'success'
                  AND s.goal CONTAINS $goal_keyword
                RETURN s.session_id as session_id,
                       s.goal as goal,
                       s.outcome as outcome
                ORDER BY s.created_at DESC
                LIMIT $limit
                """,
                goal_keyword=goal.split()[0] if goal else "",
                limit=limit
            )
            
            records = []
            async for record in result:
                records.append(dict(record))
            
            return records
    
    async def get_successful_action_patterns(
        self,
        goal_context: str
    ) -> List[Dict[str, Any]]:
        """
        Retrieve action sequences that led to success in similar contexts.
        """
        if not self.enabled or not self.driver:
            return []
        
        async with self.driver.session() as neo4j_session:
            result = await neo4j_session.run(
                """
                MATCH (s:BrowserSession)-[:TOOK_ACTION]->(a:Action)
                WHERE s.outcome = 'success'
                  AND s.goal CONTAINS $context
                WITH s, collect(a.tool) as action_sequence
                RETURN s.goal as goal,
                       action_sequence,
                       count(a) as action_count
                ORDER BY action_count ASC
                LIMIT 3
                """,
                context=goal_context
            )
            
            patterns = []
            async for record in result:
                patterns.append(dict(record))
            
            return patterns
    
    async def record_failure_pattern(
        self,
        session_id: str,
        failed_action: str,
        error_message: str,
        page_context: Dict[str, Any]
    ):
        """
        Record a failure pattern for future learning.
        """
        if not self.enabled or not self.driver:
            return

        failure_uuid = str(uuid.uuid4())

        async with self.driver.session() as neo4j_session:
            await neo4j_session.run(
                """
                MATCH (s:BrowserSession {session_id: $session_id})
                CREATE (f:Failure {
                    uuid: $failure_uuid,
                    action: $action,
                    error: $error,
                    page_url: $page_url,
                    timestamp: datetime($timestamp)
                })
                CREATE (s)-[:ENCOUNTERED_FAILURE]->(f)
                """,
                session_id=session_id,
                action=failed_action,
                error=error_message,
                page_url=page_context.get("url", ""),
                timestamp=datetime.now().isoformat(),
                failure_uuid=failure_uuid
            )

        # Also link the failure to the chat session if tracked there
        try:
            await self.link_experience_to_chat(session_id, "Failure", failure_uuid)
        except Exception as exc:
            logger.warning(f"⚠️ Failed to back-link failure {failure_uuid} to chat session {session_id}: {exc}")
    
    async def get_failure_insights(self, action_tool: str) -> List[str]:
        """
        Get insights about common failures for a specific tool.
        """
        if not self.enabled or not self.driver:
            return []
        
        async with self.driver.session() as neo4j_session:
            result = await neo4j_session.run(
                """
                MATCH (f:Failure {action: $tool})
                RETURN f.error as error, count(*) as frequency
                ORDER BY frequency DESC
                LIMIT 5
                """,
                tool=action_tool
            )
            
            insights = []
            async for record in result:
                insights.append(
                    f"'{record['error']}' occurred {record['frequency']} times"
                )
            
            return insights


class ContextSummarizerWithMemory:
    """
    Enhanced context summarizer that uses Neo4j to inform summaries.
    """
    
    def __init__(self, memory_graph: BrowserMemoryGraph, llm_client=None):
        self.memory_graph = memory_graph
        self.llm_client = llm_client
    
    async def summarize_with_context(
        self,
        session_id: str,
        goal: str,
        thoughts: List[Dict[str, Any]],
        actions: List[Dict[str, Any]]
    ) -> str:
        """
        Summarize session with enriched context from similar past sessions.
        """
        # Get similar successful sessions
        similar_sessions = await self.memory_graph.find_similar_goals(goal)
        
        # Get successful patterns
        patterns = await self.memory_graph.get_successful_action_patterns(goal)
        
        # Build enriched prompt
        prompt = self._build_enriched_prompt(
            goal,
            thoughts,
            actions,
            similar_sessions,
            patterns
        )
        
        # Generate summary (with LLM or template)
        summary = await self._generate_summary(prompt)
        
        return summary
    
    def _build_enriched_prompt(
        self,
        goal: str,
        thoughts: List[Dict],
        actions: List[Dict],
        similar_sessions: List[Dict],
        patterns: List[Dict]
    ) -> str:
        """Build prompt with historical context."""
        prompt = f"""Summarize this browser automation session:

Goal: {goal}

Recent Actions: {json.dumps([a['tool'] for a in actions], indent=2)}

Historical Context:
- {len(similar_sessions)} similar successful sessions found
- Common successful patterns: {patterns[:2] if patterns else 'None'}

Provide a 2-3 sentence summary focusing on progress toward the goal:"""
        
        return prompt
    
    async def _generate_summary(self, prompt: str) -> str:
        """Generate summary using LLM or template."""
        if self.llm_client:
            # TODO: Integrate with LLM
            pass
        
        return "Session progressed with multiple actions taken toward goal."


# Global instance
_memory_graph: Optional[BrowserMemoryGraph] = None


def get_memory_graph(
    neo4j_uri: str = "bolt://localhost:7687",
    neo4j_user: str = "neo4j",
    neo4j_password: str = "BumBleBtuna1011*"
) -> BrowserMemoryGraph:
    """Get or create global memory graph."""
    global _memory_graph
    if _memory_graph is None:
        _memory_graph = BrowserMemoryGraph(neo4j_uri, neo4j_user, neo4j_password)
    return _memory_graph


router = APIRouter(prefix="/browser-memory", tags=["browser-memory"])


@router.get("/health")
async def browser_memory_health() -> Dict[str, Any]:
    """Report whether Neo4j-backed browser memory is currently available."""
    memory_graph = get_memory_graph()
    return {"neo4j_enabled": memory_graph.enabled}


@router.get("/sessions/{user_name}")
async def list_chat_sessions(user_name: str, limit_per_bucket: int = 10) -> Dict[str, Any]:
    """Return grouped chat sessions for a given user."""
    memory_graph = get_memory_graph()

    if not memory_graph.enabled:
        raise HTTPException(status_code=503, detail="Neo4j browser memory is disabled")

    buckets = await memory_graph.get_chat_sessions_by_timeframe(
        user_name=user_name,
        limit_per_bucket=limit_per_bucket,
    )

    return {
        "user": user_name,
        "buckets": buckets,
    }
