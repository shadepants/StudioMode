/**
 * Type Analysis Tools
 * 
 * Tools for analyzing Python type annotations and extracting function signatures.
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
 * Result of type analysis
 */
export interface TypeAnalysisResult {
    success: boolean;
    functions: FunctionSignature[];
    error?: {
        type: string;
        message: string;
        line?: number;
        offset?: number;
    };
}

/**
 * Function signature extracted from Python code
 */
export interface FunctionSignature {
    name: string;
    parameters: Parameter[];
    return_type: TypeAnnotation;
    source_location: {
        line_number: number;
        column_number: number;
    };
}

/**
 * Function parameter information
 */
export interface Parameter {
    name: string;
    type_annotation: TypeAnnotation;
    default_value: any;
}

/**
 * Type annotation information
 */
export interface TypeAnnotation {
    base_type: string;
    generic_args: TypeAnnotation[];
    is_optional: boolean;
    is_union: boolean;
    union_types: TypeAnnotation[];
    custom_type: string | null;
}

/**
 * Register type analysis tools
 * 
 * @param tools Tool registry map
 * @param pythonSubprocess Python subprocess instance
 */
export function registerTypeAnalysisTools(
    tools: Map<string, Tool>,
    pythonSubprocess: PythonSubprocess
): void {
    // Store python subprocess for use in handlers
    (registerTypeAnalysisTools as any).pythonSubprocess = pythonSubprocess;

    // Analyze Python types tool
    tools.set('analyze_python_types', {
        name: 'analyze_python_types',
        description: 'Analyze Python source code and extract type information from function signatures. ' +
            'Parses Python AST to extract function names, parameter types, return types, and handles ' +
            'complex types including unions, generics, and Optional types. ' +
            'Returns structured JSON with complete type information.',
        inputSchema: {
            type: 'object',
            properties: {
                source_code: {
                    type: 'string',
                    description: 'Python source code to analyze. Should contain one or more function definitions with type annotations.',
                },
            },
            required: ['source_code'],
        },
    });

    console.error('[Type Analysis Tools] Registered analyze_python_types tool');
}

/**
 * Handle analyze_python_types tool execution
 * 
 * @param sourceCode Python source code to analyze
 * @param pythonSubprocess Python subprocess instance
 * @returns Type analysis result
 */
export async function handleAnalyzePythonTypes(
    sourceCode: string,
    pythonSubprocess: PythonSubprocess
): Promise<{ content: Array<{ type: string; text: string }> }> {
    try {
        // Path to the type analyzer Python script
        const scriptPath = path.join(getScriptDirectory(), 'type_analyzer.py');

        // Execute the type analyzer script with source code as argument
        const result = await pythonSubprocess.executeScript(
            scriptPath,
            [sourceCode],
            { timeout: 30000 } // 30 second timeout
        );

        if (!result.success) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            functions: [],
                            error: {
                                type: 'ExecutionError',
                                message: result.error || 'Failed to execute type analyzer',
                            },
                        }),
                    },
                ],
            };
        }

        // Parse the JSON output from the Python script
        let analysisResult: TypeAnalysisResult;
        try {
            analysisResult = JSON.parse(result.output);
        } catch (parseError) {
            return {
                content: [
                    {
                        type: 'text',
                        text: JSON.stringify({
                            success: false,
                            functions: [],
                            error: {
                                type: 'ParseError',
                                message: `Failed to parse type analyzer output: ${parseError}`,
                            },
                        }),
                    },
                ],
            };
        }

        // Return the analysis result
        return {
            content: [
                {
                    type: 'text',
                    text: JSON.stringify(analysisResult),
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
                        functions: [],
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
    return (registerTypeAnalysisTools as any).pythonSubprocess;
}
