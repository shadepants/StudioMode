/**
 * Health Check Tools
 * 
 * Tools for checking server health and availability.
 */

import { Tool } from '@modelcontextprotocol/sdk/types.js';
import { PythonSubprocess } from '../python_subprocess.js';

/**
 * Register health check tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerHealthTools(
    tools: Map<string, Tool>,
    _pythonSubprocess: PythonSubprocess
): void {
    // Health check tool
    tools.set('health_check', {
        name: 'health_check',
        description: 'Check if the Hypothesis MCP server is running and healthy. ' +
            'Returns server status, version, and Python subprocess status.',
        inputSchema: {
            type: 'object',
            properties: {},
            required: [],
        },
    });

    console.error('[Health Tools] Registered health_check tool');
}
