"""
MCP Server for Code Complexity Analyzer.

This module provides the Model Context Protocol server interface for complexity analysis.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from pathlib import Path

from mcp.server import Server
from mcp.types import Tool, TextContent

from .core.file_analyzer import FileAnalyzer
from .core.directory_analyzer import DirectoryAnalyzer
from .core.threshold_manager import ThresholdManager
from .core.report_generator import ReportGenerator
from .core.refactoring_engine import RefactoringEngine
from .trends.trend_storage import TrendStorage
from .trends.trend_analyzer import TrendAnalyzer
from .config.config_manager import ConfigManager


class ComplexityAnalyzerServer:
    """MCP Server for code complexity analysis."""
    
    def __init__(self):
        """Initialize the MCP server."""
        self.server = Server("code-complexity-analyzer")
        self.config = ConfigManager()
        self.threshold_manager = ThresholdManager()
        self.file_analyzer = FileAnalyzer(self.threshold_manager)
        self.directory_analyzer = DirectoryAnalyzer(self.threshold_manager)
        self.report_generator = ReportGenerator()
        self.refactoring_engine = RefactoringEngine(self.threshold_manager)
        self.trend_storage = TrendStorage()
        self.trend_analyzer = TrendAnalyzer(self.trend_storage)
        
        # Apply config thresholds
        self._apply_config_thresholds()
        
        # Register tools
        self._register_tools()
    
    def _apply_config_thresholds(self):
        """Apply thresholds from configuration."""
        cyclomatic = self.config.get_threshold('cyclomatic')
        cognitive = self.config.get_threshold('cognitive')
        
        self.threshold_manager.set_threshold('cyclomatic', cyclomatic)
        self.threshold_manager.set_threshold('cognitive', cognitive)
    
    def _register_tools(self):
        """Register all MCP tools."""
        
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="analyze_file",
                    description="Analyze complexity metrics for a single code file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "File path to analyze"
                            },
                            "language": {
                                "type": "string",
                                "description": "Programming language (optional, auto-detected if omitted)"
                            },
                            "include_source": {
                                "type": "boolean",
                                "description": "Include source code snippets in results",
                                "default": False
                            }
                        },
                        "required": ["path"]
                    }
                ),
                Tool(
                    name="analyze_directory",
                    description="Analyze complexity metrics for all files in a directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "Directory path to analyze"
                            },
                            "language": {
                                "type": "string",
                                "description": "Filter by language (optional)"
                            },
                            "recursive": {
                                "type": "boolean",
                                "description": "Analyze subdirectories",
                                "default": True
                            },
                            "exclude_patterns": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Glob patterns to exclude"
                            }
                        },
                        "required": ["path"]
                    }
                ),
                Tool(
                    name="set_complexity_threshold",
                    description="Configure complexity thresholds for analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "metric": {
                                "type": "string",
                                "enum": ["cyclomatic", "cognitive"],
                                "description": "Complexity metric type"
                            },
                            "value": {
                                "type": "number",
                                "description": "Threshold value"
                            },
                            "language": {
                                "type": "string",
                                "description": "Language for language-specific thresholds (optional)"
                            }
                        },
                        "required": ["metric", "value"]
                    }
                ),
                Tool(
                    name="get_complexity_report",
                    description="Generate a formatted complexity report",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "format": {
                                "type": "string",
                                "enum": ["json", "html", "markdown"],
                                "description": "Report format"
                            },
                            "path": {
                                "type": "string",
                                "description": "File or directory path to analyze"
                            },
                            "include_suggestions": {
                                "type": "boolean",
                                "description": "Include refactoring suggestions",
                                "default": True
                            }
                        },
                        "required": ["format", "path"]
                    }
                ),
                Tool(
                    name="suggest_refactoring",
                    description="Get refactoring suggestions for a complex function",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file": {
                                "type": "string",
                                "description": "File path"
                            },
                            "function": {
                                "type": "string",
                                "description": "Function name"
                            },
                            "language": {
                                "type": "string",
                                "description": "Programming language (optional)"
                            }
                        },
                        "required": ["file", "function"]
                    }
                ),
                Tool(
                    name="track_complexity_trend",
                    description="Analyze complexity trends over time",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file": {
                                "type": "string",
                                "description": "File path to track"
                            },
                            "days": {
                                "type": "number",
                                "description": "Number of days to analyze",
                                "default": 30
                            },
                            "function": {
                                "type": "string",
                                "description": "Specific function to track (optional)"
                            }
                        },
                        "required": ["file"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
            """Handle tool calls."""
            try:
                if name == "analyze_file":
                    result = await self._handle_analyze_file(arguments)
                elif name == "analyze_directory":
                    result = await self._handle_analyze_directory(arguments)
                elif name == "set_complexity_threshold":
                    result = await self._handle_set_threshold(arguments)
                elif name == "get_complexity_report":
                    result = await self._handle_get_report(arguments)
                elif name == "suggest_refactoring":
                    result = await self._handle_suggest_refactoring(arguments)
                elif name == "track_complexity_trend":
                    result = await self._handle_track_trend(arguments)
                else:
                    result = {"error": f"Unknown tool: {name}"}
                
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            except Exception as e:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "success": False,
                        "error": {
                            "code": "TOOL_ERROR",
                            "message": str(e)
                        }
                    }, indent=2)
                )]
    
    async def _handle_analyze_file(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analyze_file tool call."""
        file_path = arguments['path']
        language = arguments.get('language')
        
        if not Path(file_path).exists():
            return {
                "success": False,
                "error": {
                    "code": "FILE_NOT_FOUND",
                    "message": f"File not found: {file_path}"
                }
            }
        
        try:
            result = self.file_analyzer.analyze_file(file_path, language)
            
            # Store in trend database
            self.trend_storage.store_analysis(file_path, result.functions)
            
            return {
                "success": True,
                "file_path": result.file_path,
                "language": result.language,
                "functions_analyzed": len(result.functions),
                "violations": len(result.violations),
                "functions": [
                    {
                        "name": func.name,
                        "line_number": func.line_number,
                        "cyclomatic_complexity": func.cyclomatic_complexity,
                        "cognitive_complexity": func.cognitive_complexity,
                        "exceeds_threshold": func.exceeds_threshold,
                        "threshold_violations": func.threshold_violations
                    }
                    for func in result.functions
                ]
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "code": "ANALYSIS_ERROR",
                    "message": str(e)
                }
            }
    
    async def _handle_analyze_directory(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle analyze_directory tool call."""
        dir_path = arguments['path']
        recursive = arguments.get('recursive', True)
        language = arguments.get('language')
        exclude_patterns = arguments.get('exclude_patterns', [])
        
        # Add config exclude patterns
        exclude_patterns.extend(self.config.get_exclude_patterns())
        
        if not Path(dir_path).exists():
            return {
                "success": False,
                "error": {
                    "code": "DIRECTORY_NOT_FOUND",
                    "message": f"Directory not found: {dir_path}"
                }
            }
        
        try:
            result = self.directory_analyzer.analyze_directory(
                dir_path,
                recursive=recursive,
                language_filter=language,
                exclude_patterns=exclude_patterns
            )
            
            return {
                "success": True,
                "directory": dir_path,
                "files_analyzed": result.files_analyzed,
                "functions_analyzed": result.functions_analyzed,
                "average_cyclomatic": result.average_cyclomatic,
                "average_cognitive": result.average_cognitive,
                "max_cyclomatic": result.max_cyclomatic,
                "max_cognitive": result.max_cognitive,
                "violations": len(result.violations),
                "summary": result.summary_statistics
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "code": "ANALYSIS_ERROR",
                    "message": str(e)
                }
            }
    
    async def _handle_set_threshold(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle set_complexity_threshold tool call."""
        metric = arguments['metric']
        value = arguments['value']
        language = arguments.get('language')
        
        if value <= 0:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_THRESHOLD",
                    "message": "Threshold value must be positive"
                }
            }
        
        self.threshold_manager.set_threshold(metric, value, language)
        
        return {
            "success": True,
            "metric": metric,
            "value": value,
            "language": language,
            "message": f"Threshold set: {metric} = {value}" + (f" for {language}" if language else "")
        }
    
    async def _handle_get_report(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get_complexity_report tool call."""
        format_type = arguments['format']
        path = arguments['path']
        include_suggestions = arguments.get('include_suggestions', True)
        
        path_obj = Path(path)
        
        # Analyze the path
        if path_obj.is_file():
            result = self.file_analyzer.analyze_file(path)
        elif path_obj.is_dir():
            result = self.directory_analyzer.analyze_directory(path)
        else:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_PATH",
                    "message": f"Path not found: {path}"
                }
            }
        
        # Generate suggestions if requested
        suggestions = []
        if include_suggestions:
            for func in result.violations:
                suggestion = self.refactoring_engine.generate_suggestions(func)
                if suggestion:
                    suggestions.append(suggestion.to_dict())
        
        # Generate report
        if format_type == 'json':
            report = self.report_generator.generate_json(result, suggestions)
        elif format_type == 'html':
            report = self.report_generator.generate_html(result, suggestions)
        elif format_type == 'markdown':
            report = self.report_generator.generate_markdown(result, suggestions)
        else:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_FORMAT",
                    "message": f"Unknown format: {format_type}"
                }
            }
        
        return {
            "success": True,
            "format": format_type,
            "report": report
        }
    
    async def _handle_suggest_refactoring(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle suggest_refactoring tool call."""
        file_path = arguments['file']
        function_name = arguments['function']
        language = arguments.get('language')
        
        # Analyze the file
        result = self.file_analyzer.analyze_file(file_path, language)
        
        # Find the function
        target_func = None
        for func in result.functions:
            if func.name == function_name:
                target_func = func
                break
        
        if not target_func:
            return {
                "success": False,
                "error": {
                    "code": "FUNCTION_NOT_FOUND",
                    "message": f"Function '{function_name}' not found in {file_path}"
                }
            }
        
        # Generate suggestions
        suggestion = self.refactoring_engine.generate_suggestions(target_func)
        
        if not suggestion:
            return {
                "success": True,
                "message": "No refactoring suggestions needed - function is within thresholds"
            }
        
        return {
            "success": True,
            "suggestion": suggestion.to_dict()
        }
    
    async def _handle_track_trend(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle track_complexity_trend tool call."""
        file_path = arguments['file']
        days = arguments.get('days', 30)
        function_name = arguments.get('function')
        
        # Analyze current state and store
        result = self.file_analyzer.analyze_file(file_path)
        self.trend_storage.store_analysis(file_path, result.functions)
        
        # Get trend analysis
        trend = self.trend_analyzer.analyze_trend(file_path, function_name, days)
        
        return {
            "success": True,
            "trend": trend.to_dict()
        }
    
    async def run(self):
        """Run the MCP server."""
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """Main entry point."""
    server = ComplexityAnalyzerServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
