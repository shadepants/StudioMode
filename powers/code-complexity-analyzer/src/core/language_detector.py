"""Language detection system for code files.

Validates: Requirements 7.1-7.8 - Multi-language support
"""

from pathlib import Path
from typing import Optional, List
import re


class LanguageDetector:
    """Detects programming language from file extensions and content.
    
    Supports: Python, JavaScript, TypeScript, Java, C#, Go
    """
    
    # File extension to language mapping
    EXTENSION_MAP = {
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".java": "java",
        ".cs": "csharp",
        ".go": "go",
    }
    
    # Content-based detection patterns (fallback)
    CONTENT_PATTERNS = {
        "python": [
            re.compile(r"^import\s+\w+", re.MULTILINE),
            re.compile(r"^from\s+\w+\s+import", re.MULTILINE),
            re.compile(r"^def\s+\w+\s*\(", re.MULTILINE),
            re.compile(r"^class\s+\w+\s*:", re.MULTILINE),
        ],
        "javascript": [
            re.compile(r"^const\s+\w+\s*=", re.MULTILINE),
            re.compile(r"^let\s+\w+\s*=", re.MULTILINE),
            re.compile(r"^function\s+\w+\s*\(", re.MULTILINE),
            re.compile(r"^import\s+.*\s+from\s+['\"]", re.MULTILINE),
        ],
        "typescript": [
            re.compile(r"^interface\s+\w+", re.MULTILINE),
            re.compile(r"^type\s+\w+\s*=", re.MULTILINE),
            re.compile(r":\s*\w+\s*=", re.MULTILINE),  # Type annotations
        ],
        "java": [
            re.compile(r"^public\s+class\s+\w+", re.MULTILINE),
            re.compile(r"^package\s+[\w.]+;", re.MULTILINE),
            re.compile(r"^import\s+[\w.]+;", re.MULTILINE),
        ],
        "csharp": [
            re.compile(r"^using\s+[\w.]+;", re.MULTILINE),
            re.compile(r"^namespace\s+[\w.]+", re.MULTILINE),
            re.compile(r"^public\s+class\s+\w+", re.MULTILINE),
        ],
        "go": [
            re.compile(r"^package\s+\w+", re.MULTILINE),
            re.compile(r"^import\s+\(", re.MULTILINE),
            re.compile(r"^func\s+\w+\s*\(", re.MULTILINE),
        ],
    }
    
    @classmethod
    def get_supported_languages(cls) -> List[str]:
        """Return list of all supported languages.
        
        Returns:
            List of language identifiers
        """
        return sorted(set(cls.EXTENSION_MAP.values()))
    
    @classmethod
    def detect_from_extension(cls, file_path: str) -> Optional[str]:
        """Detect language from file extension.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Language identifier or None if not recognized
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        return cls.EXTENSION_MAP.get(extension)
    
    @classmethod
    def detect_from_content(cls, content: str) -> Optional[str]:
        """Detect language from file content using pattern matching.
        
        This is a fallback method when extension-based detection fails.
        
        Args:
            content: File content as string
            
        Returns:
            Language identifier or None if not recognized
        """
        if not content or not content.strip():
            return None
        
        # Score each language based on pattern matches
        scores = {lang: 0 for lang in cls.CONTENT_PATTERNS}
        
        for language, patterns in cls.CONTENT_PATTERNS.items():
            for pattern in patterns:
                if pattern.search(content):
                    scores[language] += 1
        
        # Return language with highest score (if any matches found)
        max_score = max(scores.values())
        if max_score > 0:
            return max(scores.items(), key=lambda x: x[1])[0]
        
        return None
    
    @classmethod
    def detect(cls, file_path: str, content: Optional[str] = None) -> str:
        """Detect language from file path and optionally content.
        
        First tries extension-based detection, then falls back to content analysis.
        
        Args:
            file_path: Path to the file
            content: Optional file content for fallback detection
            
        Returns:
            Language identifier
            
        Raises:
            ValueError: If language cannot be detected or is unsupported
        """
        # Try extension-based detection first
        language = cls.detect_from_extension(file_path)
        
        # Fall back to content-based detection if available
        if language is None and content is not None:
            language = cls.detect_from_content(content)
        
        # Raise error if still not detected
        if language is None:
            supported = ", ".join(cls.get_supported_languages())
            raise ValueError(
                f"Could not detect language for file: {file_path}. "
                f"Supported languages: {supported}"
            )
        
        return language
    
    @classmethod
    def is_supported(cls, language: str) -> bool:
        """Check if a language is supported.
        
        Args:
            language: Language identifier
            
        Returns:
            True if language is supported, False otherwise
        """
        return language.lower() in cls.get_supported_languages()
    
    @classmethod
    def validate_language(cls, language: str) -> str:
        """Validate and normalize a language identifier.
        
        Args:
            language: Language identifier to validate
            
        Returns:
            Normalized language identifier
            
        Raises:
            ValueError: If language is not supported
        """
        normalized = language.lower()
        if not cls.is_supported(normalized):
            supported = ", ".join(cls.get_supported_languages())
            raise ValueError(
                f"Unsupported language: {language}. "
                f"Supported languages: {supported}"
            )
        return normalized
