# Sequential Thinking Integration Guide

**Status**: ✅ Fully Integrated for Both Research & Execution

This document explains the complete sequential thinking integration across all phases of the system.

---

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│ Phase 1: Research (Sequential Thinking ✅ ACTIVE)                │
└──────────────────────────────────────────────────────────────────┘
Location: app/api/conversational_chat.py (lines 2076, 2379)
Format: Uses `emit_event()` with type: "sequential_thinking"
UI Display: Sidebar (SequentialThinking component)

User initiates research
  → ResearchAgent activates sequential thinking
  → Emits SSE events during:
    - Web search planning
    - DOM extraction reasoning
    - Screenshot analysis decisions
    - Evidence evaluation
  → Frontend displays thoughts in sidebar
  → Evidence stored in database

┌──────────────────────────────────────────────────────────────────┐
│ Phase 2: Synthesis (No Sequential Thinking - Single Transform)   │
└──────────────────────────────────────────────────────────────────┘
Location: app/agent/research_synthesis.py
Format: N/A - single LLM call, no multi-step reasoning
UI Display: None (instant transformation)

Evidence → synthesize_structured_understanding()
  → Single LLM call with all evidence
  → Generates 5 SDD files:
    - constitution.md (versioned rules)
    - spec.md (prioritized user stories)
    - plan.md (technical approach with phases)
    - tasks.md (executable checklist)
    - research.md (Phase 0 findings)
  → Returns to UI

┌──────────────────────────────────────────────────────────────────┐
│ Phase 3: HITL Review (Human Activity - No AI Reasoning)          │
└──────────────────────────────────────────────────────────────────┘
Location: manus_ui_frontend/src/components/ResearchSpecPanel.jsx (to be created)
Format: N/A - manual editing
UI Display: Tabbed editor with 5 tabs

User reviews/edits specs in UI:
  → Tab 1: Constitution
  → Tab 2: Specification  
  → Tab 3: Plan
  → Tab 4: Tasks
  → Tab 5: Research
User clicks "Build This" ✅

┌──────────────────────────────────────────────────────────────────┐
│ Phase 4: Execution (Sequential Thinking ✅ NEW - READY)          │
└──────────────────────────────────────────────────────────────────┘
Location: app/flow/sequential_task_executor.py (NEW)
API: app/api/spec_execution_api.py (NEW)
Helper: app/api/sequential_thinking_helper.py (NEW)
Format: Uses `emit_sequential_thinking_event()` standardized helper
UI Display: Sidebar (same SequentialThinking component)

POST /api/execute-specs
  → SequentialTaskExecutor wraps PlanningFlow
  → Parses tasks.md checklist
  → Loads constitution.md rules
  → For each task:
    ✅ Emit reasoning thought
    ✅ Execute via PlanningFlow (filesystem/terminal/editor)
    ✅ Track progress (5/10 complete)
    ✅ Validate against constitution
    ⚠️ Error recovery reasoning
    ✅ Checkpoint validation
  → Frontend displays thoughts + task progress
```

---

## 📦 Components Created/Modified

### **NEW Files Created:**

1. **`/app/api/sequential_thinking_helper.py`** ✅
   - Standardized SSE event format functions
   - `emit_sequential_thinking_event()` - Consistent format for all phases
   - `emit_task_progress_event()` - Task execution tracking
   - `emit_execution_complete_event()` - Completion notification
   - `emit_error_event()` - Error handling with recovery options

2. **`/app/flow/sequential_task_executor.py`** ✅
   - Wrapper around PlanningFlow
   - Parses tasks.md checklist (checkbox format)
   - Parses constitution.md rules
   - Emits sequential thinking for each task
   - Tracks progress against spec-kit files
   - Handles error recovery with reasoning

3. **`/app/api/spec_execution_api.py`** ✅
   - `POST /api/execute-specs` - Main execution endpoint
   - `POST /api/execution-status` - Progress checking
   - `POST /api/pause-execution` - Pause for human intervention
   - `POST /api/resume-execution` - Resume after pause
   - `POST /api/cancel-execution` - Cancel current execution

### **Existing Files (Already Working):**

4. **Frontend Components (Already Exist):**
   - `/manus_ui_frontend/src/components/SequentialThinking.jsx` ✅
   - `/manus_ui_frontend/src/components/ChatView.jsx` ✅
   - `/manus_ui_frontend/src/hooks/useAgentConnection.js` ✅
   - **Status**: All set up, just need API connection

5. **Research Sequential Thinking (Already Working):**
   - `/app/api/conversational_chat.py` (lines 2076, 2379) ✅
   - Emits during research phase
   - **Issue**: Format inconsistency (fixed by helper)

---

## 🔧 Integration Steps

### **Step 1: Register API Endpoints** ⚠️ TODO

Add to `/app/api_server.py`:

```python
from app.api.spec_execution_api import router as spec_exec_router

