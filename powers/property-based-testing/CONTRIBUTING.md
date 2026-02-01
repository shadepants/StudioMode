# Contributing to Property-Based Testing Power

Thank you for your interest in contributing to the Property-Based Testing Power!

## Development Setup

1. Clone the repository
2. Install Python dependencies:
   ```bash
   pip install -e ".[dev]"
   ```
3. Install MCP server dependencies:
   ```bash
   cd mcp-servers/hypothesis-mcp-server
   npm install
   cd ../fast-check-mcp-server
   npm install
   ```

## Running Tests

```bash
# Run all tests
pytest

# Run only unit tests
pytest -m unit

# Run only property tests
pytest -m property

# Run with coverage
pytest --cov=src --cov-report=html
```

## Code Style

We use:
- **Black** for Python code formatting
- **Ruff** for Python linting
- **mypy** for Python type checking
- **Prettier** for TypeScript formatting
- **ESLint** for TypeScript linting

```bash
# Format Python code
black src tests

# Lint Python code
ruff check src tests

# Type check Python code
mypy src

# Format TypeScript code
cd mcp-servers/hypothesis-mcp-server
npm run format

# Lint TypeScript code
npm run lint
```

## Testing Guidelines

### Unit Tests
- Test specific examples and edge cases
- Test error conditions
- Test integration points
- Keep tests fast (< 1 second each)

### Property Tests
- Test universal properties across all inputs
- Use minimum 100 iterations
- Tag with `@pytest.mark.property`
- Reference design document properties in docstrings
- Format: `**Feature: property-based-testing, Property {number}: {description}**`

### Integration Tests
- Test end-to-end workflows
- Test MCP server communication
- Test framework integration
- May be slower (< 10 seconds each)

## Pull Request Process

1. Create a feature branch from `main`
2. Make your changes
3. Add tests for new functionality
4. Ensure all tests pass
5. Update documentation if needed
6. Submit a pull request

## Commit Message Format

Use conventional commits:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `test:` for test changes
- `refactor:` for code refactoring
- `chore:` for maintenance tasks

Example: `feat: add support for custom shrinking strategies`

## Code Review

All submissions require review. We use GitHub pull requests for this purpose.

## Questions?

Feel free to open an issue for questions or discussions.
