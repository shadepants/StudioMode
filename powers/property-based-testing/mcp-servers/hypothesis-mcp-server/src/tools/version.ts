/**
 * Version Info Tools
 * 
 * Tools for retrieving version information about the server and dependencies.
 */

import { Tool } from '@modelcontextprotocol/sdk/types.js';
import { PythonSubprocess } from '../python_subprocess.js';

/**
 * Register version info tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerVersionTools(
    tools: Map<string, Tool>,
    _pythonSubprocess: PythonSubprocess
): void {
    // Version info tool
    tools.set('version_info', {
        name: 'version_info',
        description: 'Get version information for the MCP server, Python interpreter, ' +
            'Hypothesis library, and Node.js runtime. Useful for debugging compatibility issues.',
        inputSchema: {
            type: 'object',
            properties: {},
            required: [],
        },
    });

    console.error('[Version Tools] Registered version_info tool');
}
