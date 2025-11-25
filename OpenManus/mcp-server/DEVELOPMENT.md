# Development Guide

This guide provides detailed information for extending and customizing the MCP server.

## Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Client    │◄──►│  MCP Server      │◄──►│  Your Tools     │
│ (Claude, etc.)  │    │ (this project)   │    │ & Resources     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                      ┌──────────────────┐
                      │ TypeScript SDK   │
                      │ (@modelcontext-  │
                      │ protocol/sdk)    │
                      └──────────────────┘
```

## Core Components

### 1. Server Class (`ExampleMCPServer`)

The main server class that:
- Initializes the MCP server
- Sets up capabilities (tools, resources, prompts)
- Handles transport (stdio)
- Manages error handling

### 2. Tool System

Tools are functions that AI can call. Each tool has:
- **Name**: Unique identifier
- **Description**: What the tool does
- **Input Schema**: JSON Schema defining parameters
- **Handler**: Function that processes the request

### 3. Resource System

Resources are data sources that AI can read. Each resource has:
- **URI**: Unique identifier (e.g., `file:///example/config.json`)
- **MIME Type**: Content type
- **Name & Description**: Human-readable information
- **Content Handler**: Function that returns the resource content

### 4. Prompt System

Prompts are templates for AI interactions. Each prompt has:
- **Name**: Unique identifier
- **Description**: Purpose of the prompt
- **Arguments**: Input parameters
- **Template Handler**: Function that generates the prompt messages

## Extending the Server

### Adding a New Tool

1. **Define the tool in `setupToolHandlers()`:**
```typescript
{
  name: 'search_web',
  description: 'Search the web for information',
  inputSchema: {
    type: 'object',
    properties: {
      query: {
        type: 'string',
        description: 'Search query',
      },
      limit: {
        type: 'number',
        description: 'Number of results',
        default: 5,
      },
    },
    required: ['query'],
  },
}
```

2. **Add handler case in `CallToolRequestSchema`:**
```typescript
case 'search_web':
  return await this.handleSearchWeb(args as { query: string; limit?: number });
```

3. **Implement the handler method:**
```typescript
private async handleSearchWeb(args: { query: string; limit?: number }): Promise<any> {
  // Implementation here
  const results = await this.performWebSearch(args.query, args.limit || 5);
  
  return {
    content: [
      {
        type: 'text',
        text: `Search results for "${args.query}":\n${results}`,
      },
    ],
  };
}
```

### Adding a New Resource

1. **Define the resource in `ListResourcesRequestSchema`:**
```typescript
{
  uri: 'file:///system/info.json',
  mimeType: 'application/json',
  name: 'System Information',
  description: 'Current system status and metrics',
}
```

2. **Add handler case in `ReadResourceRequestSchema`:**
```typescript
case 'file:///system/info.json':
  return {
    contents: [
      {
        uri: uri,
        mimeType: 'application/json',
        text: JSON.stringify({
          platform: process.platform,
          arch: process.arch,
          nodeVersion: process.version,
          memoryUsage: process.memoryUsage(),
        }, null, 2),
      },
    ],
  };
```

### Adding a New Prompt

1. **Define the prompt in `ListPromptsRequestSchema`:**
```typescript
{
  name: 'documentation',
  description: 'Generate documentation for code',
  arguments: [
    {
      name: 'code',
      description: 'Code to document',
      required: true,
    },
    {
      name: 'language',
      description: 'Programming language',
      required: false,
    },
  ],
}
```

2. **Add handler case in `GetPromptRequestSchema`:**
```typescript
case 'documentation':
  const code = (args as { code: string })?.code;
  const language = (args as { language?: string })?.language || 'unknown';
  
  return {
    messages: [
      {
        role: 'user',
        content: {
          type: 'text',
          text: `Please generate comprehensive documentation for this ${language} code:\n\n${code}\n\nInclude:\n- Function descriptions\n- Parameter documentation\n- Return value explanation\n- Usage examples`,
        },
      },
    ],
  };
```

## Advanced Features

### Error Handling

All tool handlers should include proper error handling:
```typescript
private async handleExampleTool(args: any): Promise<any> {
  try {
    // Tool logic
    return {
      content: [
        {
          type: 'text',
          text: 'Success result',
        },
      ],
    };
  } catch (error) {
    return {
      content: [
        {
          type: 'text',
          text: `Error: ${error}`,
        },
      ],
      isError: true,
    };
  }
}
```

### Authentication & Security

For production servers, consider:
- Input validation and sanitization
- Rate limiting
- API key authentication
- Environment-specific configurations

### Testing

Create unit tests for your tools:
```typescript
// test/tools.test.ts
import { ExampleMCPServer } from '../src/index';

describe('Tools', () => {
  let server: ExampleMCPServer;
  
  beforeEach(() => {
    server = new ExampleMCPServer();
  });
  
  test('calculate tool handles valid expressions', async () => {
    const result = await server.handleCalculate({ expression: '2 + 2' });
    expect(result.content[0].text).toContain('4');
  });
});
```

## Performance Optimization

1. **Caching**: Cache expensive operations
2. **Lazy Loading**: Load resources only when needed
3. **Connection Pooling**: For database/API connections
4. **Memory Management**: Monitor and optimize memory usage

## Deployment

### Docker

Create a `Dockerfile`:
```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY dist/ ./dist/

USER node

CMD ["node", "dist/index.js"]
```

### Environment Configuration

Use environment variables for configuration:
```typescript
const config = {
  serverName: process.env.SERVER_NAME || 'Example MCP Server',
  logLevel: process.env.LOG_LEVEL || 'info',
  maxConnections: parseInt(process.env.MAX_CONNECTIONS || '10'),
};
```

## Monitoring & Logging

Implement structured logging:
```typescript
import winston from 'winston';

const logger = winston.createLogger({
  level: 'info',
  format: winston.format.json(),
  transports: [
    new winston.transports.File({ filename: 'error.log', level: 'error' }),
    new winston.transports.File({ filename: 'combined.log' }),
  ],
});
```

## Best Practices

1. **Idempotency**: Make tools idempotent when possible
2. **Validation**: Always validate inputs
3. **Documentation**: Keep documentation up to date
4. **Testing**: Write comprehensive tests
5. **Security**: Follow security best practices
6. **Performance**: Monitor and optimize performance
7. **Error Handling**: Provide clear error messages
8. **Logging**: Implement structured logging