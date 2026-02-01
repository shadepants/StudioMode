# fast-check MCP Server

MCP server that wraps the fast-check library for property-based testing in JavaScript/TypeScript.

## Overview

This MCP server provides tools for:
- Analyzing TypeScript type annotations
- Generating fast-check arbitraries
- Executing property tests with fast-check
- Handling async properties
- Shrinking counterexamples
- Managing custom arbitraries

## Installation

```bash
npm install
npm run build
```

## Requirements

- Node.js 18+
- TypeScript 5.0+

## Usage

```bash
# Start the server
npm start

# Development mode with watch
npm run dev
```

## Available Tools

### analyze_typescript_types
Extract type annotations from TypeScript source code.

### generate_fastcheck_test
Generate complete fast-check test code with arbitraries.

### execute_fastcheck_test
Execute a fast-check test with configuration.

### execute_async_property
Execute async property tests with promise handling.

### shrink_counterexample
Shrink a failing counterexample to minimal form.

### create_custom_arbitrary
Register a custom fast-check arbitrary.

### validate_arbitrary
Validate that an arbitrary produces correct types.

### get_fastcheck_parameters
Get current fast-check parameters and defaults.

## Configuration

The server can be configured via environment variables:
- `FASTCHECK_NUM_RUNS`: Default number of runs (default: 100)
- `FASTCHECK_TIMEOUT`: Default timeout in milliseconds (default: 60000)
- `FASTCHECK_VERBOSE`: Enable verbose output (default: false)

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
