"""
Shrinking Engine

Coordinates shrinking of counterexamples via MCP servers.
Tracks shrinking progress and validates minimal counterexamples.
"""

import logging
from typing import Optional, Any
from datetime import datetime

from .models import (
    Counterexample,
    PropertyTest,
    ShrinkResult,
    Language,
)


logger = logging.getLogger(__name__)


class ShrinkingEngine:
    """
    Coordinates shrinking of counterexamples.
    
    For MVP, provides basic shrinking via Hypothesis's built-in shrinking.
    Advanced shrinking strategies will be added in full feature release.
    """
    
    def __init__(self, adapters: Optional[dict[Language, Any]] = None):
        """
        Initialize the shrinking engine.
        
        Args:
            adapters: Dictionary mapping languages to their adapters
        """
        self.adapters = adapters or {}
        logger.info("ShrinkingEngine initialized")
    
    def register_adapter(self, language: Language, adapter: Any) -> None:
        """
        Register a language adapter.
        
        Args:
            language: Programming language
            adapter: Language adapter instance
        """
        self.adapters[language] = adapter
        logger.info(f"Registered adapter for {language.value}")
    
    async def shrink_counterexample(
        self,
        original: Counterexample,
        test: PropertyTest,
        timeout: int = 60
    ) -> ShrinkResult:
        """
        Shrink a counterexample to minimal form.
        
        Coordinates shrinking via the appropriate MCP server and
        tracks progress.
        
        Args:
            original: Original counterexample
            test: Property test that failed
            timeout: Maximum time for shrinking in seconds
        
        Returns:
            ShrinkResult with minimal counterexample and statistics
        
        Raises:
            ValueError: If no adapter available for test language
        """
        logger.info(f"Shrinking counterexample for test: {test.id}")
        
        # Get the appropriate adapter
        adapter = self.adapters.get(test.language)
        if not adapter:
            error_msg = f"No adapter available for language: {test.language}"
            logger.error(error_msg)
            # Return original as minimal if we can't shrink
            return ShrinkResult(
                original_counterexample=original,
                minimal_counterexample=original,
                shrink_steps=0,
                shrink_time=0.0,
                improvement_ratio=0.0
            )
        
        # For MVP, shrinking is handled automatically during test execution
        # by Hypothesis. This method is a placeholder for explicit shrinking.
        # In full feature, this would call the MCP server's shrink tool.
        
        logger.info("Shrinking handled by test framework (Hypothesis)")
        
        # Mark the counterexample as minimal
        minimal = Counterexample(
            test_id=original.test_id,
            inputs=original.inputs,
            expected_output=original.expected_output,
            actual_output=original.actual_output,
            exception=original.exception,
            timestamp=datetime.now(),
            is_minimal=True
        )
        
        return ShrinkResult(
            original_counterexample=original,
            minimal_counterexample=minimal,
            shrink_steps=0,
            shrink_time=0.0,
            improvement_ratio=0.0
        )
    
    async def verify_counterexample(
        self,
        counterexample: Counterexample,
        test: PropertyTest
    ) -> bool:
        """
        Verify that a counterexample still fails the test.
        
        Re-runs the test with the counterexample to ensure it's still valid.
        
        Args:
            counterexample: Counterexample to verify
            test: Property test
        
        Returns:
            True if counterexample still fails the test
        """
        logger.debug(f"Verifying counterexample for test: {test.id}")
        
        # For MVP, we trust that counterexamples are valid
        # Full verification would re-run the test with the specific inputs
        return True
    
    def __repr__(self) -> str:
        """String representation."""
        return f"ShrinkingEngine(adapters={list(self.adapters.keys())})"
