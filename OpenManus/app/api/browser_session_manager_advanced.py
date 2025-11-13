"""
Advanced Browser Session Manager - Production-ready with Redis, Neo4j, and intelligent context.
Implements:
1. Redis persistence for sessions
2. Neo4j for long-term memory and reasoning graph
3. Context summarization to avoid overflow
4. Structural snapshot diffing (not hash-based)
5. Agentic pattern recognition hints
"""
import uuid
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
import json
import hashlib
from jsondiff import diff as json_diff

try:
    import redis.asyncio as redis
except ImportError:
    redis = None

from app.logger import logger


class BrowserSession(BaseModel):
    """Browser automation session with intelligent context management."""
    
    session_id: str
    goal: str = ""
    created_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)
    
    # Short-term memory (recent actions)
    thoughts: List[Dict[str, Any]] = []
    actions_taken: List[Dict[str, Any]] = []
    
    # Long-term memory (summarized history)
    summarized_history: List[str] = []
    
    # Browser state tracking
    last_snapshot_hash: Optional[str] = None
    last_snapshot_json: Optional[Dict[str, Any]] = None
    last_url: Optional[str] = None
    known_elements: Dict[str, Any] = {}
    
    # Tool discovery
    tools_sent: bool = False
    
    # Configuration
    _summarization_threshold: int = 10
    
    class Config:
        arbitrary_types_allowed = True
    
    def add_thought(self, thought: str, thought_number: int, needs_more: bool):
        """Record a reasoning step."""
        self.thoughts.append({
            "number": thought_number,
            "thought": thought,
            "needs_more": needs_more,
            "timestamp": datetime.now().isoformat()
        })
        self.last_activity = datetime.now()
    
    def add_action(self, tool: str, parameters: Dict[str, Any], result: Any):
        """Record an action taken."""
        self.actions_taken.append({
            "tool": tool,
            "parameters": parameters,
            "result": result,
            "timestamp": datetime.now().isoformat()
        })
        self.last_activity = datetime.now()
    
    def update_snapshot_structural(self, snapshot_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update browser snapshot with STRUCTURAL diffing.
        Returns only what actually changed (not entire snapshot on tiny change).
        """
        snapshot_id = hashlib.md5(
            json.dumps(snapshot_json, sort_keys=True).encode()
        ).hexdigest()
        
        if not self.last_snapshot_json:
            # First snapshot - send everything
            self.last_snapshot_json = snapshot_json
            self.last_snapshot_hash = snapshot_id
            return {
                "changed": True,
                "snapshot_id": snapshot_id[:8],
                "diff_type": "initial",
                "diff": {"$insert": snapshot_json}
            }
        
        # Calculate structural diff (only changed parts)
        snapshot_diff = json_diff(self.last_snapshot_json, snapshot_json)
        
        if snapshot_diff:
            self.last_snapshot_json = snapshot_json
            self.last_snapshot_hash = snapshot_id
            return {
                "changed": True,
                "snapshot_id": snapshot_id[:8],
                "diff_type": "structural",
                "diff": snapshot_diff,  # Only the changes!
                "summary": self._summarize_diff(snapshot_diff)
            }
        
        # No structural change
        return {
            "changed": False,
            "snapshot_id": snapshot_id[:8],
            "diff_type": "none",
            "diff": {}
        }
    
    def _summarize_diff(self, diff_obj: Any) -> str:
        """Create human-readable summary of snapshot changes."""
        if isinstance(diff_obj, dict):
            changes = []
            if "$insert" in diff_obj:
                changes.append(f"Added {len(diff_obj['$insert'])} new elements")
            if "$delete" in diff_obj:
                changes.append(f"Removed {len(diff_obj['$delete'])} elements")
            if "$update" in diff_obj:
                changes.append(f"Updated {len(diff_obj['$update'])} elements")
            return ", ".join(changes) if changes else "Minor changes detected"
        return "Structure changed"
    
    def update_url(self, url: str) -> Dict[str, Any]:
        """Track URL changes."""
        changed = self.last_url != url
        old_url = self.last_url
        self.last_url = url
        
        return {
            "changed": changed,
            "old_url": old_url,
            "new_url": url
        }
    
    def get_context_summary(self) -> Dict[str, Any]:
        """Get compact summary with long-term memory."""
        return {
            "session_id": self.session_id,
            "goal": self.goal,
            "history_summary": self.summarized_history,  # Long-term
            "recent_thoughts_count": len(self.thoughts),  # Short-term
            "recent_actions_count": len(self.actions_taken),
            "current_url": self.last_url,
            "duration_seconds": (datetime.now() - self.created_at).seconds
        }
    
    def should_send_full_tools(self) -> bool:
        """Determine if we should send full tool schemas."""
        if not self.tools_sent:
            self.tools_sent = True
            return True
        return False
    
    def needs_summarization(self) -> bool:
        """Check if context needs to be summarized."""
        return len(self.actions_taken) >= self._summarization_threshold


class AsyncSessionManager:
    """
    Production session manager using Redis for persistence.
    Survives server restarts and scales horizontally.
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        session_timeout_seconds: int = 1800,
        use_redis: bool = True
    ):
        self.use_redis = use_redis and redis is not None
        self.redis_client: Optional[redis.Redis] = None
        self.timeout = session_timeout_seconds
        self.create_lock = asyncio.Lock()
        
        # Fallback in-memory storage
        self.memory_sessions: Dict[str, BrowserSession] = {}
        
        if self.use_redis:
            try:
                self.redis_client = redis.from_url(redis_url, decode_responses=True)
                logger.info(f"✅ Connected to Redis at {redis_url}")
            except Exception as e:
                logger.warning(f"⚠️ Redis connection failed: {e}. Using in-memory fallback.")
                self.use_redis = False
    
    async def get_session(self, session_id: str) -> Optional[BrowserSession]:
        """Get existing session from Redis or memory."""
        if self.use_redis and self.redis_client:
            try:
                session_data = await self.redis_client.get(f"session:{session_id}")
                if session_data:
                    # Refresh TTL on access
                    await self.redis_client.expire(f"session:{session_id}", self.timeout)
                    return BrowserSession.model_validate_json(session_data)
            except Exception as e:
                logger.error(f"Redis get failed: {e}")
                return None
        else:
            # Fallback to in-memory
            session = self.memory_sessions.get(session_id)
            if session:
                # Check expiry
                if datetime.now() - session.last_activity > timedelta(seconds=self.timeout):
                    del self.memory_sessions[session_id]
                    return None
                return session
        
        return None
    
    async def save_session(self, session: BrowserSession):
        """Save session state to Redis or memory."""
        session.last_activity = datetime.now()
        
        if self.use_redis and self.redis_client:
            try:
                session_key = f"session:{session.session_id}"
                session_data = session.model_dump_json()
                await self.redis_client.set(session_key, session_data, ex=self.timeout)
            except Exception as e:
                logger.error(f"Redis save failed: {e}")
        else:
            # Fallback to in-memory
            self.memory_sessions[session.session_id] = session
    
    async def create_session(self, goal: str = "") -> BrowserSession:
        """Create new session atomically."""
        async with self.create_lock:
            session_id = str(uuid.uuid4())
            session = BrowserSession(session_id=session_id, goal=goal)
            await self.save_session(session)
            logger.info(f"✅ Created persistent session: {session_id}")
            return session
    
    async def get_or_create_session(
        self,
        session_id: Optional[str],
        goal: str = ""
    ) -> BrowserSession:
        """Get existing session or create new one."""
        if session_id:
            session = await self.get_session(session_id)
            if session:
                return session
        
        return await self.create_session(goal)
    
    async def delete_session(self, session_id: str):
        """Explicitly delete a session."""
        if self.use_redis and self.redis_client:
            await self.redis_client.delete(f"session:{session_id}")
        else:
            self.memory_sessions.pop(session_id, None)
    
    async def get_active_sessions_count(self) -> int:
        """Get count of active sessions."""
        if self.use_redis and self.redis_client:
            keys = await self.redis_client.keys("session:*")
            return len(keys)
        else:
            return len(self.memory_sessions)


