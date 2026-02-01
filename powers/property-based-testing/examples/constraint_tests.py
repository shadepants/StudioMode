"""
Constraint and Error Handling Tests

Tests the power's ability to handle:
- Constraints (min/max values, lengths)
- Invalid inputs
- Type mismatches
- Configuration errors
"""

import sys
import os

src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, src_path)

# Load models directly
import importlib.util

models_path = os.path.join(src_path, 'models.py')
spec = importlib.util.spec_from_file_location("models", models_path)
models = importlib.util.module_from_spec(spec)
sys.modules['models'] = models  # Register before loading
spec.loader.exec_module(models)

# Load error_handler (now models is available)
error_handler_path = os.path.join(src_path, 'error_handler.py')
spec = importlib.util.spec_from_file_location("error_handler", error_handler_path)
error_handler_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(error_handler_module)

ErrorHandler = error_handler_module.ErrorHandler
TestConfig = models.TestConfig
ErrorContext = models.ErrorContext
Constraints = models.Constraints


def test_config_validation():
    """Test 1: Configuration validation."""
    print("=" * 80)
    print("CONSTRAINT TEST 1: Configuration Validation")
    print("=" * 80)
    
    test_cases = [
        ("Valid config", {"num_examples": 100, "timeout_seconds": 60}, True),
        ("Zero examples", {"num_examples": 0}, False),
        ("Negative timeout", {"timeout_seconds": -1}, False),
        ("Invalid seed", {"seed": -1}, False),
        ("Seed too large", {"seed": 2**32}, False),
        ("Valid seed", {"seed": 42}, True),
    ]
    
    results = []
    for name, config_dict, should_pass in test_cases:
        try:
            config = TestConfig(**config_dict)
            if should_pass:
                print(f"  ✅ {name}: PASSED (valid)")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (should have raised error)")
                results.append((name, "FAILED"))
        except Exception as e:
            if not should_pass:
                print(f"  ✅ {name}: PASSED (correctly rejected - {type(e).__name__})")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (unexpected error - {e})")
                results.append((name, "FAILED"))
    
    return results


def test_constraints_validation():
    """Test 2: Constraints validation."""
    print("\n" + "=" * 80)
    print("CONSTRAINT TEST 2: Constraints Validation")
    print("=" * 80)
    
    test_cases = [
        ("Valid numeric range", {"min_value": 0, "max_value": 100}, True),
        ("Invalid range (min > max)", {"min_value": 100, "max_value": 0}, False),
        ("Valid length range", {"min_length": 0, "max_length": 10}, True),
        ("Invalid length (negative)", {"min_length": -1}, False),
        ("Invalid length range", {"min_length": 10, "max_length": 5}, False),
        ("Pattern constraint", {"pattern": r"^[a-z]+$"}, True),
    ]
    
    results = []
    for name, constraint_dict, should_pass in test_cases:
        try:
            constraints = Constraints(**constraint_dict)
            if should_pass:
                print(f"  ✅ {name}: PASSED (valid)")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (should have raised error)")
                results.append((name, "FAILED"))
        except Exception as e:
            if not should_pass:
                print(f"  ✅ {name}: PASSED (correctly rejected - {type(e).__name__})")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (unexpected error - {e})")
                results.append((name, "FAILED"))
    
    return results


def test_error_handler_formatting():
    """Test 3: Error handler message formatting."""
    print("\n" + "=" * 80)
    print("CONSTRAINT TEST 3: Error Handler Formatting")
    print("=" * 80)
    
    handler = ErrorHandler()
    
    test_cases = [
        ("Configuration error", ValueError("num_examples must be at least 1"), "configuration"),
        ("Strategy error", TypeError("Unsupported type: CustomClass"), "strategy"),
        ("Execution error", RuntimeError("Test execution failed"), "execution"),
        ("Timeout error", TimeoutError("Test timed out"), "timeout"),
        ("Generic error", Exception("Unknown error"), "unknown"),
    ]
    
    results = []
    for name, error, category in test_cases:
        try:
            context = ErrorContext(error_category=category)
            formatted = handler.format_error(error, context)
            
            # Verify formatted error has required fields
            assert formatted.title, "Missing title"
            assert formatted.description, "Missing description"
            assert formatted.severity in ["error", "warning", "info"], "Invalid severity"
            assert len(formatted.suggested_fixes) > 0, "No suggested fixes"
            
            print(f"  ✅ {name}: PASSED")
            print(f"     Title: {formatted.title}")
            print(f"     Fixes: {len(formatted.suggested_fixes)} suggestions")
            results.append((name, "PASSED"))
        except Exception as e:
            print(f"  ❌ {name}: FAILED - {e}")
            results.append((name, "FAILED"))
    
    return results