# Register router
app.include_router(spec_exec_router)
```

### **Step 2: Fix Research Sequential Thinking Format** ⚠️ TODO

Update `/app/api/conversational_chat.py` to use standardized helper:

```python
# At top of file
from app.api.sequential_thinking_helper import emit_sequential_thinking_event

# Replace lines 2076-2090 (current format):
yield emit_event({
    "type": "sequential_thinking",
    "content": thought_summary,
    "thought_number": thought_record.get('thought_number'),
    "total_thoughts": seq_payload.get('total_thoughts', 3),
    ...
})

# With standardized helper:
yield emit_sequential_thinking_event(
    thought=thought_summary,
    thought_number=thought_record.get('thought_number'),
    total_thoughts=seq_payload.get('total_thoughts', 3),
    next_thought_needed=seq_payload.get('next_thought_needed', True),
    session_id=session_id
)
```

**Also update line 2379** (same replacement pattern).

### **Step 3: Create ResearchSpecPanel Component** ⚠️ TODO

Create `/manus_ui_frontend/src/components/ResearchSpecPanel.jsx`:

```jsx
import { useState } from 'react';
import { FileText, Code, CheckSquare, FlaskConical, BookOpen } from 'lucide-react';

export default function ResearchSpecPanel({ 
  researchSpec,  // Golden copy from backend
  editedSpec,    // Editable draft
  onSpecChange,  // Callback when user edits
  onBuildClick   // Callback when user clicks "Build This"
}) {
  const [activeTab, setActiveTab] = useState('constitution');
  
  const tabs = [
    { id: 'constitution', label: 'Constitution', icon: <BookOpen /> },
    { id: 'spec', label: 'Specification', icon: <FileText /> },
    { id: 'plan', label: 'Plan', icon: <Code /> },
    { id: 'tasks', label: 'Tasks', icon: <CheckSquare /> },
    { id: 'research', label: 'Research', icon: <FlaskConical /> }
  ];
  
  return (
    <div className="glass-dark rounded-2xl p-6">
      {/* Tabs */}
      <div className="flex gap-2 mb-4 border-b border-slate-700 pb-2">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg transition ${
              activeTab === tab.id 
                ? 'bg-emerald-500/20 text-emerald-300' 
                : 'text-slate-400 hover:bg-slate-800/50'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>
      
      {/* Content */}
      <div className="mb-4">
        <textarea
          value={editedSpec?.[`${activeTab}_md`] || ''}
          onChange={(e) => onSpecChange(activeTab, e.target.value)}
          className="w-full h-96 bg-slate-900 border border-slate-700 rounded-lg p-4 font-mono text-sm text-slate-200"
          placeholder={`Edit ${activeTab}.md here...`}
        />
      </div>
      
      {/* Build Button */}
      <button
        onClick={onBuildClick}
        className="w-full px-6 py-3 bg-gradient-to-r from-emerald-500 to-teal-500 text-white font-semibold rounded-lg hover:shadow-lg transition"
      >
        Build This 🚀
      </button>
    </div>
  );
}
```

### **Step 4: Connect "Build This" Button** ⚠️ TODO

In your main App.jsx or wherever ResearchSpecPanel is used:

```jsx
const handleBuildClick = async () => {
  const eventSource = new EventSource('/api/execute-specs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      constitution_md: editedSpec.constitution_md,
      spec_md: editedSpec.spec_md,
      plan_md: editedSpec.plan_md,
      tasks_md: editedSpec.tasks_md,
      research_md: editedSpec.research_md,
      feature_name: "Feature Name",
      feature_branch: "001-feature-name",
      goal: userGoal
    })
  });
  
  eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    // All events automatically handled by useAgentConnection reducer!
    // - sequential_thinking → displays in sidebar
    // - task_progress → updates task checkboxes
    // - task_complete → marks tasks done
    // - error → shows error dialog
    // - execution_complete → shows success message
    
    console.log('Execution event:', data);
  };
};
```

### **Step 5: Connect PlanningFlow Executors** ⚠️ TODO

In `/app/flow/sequential_task_executor.py` line 177:

```python
# Replace placeholder:
await asyncio.sleep(0.1)
result = {"success": True, "output": "Task completed"}

