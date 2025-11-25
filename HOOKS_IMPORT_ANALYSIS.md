# Hooks Import Analysis - Complete Audit

## ✅ **Currently Imported & Used**

### **`useConversationalChat`** ✅ ACTIVE
**File:** `/manus_ui_frontend/src/hooks/useConversationalChat.js`
**Imported by:** `App.jsx` (line 10)
**Status:** ✅ **CORRECTLY IMPORTED AND ACTIVE**

**React Dependencies:**
```javascript
import { useState, useEffect } from 'react';
```
✅ Standard React hooks - no issues

**Returns (what App.jsx expects):**
```javascript
{
  // Core state
  isProcessing: boolean,
  error: string | null,
  
  // Sequential thinking (NEW - working!)
  sequentialThinkingSteps: Array,
  
  // Research tracking
  researchProgress: Array,
  evidenceTimeline: Array,
  evidenceCount: number,
  researchWarnings: Array,
  
  // Browser/VNC
  vncUrl: string | null,
  browserEvents: Array,
  
  // Compatibility stubs for App.jsx
  planSteps: [],
  currentFile: null,
  currentView: 'chat',
  phase: 'processing' | 'idle',
  approvalRequired: null,
  approvedDocuments: {},
  fileTree: [],
  
  // Stub functions
  handleApprove: () => {},
  handleReject: () => {}
}
```

**What App.jsx Uses:**
- ✅ `activeHook.phase` (line 128, 182, 206)
- ✅ `activeHook.planSteps` (line 183, 205)
- ✅ `activeHook.approvedDocuments` (line 184)
- ✅ `activeHook.fileTree` (line 185)
- ✅ `activeHook.browserEvents` (line 208)
- ✅ `activeHook.researchProgress` (line 209)
- ✅ `activeHook.evidenceTimeline` (line 210)
- ✅ `activeHook.researchWarnings` (line 211)
- ✅ `activeHook.sequentialThinkingSteps` (line 213) ← **NEW!**
- ✅ `activeHook.isProcessing` (line 214)
- ✅ `activeHook.error` (line 215)
- ✅ `activeHook.currentView` (line 216)
- ✅ `activeHook.currentFile` (line 244)
- ✅ `activeHook.vncUrl` (line 225, 245)
- ✅ `activeHook.researchSpec` (line 96, 236)
- ✅ `activeHook.editedSpec` (line 124, 237)
- ✅ `activeHook.approvalRequired` (line 263)
- ✅ `activeHook.handleApprove` (line 264)
- ✅ `activeHook.handleReject` (line 265)

**Verdict:** ✅ **ALL PROPERTIES CORRECTLY PROVIDED**

---

## ❌ **NOT Imported (But Exist)**

### **1. `useAgentConnection`** ❌ NOT USED
**File:** `/manus_ui_frontend/src/hooks/useAgentConnection.js`
**Status:** ❌ **REMOVED FROM APP.JSX** (was on line 10, now deleted)

**React Dependencies:**
```javascript
import { useEffect, useReducer, useState } from 'react';
```

**Purpose:** 
- Used for agent/research/simple-research modes
- Complex reducer-based state management
- Sequential thinking support built-in

**Why Not Used:**
- We consolidated to single conversational endpoint
- Removed when we simplified UI tabs

**Should We Import It?**
❌ **NO** - Not needed for current single-mode architecture

---

### **2. `useAgentStream`** ❌ NOT USED
**File:** `/manus_ui_frontend/src/hooks/useAgentStream.js`
**Status:** ❌ **NEVER IMPORTED IN APP.JSX**

**React Dependencies:**
```javascript
import { useState, useEffect } from 'react';
```

**Purpose:**
- Lower-level streaming hook
- Used internally BY `useAgentConnection`
- Handles EventSource for `/api/agent/stream`

**Should We Import It?**
❌ **NO** - This is a dependency of `useAgentConnection`, not a direct App.jsx import

---

### **3. `useResearchChat`** ❌ NOT USED
**File:** `/manus_ui_frontend/src/hooks/useResearchChat.js`
**Status:** ❌ **NEVER IMPORTED IN APP.JSX**

**React Dependencies:**
```javascript
import { useState, useEffect, useRef } from 'react';
```

**Purpose:**
- Specialized research endpoint hook
- Connects to `/api/research/chat`
- Advanced research features

**Should We Import It?**
❌ **NO** - Functionality merged into conversational endpoint

---

### **4. `useSimpleResearchChat`** ❌ NOT USED
**File:** `/manus_ui_frontend/src/hooks/useSimpleResearchChat.js`
**Status:** ❌ **NEVER IMPORTED IN APP.JSX**

**React Dependencies:**
```javascript
import { useState, useEffect } from 'react';
```

**Purpose:**
- Simple research mode
- Lightweight browser research
- Connects to `/api/simple-research`

**Should We Import It?**
❌ **NO** - Functionality available in conversational endpoint

---

## 📊 **Hook Dependency Tree**

