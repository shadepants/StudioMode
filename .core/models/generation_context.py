"""
Generation Context Models
=========================
Data models for code generation context gathering.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class CodePattern:
    """Represents a similar code pattern from vector memory."""
    content: str
    file_path: str
    similarity_score: float
    metadata: Dict[str, any] = field(default_factory=dict)


@dataclass
class StyleGuide:
    """Detected code style conventions from existing codebase."""
    indentation: str = "    "  # Default: 4 spaces
    indentation_type: str = "spaces"  # "spaces" or "tabs"
    naming_convention: str = "snake_case"  # "snake_case", "camelCase", "PascalCase"
    docstring_style: str = "google"  # "google", "numpy", "restructuredtext"
    max_line_length: int = 100
    quote_style: str = "double"  # "double" or "single"


@dataclass
class GenerationContext:
    """Complete context for code generation."""
    task_id: str
    task_text: str
    similar_patterns: List[CodePattern] = field(default_factory=list)
    related_files: Dict[str, str] = field(default_factory=dict)  # path -> content
    style_guide: StyleGuide = field(default_factory=StyleGuide)
    dependencies: List[str] = field(default_factory=list)
    total_tokens: int = 0
    truncated: bool = False