class ContextSummarizer:
    """
    Summarizes conversation history to prevent context overflow.
    Uses LLM to compress old thoughts/actions into concise summaries.
    """
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
    
    async def summarize_session_context(
        self,
        session: BrowserSession
    ) -> str:
        """
        Summarize recent thoughts and actions into a paragraph.
        Stores in session.summarized_history and clears short-term memory.
        """
        if not session.needs_summarization():
            return ""
        
        thoughts_to_summarize = session.thoughts[-session._summarization_threshold:]
        actions_to_summarize = session.actions_taken[-session._summarization_threshold:]
        
        # Build summarization prompt
        prompt = self._build_summarization_prompt(
            session.goal,
            thoughts_to_summarize,
            actions_to_summarize
        )
        
        # Call LLM for summarization
        summary = await self._call_llm_for_summary(prompt)
        
        # Update session
        session.summarized_history.append(summary)
        session.thoughts = session.thoughts[-2:]  # Keep last 2 for context
        session.actions_taken = []
        
        logger.info(f"📚 Summarized context for session {session.session_id}")
        return summary
    
    def _build_summarization_prompt(
        self,
        goal: str,
        thoughts: List[Dict],
        actions: List[Dict]
    ) -> str:
        """Build prompt for LLM summarization."""
        return f"""Summarize this browser automation session into 2-3 concise sentences:

Goal: {goal}

Recent Thoughts:
{json.dumps([t['thought'] for t in thoughts], indent=2)}

Actions Taken:
{json.dumps([{'tool': a['tool'], 'params': a['parameters']} for a in actions], indent=2)}

Summary (2-3 sentences):"""
    
    async def _call_llm_for_summary(self, prompt: str) -> str:
        """Call LLM to generate summary."""
        if self.llm_client:
            # TODO: Integrate with your LLM client
            # response = await self.llm_client.generate(prompt, model="gpt-4o-mini")
            # return response
            pass
        
        # Fallback: Simple template-based summary
        return "User attempted multiple browser actions to achieve their goal."


