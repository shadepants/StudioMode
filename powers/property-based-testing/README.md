# Property-Based Testing Power (MVP)

> **Status:** MVP (Minimum Viable Product) - Python-only support

Generate and execute property-based tests automatically from your Python code.

## Quick Start

### Installation

```bash
# Install the power
pip install -e powers/property-based-testing

# Install dependencies
pip install hypothesis pytest
```

### Basic Usage

```python
from property_based_testing import PropertyTestingPower
import asyncio

async def main():
    # Initialize the power
    power = PropertyTestingPower()
    await power.initialize()
    
    # Analyze a function
    signature = await power.python_adapter.analyze_function(
        file_path="src/math_utils.py",
        function_name="add"
    )
    
    # Generate a property test
    test_code = await power.python_adapter.generate_test_code(
        signature=signature,
        property_assertion="add(a, b) == add(b, a)"
    )
    
    print(test_code)

asyncio.run(main())
```

## MVP Features

✅ **Implemented:**
- Python-only support
- Basic type annotations (int, str, list, dict, Optional, Union)
- Hypothesis integration
- Automatic test generation
- Counterexample shrinking
- Pytest plugin
- Error handling with remediation guidance

❌ **Not in MVP (coming in full release):**
- JavaScript/TypeScript support
- Custom strategies
- Coverage tracking
- Parallel execution
- Advanced reporting
- Test conversion

## Documentation

- [POWER.md](./POWER.md) - Complete power documentation
- [Getting Started](./docs/getting-started.md) - Step-by-step tutorial
- [Type Strategies](./docs/type-strategies.md) - Type mapping reference

## Project Structure

```
property-based-testing/
├── src/                          # Python source code
│   ├── core.py                   # Main PropertyTestingPower class
│   ├── models.py                 # Data models
│   ├── adapters/                 # Language adapters
│   │   └── python_adapter.py     # Python adapter
│   ├── strategy_builder.py       # Strategy builder
│   ├── test_executor.py          # Test executor
│   ├── shrinking_engine.py       # Shrinking engine
│   ├── error_handler.py          # Error handler
│   └── pytest_plugin.py          # Pytest plugin
├── mcp-servers/                  # MCP servers
│   └── hypothesis-mcp-server/    # Hypothesis MCP server
│       ├── src/                  # TypeScript source
│       │   ├── tools/            # MCP tools
│       │   └── python/           # Python scripts
│       └── config.json           # Server configuration
├── docs/                         # Documentation
│   ├── getting-started.md
│   └── type-strategies.md
├── tests/                        # Test suite
├── POWER.md                      # Power documentation
├── config.yaml                   # Default configuration
├── power.json                    # Power manifest
├── setup.py                      # Python package setup
└── README.md                     # This file
```

## Development

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=src tests/

# Run specific test
pytest tests/test_core.py -v
```

### Building MCP Server

```bash
cd mcp-servers/hypothesis-mcp-server
npm install
npm run build
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
pylint src/

# Type check
mypy src/
```

## Requirements

- Python 3.8+
- Hypothesis 6.0+
- pytest 7.0+
- Node.js 16+ (for MCP server)

## MVP Scope

This MVP focuses on core functionality for Python:

**Week 1:** MCP server shrinking tool ✅  
**Week 2:** Core power and Python adapter ✅  
**Week 3:** Execution, integration, and documentation ✅

See [MVP_PLAN.md](../../.kiro/specs/property-based-testing/MVP_PLAN.md) for details.

## Roadmap to Full Release

**v1.0.0 (Full Release):**
- JavaScript/TypeScript support with fast-check
- Custom strategy builders
- Coverage tracking and gap identification
- Parallel test execution
- Advanced reporting (HTML, JSON, Markdown)
- Test conversion from example-based tests
- Performance optimization
- Extensibility APIs

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

## License

MIT License - see [LICENSE](./LICENSE) for details.

## Support

- Documentation: https://kiro.dev/powers/pbt
- Issues: https://github.com/kiro/powers/property-based-testing/issues
- Community: https://discord.gg/kiro

## Acknowledgments

Built with:
- [Hypothesis](https://hypothesis.readthedocs.io/) - Python property-based testing
- [MCP](https://modelcontextprotocol.io/) - Model Context Protocol
- [pytest](https://pytest.org/) - Python testing framework
