#!/usr/bin/env node

/**
 * Hypothesis MCP Server
 * 
 * MCP server that wraps the Python Hypothesis library for property-based testing.
 * Provides tools for type analysis, test generation, execution, and shrinking.
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
    CallToolRequestSchema,
    ListToolsRequestSchema,
    Tool,
} from '@modelcontextprotocol/sdk/types.js';
import { PythonSubprocess } from './python_subprocess.js';
import { registerHealthTools } from './tools/health.js';
import { registerVersionTools } from './tools/version.js';
import { registerDependencyTools } from './tools/dependency.js';
import { registerTypeAnalysisTools, handleAnalyzePythonTypes } from './tools/type_analysis.js';
import { registerTestGenerationTools, handleGenerateHypothesisTest } from './tools/test_generation.js';
import { registerTestExecutionTools, handleExecuteHypothesisTest } from './tools/test_execution.js';
import { registerShrinkingTools, handleShrinkCounterexample } from './tools/shrinking.js';

/**
 * Main server class for Hypothesis MCP integration
 */
class HypothesisMCPServer {
    private server: Server;
    private pythonSubprocess: PythonSubprocess;
    private tools: Map<string, Tool>;

    constructor() {
        this.server = new Server(
            {
                name: 'hypothesis-mcp-server',
                version: '0.1.0',
            },
            {
                capabilities: {
                    tools: {},
                },
            }
        );

        // Initialize Python subprocess wrapper
        const pythonPath = process.env.PYTHON_PATH || 'python3';
        this.pythonSubprocess = new PythonSubprocess(pythonPath);

        // Initialize tools registry
        this.tools = new Map();

        // Set up request handlers
        this.setupHandlers();

        // Register all tools
        this.registerTools();

        // Handle errors
        this.server.onerror = (error) => {
            console.error('[MCP Error]', error);
        };

        // Handle cleanup on exit
        process.on('SIGINT', () => this.cleanup());
        process.on('SIGTERM', () => this.cleanup());
    }

