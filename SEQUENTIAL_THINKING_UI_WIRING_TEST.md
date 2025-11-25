# Sequential Thinking UI Wiring - Test Guide

## ✅ Changes Made

I've wired up the UI to display sequential thinking by updating the research endpoint to use standardized event format.

### **Backend Changes:**

1. **`app/api/conversational_chat.py`** ✅ Updated
   - Line 40: Imported `emit_sequential_thinking_event` helper
   - Line 2076: Replaced custom event with standardized helper
   - Line 2376: Replaced custom event with standardized helper

**Result**: Sequential thinking events now emit in the format the frontend expects.

---

## 🧪 Testing Steps

### **Step 1: Restart Backend**

```bash
cd /home/thedoc/metagpt/OpenManus

# Kill any running instance
pkill -f "python.*api_server.py"

# Start fresh
python app/api_server.py
```

### **Step 2: Test SSE Event Format**

```bash
# Test the research endpoint directly
curl -N "http://localhost:8002/api/chat/research?message=test%20sequential%20thinking&session_id=test_123"

# You should see events like:
# data: {"type":"sequential_thinking","step":{"thought":"...","thought_number":1,"total_thoughts":5,...},"content":"..."}
```

### **Step 3: Start Frontend**

```bash
cd /home/thedoc/metagpt/manus_ui_frontend
npm run dev
```

### **Step 4: Test in Browser**

1. Open `http://localhost:3000`
2. Start a research session
3. Type: `"research the latest AI breakthroughs"`
4. **Watch for:**
   - 💭 Sequential thinking thoughts appearing in sidebar
   - Thought counter showing (e.g., "3/5 steps")
   - Thoughts displayed in the SequentialThinking component

---

## 🔍 Debugging

### **Problem: No thoughts showing**

**Check browser console:**
```javascript
// Open browser DevTools (F12) → Console
// Check state
console.log(window.agentState?.sequentialThinkingSteps);
// Should show array of thoughts
```

**Check network tab:**
- Look for EventSource connection to `/api/chat/research`
- Click on the connection
- Check "EventStream" tab
- Should see `sequential_thinking` events

### **Problem: Events not in right format**

**Check backend logs:**
```bash
tail -f /tmp/manus_backend.log | grep sequential
```

**Verify event structure:**
```python
# In Python console
from app.api.sequential_thinking_helper import emit_sequential_thinking_event

event = emit_sequential_thinking_event(
    thought="Test thought",
    thought_number=1,
    total_thoughts=5,
    next_thought_needed=True,
    session_id="test_123"
)
print(event)

# Should output:
# data: {"type":"sequential_thinking","step":{...},"content":"..."}
```

### **Problem: Connection errors**

**Check EventSource:**
```javascript
// In browser console
const es = new EventSource('http://localhost:8002/api/chat/research?message=test&session_id=abc');
es.onmessage = (e) => console.log('Event:', JSON.parse(e.data));
es.onerror = (e) => console.error('Error:', e);
```

---

## 📊 Expected Event Flow

```
User: "Research AI breakthroughs"
  ↓
Backend: /api/chat/research (SSE)
  ↓
Sequential thinking emitted:
  data: {
    "type": "sequential_thinking",
    "step": {
      "thought": "I need to search for recent AI news",
      "thought_number": 1,
      "total_thoughts": 5,
      "next_thought_needed": true,
      "session_id": "abc123",
      "timestamp": "2025-11-17T13:30:00.000Z"
    },
    "content": "I need to search for recent AI news",
    "thought_number": 1,
    "total_thoughts": 5
  }
  ↓
Frontend: useAgentConnection reducer
  - Captures event
  - Adds to sequentialThinkingSteps array
  - Updates browserEvents
  ↓
UI: SequentialThinking component
  - Displays thought in sidebar
  - Shows "1/5 steps"
  - Animates appearance
  ↓
UI: BrowserEventsSidebar
  - Shows 💭 icon
  - Displays thought preview
```

---

## ✅ Verification Checklist

- [ ] Backend starts without errors
- [ ] Can curl the research endpoint and see events
- [ ] Events have correct structure (type, step, content)
- [ ] Frontend loads without errors
- [ ] EventSource connection established
- [ ] Browser console shows no errors
- [ ] Thoughts appear in sidebar during research
- [ ] Thought counter updates (1/5, 2/5, etc.)
- [ ] Thoughts are clickable/expandable
- [ ] Multiple thoughts display in order

---

## 🎯 Success Criteria

**You know it's working when:**
1. You start a research task
2. The sidebar immediately shows "Sequential Thinking" section
3. Thoughts appear one by one as research progresses
4. Each thought shows its number (e.g., "Thought 3/10")
5. Thoughts are displayed in a nice animated list
6. The SequentialThinking component shows:
   - Brain icon (🧠)
   - "Sequential Thinking" header
   - Thought count
   - Expandable/collapsible list
   - Individual thoughts with timestamps

---

## 🔗 Files Modified

| File | Lines | Change |
|------|-------|--------|
| `/app/api/conversational_chat.py` | 40 | Added import of `emit_sequential_thinking_event` |
| `/app/api/conversational_chat.py` | 2076 | Replaced custom event with standardized helper |
| `/app/api/conversational_chat.py` | 2376 | Replaced custom event with standardized helper |

**No frontend changes needed** - components already wired!

---

## 📝 Next Steps (If Still Not Working)

1. **Check API Server Logs**
   ```bash
   tail -f /tmp/manus_backend.log
   ```

2. **Test Helper Directly**
   ```bash
   cd /home/thedoc/metagpt/OpenManus
   python -c "from app.api.sequential_thinking_helper import emit_sequential_thinking_event; print(emit_sequential_thinking_event('test', 1, 5, True, 'abc'))"
   ```

3. **Verify EventSource**
   - Open browser DevTools → Network tab
   - Filter by "EventSource" or "research"
   - Check headers and response

4. **Check Redux State** (if using Redux)
   - Use Redux DevTools extension
   - Look for `sequential_thinking` actions

5. **Console Logging**
   - Add `console.log` in `useAgentConnection.js` reducer
   - Log every `sequential_thinking` event

---

**The UI should now display sequential thinking! 🎉**
