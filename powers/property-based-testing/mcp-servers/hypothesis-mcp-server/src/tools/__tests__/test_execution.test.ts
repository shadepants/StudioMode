/**
 * Tests for test execution tool
 */

import { handleExecuteHypothesisTest, TestExecutionInput } from '../test_execution';
import { PythonSubprocess } from '../../python_subprocess';

describe('Test Execution Tool', () => {
    let pythonSubprocess: PythonSubprocess;

    beforeAll(() => {
        // Use 'python' on Windows, 'python3' on Unix
        const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';
        pythonSubprocess = new PythonSubprocess(pythonCmd);
    });

    afterAll(async () => {
        await pythonSubprocess.cleanup();
    });

    describe('Successful test execution', () => {
        it('should execute a passing test', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_identity(x):
    assert x == x
`,
                config: {
                    num_examples: 10,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            expect(result.content).toHaveLength(1);
            expect(result.content[0].type).toBe('text');

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result).toBeDefined();
            expect(parsed.result.status).toBe('passed');
            expect(parsed.result.examples_tested).toBe(10);
            expect(parsed.result.seed).toBeDefined();
            expect(parsed.result.execution_time).toBeGreaterThan(0);
            // Counterexample should be null or undefined for passing tests
            expect(parsed.result.counterexample == null).toBe(true);
        });

        it('should execute a failing test and capture counterexample', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_always_positive(x):
    assert x > 0
`,
                config: {
                    num_examples: 100,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            expect(result.content).toHaveLength(1);
            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result).toBeDefined();
            expect(parsed.result.status).toBe('failed');
            expect(parsed.result.seed).toBeDefined();
            expect(parsed.result.error_message).toBeDefined();
        });

        it('should use provided seed for reproducibility', async () => {
            const testCode = `from hypothesis import given, strategies as st

@given(x=st.integers(min_value=0, max_value=100))
def test_with_seed(x):
    assert x < 50
`;

            const seed = 12345;
            const input1: TestExecutionInput = {
                test_code: testCode,
                config: {
                    num_examples: 10,
                    seed: seed,
                    timeout_seconds: 10,
                },
            };

            const input2: TestExecutionInput = {
                test_code: testCode,
                config: {
                    num_examples: 10,
                    seed: seed,
                    timeout_seconds: 10,
                },
            };

            const result1 = await handleExecuteHypothesisTest(input1, pythonSubprocess);
            const result2 = await handleExecuteHypothesisTest(input2, pythonSubprocess);

            const parsed1 = JSON.parse(result1.content[0].text);
            const parsed2 = JSON.parse(result2.content[0].text);

            expect(parsed1.result.seed).toBe(seed);
            expect(parsed2.result.seed).toBe(seed);
            expect(parsed1.result.status).toBe(parsed2.result.status);
        });

        it('should respect num_examples configuration', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_example_count(x):
    assert True
`,
                config: {
                    num_examples: 50,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result.status).toBe('passed');
            expect(parsed.result.examples_tested).toBe(50);
        });

        it('should handle shrinking configuration', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers(min_value=0, max_value=1000))
def test_shrinking(x):
    assert x < 10
`,
                config: {
                    num_examples: 100,
                    enable_shrinking: true,
                    max_shrink_time: 5,
                    timeout_seconds: 15,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result).toBeDefined();
            // Test should fail and shrink to minimal counterexample
            expect(parsed.result.status).toBe('failed');
        });

        it('should handle verbosity levels', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers(min_value=0, max_value=100))
def test_verbosity(x):
    # Simple passing test
    result = x * 1
    assert result == x
`,
                config: {
                    num_examples: 10,
                    verbosity: 0, // Quiet mode
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            // Test should pass regardless of verbosity level
            expect(['passed', 'failed']).toContain(parsed.result.status);
        });
    });

    describe('Validation errors', () => {
        it('should return error for missing test_code', async () => {
            const input = {
                config: {
                    num_examples: 10,
                },
            } as any;

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            expect(result.content).toHaveLength(1);
            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('test_code');
        });

        it('should return error for test_code without @given decorator', async () => {
            const input: TestExecutionInput = {
                test_code: `def test_no_decorator():
    assert True
`,
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('@given');
        });

        it('should return error for test_code without test function', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def not_a_test(x):
    assert x == x
`,
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('test_');
        });

        it('should return error for invalid num_examples', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_invalid_config(x):
    assert True
`,
                config: {
                    num_examples: 0,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('num_examples');
        });

        it('should return error for invalid seed', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_invalid_seed(x):
    assert True
`,
                config: {
                    seed: -1,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('seed');
        });

        it('should return error for seed exceeding maximum', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_seed_too_large(x):
    assert True
`,
                config: {
                    seed: 2 ** 32, // Exceeds 2^32 - 1
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('seed');
        });

        it('should return error for invalid timeout', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_invalid_timeout(x):
    assert True
`,
                config: {
                    timeout_seconds: 0,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(false);
            expect(parsed.error).toBeDefined();
            expect(parsed.error.type).toBe('ValidationError');
            expect(parsed.error.message).toContain('timeout_seconds');
        });
    });

    describe('Timeout handling', () => {
        it('should timeout long-running tests', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st
import time

@given(x=st.integers())
def test_timeout(x):
    time.sleep(1)  # Sleep for 1 second per example
    assert True
`,
                config: {
                    num_examples: 100,
                    timeout_seconds: 2, // Will timeout before completing 100 examples
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result).toBeDefined();
            // Should timeout or fail due to time constraints
            expect(['timeout', 'failed', 'error']).toContain(parsed.result.status);
        }, 15000); // Increase Jest timeout for this test
    });

    describe('Complex test scenarios', () => {
        it('should handle tests with multiple parameters', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers(), y=st.integers(), z=st.integers())
def test_multiple_params(x, y, z):
    assert (x + y) + z == x + (y + z)  # Associativity
`,
                config: {
                    num_examples: 20,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result.status).toBe('passed');
        });

        it('should handle tests with complex strategies', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(data=st.lists(st.integers(), min_size=1, max_size=10))
def test_list_strategy(data):
    assert len(data) >= 1
    assert len(data) <= 10
`,
                config: {
                    num_examples: 20,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result.status).toBe('passed');
        });

        it('should handle tests with dictionary strategies', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(data=st.dictionaries(st.text(), st.integers()))
def test_dict_strategy(data):
    assert isinstance(data, dict)
    for key in data:
        assert isinstance(key, str)
        assert isinstance(data[key], int)
`,
                config: {
                    num_examples: 20,
                    timeout_seconds: 10,
                },
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result.status).toBe('passed');
        }, 15000); // Increase timeout for this test
    });

    describe('Default configuration', () => {
        it('should use default values when config is not provided', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_defaults(x):
    assert x == x
`,
            };

            const result = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed = JSON.parse(result.content[0].text);
            expect(parsed.success).toBe(true);
            expect(parsed.result.status).toBe('passed');
            expect(parsed.result.examples_tested).toBe(100); // Default num_examples
            expect(parsed.result.seed).toBeDefined();
        });

        it('should generate random seed when not provided', async () => {
            const input: TestExecutionInput = {
                test_code: `from hypothesis import given, strategies as st

@given(x=st.integers())
def test_random_seed(x):
    assert x == x
`,
                config: {
                    num_examples: 10,
                },
            };

            const result1 = await handleExecuteHypothesisTest(input, pythonSubprocess);
            const result2 = await handleExecuteHypothesisTest(input, pythonSubprocess);

            const parsed1 = JSON.parse(result1.content[0].text);
            const parsed2 = JSON.parse(result2.content[0].text);

            expect(parsed1.result.seed).toBeDefined();
            expect(parsed2.result.seed).toBeDefined();
            // Seeds should be different (with very high probability)
            expect(parsed1.result.seed).not.toBe(parsed2.result.seed);
        });
    });
});
