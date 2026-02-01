"""
Context Gatherer for Engineer Service
======================================
Gathers relevant context from vector memory and existing codebase
for context-aware code generation.
"""

import asyncio
import logging
import sys
import os
import time
import re
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

# Handle imports for both relative and absolute contexts
try:
    from ..models.generation_context import GenerationContext, CodePattern, StyleGuide
    from ..lib.memory_client import AsyncMemoryClient
    from ..services.vector_store import VectorStore
    from ..config.settings import (
        CONTEXT_MAX_TOKENS,
        VECTOR_SIMILARITY_THRESHOLD,
        VECTOR_SEARCH_LIMIT,
        MAX_RELATED_FILES,
        DB_URI,
        WORKSPACE_DIR
    )
except (ImportError, ValueError):
    # Fallback for when imported from .core context
    from models.generation_context import GenerationContext, CodePattern, StyleGuide
    from lib.memory_client import AsyncMemoryClient
    from services.vector_store import VectorStore
    from config.settings import (
        CONTEXT_MAX_TOKENS,
        VECTOR_SIMILARITY_THRESHOLD,
        VECTOR_SEARCH_LIMIT,
        MAX_RELATED_FILES,
        DB_URI,
        WORKSPACE_DIR
    )

logger = logging.getLogger(__name__)