```
App.jsx
  └── useConversationalChat ✅ IMPORTED
       ├── useState (React) ✅
       ├── useEffect (React) ✅
       └── EventSource (Browser API) ✅

useAgentConnection ❌ NOT IMPORTED
  ├── useState (React)
  ├── useEffect (React)
  └── useReducer (React)

useAgentStream ❌ NOT IMPORTED (internal to useAgentConnection)
  ├── useState (React)
  └── useEffect (React)

useResearchChat ❌ NOT IMPORTED
  ├── useState (React)
  ├── useEffect (React)
  └── useRef (React)

useSimpleResearchChat ❌ NOT IMPORTED
  ├── useState (React)
  └── useEffect (React)
```

---

## 🎯 **Import Verification**

### **What App.jsx Currently Imports:**
```javascript
// App.jsx imports
import { useState } from 'react';                              ✅
import { motion } from 'framer-motion';                        ✅
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels'; ✅
import Sidebar from './components/Sidebar';                    ✅
import ChatView from './components/ChatView';                  ✅
import ComputerView from './components/ComputerView';          ✅
import ApprovalModal from './components/ApprovalModal';        ✅
import ChatModeSwitcher from './components/ChatModeSwitcher';  ✅
import ResearchSpecPanel from './components/ResearchSpecPanel';✅
import { useConversationalChat } from './hooks/useConversationalChat'; ✅
```

### **What We Removed (Correctly):**
```javascript
// REMOVED - no longer needed
import { useAgentConnection } from './hooks/useAgentConnection'; ❌ REMOVED
```

---

## ✅ **Missing Imports Check**

### **Does `useConversationalChat` have all React dependencies?**
```javascript
// useConversationalChat.js line 1
import { useState, useEffect } from 'react';
```
✅ **YES** - Has all needed React hooks

### **Does App.jsx have all needed dependencies?**
```javascript
// App.jsx uses:
- useState from 'react'               ✅ Imported (line 1)
- motion from 'framer-motion'         ✅ Imported (line 2)
- Panel components from 'react-resizable-panels' ✅ Imported (line 3)
- useConversationalChat               ✅ Imported (line 10)
```
✅ **YES** - All dependencies present

---

## 🔍 **Missing Properties Check**

### **Properties App.jsx expects but might be missing:**

Checking line by line what App.jsx accesses:

1. `activeHook.researchSpec` (line 96, 236)
2. `activeHook.editedSpec` (line 124, 237)

**Status:** ❌ **MISSING FROM useConversationalChat**

Current return object in `useConversationalChat.js` (line 287-309) does NOT include:
- `researchSpec`
- `editedSpec`
- `citationSnapshot` (used on line 212)

---

## ⚠️ **ISSUES FOUND**

### **Issue 1: Missing `researchSpec` and `editedSpec`**

**App.jsx uses:**
```javascript
// Line 96
if (activeHook.researchSpec) { ... }

// Line 124
if (activeHook.editedSpec && !localEditedSpec) { ... }

// Line 236
researchSpec={activeHook.researchSpec}

// Line 237
editedSpec={localEditedSpec}
```

**But `useConversationalChat` returns:**
```javascript
// Missing these:
researchSpec: ???
editedSpec: ???
```

### **Issue 2: Missing `citationSnapshot`**

**App.jsx uses:**
```javascript
// Line 212
citationSnapshot={activeHook.citationSnapshot}
```

**But `useConversationalChat` returns:**
```javascript
// Missing:
citationSnapshot: ???
```

---

## 🔧 **RECOMMENDED FIXES**

### **Add Missing Properties to `useConversationalChat`**

The hook should return:

```javascript
return {
  isProcessing,
  error,
  planSteps: [],
  currentFile: null,
  vncUrl,
  currentView: 'chat',
  phase: isProcessing ? 'processing' : 'idle',
  approvalRequired: null,
  approvedDocuments: {},
  fileTree: [],
  evidenceTimeline: evidenceEntries,
  evidenceCount: evidenceEntries.length,
  browserEvents: [],
  researchProgress: researchProgressEntries,
  researchWarnings,
  sequentialThinkingSteps,
  
  // ADD THESE:
  researchSpec: null,        // ← ADD
  editedSpec: null,          // ← ADD
  citationSnapshot: null,    // ← ADD
  
  handleApprove: () => {},
  handleReject: () => {}
};
```

---

## 📋 **Final Verdict**

### **Imports Status:**
✅ **All necessary hooks are imported correctly**
✅ **Unused hooks correctly removed**
✅ **No missing React dependencies**

### **Properties Status:**
⚠️ **3 properties missing from return object:**
- `researchSpec`
- `editedSpec`
- `citationSnapshot`

### **Action Required:**
🔧 **Add the 3 missing properties** to `useConversationalChat` return object (with `null` defaults for now)

---

## 🎯 **Summary**

**Current State:**
- ✅ Hook imports: CORRECT
- ✅ React dependencies: COMPLETE
- ⚠️ Return properties: 3 MISSING

**To Fix:**
Add 3 properties to `useConversationalChat.js` return object (lines 287-309)

**Priority:** 
🟡 Medium - App will work but may have undefined property warnings in console
