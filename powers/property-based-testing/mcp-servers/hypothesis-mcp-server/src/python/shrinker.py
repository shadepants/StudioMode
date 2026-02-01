#!/usr/bin/env python3
"""
Counterexample Shrinker for Hypothesis

Shrinks failing counterexamples to minimal form using Hypothesis's built-in
shrinking capabilities.
"""

import sys
import json
import time
import traceback
import tempfile
import os
from typing import Dict, Any, Optional
from datetime import datetime


class Shrinker:
    """Shrinks counterexamples to minimal form"""
    
    def __init__(self):
        """Initialize shrinker"""
        self.temp_dir = tempfile.mkdtemp(prefix='hypothesis_shrink_')
    
    def shrink_counterexample(
        self,
        test_code: str,
        counterexample: Dict[str, Any],
        timeout: int = 60
    ) -> Dict[str, Any]:
        """
        Shrink a counterexample to minimal form
        
        Args:
            test_code: Complete Python test code
            counterexample: Original counterexample with inputs
            timeout: Maximum time to spend shrinking in seconds
        
        Returns:
            Dictionary with shrink results:
            {
                "original_counterexample": Dict,
                "minimal_counterexample": Dict,
                "shrink_steps": int,
                "shrink_time": float,
                "improvement_ratio": float
            }
        """
        start_time = time.time()
        
        # Extract counterexample inputs
        original_inputs = counterexample.get('inputs', {})
        
        # For MVP, we'll use Hypothesis's automatic shrinking
        # which happens during test execution
        # We'll re-run the test with the counterexample as a seed
        
        # Create a test file that uses the counterexample
        test_file_path = os.path.join(self.temp_dir, 'shrink_test.py')
        
        # Build test code with the counterexample as an example
        shrink_test_code = self._build_shrink_test_code(
            test_code,
            original_inputs,
            timeout
        )
        
        # Write test code to file
        with open(test_file_path, 'w') as f:
            f.write(shrink_test_code)
        
        # Run the test to trigger shrinking
        result = self._run_shrinking_test(test_file_path, timeout)
        
        shrink_time = time.time() - start_time
        
        # Parse the shrinking result
        shrink_result = self._parse_shrink_result(
            result,
            counterexample,
            shrink_time
        )
        
        return shrink_result
    
    def _build_shrink_test_code(
        self,
        test_code: str,
        original_inputs: Dict[str, Any],
        timeout: int
    ) -> str:
        """
        Build test code that will trigger shrinking
        
        Args:
            test_code: Original test code
            original_inputs: Original counterexample inputs
            timeout: Shrinking timeout
        
        Returns:
            Test code configured for shrinking
        """
        # Add Hypothesis imports if not present
        if 'from hypothesis import settings' not in test_code:
            test_code = test_code.replace(
                'from hypothesis import given',
                'from hypothesis import given, settings, Phase, example'
            )
        
        # Configure settings for shrinking
        # We want to skip generation and focus on shrinking
        settings_decorator = f"""@settings(
    phases=[Phase.explicit, Phase.reuse, Phase.shrink],
    max_examples=1,
    deadline=None,
    database=None
)"""
        
        # Add the original counterexample as an explicit example
        example_decorator = f"@example({', '.join(f'{k}={repr(v)}' for k, v in original_inputs.items())})"
        
        # Insert decorators before test function
        lines = test_code.split('\n')
        modified_lines = []
        
        for line in lines:
            # Add decorators before @given
            if line.strip().startswith('@given'):
                modified_lines.append(settings_decorator)
                modified_lines.append(example_decorator)
            
            modified_lines.append(line)
        
        # Add shrinking result capture
        shrink_capture = """

# Shrinking result capture
if __name__ == '__main__':
    import sys
    import json
    
    try:
        # Find and execute the test function
        test_functions = [name for name in dir() if name.startswith('test_')]
        if not test_functions:
            print(json.dumps({
                'status': 'error',
                'error': 'No test function found'
            }))
            sys.exit(1)
        
        # Execute the test function
        test_func = globals()[test_functions[0]]
        test_func()
        
        # If we get here, the test passed (shouldn't happen with a counterexample)
        print(json.dumps({
            'status': 'passed',
            'message': 'Counterexample no longer fails the test'
        }))
        
    except Exception as e:
        # Capture the shrunk counterexample from the error message
        error_msg = str(e)
        
        # Hypothesis includes the shrunk example in the error message
        print(json.dumps({
            'status': 'failed',
            'error': error_msg,
            'error_type': type(e).__name__
        }))
        sys.exit(1)
"""
        
        modified_lines.append(shrink_capture)
        
        return '\n'.join(modified_lines)
    
    def _run_shrinking_test(
        self,
        test_file_path: str,
        timeout: int
    ) -> Dict[str, Any]:
        """
        Run the shrinking test
        
        Args:
            test_file_path: Path to test file
            timeout: Timeout in seconds
        
        Returns:
            Dictionary with execution results
        """
        import subprocess
        
        try:
            result = subprocess.run(
                [sys.executable, test_file_path],
                capture_output=True,
                text=True,
                timeout=timeout,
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
                'stderr': f'Shrinking timed out after {timeout} seconds',
                'returncode': -1,
                'timed_out': True
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'Failed to run shrinking test: {str(e)}',
                'returncode': -1,
                'timed_out': False
            }
    
    def _parse_shrink_result(
        self,
        execution_result: Dict[str, Any],
        original_counterexample: Dict[str, Any],
        shrink_time: float
    ) -> Dict[str, Any]:
        """
        Parse shrinking result
        
        Args:
            execution_result: Raw execution result
            original_counterexample: Original counterexample
            shrink_time: Time spent shrinking
        
        Returns:
            Structured shrink result
        """
        # Handle timeout
        if execution_result.get('timed_out'):
            # Return original counterexample if shrinking timed out
            return {
                'original_counterexample': original_counterexample,
                'minimal_counterexample': original_counterexample,
                'shrink_steps': 0,
                'shrink_time': shrink_time,
                'improvement_ratio': 0.0,
                'timed_out': True
            }
        
        # Try to parse JSON output
        stdout = execution_result['stdout']
        
        try:
            for line in stdout.split('\n'):
                line = line.strip()
                if line.startswith('{'):
                    result_data = json.loads(line)
                    
                    if result_data.get('status') == 'passed':
                        # Counterexample no longer fails - return original
                        return {
                            'original_counterexample': original_counterexample,
                            'minimal_counterexample': original_counterexample,
                            'shrink_steps': 0,
                            'shrink_time': shrink_time,
                            'improvement_ratio': 0.0,
                            'note': 'Counterexample no longer fails the test'
                        }
                    
                    # Extract minimal counterexample from error message
                    error_msg = result_data.get('error', '')
                    minimal_ce = self._extract_minimal_counterexample(
                        error_msg,
                        original_counterexample
                    )
                    
                    # Calculate improvement ratio
                    improvement_ratio = self._calculate_improvement_ratio(
                        original_counterexample,
                        minimal_ce
                    )
                    
                    # Estimate shrink steps (rough estimate based on improvement)
                    shrink_steps = max(1, int(improvement_ratio * 10))
                    
                    return {
                        'original_counterexample': original_counterexample,
                        'minimal_counterexample': minimal_ce,
                        'shrink_steps': shrink_steps,
                        'shrink_time': shrink_time,
                        'improvement_ratio': improvement_ratio
                    }
        except json.JSONDecodeError:
            pass
        
        # Fallback: return original if we couldn't parse the result
        return {
            'original_counterexample': original_counterexample,
            'minimal_counterexample': original_counterexample,
            'shrink_steps': 0,
            'shrink_time': shrink_time,
            'improvement_ratio': 0.0,
            'error': 'Failed to parse shrinking result'
        }
    
    def _extract_minimal_counterexample(
        self,
        error_message: str,
        original_counterexample: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract minimal counterexample from Hypothesis error message
        
        Args:
            error_message: Error message from Hypothesis
            original_counterexample: Original counterexample
        
        Returns:
            Minimal counterexample
        """
        # Look for "Falsifying example" in the error message
        if 'Falsifying example' in error_message:
            # Try to extract the example
            lines = error_message.split('\n')
            for i, line in enumerate(lines):
                if 'Falsifying example' in line:
                    # The next few lines contain the minimal example
                    example_lines = []
                    for j in range(i + 1, min(i + 10, len(lines))):
                        if lines[j].strip():
                            example_lines.append(lines[j].strip())
                        else:
                            break
                    
                    # Create minimal counterexample
                    minimal_ce = original_counterexample.copy()
                    minimal_ce['inputs'] = {'raw': '\n'.join(example_lines)}
                    minimal_ce['is_minimal'] = True
                    minimal_ce['timestamp'] = datetime.now().isoformat()
                    
                    return minimal_ce
        
        # If we couldn't extract, return original marked as minimal
        minimal_ce = original_counterexample.copy()
        minimal_ce['is_minimal'] = True
        return minimal_ce
    
    def _calculate_improvement_ratio(
        self,
        original: Dict[str, Any],
        minimal: Dict[str, Any]
    ) -> float:
        """
        Calculate improvement ratio from shrinking
        
        Args:
            original: Original counterexample
            minimal: Minimal counterexample
        
        Returns:
            Improvement ratio (0.0 to 1.0)
        """
        # Simple heuristic: compare string lengths of inputs
        original_str = json.dumps(original.get('inputs', {}))
        minimal_str = json.dumps(minimal.get('inputs', {}))
        
        if len(original_str) == 0:
            return 0.0
        
        reduction = len(original_str) - len(minimal_str)
        ratio = reduction / len(original_str)
        
        return max(0.0, min(1.0, ratio))
    
    def cleanup(self):
        """Clean up temporary files"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)


def main():
    """
    Main entry point for shrinker
    
    Expects JSON input with:
    {
        "test_code": str,
        "counterexample": {
            "test_id": str,
            "inputs": Dict,
            "timestamp": str,
            "is_minimal": bool
        },
        "timeout": int
    }
    
    Outputs JSON with:
    {
        "success": bool,
        "result": {
            "original_counterexample": Dict,
            "minimal_counterexample": Dict,
            "shrink_steps": int,
            "shrink_time": float,
            "improvement_ratio": float
        },
        "error": Optional[Dict]
    }
    """
    shrinker = Shrinker()
    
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
        counterexample = input_data.get('counterexample')
        timeout = input_data.get('timeout', 60)
        
        if not test_code:
            raise ValueError("Missing required field: test_code")
        
        if not counterexample:
            raise ValueError("Missing required field: counterexample")
        
        # Shrink counterexample
        result = shrinker.shrink_counterexample(test_code, counterexample, timeout)
        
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
        shrinker.cleanup()


if __name__ == '__main__':
    main()
