# Complete MCP Server Implementation Guide

## 📋 Overview

This comprehensive guide covers everything you need to build, deploy, and maintain a Model Context Protocol (MCP) server. Based on official documentation and real-world examples.

## 🏗️ MCP Architecture Overview

### Core Components

```
MCP Host (Claude Desktop, IDEs, AI Tools)
        ↓
   MCP Client
        ↓
   MCP Server ←→ External Data/Tools
```

### Protocol Capabilities
1. **Tools** - Functions that AI can call
2. **Resources** - Data sources that AI can read  
3. **Prompts** - Pre-defined templates for AI interactions

## 🚀 Quick Start: Building Your First MCP Server

### Option 1: TypeScript (Recommended)

#### Prerequisites
```bash
npm install @modelcontextprotocol/sdk
```

#### Basic Server Structure
```typescript
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';

class MyMCPServer {
  private server: Server;

  constructor() {
    this.server = new Server(
      {
        name: 'my-mcp-server',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
          resources: {},
          prompts: {},
        },
      }
    );
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
  }
}
```

### Option 2: Python

#### Prerequisites
```bash
pip install mcp httpx
```

#### Basic Server Structure
```python
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("my-server")

@mcp.tool()
def hello_world(name: str) -> str:
    """Say hello to someone."""
    return f"Hello, {name}!"

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

## 🔧 Implementing MCP Capabilities

### 1. Tools Implementation

#### TypeScript Example
```typescript
private setupToolHandlers() {
  // List available tools
  this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: [
      {
        name: 'calculate',
        description: 'Perform mathematical calculations',
        inputSchema: {
          type: 'object',
          properties: {
            expression: { type: 'string', description: 'Math expression' },
          },
          required: ['expression'],
        },
      },
    ],
  }));

  // Handle tool calls
  this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const { name, arguments: args } = request.params;
    
    switch (name) {
      case 'calculate':
        return await this.handleCalculate(args as { expression: string });
      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  });
}

private async handleCalculate(args: { expression: string }): Promise<any> {
  try {
    const result = eval(args.expression); // Use math library in production
    return {
      content: [{ type: 'text', text: `Result: ${result}` }],
    };
  } catch (error) {
    return {
      content: [{ type: 'text', text: `Error: ${error}` }],
      isError: true,
    };
  }
}
```

#### Python Example
```python
from mcp.server.fastmcp import FastMCP
import math

mcp = FastMCP("calculator")

@mcp.tool()
def calculate(expression: str) -> str:
    """Evaluate a mathematical expression."""
    try:
        # Use safer evaluation in production
        result = eval(expression, {"__builtins__": {}}, {"math": math})
        return f"Result: {result}"
    except Exception as e:
        return f"Error: {e}"
```

### 2. Resources Implementation

#### TypeScript Example
```typescript
private setupResourceHandlers() {
  // List available resources
  this.server.setRequestHandler(ListResourcesRequestSchema, async () => ({
    resources: [
      {
        uri: 'file:///config/settings.json',
        mimeType: 'application/json',
        name: 'Server Settings',
        description: 'Current server configuration',
      },
    ],
  }));

  // Read resources
  this.server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
    const { uri } = request.params;
    
    switch (uri) {
      case 'file:///config/settings.json':
        return {
          contents: [{
            uri: uri,
            mimeType: 'application/json',
            text: JSON.stringify({
              serverName: 'My MCP Server',
              version: '1.0.0',
              status: 'running',
            }, null, 2),
          }],
        };
      default:
        throw new Error(`Unknown resource: ${uri}`);
    }
  });
}
```

### 3. Prompts Implementation

#### TypeScript Example
```typescript
private setupPromptHandlers() {
  // List available prompts
  this.server.setRequestHandler(ListPromptsRequestSchema, async () => ({
    prompts: [
      {
        name: 'greeting',
        description: 'Generate a friendly greeting',
        arguments: [
          {
            name: 'name',
            description: 'Name to greet',
            required: true,
          },
        ],
      },
    ],
  }));

  // Get prompt templates
  this.server.setRequestHandler(GetPromptRequestSchema, async (request) => {
    const { name, arguments: args } = request.params;
    
    switch (name) {
      case 'greeting':
        const userName = (args as { name: string })?.name || 'User';
        return {
          messages: [{
            role: 'user',
            content: {
              type: 'text',
              text: `Create a warm greeting for ${userName} that explains our MCP server capabilities.`,
            },
          }],
        };
      default:
        throw new Error(`Unknown prompt: ${name}`);
    }
  });
}
```

## 🛠️ Advanced Features

### Error Handling
```typescript
private setupErrorHandling() {
  this.server.onerror = (error) => {
    console.error('[MCP Server Error]', error);
  };

  process.on('SIGINT', async () => {
    await this.server.close();
    process.exit(0);
  });
}
```

### Async Operations
```typescript
private async handleApiCall(args: { endpoint: string }): Promise<any> {
  try {
    const response = await fetch(args.endpoint);
    const data = await response.json();
    
    return {
      content: [{
        type: 'text',
        text: `API Response: ${JSON.stringify(data, null, 2)}`,
      }],
    };
  } catch (error) {
    return {
      content: [{ type: 'text', text: `API Error: ${error}` }],
      isError: true,
    };
  }
}
```

## 📦 Deployment & Integration

### Building for Production

#### TypeScript
```bash
# Build
npm run build

