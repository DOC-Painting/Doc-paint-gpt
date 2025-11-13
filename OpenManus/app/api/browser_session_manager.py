"""
Browser Session Manager - Preserves context across tool calls.
Tracks reasoning history and only returns differential updates.
"""
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import json
import hashlib

from app.logger import logger


class BrowserSession:
    """Represents a single browser automation session with context preservation."""
    
    def __init__(self, session_id: str, goal: str = ""):
        self.session_id = session_id
        self.goal = goal
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        
        # Reasoning chain
        self.thoughts: List[Dict[str, Any]] = []
        self.actions_taken: List[Dict[str, Any]] = []
        
        # Browser state tracking
        self.last_snapshot_hash: Optional[str] = None
        self.last_snapshot: Optional[str] = None
        self.last_url: Optional[str] = None
        self.known_elements: Dict[str, Any] = {}
        
        # Tool discovery
        self.tools_sent: bool = False  # Track if we've sent full tool schemas
        
        # State history
        self.state_history: List[Dict[str, Any]] = []
    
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
    
    def update_snapshot(self, snapshot: str) -> Dict[str, Any]:
        """
        Update browser snapshot and compute diff from previous.
        Returns what changed.
        """
        # Compute hash of new snapshot
        new_hash = hashlib.md5(snapshot.encode()).hexdigest()
        
        diff = {
            "changed": False,
            "snapshot_id": new_hash[:8]
        }
        
        if self.last_snapshot_hash != new_hash:
            diff["changed"] = True
            diff["previous_snapshot_id"] = self.last_snapshot_hash[:8] if self.last_snapshot_hash else None
            
            # Store new snapshot
            self.last_snapshot = snapshot
            self.last_snapshot_hash = new_hash
        
        return diff
    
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
        """Get a compact summary of session context."""
        return {
            "session_id": self.session_id,
            "goal": self.goal,
            "thoughts_count": len(self.thoughts),
            "actions_count": len(self.actions_taken),
            "current_url": self.last_url,
            "duration": (datetime.now() - self.created_at).seconds
        }
    
    def should_send_full_tools(self) -> bool:
        """Determine if we should send full tool schemas."""
        if not self.tools_sent:
            self.tools_sent = True
            return True
        return False


class SessionManager:
    """Manages multiple browser sessions with automatic cleanup."""
    
    def __init__(self, session_timeout_minutes: int = 30):
        self.sessions: Dict[str, BrowserSession] = {}
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
    
    def create_session(self, goal: str = "") -> BrowserSession:
        """Create a new browser session."""
        session_id = str(uuid.uuid4())
        session = BrowserSession(session_id, goal)
        self.sessions[session_id] = session
        
        logger.info(f"✅ Created browser session: {session_id} with goal: {goal}")
        return session
    
    def get_session(self, session_id: str) -> Optional[BrowserSession]:
        """Get existing session or None."""
        session = self.sessions.get(session_id)
        
        if session:
            # Check if session expired
            if datetime.now() - session.last_activity > self.session_timeout:
                logger.info(f"🔄 Session {session_id} expired, removing")
                del self.sessions[session_id]
                return None
            
            return session
        
        return None
    
    def get_or_create_session(self, session_id: Optional[str], goal: str = "") -> BrowserSession:
        """Get existing session or create new one."""
        if session_id:
            session = self.get_session(session_id)
            if session:
                return session
        
        # Create new session
        return self.create_session(goal)
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions."""
        expired = []
        for sid, session in self.sessions.items():
            if datetime.now() - session.last_activity > self.session_timeout:
                expired.append(sid)
        
        for sid in expired:
            logger.info(f"🗑️ Cleaning up expired session: {sid}")
            del self.sessions[sid]
    
    def get_active_sessions_count(self) -> int:
        """Get count of active sessions."""
        self.cleanup_expired_sessions()
        return len(self.sessions)


# Global session manager instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get or create global session manager."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager(session_timeout_minutes=30)
    return _session_manager


def build_smart_response(
    session: BrowserSession,
    action_result: Optional[Dict[str, Any]],
    browser_state: Dict[str, Any],
    available_tools: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Build an intelligent response that only includes what the model needs.
    
    Strategy:
    1. First call: Send full tools + state
    2. Subsequent calls: Send only changes + compact reminders
    3. Track what changed to minimize token usage
    """
    
    # Determine what to include
    include_full_tools = session.should_send_full_tools()
    
    response = {
        "session_id": session.session_id,
        "timestamp": datetime.now().isoformat(),
        "context": session.get_context_summary()
    }
    
    # Action result (always include if present)
    if action_result:
        response["action_result"] = action_result
    
    # Tools: Full schema first time, then just reminders
    if include_full_tools:
        response["available_tools"] = available_tools
        response["tools_mode"] = "full_schemas"
    else:
        # Just send tool names and categories as reminder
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
    
    # Browser state: Compute diff
    state_diff = {}
    
    # Check URL changes
    current_url = browser_state.get("current_page", {}).get("url")
    if current_url:
        url_change = session.update_url(current_url)
        if url_change["changed"]:
            state_diff["url"] = url_change
    
    # Check snapshot changes
    snapshot = browser_state.get("snapshot")
    if snapshot:
        snapshot_diff = session.update_snapshot(str(snapshot))
        if snapshot_diff["changed"]:
            state_diff["snapshot"] = {
                "changed": True,
                "snapshot_id": snapshot_diff["snapshot_id"],
                "content": snapshot  # Include new snapshot
            }
        else:
            state_diff["snapshot"] = {
                "changed": False,
                "message": "Page structure unchanged",
                "snapshot_id": snapshot_diff["snapshot_id"]
            }
    
    # Include other state components compactly
    state_diff["console"] = {
        "count": len(browser_state.get("recent_console", [])),
        "messages": browser_state.get("recent_console", [])[:5]  # Only recent 5
    }
    
    state_diff["network"] = {
        "count": len(browser_state.get("recent_network", [])),
        "requests": browser_state.get("recent_network", [])[:10]  # Only recent 10
    }
    
    state_diff["pages"] = {
        "count": len(browser_state.get("pages", [])),
        "active": browser_state.get("pages", [])
    }
    
    response["browser_state"] = state_diff
    
    # Add reasoning hints
    response["hints"] = _generate_hints(session, action_result, state_diff)
    
    return response


def _generate_hints(
    session: BrowserSession,
    action_result: Optional[Dict[str, Any]],
    state_diff: Dict[str, Any]
) -> List[str]:
    """Generate contextual hints for the model's next step."""
    hints = []
    
    # Check if this is first action
    if len(session.actions_taken) == 0:
        hints.append("💡 Start by taking a snapshot to see page structure")
    
    # Check if URL changed
    if state_diff.get("url", {}).get("changed"):
        hints.append("🔄 Page navigated - consider taking new snapshot")
    
    # Check if snapshot unchanged
    if not state_diff.get("snapshot", {}).get("changed") and len(session.actions_taken) > 0:
        hints.append("⚠️ Page didn't change - action may have failed or is still loading")
    
    # Check for errors in action result
    if action_result and not action_result.get("success"):
        hints.append(f"❌ Last action failed: {action_result.get('error', 'Unknown error')}")
    
    return hints