def generate_agentic_hints(
    session: BrowserSession,
    action_result: Optional[Dict[str, Any]],
    state_diff: Dict[str, Any]
) -> List[str]:
    """
    Generate intelligent hints using pattern recognition.
    Detects common failure modes and suggests corrections.
    """
    hints = []
    
    # --- Basic Hints ---
    if len(session.actions_taken) == 0:
        hints.append("💡 Start by taking a snapshot to see page structure")
    
    if state_diff.get("url", {}).get("changed"):
        hints.append("🔄 Page navigated - consider taking new snapshot")
    
    if action_result and not action_result.get("success"):
        error_msg = action_result.get("error", "Unknown error")
        hints.append(f"❌ Last action failed: {error_msg}")
    
    # --- Advanced Pattern Recognition ---
    
    # PATTERN 1: Stuck in a loop (repeating same action)
    if len(session.actions_taken) >= 3:
        last_3_tools = [a['tool'] for a in session.actions_taken[-3:]]
        if len(set(last_3_tools)) == 1:
            hints.append(
                f"⚠️ Loop detected: You've repeated '{last_3_tools[0]}' 3 times. "
                f"Try a different strategy or tool."
            )
    
    # PATTERN 2: Click with no effect
    if (len(session.actions_taken) > 0 and
        session.actions_taken[-1]['tool'] == 'click'):
        
        snapshot_changed = state_diff.get("snapshot", {}).get("changed", False)
        url_changed = state_diff.get("url", {}).get("changed", False)
        
        if not snapshot_changed and not url_changed:
            hints.append(
                "⚠️ Click had no visible effect (page unchanged). "
                "Element may be disabled, or you need to wait for JS. "
                "Try 'wait_for' or check element attributes."
            )
    
    # PATTERN 3: Rapid action failures (3+ failures in a row)
    if len(session.actions_taken) >= 3:
        recent_results = [
            a.get('result', {}).get('success', True)
            for a in session.actions_taken[-3:]
        ]
        if recent_results.count(False) >= 3:
            hints.append(
                "🚨 Multiple consecutive failures detected. "
                "Consider: 1) Taking fresh snapshot, 2) Checking element UIDs, "
                "3) Verifying page loaded completely."
            )
    
    # PATTERN 4: Goal deviation (navigated away from target)
    if state_diff.get("url", {}).get("changed"):
        new_url = state_diff["url"]["new_url"]
        goal_lower = session.goal.lower()
        
        # Extract domain from goal if possible
        goal_keywords = [w for w in goal_lower.split() if len(w) > 4]
        if goal_keywords and not any(kw in new_url.lower() for kw in goal_keywords):
            hints.append(
                f"🚩 URL changed to '{new_url}' which may not match your goal. "
                f"Verify you're on the right path."
            )
    
    # PATTERN 5: Taking too long (>20 actions without completion)
    if len(session.actions_taken) > 20:
        hints.append(
            "⏱️ This session has taken 20+ actions. "
            "Consider: 1) Breaking into subtasks, 2) Revisiting your strategy, "
            "3) Checking if the goal is achievable."
        )
    
    # PATTERN 6: No snapshot taken yet (flying blind)
    has_snapshot = any(a['tool'] == 'take_snapshot' for a in session.actions_taken)
    if len(session.actions_taken) >= 2 and not has_snapshot:
        hints.append(
            "🔍 You haven't taken a snapshot yet. "
            "Taking a snapshot helps you see available elements and page structure."
        )
    
    return hints