# Start
npm start

# Development
npm run dev
```

#### Python
```bash
# Install dependencies
pip install -r requirements.txt

# Run
python server.py
```

### Client Integration

#### Claude Desktop Configuration
```json
{
  "mcpServers": {
    "my-mcp-server": {
      "command": "node",
      "args": ["/path/to/dist/index.js"]
    }
  }
}
```

#### Custom Client Integration
```typescript
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';

const client = new Client(
  { name: 'my-client', version: '1.0.0' },
  { capabilities: {} }
);

const transport = new StdioClientTransport({
  command: 'node',
  args: ['/path/to/server.js']
});

await client.connect(transport);
```

## 🔒 Security Best Practices

### Input Validation
```typescript
private validateInput(input: any, schema: any): boolean {
  // Implement JSON schema validation
  // Sanitize inputs
  // Rate limiting
  return true;
}
```

### Safe Math Evaluation
```typescript
import * as math from 'mathjs';

private async safeCalculate(expression: string): Promise<number> {
  try {
    return math.evaluate(expression);
  } catch (error) {
    throw new Error(`Invalid expression: ${error}`);
  }
}
```

## 🧪 Testing Your Server

### Manual Testing
```bash
# Test with MCP Inspector
npm install -g @modelcontextprotocol/inspector
mcp-inspector node dist/index.js
```

### Automated Testing
```typescript
import { TestClient } from '@modelcontextprotocol/sdk/testing.js';

describe('MCP Server', () => {
  it('should handle tool calls', async () => {
    const client = new TestClient();
    await client.connectToServer('node', ['dist/index.js']);
    
    const result = await client.callTool('calculate', { expression: '2+2' });
    expect(result.content[0].text).toContain('4');
  });
});
```

## 📚 Real-World Examples

### Weather Server (Based on Official Docs)
```python
from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather")

async def make_api_request(url: str) -> dict[str, Any] | None:
    """Make API request with proper error handling."""
    headers = {
        "User-Agent": "weather-app/1.0",
        "Accept": "application/json"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

@mcp.tool()
async def get_weather(city: str) -> str:
    """Get current weather for a city."""
    # Implementation using weather API
    return f"Weather in {city}: 22°C, Sunny"

@mcp.tool()
async def get_alerts(location: str) -> str:
    """Get weather alerts for a location."""
    # Implementation using alerts API
    return f"No alerts for {location}"
```

### File Manager Server
```typescript
import * as fs from 'fs/promises';
import * as path from 'path';

private async handleReadFile(args: { filepath: string }): Promise<any> {
  try {
    const content = await fs.readFile(args.filepath, 'utf-8');
    return {
      content: [{
        type: 'text',
        text: `File content:\n${content}`,
      }],
    };
  } catch (error) {
    return {
      content: [{ type: 'text', text: `Error reading file: ${error}` }],
      isError: true,
    };
  }
}
```

## 🚨 Common Issues & Troubleshooting

### Connection Issues
- Verify server is running
- Check client configuration
- Ensure correct transport (stdio/HTTP)

### Tool Execution Errors
- Validate input schemas
- Implement proper error handling
- Use safe evaluation methods

### Performance Issues
- Implement caching
- Use async operations
- Monitor resource usage

## 📈 Production Considerations

### Monitoring
- Log tool usage
- Track performance metrics
- Monitor error rates

### Scaling
- Connection pooling
- Load balancing
- Horizontal scaling

### Maintenance
- Regular updates
- Security patches
- Performance optimization

## 🔗 Additional Resources

- [Official MCP Documentation](https://modelcontextprotocol.info/)
- [MCP Specification](https://modelcontextprotocol.info/specification/)
- [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk)
- [Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP Registry](https://github.com/mcp)

## 🎯 Next Steps

1. **Start Simple**: Build a basic server with 1-2 tools
2. **Test Thoroughly**: Use MCP Inspector for validation
3. **Integrate**: Connect to Claude Desktop or custom client
4. **Expand**: Add more capabilities based on your needs
5. **Publish**: Share your server via MCP Registry

---

**Remember**: MCP servers should be lightweight, focused, and secure. Each server should provide specific capabilities that enhance AI agent functionality without unnecessary complexity.