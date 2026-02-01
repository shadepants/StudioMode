#!/bin/bash
# Pre-commit hook for complexity analysis
# Place this file in .git/hooks/pre-commit and make it executable

set -e

echo "Running complexity analysis on staged files..."

# Get list of staged files
STAGED_FILES=$(git diff --cached --name-only --diff-filter=ACM)

# Filter for supported file types
PYTHON_FILES=$(echo "$STAGED_FILES" | grep '\.py$' || true)
JS_FILES=$(echo "$STAGED_FILES" | grep '\.\(js\|ts\)$' || true)
JAVA_FILES=$(echo "$STAGED_FILES" | grep '\.java$' || true)

# Check if we have any files to analyze
if [ -z "$PYTHON_FILES" ] && [ -z "$JS_FILES" ] && [ -z "$JAVA_FILES" ]; then
    echo "No code files to analyze"
    exit 0
fi

# Analyze Python files
if [ -n "$PYTHON_FILES" ]; then
    echo "Analyzing Python files..."
    for file in $PYTHON_FILES; do
        if [ -f "$file" ]; then
            python -m complexity_analyzer.cli analyze-file "$file" --fail-on-violation
            if [ $? -ne 0 ]; then
                echo "❌ Complexity check failed for $file"
                echo "Run 'python -m complexity_analyzer.cli suggest-refactoring $file <function>' for suggestions"
                exit 1
            fi
        fi
    done
fi

# Analyze JavaScript/TypeScript files
if [ -n "$JS_FILES" ]; then
    echo "Analyzing JavaScript/TypeScript files..."
    for file in $JS_FILES; do
        if [ -f "$file" ]; then
            python -m complexity_analyzer.cli analyze-file "$file" --fail-on-violation
            if [ $? -ne 0 ]; then
                echo "❌ Complexity check failed for $file"
                exit 1
            fi
        fi
    done
fi

# Analyze Java files
if [ -n "$JAVA_FILES" ]; then
    echo "Analyzing Java files..."
    for file in $JAVA_FILES; do
        if [ -f "$file" ]; then
            python -m complexity_analyzer.cli analyze-file "$file" --fail-on-violation
            if [ $? -ne 0 ]; then
                echo "❌ Complexity check failed for $file"
                exit 1
            fi
        fi
    done
fi

echo "✅ All complexity checks passed"
exit 0
