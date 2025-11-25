"""Prompts for Sequential Thinking MCP Tool"""

SEQUENTIAL_THINKING_USAGE = """
## Sequential Thinking Tool Usage

The `mcp_sequential_thinking_sequentialthinking` tool helps you break down complex problems into structured reasoning steps.

### When to Use:
- Complex research tasks requiring multi-step analysis
- Planning that needs revision as understanding deepens
- Problems where the full scope isn't clear initially
- Decision-making that benefits from explicit reasoning

### Required Parameters:
```json
{
  "thought": "Your current analytical step - be specific and detailed",
  "thoughtNumber": 1,  // Current step number (integer, starts at 1)
  "totalThoughts": 5,  // Estimated total steps (integer, can adjust later)
  "nextThoughtNeeded": true  // Boolean: true if more thinking needed
}
```

### Optional Parameters:
- `isRevision` (boolean): Set true if revising a previous thought
- `revisesThought` (integer): Which thought number you're reconsidering
- `branchFromThought` (integer): If exploring an alternative path
- `branchId` (string): Identifier for the branch

### Example Flow for "Design a task manager app":

**Step 1:**
```json
{
  "thought": "First, I need to identify core requirements: user management, task CRUD operations, due dates, priority levels, and status tracking.",
  "thoughtNumber": 1,
  "totalThoughts": 5,
  "nextThoughtNeeded": true
}
```

**Step 2:**
```json
{
  "thought": "Next, determine the tech stack. Based on modern web standards and ease of deployment: React frontend, Node.js backend, MongoDB for flexible task schema.",
  "thoughtNumber": 2,
  "totalThoughts": 5,
  "nextThoughtNeeded": true
}
```

**Step 3:**
```json
{
  "thought": "Plan the UI architecture: Dashboard with task list, filter/sort controls, add task modal, task detail view with edit capabilities, and user settings.",
  "thoughtNumber": 3,
  "totalThoughts": 5,
  "nextThoughtNeeded": true
}
```

**Step 4:**
```json
{
  "thought": "Define the API endpoints: POST /tasks, GET /tasks?status=&priority=, PUT /tasks/:id, DELETE /tasks/:id, GET /user/profile.",
  "thoughtNumber": 4,
  "totalThoughts": 5,
  "nextThoughtNeeded": true
}
```

**Step 5 (Final):**
```json
{
  "thought": "Synthesis: The task manager needs user auth, RESTful task API, responsive React UI with state management (Redux/Zustand), and real-time updates via WebSockets for collaborative features.",
  "thoughtNumber": 5,
  "totalThoughts": 5,
  "nextThoughtNeeded": false
}
```

### Revision Example:
If you realize step 2 needs refinement:
```json
{
  "thought": "Revising tech stack: PostgreSQL is better than MongoDB for relational task data (users, projects, tasks with foreign keys). Keeps everything else the same.",
  "thoughtNumber": 6,
  "totalThoughts": 6,
  "nextThoughtNeeded": false,
  "isRevision": true,
  "revisesThought": 2
}
```

### Best Practices:
1. **Be Specific**: Each thought should contain concrete details, not vague statements
2. **Build Progressively**: Each thought should build on previous ones
3. **Adjust Total**: Update `totalThoughts` if you realize you need more/fewer steps
4. **Use Revisions**: Don't hesitate to revise previous thoughts when you gain new insights
5. **Final Synthesis**: Last thought should tie everything together

### Common Mistakes to Avoid:
❌ Vague thoughts: "Think about the requirements" 
✅ Specific thoughts: "Core requirements include: user authentication, task CRUD with due dates, priority levels (high/medium/low), status tracking (todo/in-progress/done), and assignment to users"

❌ Missing parameters: `{"thought": "My thinking..."}`
✅ Complete call: `{"thought": "My thinking...", "thoughtNumber": 1, "totalThoughts": 3, "nextThoughtNeeded": true}`

❌ Wrong types: `{"thoughtNumber": "1"}` (string instead of integer)
✅ Correct types: `{"thoughtNumber": 1}` (integer)
"""

SEQUENTIAL_THINKING_REMINDER = """
💡 Remember: For complex analysis, use the sequential thinking tool to structure your reasoning.
Each call records one step - call it multiple times to build your complete analysis.
"""
