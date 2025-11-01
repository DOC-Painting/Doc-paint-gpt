# Manus AI Complete Logging Guide

## Overview
Comprehensive logging has been added throughout the entire Manus AI pipeline to track every operation from user input to final output.

## Logging Locations

### 1. PRD Phase (ProductManager)
```
✅ "PRD generated, waiting for user approval"
✅ "Simulating approval wait (3 seconds)"
✅ "PRD approved (simulated), continuing to Architecture phase"
```

### 2. Architecture Phase (Architect)
```
✅ "=== ARCHITECTURE PHASE STARTING ==="
✅ "Calling DeepSeek for Architecture design"
✅ "Architecture generated: X characters"
✅ "Architecture.md sent to editor"
✅ "Architecture generated, waiting for user approval"
✅ "Simulating approval wait (3 seconds)"
✅ "Architecture approved (simulated), continuing to ARD phase"
```

### 3. ARD Phase (Engineer)
```
✅ "=== ARD PHASE STARTING ==="
✅ "Engineer analyzing PRD and Architecture for ARD generation"
✅ "Calling DeepSeek to generate ARD with file contents"
✅ "ARD response received: X characters"
✅ "Parsing ARD JSON response"
✅ "Extracted JSON from markdown code block" (or other extraction method)
✅ "ARD parsed successfully: X files, Y commands"
✅ "Sending ARD.md to editor for display"
✅ "ARD.md sent successfully"
✅ "ARD generated, waiting for user approval"
✅ "Simulating approval wait (3 seconds)"
✅ "ARD approved (simulated), continuing to Build phase"
✅ "=== DESIGN PHASE COMPLETE ==="
✅ "Design doc contains: X files, Y commands"
```

### 4. Build Phase (OpenManus)
```
✅ "=== BUILD PHASE STARTING ==="
✅ "Received design doc with X files and Y commands"
✅ "Research required, starting browser" (if applicable)
✅ "Browser action sent to frontend"
✅ "Build plan created with X steps"
✅ "Plan sent to frontend"
✅ "Initializing OpenManus MCPAgent"
✅ "MCPAgent instance created"
✅ "Connecting to MCP server via stdio"
✅ "MCP server connection established"
✅ "Starting file creation: X files to create"
✅ "[1/X] Creating file: path/to/file"
✅ "Terminal output sent: [message]"
✅ "Directory created: path/to/dir"
✅ "File creation command sent"
✅ "Written X bytes to file"
✅ "File update sent to editor: filename"
✅ "Plan step updated: step X status"
```

### 5. Error Handling
```
❌ "Design phase error: [error message]"
❌ "Failed to parse ARD JSON: [error]"
❌ "Response was: [first 500 chars]..."
⚠️  "Using fallback ARD structure"
❌ "Build phase error: [error message]"
```

## Log File Location
All logs are written to: `/home/thedoc/metagpt/logs/api_server.log`

## How to Monitor Logs

### Real-time monitoring:
```bash
tail -f /home/thedoc/metagpt/logs/api_server.log
```

### Filter by phase:
```bash
# PRD Phase
grep "PRD" logs/api_server.log

# Architecture Phase
grep "ARCHITECTURE" logs/api_server.log

# ARD Phase
grep "ARD" logs/api_server.log

# Build Phase
grep "BUILD" logs/api_server.log

# MCP Operations
grep "MCP" logs/api_server.log

# Errors only
grep "ERROR" logs/api_server.log
```

### Check specific operations:
```bash
# DeepSeek API calls
grep "DeepSeek" logs/api_server.log

# File operations
grep "Creating file" logs/api_server.log

# Terminal output
grep "Terminal output" logs/api_server.log

# Approvals
grep "approval" logs/api_server.log
```

## What Each Component Logs

### MetaGPT Components:
- **ProductManager**: PRD generation, approval wait
- **Architect**: Architecture design, DeepSeek calls
- **Engineer**: ARD generation, JSON parsing

### OpenManus Components:
- **MCPAgent**: Initialization, MCP server connection
- **File Creation**: Directory creation, file writing, byte counts
- **Terminal**: All bash commands and output
- **Plan Updates**: Step status changes

### Frontend Communication:
- **SSE Events**: All events sent to frontend
- **Editor Updates**: File content sent to Monaco editor
- **Terminal Updates**: Commands sent to xterm.js
- **Approval Gates**: User approval requests

## Debugging Tips

1. **If PRD doesn't appear**: Check for "PRD.md sent to editor" log
2. **If Architecture missing**: Look for "ARCHITECTURE PHASE STARTING"
3. **If ARD fails**: Check "Failed to parse ARD JSON" and see the response
4. **If files not created**: Look for "MCP server connection established"
5. **If terminal empty**: Search for "Terminal output sent"

## Complete Flow Example

```
INFO: === DESIGN PHASE STARTING ===
INFO: Calling DeepSeek for PRD
INFO: PRD generated, waiting for user approval
INFO: PRD approved (simulated), continuing to Architecture phase
INFO: === ARCHITECTURE PHASE STARTING ===
INFO: Calling DeepSeek for Architecture design
INFO: Architecture generated: 1523 characters
INFO: Architecture.md sent to editor
INFO: Architecture approved (simulated), continuing to ARD phase
INFO: === ARD PHASE STARTING ===
INFO: Calling DeepSeek to generate ARD with file contents
INFO: ARD response received: 2847 characters
INFO: ARD parsed successfully: 3 files, 2 commands
INFO: ARD.md sent successfully
INFO: ARD approved (simulated), continuing to Build phase
INFO: === DESIGN PHASE COMPLETE ===
INFO: === BUILD PHASE STARTING ===
INFO: MCP server connection established
INFO: Starting file creation: 3 files to create
INFO: [1/3] Creating file: index.html
INFO: Terminal output sent: Creating file: index.html
INFO: File update sent to editor: index.html
INFO: [2/3] Creating file: styles.css
...
```

## Next Steps

All logging is now in place! You can:
1. Run `./start_manus_ui.sh`
2. Monitor logs with `tail -f logs/api_server.log`
3. Submit a prompt and watch the complete flow
4. Debug any issues by searching the logs

Every operation is now tracked and visible! 🎉
