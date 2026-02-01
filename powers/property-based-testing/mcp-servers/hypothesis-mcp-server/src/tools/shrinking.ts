/**
 * Shrinking Tools
 * 
 * Tools for shrinking counterexamples to minimal form using Hypothesis.
 */

import { Tool } from '@modelcontextprotocol/sdk/types.js';
import { PythonSubprocess } from '../python_subprocess.js';
import * as path from 'path';

/**
 * Get the Python script directory
 * Can be overridden for testing
 */
export function getScriptDirectory(): string {
    // Default to relative path from tools directory
    return path.join(process.cwd(), 'src', 'python');
}

/**
 * Counterexample data
 */
export interface Counterexample {
    test_id: string;
    inputs: Record<string, any>;
    expected_output?: any;
    actual_output?: any;
    exception?: string;
    timestamp: string;
    is_minimal: boolean;
}

/**
 * Shrink result
 */
export interface ShrinkResult {
    original_counterexample: Counterexample;
    minimal_counterexample: Counterexample;
    shrink_steps: number;
    shrink_time: number;
    improvement_ratio: number;
}

/**
 * Shrinking result
 */
export interface ShrinkingResult {
    success: boolean;
    result?: ShrinkResult;
    error?: {
        type: string;
        message: string;
        traceback?: string;
    };
}

/**
 * Shrinking input
 */
export interface ShrinkingInput {
    test_code: string;
    counterexample: Counterexample;
    timeout?: number;
}

/**
 * Register shrinking tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerShrinkingTools(
    tools: Map<string, Tool>,
    pythonSubprocess: PythonSubprocess
): void {
    // Store python subprocess for use in handlers
    (registerShrinkingTools as any).pythonSubprocess = pythonSubprocess;

    // Shrink counterexample tool
    tools.set('shrink_counterexample', {
        name: 'shrink_counterexample',
        description: 'Shrink a failing counterexample to its minimal form using Hypothesis. ' +
            'Takes a counterexample that causes a test to fail and attempts to find a simpler ' +
            'example that still fails the test. Shrinking makes debugging easier by removing ' +
            'irrelevant complexity from failing examples. Returns the minimal counterexample ' +
            'along with statistics about the shrinking process (steps taken, time spent, ' +
            'improvement ratio).',
        inputSchema: {
            type: 'object',
            properties: {
                test_code: {
                    type: 'string',
                    description: 'Complete Python test code including imports, Hypothesis decorators (@given), ' +
                        'and test function. This is the same test code that produced the original counterexample. ' +
                        'The code should be executable as a standalone Python script.',
                },
                counterexample: {
                    type: 'object',
                    description: 'The original counterexample that caused the test to fail',
                    properties: {
                        test_id: {
                            type: 'string',
                            description: 'Unique identifier for the test',
                        },
                        inputs: {
                            type: 'object',
                            description: 'Dictionary mapping parameter names to their values in the counterexample',
                        },
                        expected_output: {
                            description: 'Expected output (optional)',
                        },
                        actual_output: {
                            description: 'Actual output that was produced (optional)',
                        },
                        exception: {
                            type: 'string',
                            description: 'Exception message if the test raised an exception (optional)',
                        },
                        timestamp: {
                            type: 'string',
                            description: 'ISO 8601 timestamp when the counterexample was found',
                        },
                        is_minimal: {
                            type: 'boolean',
                            description: 'Whether this counterexample is already minimal (should be false)',
                        },
                    },
                    required: ['test_id', 'inputs', 'timestamp', 'is_minimal'],
                },
                timeout: {
                    type: 'integer',
                    description: 'Maximum time in seconds to spend shrinking (default: 60). ' +
                        'If shrinking exceeds this timeout, the best counterexample found so far will be returned.',
                    minimum: 1,
                    default: 60,
                },
            },
            required: ['test_code', 'counterexample'],
        },
    });

    console.error('[Shrinking Tools] Registered shrink_counterexample tool');
}

/**
 * Handle shrink_counterexample tool execution
 * 
 * @param input Shrinking input
 * @param pythonSubprocess Python subprocess instance
 * @returns Shrinking result
 */
export async function handleShrinkCounterexample(
    input: ShrinkingInput,
    pythonSubprocess: PythonSubprocess
): Promise<{ content: Array<{ type: string; text: string }> }> {
    try {
        // Validate input
        if (!input.test_code) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'Missing required field: test_code',
                            },
                        }),
                    },
                ],
            };
        }

        if (!input.counterexample) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'Missing required field: counterexample',
                            },
                        }),
                    },
                ],
            };
        }

        // Validate counterexample structure
        const ce = input.counterexample;
        if (!ce.test_id || !ce.inputs || !ce.timestamp || ce.is_minimal === undefined) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'Counterexample must include test_id, inputs, timestamp, and is_minimal fields',
                            },
                        }),
                    },
                ],
            };
        }

        // Validate timeout
        const timeout = input.timeout || 60;
        if (timeout < 1) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'timeout must be at least 1 second',
                            },
                        }),
                    },
                ],
            };
        }

        // Path to the shrinker Python script
        const scriptPath = path.join(getScriptDirectory(), 'shrinker.py');

        // Prepare input JSON for Python script
        const inputJson = JSON.stringify({
            test_code: input.test_code,
            counterexample: input.counterexample,
            timeout: timeout,
        });

        // Calculate timeout for subprocess (add buffer)
        const subprocessTimeout = (timeout + 10) * 1000; // Add 10 second buffer, convert to ms

        // Execute the shrinker script
        const result = await pythonSubprocess.executeScript(
            scriptPath,
            [inputJson],
            { timeout: subprocessTimeout }
        );

        if (!result.success) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ExecutionError',
                                message: result.error || 'Failed to shrink counterexample',
                            },
                        }),
                    },
                ],
            };
        }

        // Parse the JSON output from the Python script
        let shrinkingResult: ShrinkingResult;
        try {
            shrinkingResult = JSON.parse(result.output);
        } catch (parseError) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ParseError',
                                message: `Failed to parse shrinker output: ${parseError}`,
                            },
                        }),
                    },
                ],
            };
        }

        // Return the shrinking result
        return {
            content: [
                {
                    type: 'text',
                    text: JSON.stringify(shrinkingResult),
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
                        success: false,
                        result: null,
                        error: {
                            type: 'UnexpectedError',
                            message: errorMessage,
                        },
                    }),
                },
            ],
        };
    }
}

/**
 * Get the stored Python subprocess instance
 */
export function getPythonSubprocess(): PythonSubprocess {
    return (registerShrinkingTools as any).pythonSubprocess;
}
