"""
Edge case example functions for testing.
"""

from typing import List, Dict, Optional


def process_empty(text: str) -> str:
    """Handle empty strings."""
    return text.strip()


def sum_list(numbers: List[int]) -> int:
    """Sum a list, handling empty case."""
    return sum(numbers) if numbers else 0


def flatten(nested: List[List[int]]) -> List[int]:
    """Flatten a nested list."""
    result = []
    for sublist in nested:
        result.extend(sublist)
    return result


def safe_upper(text: Optional[str]) -> Optional[str]:
    """Uppercase a string, handling None."""
    return text.upper() if text is not None else None


def count_all_values(data: Dict[str, List[int]]) -> int:
    """Count all values in dict of lists."""
    return sum(len(v) for v in data.values())


def safe_multiply(a: int, b: int) -> int:
    """Multiply two integers safely."""
    return a * b


def normalize_text(text: str) -> str:
    """Normalize text (handle Unicode)."""
    return text.strip().lower()


def logical_xor(a: bool, b: bool) -> bool:
    """XOR operation."""
    return a != b


def divide(a: int, b: int) -> float:
    """Divide with zero check."""
    if b == 0:
        raise ValueError("Division by zero")
    return a / b