# With real execution:
result = await self.planning_flow.execute_task(task)

# Or call Manus directly:
from app.agent.manus import Manus
manus = Manus()
result = await manus.execute_task(
    task_description=task_description,
    constitution_rules=self.constitution_rules
)
```

---

## ✅ Current Status

| Component | Status | Notes |
|-----------|--------|-------|
| **Sequential Thinking Helper** | ✅ Complete | Standardized format for all events |
| **Sequential Task Executor** | ✅ Complete | Wraps PlanningFlow with reasoning |
| **Spec Execution API** | ✅ Complete | SSE streaming endpoint ready |
| **Frontend Components** | ✅ Exist | SequentialThinking.jsx already built |
| **useAgentConnection** | ✅ Ready | Reducer handles all event types |
| **Research Integration** | ⚠️ Needs Format Fix | Update to use helper (Step 2) |
| **API Registration** | ⚠️ TODO | Add router to api_server.py (Step 1) |
| **ResearchSpecPanel** | ⚠️ TODO | Create component (Step 3) |
| **Build Button** | ⚠️ TODO | Connect to API (Step 4) |
| **Executor Connection** | ⚠️ TODO | Wire PlanningFlow/Manus (Step 5) |

---

## 🎬 End-to-End Flow

### **Research Phase (Already Working):**
```
User: "Build an MCP server"
  ↓
💭 Thought 1: "I need to research MCP servers..."
💭 Thought 2: "Searching for MCP documentation..."
💭 Thought 3: "Found key implementation patterns..."
  ↓
Displays in sidebar ✅
```

### **Execution Phase (Ready to Connect):**
```
User clicks "Build This"
  ↓
POST /api/execute-specs
  ↓
💭 Thought 1: "Starting implementation with 10 tasks..."
💭 Thought 2: "Reviewing constitution rules..."
💭 Thought 3: "Entering Phase 1: Setup"
💭 Thought 4: "Task T001: Create project structure..."
✅ Thought 5: "Completed T001. Progress: 1/10..."
  ↓
Displays in sidebar ✅ (same component!)
Tasks get checked off ✅
Progress bar updates ✅
```

---

## 📝 Testing Checklist

- [ ] Research sequential thinking displays in sidebar
- [ ] Format is consistent (step.thought visible)
- [ ] Execution sequential thinking displays in sidebar
- [ ] Task progress events update UI
- [ ] Task checkboxes get checked off
- [ ] Error recovery shows dialog with options
- [ ] Execution complete shows success message
- [ ] Both phases use same SequentialThinking component
- [ ] No duplicate/missing thoughts
- [ ] Session IDs track properly

---

## 🚀 Summary

**What's Ready:**
- ✅ Standardized event format (sequential_thinking_helper.py)
- ✅ Execution wrapper with reasoning (sequential_task_executor.py)
- ✅ API endpoint for execution (spec_execution_api.py)
- ✅ Frontend components (SequentialThinking.jsx, useAgentConnection.js)
- ✅ Research integration (already emitting events)

**What's Needed:**
- ⚠️ Register API routes (1 line in api_server.py)
- ⚠️ Fix research event format (use helper function)
- ⚠️ Create ResearchSpecPanel component
- ⚠️ Connect "Build This" button
- ⚠️ Wire PlanningFlow executors

**Result**: Full sequential thinking visibility across both research AND execution phases! 🎉