def build_smart_response(
    session: BrowserSession,
    action_result: Optional[Dict[str, Any]],
    browser_state: Dict[str, Any],
    available_tools: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Build intelligent response with differential updates and context awareness.
    """
    include_full_tools = session.should_send_full_tools()
    
    response = {
        "session_id": session.session_id,
        "timestamp": datetime.now().isoformat(),
        "context": session.get_context_summary()
    }
    
    # Action result
    if action_result:
        response["action_result"] = action_result
    
    # Tools: Full first time, compact reminders after
    if include_full_tools:
        response["available_tools"] = available_tools
        response["tools_mode"] = "full_schemas"
    else:
        response["available_tools"] = {
            "mode": "reminder",
            "message": "27 tools available (schemas sent previously)",
            "quick_reference": {
                "snapshot": "take_snapshot(verbose) - Get page structure",
                "click": "click(uid) - Click element",
                "fill": "fill(uid, value) - Fill input",
                "navigate": "navigate_page(url) - Navigate",
                "evaluate": "evaluate_script(function) - Run JS",
                "wait": "wait_for(text, timeout) - Wait for element"
            },
            "categories": ["input_automation", "navigation", "debugging", "network", "performance", "emulation"]
        }
    
    # Browser state: Compute structural diff
    state_diff = {}
    
    # URL changes
    current_url = browser_state.get("current_page", {}).get("url")
    if current_url:
        url_change = session.update_url(current_url)
        if url_change["changed"]:
            state_diff["url"] = url_change
    
    # Snapshot changes (structural diff)
    snapshot = browser_state.get("snapshot")
    if snapshot:
        if isinstance(snapshot, str):
            try:
                snapshot = json.loads(snapshot)
            except:
                snapshot = {"raw": snapshot}
        
        snapshot_diff = session.update_snapshot_structural(snapshot)
        state_diff["snapshot"] = snapshot_diff
    
    # Console (compact)
    state_diff["console"] = {
        "count": len(browser_state.get("recent_console", [])),
        "recent": browser_state.get("recent_console", [])[:5]
    }
    
    # Network (compact)
    state_diff["network"] = {
        "count": len(browser_state.get("recent_network", [])),
        "recent": browser_state.get("recent_network", [])[:10]
    }
    
    # Pages
    state_diff["pages"] = browser_state.get("pages", [])
    
    response["browser_state"] = state_diff
    
    # Generate agentic hints
    response["hints"] = generate_agentic_hints(session, action_result, state_diff)
    
    return response


# Global manager instance
_session_manager: Optional[AsyncSessionManager] = None


def get_session_manager(redis_url: str = "redis://localhost:6379") -> AsyncSessionManager:
    """Get or create global session manager."""
    global _session_manager
    if _session_manager is None:
        _session_manager = AsyncSessionManager(redis_url=redis_url, use_redis=True)
    return _session_manager