class ContextGatherer:
    """
    Gathers comprehensive context for code generation tasks.
    
    This class is responsible for:
    - Querying vector store for similar code patterns
    - Parsing and retrieving referenced files
    - Analyzing existing code style conventions
    - Ranking and truncating context to fit token budget
    
    All operations are async and include timeout handling.
    """
    
    def __init__(
        self,
        memory_client: Optional[AsyncMemoryClient] = None,
        vector_store: Optional[VectorStore] = None,
        max_tokens: int = CONTEXT_MAX_TOKENS
    ):
        """
        Initialize the ContextGatherer.
        
        Args:
            memory_client: AsyncMemoryClient instance for Memory Server communication.
                          If None, creates a new instance.
            vector_store: Vector store instance for semantic search.
                         If None, will be initialized from DB_URI.
            max_tokens: Maximum tokens allowed for context (default from settings).
        """
        self.memory_client = memory_client or AsyncMemoryClient()
        self.vector_store = vector_store or VectorStore(DB_URI)
        self.max_tokens = max_tokens
        
        logger.debug(
            "ContextGatherer initialized",
            extra={
                "max_tokens": max_tokens,
                "has_vector_store": vector_store is not None
            }
        )
    
    async def _query_similar_patterns(
        self,
        query_text: str,
        limit: int = VECTOR_SEARCH_LIMIT,
        similarity_threshold: float = VECTOR_SIMILARITY_THRESHOLD,
        timeout: float = 5.0
    ) -> List[CodePattern]:
        """
        Query vector store for similar code patterns.
        
        This method searches the vector store for code patterns similar to the
        query text, filters by similarity threshold, and returns the top results.
        
        Args:
            query_text: Text to search for (typically task description)
            limit: Maximum number of results to return (default from settings)
            similarity_threshold: Minimum similarity score (0.0-1.0, default from settings)
            timeout: Maximum time to wait for query (seconds)
        
        Returns:
            List of CodePattern objects with similarity scores
        
        Raises:
            asyncio.TimeoutError: If query exceeds timeout
        """
        start_time = time.time()
        
        logger.debug(
            "Querying vector store for similar patterns",
            extra={
                "query_length": len(query_text),
                "limit": limit,
                "threshold": similarity_threshold
            }
        )
        
        try:
            # Run synchronous vector store search in executor to avoid blocking
            loop = asyncio.get_event_loop()
            results = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: self.vector_store.search(
                        query_text,
                        limit=limit,
                        filter_type="semantic"  # Filter for code/semantic entries
                    )
                ),
                timeout=timeout
            )
            
            # Convert results to CodePattern objects and filter by threshold
            patterns = []
            for result in results:
                # Calculate similarity score from distance
                # LanceDB returns _distance (lower is better), convert to similarity (higher is better)
                distance = result.get('_distance', 1.0)
                similarity = 1.0 - distance
                
                # Apply similarity threshold filter
                if similarity >= similarity_threshold:
                    # Parse metadata if it's a JSON string
                    metadata = result.get('metadata', {})
                    if isinstance(metadata, str):
                        try:
                            import json
                            metadata = json.loads(metadata)
                        except:
                            metadata = {}
                    
                    pattern = CodePattern(
                        content=result.get('text', ''),
                        file_path=metadata.get('file_path', 'unknown'),
                        similarity_score=similarity,
                        metadata=metadata
                    )
                    patterns.append(pattern)
            
            query_time = time.time() - start_time
            
            logger.info(
                "Vector store query completed",
                extra={
                    "results_found": len(results),
                    "patterns_after_filter": len(patterns),
                    "query_time_ms": int(query_time * 1000),
                    "threshold": similarity_threshold
                }
            )
            
            return patterns
            
        except asyncio.TimeoutError:
            logger.error(
                "Vector store query timeout",
                extra={
                    "timeout": timeout,
                    "query_length": len(query_text)
                }
            )
            raise
        except Exception as e:
            logger.exception(
                "Vector store query failed",
                extra={
                    "error": str(e),
                    "query_length": len(query_text)
                }
            )
            # Return empty list on error to allow graceful degradation
            return []
    
    async def _parse_file_references(
        self,
        task_text: str,
        limit: int = MAX_RELATED_FILES
    ) -> Dict[str, str]:
        """
        Parse and retrieve file references from task description.
        
        This method extracts file paths from the task text using regex patterns,
        validates they are within workspace boundaries, and reads their contents.
        
        Supported path formats:
        - Relative paths: src/main.py, ./lib/utils.py
        - Absolute paths: /workspace/src/main.py
        - With/without extensions: main.py, main
        - Quoted paths: "src/main.py", 'lib/utils.py'
        
        Args:
            task_text: Task description text to parse for file references
            limit: Maximum number of files to retrieve (default from settings)
        
        Returns:
            Dictionary mapping file path to file content
        
        Raises:
            None - handles errors gracefully and logs them
        """
        start_time = time.time()
        
        logger.debug(
            "Parsing file references from task text",
            extra={
                "text_length": len(task_text),
                "limit": limit
            }
        )
        
        # Regex patterns to match file paths
        patterns = [
            # Quoted paths: "path/to/file.py" or 'path/to/file.py'
            r'["\']([a-zA-Z0-9_\-./\\]+\.[a-zA-Z0-9]+)["\']',
            # Unquoted paths with extensions: path/to/file.py
            r'\b([a-zA-Z0-9_\-./\\]+\.[a-zA-Z0-9]+)\b',
            # Python module paths: module.submodule
            r'\b([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+)\b',
        ]
        
        # Extract all potential file paths
        potential_paths = set()
        for pattern in patterns:
            matches = re.findall(pattern, task_text)
            potential_paths.update(matches)
        
        logger.debug(
            "Found potential file references",
            extra={"count": len(potential_paths)}
        )
        
        # Validate and read files
        file_contents = {}
        workspace_path = Path(WORKSPACE_DIR).resolve()
        
        for path_str in potential_paths:
            if len(file_contents) >= limit:
                logger.debug(
                    "Reached file limit",
                    extra={"limit": limit}
                )
                break
            
            try:
                # Convert module path to file path (e.g., module.submodule -> module/submodule.py)
                if '/' not in path_str and '\\' not in path_str and '.' in path_str:
                    # Might be a Python module path
                    potential_file = path_str.replace('.', '/') + '.py'
                else:
                    potential_file = path_str
                
                # Try multiple base paths
                base_paths = [
                    Path.cwd(),  # Current directory
                    workspace_path,  # Workspace directory
                    Path.cwd() / '.core',  # .core directory
                ]
                
                file_path = None
                for base in base_paths:
                    candidate = (base / potential_file).resolve()
                    if candidate.exists() and candidate.is_file():
                        file_path = candidate
                        break
                
                if not file_path:
                    logger.debug(
                        "File not found",
                        extra={"path": path_str}
                    )
                    continue
                
                # Validate path is within allowed boundaries
                # Allow workspace, .core, and current directory
                allowed_bases = [workspace_path, Path.cwd().resolve(), (Path.cwd() / '.core').resolve()]
                is_within_bounds = any(
                    str(file_path).startswith(str(base)) for base in allowed_bases
                )
                
                if not is_within_bounds:
                    logger.warning(
                        "File path outside workspace boundaries",
                        extra={
                            "path": str(file_path),
                            "workspace": str(workspace_path)
                        }
                    )
                    continue
                
                # Read file content
                read_start = time.time()
                try:
                    content = file_path.read_text(encoding='utf-8')
                    file_contents[str(file_path.relative_to(Path.cwd()))] = content
                    
                    read_time = time.time() - read_start
                    logger.info(
                        "File read successfully",
                        extra={
                            "path": str(file_path.relative_to(Path.cwd())),
                            "size_bytes": len(content),
                            "read_time_ms": int(read_time * 1000)
                        }
                    )
                except UnicodeDecodeError:
                    logger.warning(
                        "File encoding error, skipping",
                        extra={"path": str(file_path)}
                    )
                except Exception as e:
                    logger.error(
                        "Error reading file",
                        extra={
                            "path": str(file_path),
                            "error": str(e)
                        }
                    )
                    
            except Exception as e:
                logger.error(
                    "Error processing file reference",
                    extra={
                        "path": path_str,
                        "error": str(e)
                    }
                )
        
        total_time = time.time() - start_time
        logger.info(
            "File reference parsing completed",
            extra={
                "files_found": len(file_contents),
                "total_time_ms": int(total_time * 1000)
            }
        )
        
        return file_contents
    
    async def _analyze_code_style(
        self,
        sample_files: Optional[List[str]] = None,
        min_files: int = 3
    ) -> StyleGuide:
        """
        Analyze code style from existing Python files in the codebase.
        
        This method examines existing Python files to detect:
        - Indentation style (spaces vs tabs, width)
        - Naming conventions (snake_case, camelCase, PascalCase)
        - Docstring style (Google, NumPy, reStructuredText)
        - Quote style (single vs double)
        - Max line length
        
        Args:
            sample_files: Optional list of file paths to analyze. If None, searches for Python files.
            min_files: Minimum number of files to analyze for reliable results (default: 3)
        
        Returns:
            StyleGuide object with detected conventions
        
        Raises:
            None - returns default style guide if analysis fails
        """
        start_time = time.time()
        
        logger.debug(
            "Analyzing code style",
            extra={
                "sample_files": len(sample_files) if sample_files else 0,
                "min_files": min_files
            }
        )
        
        try:
            # Find Python files to analyze if not provided
            if not sample_files:
                sample_files = []
                search_dirs = [
                    Path.cwd() / '.core',
                    Path.cwd() / 'tests',
                    Path(WORKSPACE_DIR)
                ]
                
                for search_dir in search_dirs:
                    if search_dir.exists():
                        # Find Python files (limit to avoid excessive analysis)
                        py_files = list(search_dir.rglob('*.py'))[:min_files]
                        sample_files.extend([str(f) for f in py_files])
                        if len(sample_files) >= min_files:
                            break
            
            if not sample_files:
                logger.warning("No Python files found for style analysis, using defaults")
                return StyleGuide()
            
            # Analyze each file
            indentation_votes = []
            naming_votes = []
            docstring_votes = []
            quote_votes = []
            max_line_lengths = []
            
            for file_path in sample_files[:min_files]:
                try:
                    path = Path(file_path)
                    if not path.exists():
                        continue
                    
                    content = path.read_text(encoding='utf-8')
                    lines = content.split('\n')
                    
                    # Analyze indentation
                    indented_lines = [line for line in lines if line and line[0] in ' \t']
                    if indented_lines:
                        # Check if tabs or spaces
                        has_tabs = any(line[0] == '\t' for line in indented_lines)
                        has_spaces = any(line[0] == ' ' for line in indented_lines)
                        
                        if has_tabs and not has_spaces:
                            indentation_votes.append(('tabs', 1))
                        elif has_spaces:
                            # Detect space width (most common leading space count)
                            space_counts = []
                            for line in indented_lines:
                                if line[0] == ' ':
                                    count = len(line) - len(line.lstrip(' '))
                                    if count > 0:
                                        space_counts.append(count)
                            
                            if space_counts:
                                # Find most common indentation width
                                from collections import Counter
                                common_widths = Counter(space_counts).most_common(3)
                                # Look for multiples of 2, 4, or 8
                                for width, _ in common_widths:
                                    if width in [2, 4, 8]:
                                        indentation_votes.append(('spaces', width))
                                        break
                                else:
                                    # Default to 4 if no clear pattern
                                    indentation_votes.append(('spaces', 4))
                    
                    # Analyze naming conventions
                    # Look for function and variable names
                    import re
                    func_pattern = r'def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
                    class_pattern = r'class\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[\(:]'
                    var_pattern = r'^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*='
                    
                    functions = re.findall(func_pattern, content)
                    classes = re.findall(class_pattern, content)
                    
                    # Count naming styles
                    snake_case_count = sum(1 for name in functions if '_' in name and name.islower())
                    camel_case_count = sum(1 for name in functions if name[0].islower() and any(c.isupper() for c in name))
                    pascal_case_count = sum(1 for name in classes if name[0].isupper())
                    
                    if snake_case_count > camel_case_count:
                        naming_votes.append('snake_case')
                    elif camel_case_count > 0:
                        naming_votes.append('camelCase')
                    
                    # Analyze docstring style
                    docstring_pattern = r'"""(.*?)"""'
                    docstrings = re.findall(docstring_pattern, content, re.DOTALL)
                    
                    for docstring in docstrings:
                        if 'Args:' in docstring or 'Returns:' in docstring:
                            docstring_votes.append('google')
                        elif 'Parameters' in docstring or '----------' in docstring:
                            docstring_votes.append('numpy')
                        elif ':param' in docstring or ':return' in docstring:
                            docstring_votes.append('restructuredtext')
                    
                    # Analyze quote style
                    single_quotes = content.count("'")
                    double_quotes = content.count('"')
                    # Exclude docstrings (triple quotes)
                    double_quotes -= content.count('"""') * 3
                    
                    if double_quotes > single_quotes:
                        quote_votes.append('double')
                    elif single_quotes > double_quotes:
                        quote_votes.append('single')
                    
                    # Analyze max line length
                    line_lengths = [len(line) for line in lines]
                    if line_lengths:
                        max_line_lengths.append(max(line_lengths))
                
                except Exception as e:
                    logger.debug(
                        "Error analyzing file",
                        extra={
                            "file": file_path,
                            "error": str(e)
                        }
                    )
                    continue
            
            # Aggregate results
            style_guide = StyleGuide()
            
            # Determine indentation
            if indentation_votes:
                from collections import Counter
                indent_type_votes = [v[0] for v in indentation_votes]
                most_common_type = Counter(indent_type_votes).most_common(1)[0][0]
                
                if most_common_type == 'spaces':
                    space_widths = [v[1] for v in indentation_votes if v[0] == 'spaces']
                    if space_widths:
                        most_common_width = Counter(space_widths).most_common(1)[0][0]
                        style_guide.indentation_type = 'spaces'
                        style_guide.indentation = ' ' * most_common_width
                else:
                    style_guide.indentation_type = 'tabs'
                    style_guide.indentation = '\t'
            
            # Determine naming convention
            if naming_votes:
                from collections import Counter
                most_common_naming = Counter(naming_votes).most_common(1)[0][0]
                style_guide.naming_convention = most_common_naming
            
            # Determine docstring style
            if docstring_votes:
                from collections import Counter
                most_common_docstring = Counter(docstring_votes).most_common(1)[0][0]
                style_guide.docstring_style = most_common_docstring
            
            # Determine quote style
            if quote_votes:
                from collections import Counter
                most_common_quote = Counter(quote_votes).most_common(1)[0][0]
                style_guide.quote_style = most_common_quote
            
            # Determine max line length (use 95th percentile to avoid outliers)
            if max_line_lengths:
                sorted_lengths = sorted(max_line_lengths)
                percentile_95 = sorted_lengths[int(len(sorted_lengths) * 0.95)]
                # Round to nearest 10
                style_guide.max_line_length = (percentile_95 // 10) * 10
            
            analysis_time = time.time() - start_time
            logger.info(
                "Code style analysis completed",
                extra={
                    "files_analyzed": len(sample_files),
                    "indentation": style_guide.indentation_type,
                    "naming": style_guide.naming_convention,
                    "docstring": style_guide.docstring_style,
                    "analysis_time_ms": int(analysis_time * 1000)
                }
            )
            
            return style_guide
            
        except Exception as e:
            logger.exception(
                "Code style analysis failed",
                extra={"error": str(e)}
            )
            # Return default style guide on error
            return StyleGuide()
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        
        Uses a simple heuristic: ~4 characters per token for English text.
        This is a rough approximation but sufficient for context budgeting.
        
        Args:
            text: Text to estimate tokens for
        
        Returns:
            Estimated token count
        """
        # Simple heuristic: average 4 characters per token
        # This is conservative and works reasonably well for code
        return len(text) // 4
    
    async def _rank_context(
        self,
        context: GenerationContext,
        max_tokens: int
    ) -> GenerationContext:
        """
        Rank context items by relevance and truncate to fit token budget.
        
        Ranking priority:
        1. Task-mentioned files (related_files) - highest priority
        2. Similar code patterns from vector search - medium priority
        3. Style guide - low token cost, always included
        
        Args:
            context: GenerationContext with all gathered information
            max_tokens: Maximum tokens allowed for context
        
        Returns:
            GenerationContext with ranked and truncated content
        """
        start_time = time.time()
        
        logger.debug(
            "Ranking and truncating context",
            extra={
                "max_tokens": max_tokens,
                "similar_patterns": len(context.similar_patterns),
                "related_files": len(context.related_files)
            }
        )
        
        # Calculate token costs for each context component
        ranked_items: List[Tuple[str, Any, int, float]] = []  # (type, content, tokens, priority)
        
        # 1. Task-mentioned files (highest priority: 1.0)
        for file_path, file_content in context.related_files.items():
            tokens = self._estimate_tokens(file_content)
            ranked_items.append(('file', (file_path, file_content), tokens, 1.0))
        
        # 2. Similar patterns (priority based on similarity score: 0.5-0.9)
        for pattern in context.similar_patterns:
            tokens = self._estimate_tokens(pattern.content)
            # Priority is 0.5 + (similarity_score * 0.4) to keep it below files
            priority = 0.5 + (pattern.similarity_score * 0.4)
            ranked_items.append(('pattern', pattern, tokens, priority))
        
        # 3. Style guide (low cost, always included)
        style_text = f"Indentation: {context.style_guide.indentation_type}, Naming: {context.style_guide.naming_convention}"
        style_tokens = self._estimate_tokens(style_text)
        ranked_items.append(('style', context.style_guide, style_tokens, 0.3))
        
        # Sort by priority (highest first)
        ranked_items.sort(key=lambda x: x[3], reverse=True)
        
        # Allocate tokens within budget
        total_tokens = 0
        selected_files = {}
        selected_patterns = []
        truncated = False
        
        for item_type, content, tokens, priority in ranked_items:
            if total_tokens + tokens <= max_tokens:
                total_tokens += tokens
                
                if item_type == 'file':
                    file_path, file_content = content
                    selected_files[file_path] = file_content
                elif item_type == 'pattern':
                    selected_patterns.append(content)
                # Style guide is always included (handled separately)
            else:
                truncated = True
                logger.debug(
                    "Context item truncated",
                    extra={
                        "type": item_type,
                        "tokens": tokens,
                        "priority": priority,
                        "budget_remaining": max_tokens - total_tokens
                    }
                )
        
        # Update context with selected items
        context.related_files = selected_files
        context.similar_patterns = selected_patterns
        context.total_tokens = total_tokens
        context.truncated = truncated
        
        ranking_time = time.time() - start_time
        logger.info(
            "Context ranking completed",
            extra={
                "total_tokens": total_tokens,
                "max_tokens": max_tokens,
                "files_kept": len(selected_files),
                "patterns_kept": len(selected_patterns),
                "truncated": truncated,
                "ranking_time_ms": int(ranking_time * 1000)
            }
        )
        
        return context
    
    async def gather_context(
        self,
        task: Dict[str, Any],
        max_context_tokens: Optional[int] = None
    ) -> GenerationContext:
        """
        Gather all relevant context for code generation.
        
        This method orchestrates the context gathering process:
        1. Query vector store for similar patterns
        2. Parse and retrieve referenced files
        3. Analyze code style from existing files
        4. Rank and truncate context to fit token budget
        
        Args:
            task: Task dictionary containing id, text, and metadata
            max_context_tokens: Override default max tokens if provided
        
        Returns:
            GenerationContext with all gathered information
        
        Raises:
            asyncio.TimeoutError: If context gathering exceeds timeout
            Exception: For other errors during context gathering
        """
        max_tokens = max_context_tokens or self.max_tokens
        task_id = task.get("id", "unknown")
        task_text = task.get("text", "")
        
        logger.info(
            "Starting context gathering",
            extra={
                "task_id": task_id,
                "max_tokens": max_tokens,
                "task_text_length": len(task_text)
            }
        )
        
        # Initialize context object
        context = GenerationContext(
            task_id=task_id,
            task_text=task_text
        )
        
        try:
            # Gather context components in parallel for efficiency
            # Query vector store for similar patterns, parse file references, and analyze style concurrently
            similar_patterns_task = self._query_similar_patterns(task_text)
            file_references_task = self._parse_file_references(task_text)
            style_analysis_task = self._analyze_code_style()
            
            # Wait for all to complete
            similar_patterns, related_files, style_guide = await asyncio.gather(
                similar_patterns_task,
                file_references_task,
                style_analysis_task,
                return_exceptions=False
            )
            
            context.similar_patterns = similar_patterns
            context.related_files = related_files
            context.style_guide = style_guide
            
            # Rank and truncate context to fit token budget
            context = await self._rank_context(context, max_tokens)
            
            logger.info(
                "Context gathering completed",
                extra={
                    "task_id": task_id,
                    "similar_patterns_count": len(context.similar_patterns),
                    "related_files_count": len(context.related_files),
                    "style_guide": f"{context.style_guide.indentation_type}/{context.style_guide.naming_convention}",
                    "total_tokens": context.total_tokens,
                    "truncated": context.truncated
                }
            )
            
            return context
            
        except asyncio.TimeoutError:
            logger.error(
                "Context gathering timeout",
                extra={"task_id": task_id}
            )
            raise
        except Exception as e:
            logger.exception(
                "Context gathering failed",
                extra={
                    "task_id": task_id,
                    "error": str(e)
                }
            )
            raise
