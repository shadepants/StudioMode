"""
Simple string utility functions for testing the Property-Based Testing Power.
"""

from typing import List, Optional


def reverse_string(s: str) -> str:
    """
    Reverse a string.
    
    Args:
        s: String to reverse
    
    Returns:
        Reversed string
    
    Examples:
        >>> reverse_string("hello")
        'olleh'
        >>> reverse_string("")
        ''
    """
    return s[::-1]


def count_words(text: str) -> int:
    """
    Count the number of words in a text.
    
    Args:
        text: Text to count words in
    
    Returns:
        Number of words
    
    Examples:
        >>> count_words("hello world")
        2
        >>> count_words("")
        0
    """
    if not text or not text.strip():
        return 0
    return len(text.split())


def merge_lists(a: List[int], b: List[int]) -> List[int]:
    """
    Merge two sorted lists into a single sorted list.
    
    Args:
        a: First sorted list
        b: Second sorted list
    
    Returns:
        Merged sorted list
    
    Examples:
        >>> merge_lists([1, 3, 5], [2, 4, 6])
        [1, 2, 3, 4, 5, 6]
        >>> merge_lists([], [1, 2])
        [1, 2]
    """
    result = []
    i, j = 0, 0
    
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            result.append(a[i])
            i += 1
        else:
            result.append(b[j])
            j += 1
    
    result.extend(a[i:])
    result.extend(b[j:])
    
    return result


def find_max(numbers: List[int]) -> Optional[int]:
    """
    Find the maximum number in a list.
    
    Args:
        numbers: List of integers
    
    Returns:
        Maximum number, or None if list is empty
    
    Examples:
        >>> find_max([1, 5, 3, 9, 2])
        9
        >>> find_max([])
        None
    """
    if not numbers:
        return None
    return max(numbers)
