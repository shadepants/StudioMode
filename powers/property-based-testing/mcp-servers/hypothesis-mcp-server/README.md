# Hypothesis MCP Server

MCP server that wraps the Python Hypothesis library for property-based testing.

## Overview

This MCP server provides tools for:
- Analyzing Python type annotations
- Generating Hypothesis test strategies
- Executing property tests with Hypothesis
- Shrinking counterexamples
- Managing custom strategies
- Supporting stateful testing

## Installation

```bash
npm install
npm run build
```

## Requirements

- Node.js 18+
- Python 3.10+ with Hypothesis installed

## Usage

```bash
# Start the server
npm start

# Development mode with watch
npm run dev
```

## Available Tools

### analyze_python_types
Extract type annotations from Python source code.

### generate_hypothesis_test
Generate complete Hypothesis test code with strategies.

### execute_hypothesis_test
Execute a Hypothesis test with configuration.

### shrink_counterexample
Shrink a failing counterexample to minimal form.

### create_custom_strategy
Register a custom Hypothesis strategy.

### validate_strategy
Validate that a strategy produces correct types.

### execute_stateful_test
Execute Hypothesis stateful tests.

### get_hypothesis_settings
Get current Hypothesis settings and defaults.

## Configuration

The server can be configured via environment variables:
- `HYPOTHESIS_MAX_EXAMPLES`: Default number of examples (default: 100)
- `HYPOTHESIS_DEADLINE`: Default deadline in milliseconds (default: 60000)
- `PYTHON_PATH`: Path to Python interpreter (default: python3)

## Development

```bash
# Run tests
npm test

# Lint code
npm run lint

# Format code
npm run format
```

## License

MIT
