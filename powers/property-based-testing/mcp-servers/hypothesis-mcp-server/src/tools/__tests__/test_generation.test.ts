/**
 * Tests for test generation tool
 */

import { handleGenerateHypothesisTest, TestGenerationInput } from '../test_generation';
import { PythonSubprocess } from '../../python_subprocess';

describe('Test Generation Tool', () => {
    let pythonSubprocess: PythonSubprocess;

    beforeAll(() => {
        // Use 'python' on Windows, 'python3' on Unix
        const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';
        pythonSubprocess = new PythonSubprocess(pythonCmd);
    });

    afterAll(async () => {
        await pythonSubprocess.cleanup();
    });

    it('should generate test for simple function with int parameters', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'add',
                parameters: [
                    {
                        name: 'x',
                        type_annotation: {
                            base_type: 'int',
                            is_optional: false,
                            is_union: false,
                        },
                    },
                    {
                        name: 'y',
                        type_annotation: {
                            base_type: 'int',
                            is_optional: false,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = add(x, y)\nassert result == x + y',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        expect(result.content[0].type).toBe('text');

        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('@given(x=st.integers(), y=st.integers())');
        expect(parsed.test_code).toContain('def test_add_property(x, y):');
        expect(parsed.test_code).toContain('result = add(x, y)');
        expect(parsed.test_code).toContain('assert result == x + y');
        expect(parsed.imports).toContain('hypothesis');
        expect(parsed.imports).toContain('typing');
    });

    it('should generate test for function with List parameter', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'sum_list',
                parameters: [
                    {
                        name: 'numbers',
                        type_annotation: {
                            base_type: 'List',
                            generic_args: [
                                {
                                    base_type: 'int',
                                    is_optional: false,
                                    is_union: false,
                                },
                            ],
                            is_optional: false,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = sum_list(numbers)\nassert result == sum(numbers)',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('st.lists(st.integers())');
        expect(parsed.test_code).toContain('def test_sum_list_property(numbers):');
    });

    it('should generate test for function with Dict parameter', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'count_values',
                parameters: [
                    {
                        name: 'data',
                        type_annotation: {
                            base_type: 'Dict',
                            generic_args: [
                                {
                                    base_type: 'str',
                                    is_optional: false,
                                    is_union: false,
                                },
                                {
                                    base_type: 'int',
                                    is_optional: false,
                                    is_union: false,
                                },
                            ],
                            is_optional: false,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = count_values(data)\nassert result >= 0',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('st.dictionaries(st.text(), st.integers())');
    });

    it('should generate test for function with Optional parameter', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'process_optional',
                parameters: [
                    {
                        name: 'value',
                        type_annotation: {
                            base_type: 'str',
                            is_optional: true,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = process_optional(value)\nassert result is not None or value is None',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('st.one_of(st.none(), st.text())');
    });

    it('should generate test with custom type mappings', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'validate_email',
                parameters: [
                    {
                        name: 'email',
                        type_annotation: {
                            base_type: 'EmailAddress',
                            custom_type: 'EmailAddress',
                            is_optional: false,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = validate_email(email)\nassert isinstance(result, bool)',
            custom_mappings: {
                EmailAddress: 'st.emails()',
            },
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('st.emails()');
    });

    it('should handle Union types', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'process_union',
                parameters: [
                    {
                        name: 'value',
                        type_annotation: {
                            base_type: 'Union',
                            is_union: true,
                            union_types: [
                                {
                                    base_type: 'int',
                                    is_optional: false,
                                    is_union: false,
                                },
                                {
                                    base_type: 'str',
                                    is_optional: false,
                                    is_union: false,
                                },
                            ],
                            is_optional: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = process_union(value)\nassert result is not None',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.test_code).toContain('st.one_of');
        expect(parsed.test_code).toContain('st.integers()');
        expect(parsed.test_code).toContain('st.text()');
    });

    it('should return error for missing function_signature', async () => {
        const input = {
            property_assertion: 'assert True',
        } as any;

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(false);
        expect(parsed.error).toBeDefined();
        expect(parsed.error.type).toBe('ValidationError');
    });

    it('should return error for missing property_assertion', async () => {
        const input = {
            function_signature: {
                name: 'test',
                parameters: [],
            },
        } as any;

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(false);
        expect(parsed.error).toBeDefined();
        expect(parsed.error.type).toBe('ValidationError');
    });

    it('should include strategies in result', async () => {
        const input: TestGenerationInput = {
            function_signature: {
                name: 'multiply',
                parameters: [
                    {
                        name: 'a',
                        type_annotation: {
                            base_type: 'int',
                            is_optional: false,
                            is_union: false,
                        },
                    },
                    {
                        name: 'b',
                        type_annotation: {
                            base_type: 'int',
                            is_optional: false,
                            is_union: false,
                        },
                    },
                ],
            },
            property_assertion: 'result = multiply(a, b)\nassert result == a * b',
        };

        const result = await handleGenerateHypothesisTest(input, pythonSubprocess);

        expect(result.content).toHaveLength(1);
        const parsed = JSON.parse(result.content[0].text);
        expect(parsed.success).toBe(true);
        expect(parsed.strategies).toBeDefined();
        expect(parsed.strategies.a).toBe('st.integers()');
        expect(parsed.strategies.b).toBe('st.integers()');
    });
});
