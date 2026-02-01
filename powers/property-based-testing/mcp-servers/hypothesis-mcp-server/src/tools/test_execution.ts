/**
 * Test Execution Tools
 * 
 * Tools for executing Hypothesis tests with configuration and capturing results.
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
 * Test configuration
 */
export interface TestConfig {
    num_examples?: number;
    seed?: number;
    timeout_seconds?: number;
    enable_shrinking?: boolean;
    max_shrink_time?: number;
    verbosity?: number;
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
 * Test result
 */
export interface TestResult {
    test_id: string;
    status: 'passed' | 'failed' | 'timeout' | 'error';
    examples_tested: number;
    execution_time: number;
    counterexample?: Counterexample;
    seed: number;
    error_message?: string;
    input_distribution: Record<string, number>;
}

/**
 * Test execution result
 */
export interface TestExecutionResult {
    success: boolean;
    result?: TestResult;
    error?: {
        type: string;
        message: string;
        traceback?: string;
    };
}

/**
 * Test execution input
 */
export interface TestExecutionInput {
    test_code: string;
    config?: TestConfig;
}

/**
 * Register test execution tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerTestExecutionTools(
    tools: Map<string, Tool>,
    pythonSubprocess: PythonSubprocess
): void {
    // Store python subprocess for use in handlers
    (registerTestExecutionTools as any).pythonSubprocess = pythonSubprocess;

    // Execute Hypothesis test tool
    tools.set('execute_hypothesis_test', {
        name: 'execute_hypothesis_test',
        description: 'Execute a Hypothesis property-based test with configurable settings. ' +
            'Runs the test with specified number of examples, captures pass/fail status, ' +
            'execution time, and counterexamples if the test fails. Supports seed-based ' +
            'reproducibility, timeout control, and shrinking configuration. Returns detailed ' +
            'test results including the seed value for reproducing failures.',
        inputSchema: {
            type: 'object',
            properties: {
                test_code: {
                    type: 'string',
                    description: 'Complete Python test code including imports, Hypothesis decorators (@given), ' +
                        'and test function. The code should be executable as a standalone Python script. ' +
                        'Example: "from hypothesis import given, strategies as st\\n\\n@given(x=st.integers())\\ndef test_example(x):\\n    assert x == x"',
                },
                config: {
                    type: 'object',
                    description: 'Test execution configuration options',
                    properties: {
                        num_examples: {
                            type: 'integer',
                            description: 'Number of test examples to generate and test (default: 100). ' +
                                'Higher values provide more thorough testing but take longer to execute.',
                            minimum: 1,
                            default: 100,
                        },
                        seed: {
                            type: 'integer',
                            description: 'Random seed for reproducible test execution (optional). ' +
                                'If not provided, a random seed will be generated and returned in the result. ' +
                                'Use the same seed to reproduce a specific test run.',
                            minimum: 0,
                            maximum: 4294967295, // 2^32 - 1
                        },
                        timeout_seconds: {
                            type: 'integer',
                            description: 'Maximum execution time in seconds before test is terminated (default: 60). ' +
                                'Prevents tests from running indefinitely.',
                            minimum: 1,
                            default: 60,
                        },
                        enable_shrinking: {
                            type: 'boolean',
                            description: 'Whether to shrink failing counterexamples to minimal form (default: true). ' +
                                'Shrinking finds simpler examples that still fail the test.',
                            default: true,
                        },
                        max_shrink_time: {
                            type: 'integer',
                            description: 'Maximum time in seconds to spend shrinking counterexamples (default: 60). ' +
                                'Only applies when enable_shrinking is true.',
                            minimum: 1,
                            default: 60,
                        },
                        verbosity: {
                            type: 'integer',
                            description: 'Verbosity level for test output: 0 (quiet), 1 (normal), 2 (verbose). Default: 1',
                            minimum: 0,
                            maximum: 2,
                            default: 1,
                        },
                    },
                },
            },
            required: ['test_code'],
        },
    });

    console.error('[Test Execution Tools] Registered execute_hypothesis_test tool');
}

/**
 * Handle execute_hypothesis_test tool execution
 * 
 * @param input Test execution input
 * @param pythonSubprocess Python subprocess instance
 * @returns Test execution result
 */
export async function handleExecuteHypothesisTest(
    input: TestExecutionInput,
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

        // Validate test code contains required elements
        if (!input.test_code.includes('@given')) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'test_code must include @given decorator from Hypothesis',
                            },
                        }),
                    },
                ],
            };
        }

        if (!input.test_code.includes('def test_')) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'test_code must include a test function (name starting with "test_")',
                            },
                        }),
                    },
                ],
            };
        }

        // Validate configuration if provided
        const config = input.config || {};

        if (config.num_examples !== undefined && config.num_examples < 1) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'num_examples must be at least 1',
                            },
                        }),
                    },
                ],
            };
        }

        if (config.seed !== undefined && (config.seed < 0 || config.seed > 4294967295)) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'seed must be between 0 and 2^32-1',
                            },
                        }),
                    },
                ],
            };
        }

        if (config.timeout_seconds !== undefined && config.timeout_seconds < 1) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            result: null,
                            error: {
                                type: 'ValidationError',
                                message: 'timeout_seconds must be at least 1',
                            },
                        }),
                    },
                ],
            };
        }

        // Path to the test executor Python script
        const scriptPath = path.join(getScriptDirectory(), 'test_executor.py');

        // Prepare input JSON for Python script
        const inputJson = JSON.stringify({
            test_code: input.test_code,
            config: config,
        });

        // Calculate timeout for subprocess (add buffer to configured timeout)
        const configuredTimeout = config.timeout_seconds || 60;
        const subprocessTimeout = (configuredTimeout + 10) * 1000; // Add 10 second buffer, convert to ms

        // Execute the test executor script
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
                                message: result.error || 'Failed to execute test',
                            },
                        }),
                    },
                ],
            };
        }

        // Parse the JSON output from the Python script
        let executionResult: TestExecutionResult;
        try {
            executionResult = JSON.parse(result.output);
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
                                message: `Failed to parse test executor output: ${parseError}`,
                            },
                        }),
                    },
                ],
            };
        }

        // Return the execution result
        return {
            content: [
                {
                    type: 'text',
                    text: JSON.stringify(executionResult),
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
    return (registerTestExecutionTools as any).pythonSubprocess;
}
