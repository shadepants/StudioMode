#!/usr/bin/env python3
"""
Python Type Analyzer

Extracts type information from Python source code using AST parsing.
Analyzes function signatures, type annotations, and returns structured JSON.
"""

import ast
import json
import sys
from typing import Any, Dict, List, Optional, Union


class TypeAnnotationExtractor(ast.NodeVisitor):
    """
    AST visitor that extracts type annotations from Python code.
    """

    def __init__(self):
        self.functions: List[Dict[str, Any]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Extract function signature information."""
        function_info = {
            "name": node.name,
            "parameters": [],
            "return_type": self._extract_type_annotation(node.returns),
            "source_location": {
                "line_number": node.lineno,
                "column_number": node.col_offset,
            },
        }

        # Extract parameter information
        for arg in node.args.args:
            param_info = {
                "name": arg.arg,
                "type_annotation": self._extract_type_annotation(arg.annotation),
                "default_value": None,
            }
            function_info["parameters"].append(param_info)

        # Handle default values
        defaults = node.args.defaults
        if defaults:
            # Defaults are aligned to the end of the parameter list
            num_params = len(function_info["parameters"])
            num_defaults = len(defaults)
            start_idx = num_params - num_defaults

            for i, default in enumerate(defaults):
                param_idx = start_idx + i
                function_info["parameters"][param_idx]["default_value"] = self._extract_default_value(default)

        self.functions.append(function_info)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Extract async function signature information."""
        # Treat async functions the same as regular functions for type analysis
        self.visit_FunctionDef(node)  # type: ignore

    def _extract_type_annotation(self, annotation: Optional[ast.expr]) -> Dict[str, Any]:
        """
        Extract type annotation information from an AST node.

        Returns a structured representation matching the TypeAnnotation model.
        """
        if annotation is None:
            return {
                "base_type": "Any",
                "generic_args": [],
                "is_optional": False,
                "is_union": False,
                "union_types": [],
                "custom_type": None,
            }

        # Handle Name nodes (simple types like int, str, etc.)
        if isinstance(annotation, ast.Name):
            return {
                "base_type": annotation.id,
                "generic_args": [],
                "is_optional": False,
                "is_union": False,
                "union_types": [],
                "custom_type": None if annotation.id in self._builtin_types() else annotation.id,
            }

        # Handle Constant nodes (for None, True, False, etc.)
        if isinstance(annotation, ast.Constant):
            return {
                "base_type": type(annotation.value).__name__,
                "generic_args": [],
                "is_optional": False,
                "is_union": False,
                "union_types": [],
                "custom_type": None,
            }

        # Handle Subscript nodes (generic types like List[int], Dict[str, int])
        if isinstance(annotation, ast.Subscript):
            base_type = self._extract_name(annotation.value)
            generic_args = self._extract_generic_args(annotation.slice)

            # Check if this is Optional (which is Union[X, None])
            is_optional = base_type == "Optional"
            if is_optional and generic_args:
                # Optional[X] is really Union[X, None], so extract the inner type
                return {
                    "base_type": generic_args[0]["base_type"],
                    "generic_args": generic_args[0]["generic_args"],
                    "is_optional": True,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": generic_args[0].get("custom_type"),
                }

            # Check if this is a Union type
            is_union = base_type == "Union"
            if is_union:
                # Check if it's Optional (Union with None)
                has_none = any(
                    arg.get("base_type") == "NoneType" or arg.get("base_type") == "None"
                    for arg in generic_args
                )
                if has_none and len(generic_args) == 2:
                    # This is Optional[X]
                    non_none_type = next(
                        arg for arg in generic_args
                        if arg.get("base_type") not in ("NoneType", "None")
                    )
                    return {
                        "base_type": non_none_type["base_type"],
                        "generic_args": non_none_type["generic_args"],
                        "is_optional": True,
                        "is_union": False,
                        "union_types": [],
                        "custom_type": non_none_type.get("custom_type"),
                    }
                else:
                    # This is a true Union type
                    return {
                        "base_type": "Union",
                        "generic_args": [],
                        "is_optional": False,
                        "is_union": True,
                        "union_types": generic_args,
                        "custom_type": None,
                    }

            return {
                "base_type": base_type,
                "generic_args": generic_args,
                "is_optional": False,
                "is_union": False,
                "union_types": [],
                "custom_type": None if base_type in self._builtin_types() else base_type,
            }

        # Handle BinOp nodes (for | union syntax in Python 3.10+)
        if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
            union_types = self._extract_union_types(annotation)
            
            # Check if this is Optional (union with None)
            has_none = any(
                t.get("base_type") in ("NoneType", "None") for t in union_types
            )
            if has_none and len(union_types) == 2:
                non_none_type = next(
                    t for t in union_types if t.get("base_type") not in ("NoneType", "None")
                )
                return {
                    "base_type": non_none_type["base_type"],
                    "generic_args": non_none_type["generic_args"],
                    "is_optional": True,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": non_none_type.get("custom_type"),
                }
            
            return {
                "base_type": "Union",
                "generic_args": [],
                "is_optional": False,
                "is_union": True,
                "union_types": union_types,
                "custom_type": None,
            }

        # Handle Attribute nodes (for types like typing.List)
        if isinstance(annotation, ast.Attribute):
            return {
                "base_type": annotation.attr,
                "generic_args": [],
                "is_optional": False,
                "is_union": False,
                "union_types": [],
                "custom_type": None if annotation.attr in self._builtin_types() else annotation.attr,
            }

        # Fallback for unknown annotation types
        return {
            "base_type": "Any",
            "generic_args": [],
            "is_optional": False,
            "is_union": False,
            "union_types": [],
            "custom_type": None,
        }

    def _extract_name(self, node: ast.expr) -> str:
        """Extract the name from an AST node."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        else:
            return "Unknown"

    def _extract_generic_args(self, slice_node: ast.expr) -> List[Dict[str, Any]]:
        """Extract generic type arguments from a subscript slice."""
        # Handle single argument
        if not isinstance(slice_node, ast.Tuple):
            return [self._extract_type_annotation(slice_node)]

        # Handle multiple arguments (e.g., Dict[str, int])
        return [self._extract_type_annotation(elt) for elt in slice_node.elts]

    def _extract_union_types(self, node: ast.BinOp) -> List[Dict[str, Any]]:
        """Extract types from a union expression using | operator."""
        types = []
        
        def extract_from_binop(n: ast.expr) -> None:
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
                extract_from_binop(n.left)
                extract_from_binop(n.right)
            else:
                types.append(self._extract_type_annotation(n))
        
        extract_from_binop(node)
        return types

    def _extract_default_value(self, node: ast.expr) -> Any:
        """Extract the default value from an AST node."""
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Name):
            # For named constants like True, False, None
            return node.id
        elif isinstance(node, ast.List):
            return []
        elif isinstance(node, ast.Dict):
            return {}
        elif isinstance(node, ast.Tuple):
            return ()
        else:
            # For complex expressions, return a string representation
            return ast.unparse(node) if hasattr(ast, 'unparse') else None

    @staticmethod
    def _builtin_types() -> set:
        """Return set of Python builtin type names."""
        return {
            "int", "float", "str", "bool", "bytes", "bytearray",
            "list", "List", "tuple", "Tuple", "dict", "Dict",
            "set", "Set", "frozenset", "FrozenSet",
            "Any", "None", "NoneType", "object",
            "Callable", "Iterable", "Iterator", "Generator",
            "Sequence", "Mapping", "Optional", "Union",
        }


def analyze_python_types(source_code: str) -> Dict[str, Any]:
    """
    Analyze Python source code and extract type information.

    Args:
        source_code: Python source code as a string

    Returns:
        Dictionary containing extracted function signatures and type information
    """
    try:
        # Parse the source code into an AST
        tree = ast.parse(source_code)

        # Extract type information
        extractor = TypeAnnotationExtractor()
        extractor.visit(tree)

        return {
            "success": True,
            "functions": extractor.functions,
            "error": None,
        }

    except SyntaxError as e:
        return {
            "success": False,
            "functions": [],
            "error": {
                "type": "SyntaxError",
                "message": str(e),
                "line": e.lineno,
                "offset": e.offset,
            },
        }

    except Exception as e:
        return {
            "success": False,
            "functions": [],
            "error": {
                "type": type(e).__name__,
                "message": str(e),
            },
        }


def main():
    """Main entry point for command-line usage."""
    if len(sys.argv) < 2:
        print(json.dumps({
            "success": False,
            "functions": [],
            "error": {
                "type": "UsageError",
                "message": "Usage: type_analyzer.py <source_code>",
            },
        }))
        sys.exit(1)

    source_code = sys.argv[1]
    result = analyze_python_types(source_code)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
