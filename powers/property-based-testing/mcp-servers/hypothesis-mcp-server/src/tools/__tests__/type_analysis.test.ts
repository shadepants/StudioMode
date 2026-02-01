/**
 * Tests for type analysis tools
 */

import { handleAnalyzePythonTypes, TypeAnalysisResult } from '../type_analysis';
import { PythonSubprocess } from '../../python_subprocess';

describe('Type Analysis Tools', () => {
    let pythonSubprocess: PythonSubprocess;

    beforeAll(() => {
        // Use 'python' on Windows, 'python3' on Unix
        const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';
        pythonSubprocess = new PythonSubprocess(pythonCmd);
    });

    afterAll(async () => {
        await pythonSubprocess.cleanup();
    });

    describe('handleAnalyzePythonTypes', () => {
        it('should extract simple function signature', async () => {
            const sourceCode = `
def add(x: int, y: int) -> int:
    return x + y
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].name).toBe('add');
            expect(data.functions[0].parameters).toHaveLength(2);
            expect(data.functions[0].parameters[0].name).toBe('x');
            expect(data.functions[0].parameters[0].type_annotation.base_type).toBe('int');
            expect(data.functions[0].parameters[1].name).toBe('y');
            expect(data.functions[0].parameters[1].type_annotation.base_type).toBe('int');
            expect(data.functions[0].return_type.base_type).toBe('int');
        });

        it('should handle Optional types', async () => {
            const sourceCode = `
from typing import Optional

def find_user(user_id: int) -> Optional[str]:
    return None
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].return_type.base_type).toBe('str');
            expect(data.functions[0].return_type.is_optional).toBe(true);
        });

        it('should handle List generic types', async () => {
            const sourceCode = `
from typing import List

def process_items(items: List[int]) -> List[str]:
    return []
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].parameters[0].type_annotation.base_type).toBe('List');
            expect(data.functions[0].parameters[0].type_annotation.generic_args).toHaveLength(1);
            expect(data.functions[0].parameters[0].type_annotation.generic_args[0].base_type).toBe('int');
            expect(data.functions[0].return_type.base_type).toBe('List');
            expect(data.functions[0].return_type.generic_args[0].base_type).toBe('str');
        });

        it('should handle Dict generic types', async () => {
            const sourceCode = `
from typing import Dict

def get_config() -> Dict[str, int]:
    return {}
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].return_type.base_type).toBe('Dict');
            expect(data.functions[0].return_type.generic_args).toHaveLength(2);
            expect(data.functions[0].return_type.generic_args[0].base_type).toBe('str');
            expect(data.functions[0].return_type.generic_args[1].base_type).toBe('int');
        });

        it('should handle Union types', async () => {
            const sourceCode = `
from typing import Union

def parse_value(value: str) -> Union[int, float, str]:
    return value
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].return_type.is_union).toBe(true);
            expect(data.functions[0].return_type.union_types).toHaveLength(3);
            expect(data.functions[0].return_type.union_types[0].base_type).toBe('int');
            expect(data.functions[0].return_type.union_types[1].base_type).toBe('float');
            expect(data.functions[0].return_type.union_types[2].base_type).toBe('str');
        });

        it('should handle default parameter values', async () => {
            const sourceCode = `
def greet(name: str, greeting: str = "Hello") -> str:
    return f"{greeting}, {name}"
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].parameters).toHaveLength(2);
            expect(data.functions[0].parameters[0].default_value).toBeNull();
            expect(data.functions[0].parameters[1].default_value).toBe('Hello');
        });

        it('should handle functions without type annotations', async () => {
            const sourceCode = `
def legacy_function(x, y):
    return x + y
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].parameters[0].type_annotation.base_type).toBe('Any');
            expect(data.functions[0].parameters[1].type_annotation.base_type).toBe('Any');
            expect(data.functions[0].return_type.base_type).toBe('Any');
        });

        it('should handle multiple functions', async () => {
            const sourceCode = `
def add(x: int, y: int) -> int:
    return x + y

def multiply(x: int, y: int) -> int:
    return x * y

def divide(x: float, y: float) -> float:
    return x / y
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(3);
            expect(data.functions[0].name).toBe('add');
            expect(data.functions[1].name).toBe('multiply');
            expect(data.functions[2].name).toBe('divide');
        });

        it('should handle syntax errors gracefully', async () => {
            const sourceCode = `
def broken_function(x: int
    return x
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(false);
            expect(data.error).toBeDefined();
            expect(data.error?.type).toBe('SyntaxError');
        });

        it('should handle custom types', async () => {
            const sourceCode = `
class User:
    pass

def create_user(name: str) -> User:
    return User()
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(1);
            expect(data.functions[0].return_type.base_type).toBe('User');
            expect(data.functions[0].return_type.custom_type).toBe('User');
        });

        it('should extract source location information', async () => {
            const sourceCode = `
def first_function(x: int) -> int:
    return x

def second_function(y: str) -> str:
    return y
`;

            const result = await handleAnalyzePythonTypes(sourceCode, pythonSubprocess);
            const data: TypeAnalysisResult = JSON.parse(result.content[0].text);

            expect(data.success).toBe(true);
            expect(data.functions).toHaveLength(2);
            expect(data.functions[0].source_location.line_number).toBe(2);
            expect(data.functions[1].source_location.line_number).toBe(5);
        });
    });
});