    /**
     * Set up MCP request handlers
     */
    private setupHandlers(): void {
        // Handle tool listing
        this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
            tools: Array.from(this.tools.values()),
        }));

        // Handle tool execution
        this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
            const toolName = request.params.name;
            const tool = this.tools.get(toolName);

            if (!tool) {
                throw new Error(`Unknown tool: ${toolName}`);
            }

            try {
                // Route to appropriate tool handler
                return await this.executeTool(toolName, request.params.arguments || {});
            } catch (error) {
                const errorMessage = error instanceof Error ? error.message : String(error);
                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify({
                                error: errorMessage,
                                tool: toolName,
                                arguments: request.params.arguments,
                            }),
                        },
                    ],
                    isError: true,
                };
            }
        });
    }

    /**
     * Register all available tools
     */
    private registerTools(): void {
        // Register health check tools
        registerHealthTools(this.tools, this.pythonSubprocess);

        // Register version info tools
        registerVersionTools(this.tools, this.pythonSubprocess);

        // Register dependency check tools
        registerDependencyTools(this.tools, this.pythonSubprocess);

        // Register type analysis tools
        registerTypeAnalysisTools(this.tools, this.pythonSubprocess);

        // Register test generation tools
        registerTestGenerationTools(this.tools, this.pythonSubprocess);

        // Register test execution tools
        registerTestExecutionTools(this.tools, this.pythonSubprocess);

        // Register shrinking tools
        registerShrinkingTools(this.tools, this.pythonSubprocess);

        console.error(`[MCP Server] Registered ${this.tools.size} tools`);
    }

    /**
     * Execute a tool by name
     */
    private async executeTool(
        toolName: string,
        args: Record<string, unknown>
    ): Promise<{ content: Array<{ type: string; text: string }> }> {
        console.error(`[MCP Server] Executing tool: ${toolName}`);

        // Route to appropriate handler based on tool name
        switch (toolName) {
            case 'health_check':
                return await this.handleHealthCheck();

            case 'version_info':
                return await this.handleVersionInfo();

            case 'dependency_check':
                return await this.handleDependencyCheck();

            case 'analyze_python_types':
                return await handleAnalyzePythonTypes(
                    args.source_code as string,
                    this.pythonSubprocess
                );

            case 'generate_hypothesis_test':
                return await handleGenerateHypothesisTest(
                    args as any,
                    this.pythonSubprocess
                );

            case 'execute_hypothesis_test':
                return await handleExecuteHypothesisTest(
                    args as any,
                    this.pythonSubprocess
                );

            case 'shrink_counterexample':
                return await handleShrinkCounterexample(
                    args as any,
                    this.pythonSubprocess
                );

            default:
                throw new Error(`Tool not implemented: ${toolName}`);
        }
    }

    /**
     * Handle health check tool
     */
    private async handleHealthCheck(): Promise<{ content: Array<{ type: string; text: string }> }> {
        try {
            const result = await this.pythonSubprocess.execute('print("healthy")', {});

            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            status: 'healthy',
                            server: 'hypothesis-mcp-server',
                            version: '0.1.0',
                            python_subprocess: result.success ? 'running' : 'error',
                            timestamp: new Date().toISOString(),
                        }),
                    },
                ],
            };
        } catch (error) {
            const errorMessage = error instanceof Error ? error.message : String(error);
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            status: 'unhealthy',
                            error: errorMessage,
                            timestamp: new Date().toISOString(),
                        }),
                    },
                ],
            };
        }
    }

    /**
     * Handle version info tool
     */
    private async handleVersionInfo(): Promise<{ content: Array<{ type: string; text: string }> }> {
        try {
            const pythonVersionResult = await this.pythonSubprocess.execute(
                'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")',
                {}
            );

            const hypothesisVersionResult = await this.pythonSubprocess.execute(
                'import hypothesis; print(hypothesis.__version__)',
                {}
            );

            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            server_version: '0.1.0',
                            python_version: pythonVersionResult.success ? pythonVersionResult.output.trim() : 'unknown',
                            hypothesis_version: hypothesisVersionResult.success ? hypothesisVersionResult.output.trim() : 'not installed',
                            node_version: process.version,
                        }),
                    },
                ],
            };
        } catch (error) {
            const errorMessage = error instanceof Error ? error.message : String(error);
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            error: errorMessage,
                        }),
                    },
                ],
            };
        }
    }

    /**
     * Handle dependency check tool
     */
    private async handleDependencyCheck(): Promise<{ content: Array<{ type: string; text: string }> }> {
        try {
            const dependencies = ['hypothesis', 'typing', 'ast', 'json'];
            const results: Record<string, { installed: boolean; version?: string; error?: string }> = {};

            for (const dep of dependencies) {
                try {
                    const checkResult = await this.pythonSubprocess.execute(
                        `import ${dep}; print(getattr(${dep}, '__version__', 'builtin'))`,
                        {}
                    );

                    results[dep] = {
                        installed: checkResult.success,
                        version: checkResult.success ? checkResult.output.trim() : undefined,
                        error: checkResult.success ? undefined : checkResult.error,
                    };
                } catch (error) {
                    results[dep] = {
                        installed: false,
                        error: error instanceof Error ? error.message : String(error),
                    };
                }
            }

            const allInstalled = Object.values(results).every((r) => r.installed);

            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            all_dependencies_installed: allInstalled,
                            dependencies: results,
                            missing: Object.entries(results)
                                .filter(([_, r]) => !r.installed)
                                .map(([name]) => name),
                        }),
                    },
                ],
            };
        } catch (error) {
            const errorMessage = error instanceof Error ? error.message : String(error);
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            error: errorMessage,
                        }),
                    },
                ],
            };
        }
    }

    /**
     * Start the MCP server
     */
    async start(): Promise<void> {
        const transport = new StdioServerTransport();
        await this.server.connect(transport);
        console.error('[MCP Server] Hypothesis MCP Server running on stdio');
    }

    /**
     * Clean up resources
     */
    private async cleanup(): Promise<void> {
        console.error('[MCP Server] Shutting down...');
        await this.pythonSubprocess.cleanup();
        process.exit(0);
    }
}

// Start the server
const server = new HypothesisMCPServer();
server.start().catch((error) => {
    console.error('[MCP Server] Failed to start:', error);
    process.exit(1);
});
