/**
 * Test Generation Tools
 * 
 * Tools for generating complete Hypothesis test code from function signatures.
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
 * Result of test generation
 */
export interface TestGenerationResult {
    success: boolean;
    test_code: string;
    imports: string[];
    strategies?: Record<string, string>;
    error?: {
        type: string;
        message: string;
    };
}

/**
 * Function signature for test generation
 */
export interface FunctionSignature {
    name: string;
    parameters: Array<{
        name: string;
        type_annotation: TypeAnnotation;
        default_value?: any;
    }>;
    return_type?: TypeAnnotation;
}

/**
 * Type annotation structure
 */
export interface TypeAnnotation {
    base_type: string;
    generic_args?: TypeAnnotation[];
    is_optional?: boolean;
    is_union?: boolean;
    union_types?: TypeAnnotation[];
    custom_type?: string | null;
}

/**
 * Test generation input
 */
export interface TestGenerationInput {
    function_signature: FunctionSignature;
    property_assertion: string;
    custom_mappings?: Record<string, string>;
}

/**
 * Register test generation tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerTestGenerationTools(
    tools: Map<string, Tool>,
    pythonSubprocess: PythonSubprocess
): void {
    // Store python subprocess for use in handlers
    (registerTestGenerationTools as any).pythonSubprocess = pythonSubprocess;

    // Generate Hypothesis test tool
    tools.set('generate_hypothesis_test', {
        name: 'generate_hypothesis_test',
        description: 'Generate complete Hypothesis test code from a function signature and property assertion. ' +
            'Maps Python types to Hypothesis strategies, generates @given decorator, and creates properly ' +
            'formatted test function with imports. Supports complex types including List, Dict, Union, ' +
            'Optional, and custom types with user-provided mappings. Returns complete, executable test code.',
        inputSchema: {
            type: 'object',
            properties: {
                function_signature: {
                    type: 'object',
                    description: 'Function signature containing name, parameters with type annotations, and optional return type',
                    properties: {
                        name: {
                            type: 'string',
                            description: 'Name of the function to test',
                        },
                        parameters: {
                            type: 'array',
                            description: 'List of function parameters with type annotations',
                            items: {
                                type: 'object',
                                properties: {
                                    name: {
                                        type: 'string',
                                        description: 'Parameter name',
                                    },
                                    type_annotation: {
                                        type: 'object',
                                        description: 'Type annotation structure',
                                        properties: {
                                            base_type: {
                                                type: 'string',
                                                description: 'Base type name (e.g., "int", "str", "List")',
                                            },
                                            generic_args: {
                                                type: 'array',
                                                description: 'Generic type arguments for parameterized types',
                                            },
                                            is_optional: {
                                                type: 'boolean',
                                                description: 'Whether the type is Optional',
                                            },
                                            is_union: {
                                                type: 'boolean',
                                                description: 'Whether the type is a Union',
                                            },
                                            union_types: {
                                                type: 'array',
                                                description: 'List of types in a Union',
                                            },
                                            custom_type: {
                                                type: ['string', 'null'],
                                                description: 'Custom type name if applicable',
                                            },
                                        },
                                        required: ['base_type'],
                                    },
                                    default_value: {
                                        description: 'Default value for the parameter (optional)',
                                    },
                                },
                                required: ['name', 'type_annotation'],
                            },
                        },
                        return_type: {
                            type: 'object',
                            description: 'Return type annotation (optional)',
                        },
                    },
                    required: ['name', 'parameters'],
                },
                property_assertion: {
                    type: 'string',
                    description: 'Python code for the property assertion to test. This code will be placed in the test function body. ' +
                        'Should include assertions using the parameter names from the function signature. ' +
                        'Example: "result = add(x, y)\\nassert result == x + y"',
                },
                custom_mappings: {
                    type: 'object',
                    description: 'Optional custom type-to-strategy mappings for domain-specific types. ' +
                        'Keys are type names, values are Hypothesis strategy code strings. ' +
                        'Example: {"EmailAddress": "st.emails()", "PhoneNumber": "st.from_regex(r\\"\\\\+?1?\\\\d{9,15}\\")"}',
                    additionalProperties: {
                        type: 'string',
                    },
                },
            },
            required: ['function_signature', 'property_assertion'],
        },
    });

    console.error('[Test Generation Tools] Registered generate_hypothesis_test tool');
}

/**
 * Handle generate_hypothesis_test tool execution
 * 
 * @param input Test generation input
 * @param pythonSubprocess Python subprocess instance
 * @returns Test generation result
 */
export async function handleGenerateHypothesisTest(
    input: TestGenerationInput,
    pythonSubprocess: PythonSubprocess
): Promise<{ content: Array<{ type: string; text: string }> }> {
    try {
        // Validate input
        if (!input.function_signature) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            test_code: '',
                            imports: [],
                            error: {
                                type: 'ValidationError',
                                message: 'Missing required field: function_signature',
                            },
                        }),
                    },
                ],
            };
        }

        if (!input.property_assertion) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            test_code: '',
                            imports: [],
                            error: {
                                type: 'ValidationError',
                                message: 'Missing required field: property_assertion',
                            },
                        }),
                    },
                ],
            };
        }

        // Path to the test generator Python script
        const scriptPath = path.join(getScriptDirectory(), 'test_generator.py');

        // Prepare input JSON for Python script
        const inputJson = JSON.stringify(input);

        // Execute the test generator script
        const result = await pythonSubprocess.executeScript(
            scriptPath,
            [inputJson],
            { timeout: 30000 } // 30 second timeout
        );

        if (!result.success) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            test_code: '',
                            imports: [],
                            error: {
                                type: 'ExecutionError',
                                message: result.error || 'Failed to execute test generator',
                            },
                        }),
                    },
                ],
            };
        }

        // Parse the JSON output from the Python script
        let generationResult: TestGenerationResult;
        try {
            generationResult = JSON.parse(result.output);
        } catch (parseError) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            test_code: '',
                            imports: [],
                            error: {
                                type: 'ParseError',
                                message: `Failed to parse test generator output: ${parseError}`,
                            },
                        }),
                    },
                ],
            };
        }

        // Return the generation result
        return {
            content: [
                {
                    type: 'text',
                    text: JSON.stringify(generationResult),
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
                        test_code: '',
                        imports: [],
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
    return (registerTestGenerationTools as any).pythonSubprocess;
}
