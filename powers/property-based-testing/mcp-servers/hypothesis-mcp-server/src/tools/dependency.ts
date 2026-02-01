/**
 * Dependency Check Tools
 * 
 * Tools for checking Python dependencies required for Hypothesis integration.
 */

import { Tool } from '@modelcontextprotocol/sdk/types.js';
import { PythonSubprocess } from '../python_subprocess.js';

/**
 * Register dependency check tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerDependencyTools(
    tools: Map<string, Tool>,
    _pythonSubprocess: PythonSubprocess
): void {
    // Dependency check tool
    tools.set('dependency_check', {
        name: 'dependency_check',
        description: 'Check if all required Python dependencies are installed. ' +
            'Verifies that hypothesis, typing, ast, and json modules are available. ' +
            'Returns installation status and version for each dependency.',
        inputSchema: {
            type: 'object',
            properties: {},
            required: [],
        },
    });

    console.error('[Dependency Tools] Registered dependency_check tool');
}
