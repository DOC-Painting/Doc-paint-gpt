# Example MCP Server

A complete implementation of a Model Context Protocol (MCP) server using the official TypeScript SDK. This server demonstrates all three MCP capabilities: Tools, Resources, and Prompts.

## Features

### 🛠️ Tools
- **calculate**: Perform mathematical calculations
- **get_weather**: Get mock weather information for cities
- **format_json**: Format and validate JSON data

### 📚 Resources
- **Example Configuration**: Sample configuration file in JSON format
- **Server Status**: Current server status information

### 💬 Prompts
- **greeting**: Generate friendly greeting messages
- **code_review**: Get code review guidelines

## Prerequisites

- Node.js 18+
- npm or yarn

## Installation

1. Clone or download this project
2. Install dependencies:
   ```bash
   npm install
   ```

## Building

Compile TypeScript to JavaScript:
```bash
npm run build
```

## Usage

### Development Mode
```bash
npm run dev
```

### Production Mode
```bash
npm run build
npm start
```

## Integration with MCP Clients

This server can be integrated with MCP-compatible clients like Claude Desktop. Add the server configuration to your client:

### For Claude Desktop
Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "example-mcp-server": {
      "command": "node",
      "args": ["/path/to/this/project/dist/index.js"]
    }
  }
}
```

## API Reference

### Tools

#### calculate
Performs mathematical calculations.

**Input:**
```json
{
  "expression": "2 + 2 * 3"
}
```

**Output:**
```
Calculation result: 8
```

#### get_weather
Gets weather information for a city (mock data).

**Input:**
```json
{
  "city": "New York"
}
```

**Output:**
```
Weather in New York: 22°C, Partly Cloudy, Humidity: 65%
```

#### format_json
Formats and validates JSON data.

**Input:**
```json
{
  "json": "{\"name\":\"test\",\"value\":123}"
}
```

**Output:**
```json
{
  "name": "test",
  "value": 123
}
```

### Resources

#### Example Configuration
URI: `file:///example/config.json`

**Content:**
```json
{
  "serverName": "Example MCP Server",
  "version": "1.0.0",
  "features": ["tools", "resources", "prompts"],
  "status": "running"
}
```

#### Server Status
URI: `file:///example/status.txt`

**Content:**
```
Server Status:
- Name: Example MCP Server
- Version: 1.0.0
- Uptime: 123 seconds
- Status: Active
```

### Prompts

#### greeting
Generates a friendly greeting message.

**Arguments:**
- `name` (required): Name of the person to greet

#### code_review
Provides code review guidelines.

**Arguments:** None

## Project Structure

```
mcp-server/
├── src/
│   └── index.ts          # Main server implementation
├── package.json          # Dependencies and scripts
├── tsconfig.json         # TypeScript configuration
└── README.md            # This file
```

## Development

### Adding New Tools

1. Add tool definition to `ListToolsRequestSchema` handler
2. Implement tool handler method
3. Add case to `CallToolRequestSchema` handler

Example:
```typescript
// In setupToolHandlers()
{
  name: 'new_tool',
  description: 'Description of new tool',
  inputSchema: {
    type: 'object',
    properties: {
      // Define input parameters
    },
    required: ['required_param'],
  },
}

// In CallToolRequestSchema handler
case 'new_tool':
  return await this.handleNewTool(args);

// Implement handler
private async handleNewTool(args: any): Promise<any> {
  // Implementation
}
```

### Adding New Resources

1. Add resource definition to `ListResourcesRequestSchema` handler
2. Add case to `ReadResourceRequestSchema` handler

### Adding New Prompts

1. Add prompt definition to `ListPromptsRequestSchema` handler
2. Add case to `GetPromptRequestSchema` handler

## Security Notes

- The `calculate` tool uses `eval()` for demonstration. In production, use a proper math evaluation library.
- Always validate and sanitize inputs in production environments.
- Consider rate limiting and authentication for production use.

## Troubleshooting

### Common Issues

1. **Module not found**: Run `npm install` to install dependencies
2. **TypeScript errors**: Check `tsconfig.json` configuration
3. **Connection issues**: Verify the server is running and client configuration

### Debugging

Enable debug logging by setting environment variable:
```bash
DEBUG=mcp:* npm run dev
```

## License

MIT