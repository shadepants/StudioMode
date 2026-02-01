"""
Generation Result Models
========================
Data models for code generation results.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from .generation_context import GenerationContext


@dataclass
class GenerationResult:
    """Result of code generation operation."""
    task_id: str
    files: Dict[str, str]  # path -> content mapping
    explanation: str
    imports: List[str] = field(default_factory=list)
    revision_number: int = 0
    context_used: Optional[GenerationContext] = None
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class RevisionEntry:
    """Single revision in the refinement history."""
    revision_number: int
    code: Dict[str, str]  # path -> content
    feedback: Optional[str]
    timestamp: float
    approved: bool = False


@dataclass
class RefinementResult:
    """Result of iterative refinement process."""
    final_code: GenerationResult
    iterations: int
    critic_approved: bool
    escalated: bool
    revision_history: List[RevisionEntry] = field(default_factory=list)
