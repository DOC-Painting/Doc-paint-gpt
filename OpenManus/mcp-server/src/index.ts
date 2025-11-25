#!/usr/bin/env node

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  ListResourcesRequestSchema,
  ReadResourceRequestSchema,
  ListPromptsRequestSchema,
  GetPromptRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';

/**
 * Example MCP Server Implementation
 * 
 * This server demonstrates the three main capabilities of MCP:
 * 1. Tools - Functions that AI can call
 * 2. Resources - Data sources that AI can read
 * 3. Prompts - Pre-defined templates for AI interactions
 */

class ExampleMCPServer {
  private server: Server;

  constructor() {
    this.server = new Server(
      {
        name: 'example-mcp-server',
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

    this.setupToolHandlers();
    this.setupResourceHandlers();
    this.setupPromptHandlers();
    this.setupErrorHandling();
  }

  private setupToolHandlers() {
    // List available tools
    this.server.setRequestHandler(ListToolsRequestSchema, async () => {
      return {
        tools: [
          {
            name: 'calculate',
            description: 'Perform mathematical calculations',
            inputSchema: {
              type: 'object',
              properties: {
                expression: {
                  type: 'string',
                  description: 'Mathematical expression to evaluate',
                },
              },
              required: ['expression'],
            },
          },
          {
            name: 'get_weather',
            description: 'Get current weather information for a city',
            inputSchema: {
              type: 'object',
              properties: {
                city: {
                  type: 'string',
                  description: 'City name',
                },
              },
              required: ['city'],
            },
          },
          {
            name: 'format_json',
            description: 'Format and validate JSON data',
            inputSchema: {
              type: 'object',
              properties: {
                json: {
                  type: 'string',
                  description: 'JSON string to format',
                },
              },
              required: ['json'],
            },
          },
        ],
      };
    });

    // Handle tool calls
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      switch (name) {
        case 'calculate':
          return await this.handleCalculate(args as { expression: string });
        case 'get_weather':
          return await this.handleGetWeather(args as { city: string });
        case 'format_json':
          return await this.handleFormatJson(args as { json: string });
        default:
          throw new Error(`Unknown tool: ${name}`);
      }
    });
  }

  private setupResourceHandlers() {
    // List available resources
    this.server.setRequestHandler(ListResourcesRequestSchema, async () => {
      return {
        resources: [
          {
            uri: 'file:///example/config.json',
            mimeType: 'application/json',
            name: 'Example Configuration',
            description: 'Sample configuration file',
          },
          {
            uri: 'file:///example/status.txt',
            mimeType: 'text/plain',
            name: 'Server Status',
            description: 'Current server status information',
          },
        ],
      };
    });

    // Read resources
    this.server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
      const { uri } = request.params;

      switch (uri) {
        case 'file:///example/config.json':
          return {
            contents: [
              {
                uri: uri,
                mimeType: 'application/json',
                text: JSON.stringify(
                  {
                    serverName: 'Example MCP Server',
                    version: '1.0.0',
                    features: ['tools', 'resources', 'prompts'],
                    status: 'running',
                  },
                  null,
                  2
                ),
              },
            ],
          };
        case 'file:///example/status.txt':
          return {
            contents: [
              {
                uri: uri,
                mimeType: 'text/plain',
                text: `Server Status:\n- Name: Example MCP Server\n- Version: 1.0.0\n- Uptime: ${process.uptime().toFixed(0)} seconds\n- Status: Active`,
              },
            ],
          };
        default:
          throw new Error(`Unknown resource: ${uri}`);
      }
    });
  }

  private setupPromptHandlers() {
    // List available prompts
    this.server.setRequestHandler(ListPromptsRequestSchema, async () => {
      return {
        prompts: [
          {
            name: 'greeting',
            description: 'Generate a friendly greeting message',
            arguments: [
              {
                name: 'name',
                description: 'Name of the person to greet',
                required: true,
              },
            ],
          },
          {
            name: 'code_review',
            description: 'Get code review guidelines',
            arguments: [],
          },
        ],
      };
    });

    // Get prompt templates
    this.server.setRequestHandler(GetPromptRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      switch (name) {
        case 'greeting':
          const userName = (args as { name: string })?.name || 'User';
          return {
            messages: [
              {
                role: 'user',
                content: {
                  type: 'text',
                  text: `Please create a friendly greeting for ${userName} that welcomes them to the MCP server and explains what tools are available.`,
                },
              },
            ],
          };
        case 'code_review':
          return {
            messages: [
              {
                role: 'user',
                content: {
                  type: 'text',
                  text: 'Please provide comprehensive code review guidelines covering:
- Code quality and best practices
- Security considerations
- Performance optimization
- Documentation standards
- Testing requirements',
                },
              },
            ],
          };
        default:
          throw new Error(`Unknown prompt: ${name}`);
      }
    });
  }

  private setupErrorHandling() {
    this.server.onerror = (error) => {
      console.error('[MCP Server Error]', error);
    };

    process.on('SIGINT', async () => {
      await this.server.close();
      process.exit(0);
    });
  }

  private async handleCalculate(args: { expression: string }): Promise<any> {
    try {
      // Simple safe evaluation - in production, use a proper math library
      const result = eval(args.expression);
      return {
        content: [
          {
            type: 'text',
            text: `Calculation result: ${result}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Error calculating expression: ${error}`,
          },
        ],
        isError: true,
      };
    }
  }

  private async handleGetWeather(args: { city: string }): Promise<any> {
    // Mock weather data - in production, integrate with a real weather API
    const mockWeatherData = {
      'New York': { temp: 22, condition: 'Partly Cloudy', humidity: 65 },
      'London': { temp: 15, condition: 'Rainy', humidity: 80 },
      'Tokyo': { temp: 18, condition: 'Clear', humidity: 55 },
      'Sydney': { temp: 25, condition: 'Sunny', humidity: 60 },
    };

    const weather = mockWeatherData[args.city as keyof typeof mockWeatherData] || 
      { temp: 20, condition: 'Unknown', humidity: 50 };

    return {
      content: [
        {
          type: 'text',
          text: `Weather in ${args.city}: ${weather.temp}°C, ${weather.condition}, Humidity: ${weather.humidity}%`,
        },
      ],
    };
  }

  private async handleFormatJson(args: { json: string }): Promise<any> {
    try {
      const parsed = JSON.parse(args.json);
      const formatted = JSON.stringify(parsed, null, 2);
      return {
        content: [
          {
            type: 'text',
            text: `Formatted JSON:\n\n${formatted}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Invalid JSON: ${error}`,
          },
        ],
        isError: true,
      };
    }
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('MCP Server running on stdio...');
  }
}

// Start the server
const server = new ExampleMCPServer();
server.run().catch(console.error);