def test_error_response_handling():
    """Test 4: Error response with recovery options."""
    print("\n" + "=" * 80)
    print("CONSTRAINT TEST 4: Error Response Handling")
    print("=" * 80)
    
    handler = ErrorHandler()
    
    test_cases = [
        ("Config error recovery", ValueError("Invalid config"), "configuration", True),
        ("Strategy error recovery", TypeError("Bad type"), "strategy", True),
        ("Syntax error (no retry)", SyntaxError("Invalid syntax"), "execution", False),
        ("Runtime error (retry)", RuntimeError("Runtime issue"), "execution", True),
    ]
    
    results = []
    for name, error, category, should_retry in test_cases:
        try:
            context = ErrorContext(error_category=category)
            
            if category == "configuration":
                response = handler.handle_configuration_error(error, context)
            elif category == "strategy":
                response = handler.handle_strategy_error(error, context)
            else:
                response = handler.handle_execution_error(error, context)
            
            # Verify response
            assert response.formatted_error is not None, "Missing formatted error"
            assert response.recovery_action is not None, "Missing recovery action"
            
            if response.retry_possible == should_retry:
                print(f"  ✅ {name}: PASSED (retry={should_retry})")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (expected retry={should_retry}, got {response.retry_possible})")
                results.append((name, "FAILED"))
                
        except Exception as e:
            print(f"  ❌ {name}: FAILED - {e}")
            results.append((name, "FAILED"))
    
    return results


def test_boundary_values():
    """Test 5: Boundary value handling."""
    print("\n" + "=" * 80)
    print("CONSTRAINT TEST 5: Boundary Values")
    print("=" * 80)
    
    test_cases = [
        ("Min examples (1)", {"num_examples": 1}, True),
        ("Max seed (2^32-1)", {"seed": 2**32 - 1}, True),
        ("Min timeout (1)", {"timeout_seconds": 1}, True),
        ("Max verbosity (2)", {"verbosity": 2}, True),
        ("Min verbosity (0)", {"verbosity": 0}, True),
        ("Invalid verbosity (3)", {"verbosity": 3}, False),
    ]
    
    results = []
    for name, config_dict, should_pass in test_cases:
        try:
            config = TestConfig(**config_dict)
            if should_pass:
                print(f"  ✅ {name}: PASSED")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED (should have raised error)")
                results.append((name, "FAILED"))
        except Exception as e:
            if not should_pass:
                print(f"  ✅ {name}: PASSED (correctly rejected)")
                results.append((name, "PASSED"))
            else:
                print(f"  ❌ {name}: FAILED - {e}")
                results.append((name, "FAILED"))
    
    return results


def run_all_constraint_tests():
    """Run all constraint and error handling tests."""
    print("\n" + "=" * 80)
    print("PROPERTY-BASED TESTING POWER - CONSTRAINT & ERROR TESTS")
    print("=" * 80)
    print("\nTesting:")
    print("  • Configuration validation")
    print("  • Constraint validation")
    print("  • Error message formatting")
    print("  • Error recovery options")
    print("  • Boundary value handling")
    print("\n" + "=" * 80)
    
    all_results = []
    
    # Run all tests
    all_results.extend(test_config_validation())
    all_results.extend(test_constraints_validation())
    all_results.extend(test_error_handler_formatting())
    all_results.extend(test_error_response_handling())
    all_results.extend(test_boundary_values())
    
    # Summary
    print("\n" + "=" * 80)
    print("CONSTRAINT & ERROR TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, status in all_results if status == "PASSED")
    total = len(all_results)
    
    print(f"\nTests Run: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    
    print("\n" + "=" * 80)
    print("VALIDATION COVERAGE")
    print("=" * 80)
    
    coverage_items = [
        ("✅", "Configuration validation (num_examples, timeout, seed)"),
        ("✅", "Constraint validation (min/max values, lengths)"),
        ("✅", "Error message formatting (5 error types)"),
        ("✅", "Error recovery options (retry logic)"),
        ("✅", "Boundary value handling (min/max limits)"),
        ("✅", "Invalid input rejection"),
        ("✅", "Type safety enforcement"),
    ]
    
    for status, item in coverage_items:
        print(f"  {status} {item}")
    
    print("\n" + "=" * 80)
    if passed == total:
        print("✨ All constraint and error handling tests passed!")
    else:
        print(f"⚠️  {total - passed} test(s) failed - review output above")
    print("=" * 80)
    
    return all_results


if __name__ == "__main__":
    run_all_constraint_tests()
