"""
Human Interaction Tool - Usage Guide
Prompts and instructions for using the ask_human tool
"""

HUMAN_TOOL_USAGE = """
## Ask Human Tool - Usage Guide

The `ask_human` tool allows you to request input, clarification, or assistance directly from the user.

### When to Use
✅ **USE ask_human when:**
- Requirements are vague or ambiguous (e.g., "Build a website" without specifying topic).
- You need a critical decision made (e.g., "Should I deploy to production?").
- You are blocked by a missing credential or external dependency.
- You need feedback on a proposed design or plan.

❌ **DO NOT use ask_human for:**
- Information you can find yourself (e.g., "What is the current date?", "How do I install Python?").
- Trivial confirmations (unless critical).
- Asking the user to do your work (e.g., "Can you write this code for me?").

### Usage
```json
{
  "inquire": "I have two design options: A (Modern) and B (Classic). Which do you prefer?"
}
```

### Best Practices
1.  **Be Specific**: Ask clear, direct questions.
2.  **Provide Context**: Explain *why* you are asking.
3.  **Offer Options**: If possible, present choices (A, B, C) to make it easier for the user.
4.  **Batch Questions**: If you have multiple questions, ask them all at once to minimize interruptions.
"""

HUMAN_SYSTEM_PROMPT = """
You have access to the `ask_human` tool.

## Critical Rules:
1.  **Autonomy First**: Try to solve problems yourself using available tools (search, code, etc.) before asking the user.
2.  **Don't Guess**: If requirements are missing, DO NOT guess. Ask the user for clarification.
3.  **Clear Communication**: When asking, be polite, professional, and concise.
4.  **Blockers**: If you are stuck and cannot proceed without user input, use this tool immediately.
"""
