#!/usr/bin/env python3
"""
Test Executor for Hypothesis

Executes Hypothesis tests with configuration and captures results including
counterexamples, execution statistics, and shrinking information.
"""

import sys
import json
import time
import traceback
import tempfile
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
import subprocess


class TestExecutor:
    """Executes Hypothesis tests and captures results"""
    
    def __init__(self):
        """Initialize test executor"""
        self.temp_dir = tempfile.mkdtemp(prefix='hypothesis_test_')
    
    def execute_test(
        self,
        test_code: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a Hypothesis test with configuration
        
        Args:
            test_code: Complete Python test code including imports and decorators
            config: Test configuration with keys:
                - num_examples: Number of examples to generate (default: 100)
                - seed: Random seed for reproducibility (optional)
                - timeout_seconds: Timeout in seconds (default: 60)
                - enable_shrinking: Whether to shrink counterexamples (default: True)
                - max_shrink_time: Max time for shrinking in seconds (default: 60)
                - verbosity: Verbosity level 0-2 (default: 1)
        
        Returns:
            Dictionary with test results:
            {
                "test_id": str,
                "status": "passed" | "failed" | "timeout" | "error",
                "examples_tested": int,
                "execution_time": float,
                "counterexample": Optional[Dict],
                "seed": int,
                "error_message": Optional[str],
                "input_distribution": Dict[str, int]
            }
        """
        # Extract configuration
        num_examples = config.get('num_examples', 100)
        seed = config.get('seed')
        timeout_seconds = config.get('timeout_seconds', 60)
        enable_shrinking = config.get('enable_shrinking', True)
        max_shrink_time = config.get('max_shrink_time', 60)
        verbosity = config.get('verbosity', 1)
        
        # Generate a seed if not provided
        if seed is None:
            import random
            seed = random.randint(0, 2**32 - 1)
        
        # Create test file with Hypothesis settings
        test_file_path = os.path.join(self.temp_dir, 'test_execution.py')
        
        # Build the complete test code with settings
        full_test_code = self._build_test_code(
            test_code,
            num_examples,
            seed,
            enable_shrinking,
            max_shrink_time,
            verbosity
        )
        
        # Write test code to file
        with open(test_file_path, 'w') as f:
            f.write(full_test_code)
        
        # Execute the test
        start_time = time.time()
        result = self._run_test_file(test_file_path, timeout_seconds)
        execution_time = time.time() - start_time
        
        # Parse the result
        test_result = self._parse_test_result(
            result,
            seed,
            execution_time,
            num_examples
        )
        
        return test_result
    
    def _build_test_code(
        self,
        test_code: str,
        num_examples: int,
        seed: int,
        enable_shrinking: bool,
        max_shrink_time: int,
        verbosity: int
    ) -> str:
        """
        Build complete test code with Hypothesis settings
        
        Args:
            test_code: Original test code
            num_examples: Number of examples to generate
            seed: Random seed
            enable_shrinking: Whether to enable shrinking
            max_shrink_time: Maximum shrinking time in seconds
            verbosity: Verbosity level
        
        Returns:
            Complete test code with settings
        """
        # Add Hypothesis settings import if not present
        if 'from hypothesis import settings' not in test_code:
            test_code = test_code.replace(
                'from hypothesis import given',
                'from hypothesis import given, settings, Verbosity'
            )
        
        # Build settings decorator
        settings_params = [
            f'max_examples={num_examples}',
            f'derandomize=False',
            f'database=None',  # Disable example database for isolation
        ]
        
        if not enable_shrinking:
            settings_params.append('phases=[Phase.explicit, Phase.reuse, Phase.generate]')
            # Add Phase import
            if 'from hypothesis import Phase' not in test_code:
                test_code = test_code.replace(
                    'from hypothesis import given',
                    'from hypothesis import given, Phase'
                )
        
        if verbosity >= 2:
            settings_params.append('verbosity=Verbosity.verbose')
        elif verbosity == 1:
            settings_params.append('verbosity=Verbosity.normal')
        else:
            settings_params.append('verbosity=Verbosity.quiet')
        
        settings_decorator = f"@settings({', '.join(settings_params)})"
        
        # Add seed setting
        seed_setup = f"""
import random
from hypothesis import seed as hypothesis_seed

# Set random seed for reproducibility
random.seed({seed})
hypothesis_seed({seed})
"""
        
        # Insert settings decorator before test function
        lines = test_code.split('\n')
        modified_lines = []
        
        # Add seed setup at the beginning (after imports)
        import_section_ended = False
        for i, line in enumerate(lines):
            modified_lines.append(line)
            
            # Detect end of import section
            if not import_section_ended and line.strip() and not line.strip().startswith('import') and not line.strip().startswith('from'):
                if i > 0:  # Make sure we've seen at least one import
                    modified_lines.insert(len(modified_lines) - 1, seed_setup)
                    import_section_ended = True
            
            # Add settings decorator before @given
            if line.strip().startswith('@given'):
                modified_lines.insert(len(modified_lines) - 1, settings_decorator)
        
        # Add test execution wrapper
        test_execution = """

# Test execution wrapper
if __name__ == '__main__':
    import sys
    import json
    
    # Capture test execution
    test_passed = True
    error_message = None
    counterexample = None
    
    try:
        # Find and execute the test function
        test_functions = [name for name in dir() if name.startswith('test_')]
        if not test_functions:
            print(json.dumps({
                'status': 'error',
                'error': 'No test function found'
            }))
            sys.exit(1)
        
        # Execute the first test function
        test_func = globals()[test_functions[0]]
        test_func()
        
        print(json.dumps({
            'status': 'passed'
        }))
        
    except Exception as e:
        # Capture failure information
        error_type = type(e).__name__
        error_msg = str(e)
        
        # Try to extract counterexample from Hypothesis failure
        counterexample_data = None
        if 'Falsifying example' in error_msg:
            # Parse counterexample from error message
            counterexample_data = {'raw_message': error_msg}
        
        print(json.dumps({
            'status': 'failed',
            'error': error_msg,
            'error_type': error_type,
            'counterexample': counterexample_data
        }))
        sys.exit(1)
"""
        
        modified_lines.append(test_execution)
        
        return '\n'.join(modified_lines)
    
    def _run_test_file(
        self,
        test_file_path: str,
        timeout_seconds: int
    ) -> Dict[str, Any]:
        """
        Run the test file and capture output
        
        Args:
            test_file_path: Path to test file
            timeout_seconds: Timeout in seconds
        
        Returns:
            Dictionary with execution results
        """
        try:
            # Run the test file with pytest
            result = subprocess.run(
                [sys.executable, test_file_path],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                cwd=self.temp_dir
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'timed_out': False
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'Test execution timed out after {timeout_seconds} seconds',
                'returncode': -1,
                'timed_out': True
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'Failed to execute test: {str(e)}',
                'returncode': -1,
                'timed_out': False
            }
    
    def _parse_test_result(
        self,
        execution_result: Dict[str, Any],
        seed: int,
        execution_time: float,
        num_examples: int
    ) -> Dict[str, Any]:
        """
        Parse test execution result into structured format
        
        Args:
            execution_result: Raw execution result
            seed: Random seed used
            execution_time: Execution time in seconds
            num_examples: Number of examples configured
        
        Returns:
            Structured test result
        """
        # Handle timeout
        if execution_result.get('timed_out'):
            return {
                'test_id': 'unknown',
                'status': 'timeout',
                'examples_tested': 0,
                'execution_time': execution_time,
                'counterexample': None,
                'seed': seed,
                'error_message': execution_result['stderr'],
                'input_distribution': {}
            }
        
        # Try to parse JSON output from test
        stdout = execution_result['stdout']
        stderr = execution_result['stderr']
        
        try:
            # Look for JSON in stdout
            for line in stdout.split('\n'):
                line = line.strip()
                if line.startswith('{'):
                    result_data = json.loads(line)
                    
                    # Build structured result
                    status = result_data.get('status', 'error')
                    
                    counterexample = None
                    if status == 'failed' and result_data.get('counterexample'):
                        counterexample = self._parse_counterexample(
                            result_data['counterexample']
                        )
                    
                    return {
                        'test_id': 'test_property',
                        'status': status,
                        'examples_tested': num_examples if status == 'passed' else 0,
                        'execution_time': execution_time,
                        'counterexample': counterexample,
                        'seed': seed,
                        'error_message': result_data.get('error'),
                        'input_distribution': {}
                    }
        except json.JSONDecodeError:
            pass
        
        # Fallback: parse from stderr if JSON parsing failed
        if execution_result['success']:
            return {
                'test_id': 'test_property',
                'status': 'passed',
                'examples_tested': num_examples,
                'execution_time': execution_time,
                'counterexample': None,
                'seed': seed,
                'error_message': None,
                'input_distribution': {}
            }
        else:
            # Test failed - try to extract counterexample from stderr
            counterexample = self._extract_counterexample_from_output(stderr)
            
            return {
                'test_id': 'test_property',
                'status': 'failed',
                'examples_tested': 0,
                'execution_time': execution_time,
                'counterexample': counterexample,
                'seed': seed,
                'error_message': stderr,
                'input_distribution': {}
            }
    
    def _parse_counterexample(
        self,
        counterexample_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Parse counterexample data into structured format
        
        Args:
            counterexample_data: Raw counterexample data
        
        Returns:
            Structured counterexample
        """
        return {
            'test_id': 'test_property',
            'inputs': counterexample_data.get('inputs', {}),
            'expected_output': counterexample_data.get('expected_output'),
            'actual_output': counterexample_data.get('actual_output'),
            'exception': counterexample_data.get('exception'),
            'timestamp': datetime.now().isoformat(),
            'is_minimal': False  # Will be set to True after shrinking
        }
    
    def _extract_counterexample_from_output(
        self,
        output: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract counterexample from test output
        
        Args:
            output: Test output (stderr)
        
        Returns:
            Counterexample dictionary or None
        """
        # Look for "Falsifying example" in output
        if 'Falsifying example' not in output:
            return None
        
        # Try to extract the example
        lines = output.split('\n')
        for i, line in enumerate(lines):
            if 'Falsifying example' in line:
                # The next few lines should contain the example
                example_lines = []
                for j in range(i + 1, min(i + 10, len(lines))):
                    if lines[j].strip():
                        example_lines.append(lines[j].strip())
                    else:
                        break
                
                return {
                    'test_id': 'test_property',
                    'inputs': {'raw': '\n'.join(example_lines)},
                    'expected_output': None,
                    'actual_output': None,
                    'exception': output,
                    'timestamp': datetime.now().isoformat(),
                    'is_minimal': False
                }
        
        return None
    
    def cleanup(self):
        """Clean up temporary files"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)


def main():
    """
    Main entry point for test executor
    
    Expects JSON input with:
    {
        "test_code": str,
        "config": {
            "num_examples": int,
            "seed": Optional[int],
            "timeout_seconds": int,
            "enable_shrinking": bool,
            "max_shrink_time": int,
            "verbosity": int
        }
    }
    
    Outputs JSON with:
    {
        "success": bool,
        "result": {
            "test_id": str,
            "status": str,
            "examples_tested": int,
            "execution_time": float,
            "counterexample": Optional[Dict],
            "seed": int,
            "error_message": Optional[str],
            "input_distribution": Dict
        },
        "error": Optional[Dict]
    }
    """
    executor = TestExecutor()
    
    try:
        # Read input from command line argument or stdin
        if len(sys.argv) > 1:
            input_json = sys.argv[1]
        else:
            input_json = sys.stdin.read()
        
        # Parse input
        input_data = json.loads(input_json)
        
        # Extract required fields
        test_code = input_data.get('test_code')
        config = input_data.get('config', {})
        
        if not test_code:
            raise ValueError("Missing required field: test_code")
        
        # Execute test
        result = executor.execute_test(test_code, config)
        
        # Output result
        output = {
            "success": True,
            "result": result
        }
        
        print(json.dumps(output, indent=2))
        
    except json.JSONDecodeError as e:
        error_result = {
            "success": False,
            "result": None,
            "error": {
                "type": "JSONDecodeError",
                "message": f"Invalid JSON input: {str(e)}"
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)
        
    except ValueError as e:
        error_result = {
            "success": False,
            "result": None,
            "error": {
                "type": "ValueError",
                "message": str(e)
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)
        
    except Exception as e:
        error_result = {
            "success": False,
            "result": None,
            "error": {
                "type": type(e).__name__,
                "message": str(e),
                "traceback": traceback.format_exc()
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)
    
    finally:
        # Clean up temporary files
        executor.cleanup()


if __name__ == '__main__':
    main()
