# CI/CD Setup for Subagents

**Version:** 1.0  
**Date:** January 29, 2026  
**Purpose:** Continuous Integration and Deployment configuration

---

## GitHub Actions Workflow

### Main Test Workflow

Create `.github/workflows/test.yml`:

```yaml
name: Subagents Tests

on:
  push:
    branches: [ main, develop ]
    paths:
      - '.kiro/subagents/**'
      - '.github/workflows/test.yml'
  pull_request:
    branches: [ main, develop ]
    paths:
      - '.kiro/subagents/**'

jobs:
  test:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
        python-version: ['3.10', '3.11', '3.12']
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Cache dependencies
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
        restore-keys: |
          ${{ runner.os }}-pip-
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov black isort mypy flake8
    
    - name: Lint with flake8
      run: |
        cd .kiro/subagents
        flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
        flake8 . --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics
    
    - name: Check code formatting
      run: |
        cd .kiro/subagents
        black --check .
        isort --check-only .
    
    - name: Type check with mypy
      run: |
        cd .kiro/subagents
        mypy plugins/kiro/ --ignore-missing-imports
      continue-on-error: true
    
    - name: Run unit tests
      run: |
        cd .kiro/subagents
        pytest -v -m "not integration" --cov=. --cov-report=xml --cov-report=term-missing
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: .kiro/subagents/coverage.xml
        flags: unittests
        name: codecov-${{ matrix.os }}-py${{ matrix.python-version }}
    
    - name: Generate coverage badge
      if: matrix.os == 'ubuntu-latest' && matrix.python-version == '3.10'
      run: |
        cd .kiro/subagents
        coverage-badge -o coverage.svg -f
    
    - name: Upload coverage badge
      if: matrix.os == 'ubuntu-latest' && matrix.python-version == '3.10'
      uses: actions/upload-artifact@v3
      with:
        name: coverage-badge
        path: .kiro/subagents/coverage.svg
```

### Integration Tests Workflow

Create `.github/workflows/integration.yml`:

```yaml
name: Integration Tests

on:
  schedule:
    - cron: '0 0 * * *'  # Daily at midnight
  workflow_dispatch:  # Manual trigger

jobs:
  integration:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-asyncio
    
    - name: Run integration tests
      run: |
        cd .kiro/subagents
        pytest -v -m integration
      env:
        OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
    
    - name: Notify on failure
      if: failure()
      uses: actions/github-script@v6
      with:
        script: |
          github.rest.issues.create({
            owner: context.repo.owner,
            repo: context.repo.repo,
            title: 'Integration Tests Failed',
            body: 'Integration tests failed. Please investigate.',
            labels: ['bug', 'integration-test']
          })
```

### Release Workflow

Create `.github/workflows/release.yml`:

```yaml
name: Release

on:
  push:
    tags:
      - 'v*'

jobs:
  release:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install build twine
    
    - name: Run tests
      run: |
        cd .kiro/subagents
        pytest -v
    
    - name: Build package
      run: |
        cd .kiro/subagents
        python -m build
    
    - name: Create GitHub Release
      uses: actions/create-release@v1
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      with:
        tag_name: ${{ github.ref }}
        release_name: Release ${{ github.ref }}
        draft: false
        prerelease: false
    
    - name: Upload release assets
      uses: actions/upload-release-asset@v1
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      with:
        upload_url: ${{ steps.create_release.outputs.upload_url }}
        asset_path: .kiro/subagents/dist/*
        asset_name: subagents-${{ github.ref }}.tar.gz
        asset_content_type: application/gzip
```

---

## Pre-commit Hooks

### Setup

Install pre-commit:

```bash
pip install pre-commit
```

Create `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict
      - id: detect-private-key
  
  - repo: https://github.com/psf/black
    rev: 23.12.1
    hooks:
      - id: black
        args: [--line-length=88]
        files: ^.kiro/subagents/
  
  - repo: https://github.com/pycqa/isort
    rev: 5.13.2
    hooks:
      - id: isort
        args: [--profile=black]
        files: ^.kiro/subagents/
  
  - repo: https://github.com/pycqa/flake8
    rev: 7.0.0
    hooks:
      - id: flake8
        args: [--max-line-length=88, --extend-ignore=E203]
        files: ^.kiro/subagents/
  
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        args: [--ignore-missing-imports]
        files: ^.kiro/subagents/
        additional_dependencies: [types-all]
```

Install hooks:

```bash
pre-commit install
```

Run manually:

```bash
pre-commit run --all-files
```

---

## Local CI Script

Create `.kiro/subagents/scripts/ci.sh`:

```bash
#!/bin/bash
# Local CI script - run before pushing

set -e  # Exit on error

echo "🔍 Running local CI checks..."

# Navigate to subagents directory
cd "$(dirname "$0")/.."

# 1. Format check
echo "📝 Checking code formatting..."
black --check .
isort --check-only .

# 2. Lint
echo "🔎 Linting code..."
flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 . --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics

# 3. Type check
echo "🔤 Type checking..."
mypy plugins/kiro/ --ignore-missing-imports || true

# 4. Run tests
echo "🧪 Running tests..."
pytest -v -m "not integration" --cov=. --cov-report=term-missing

# 5. Check coverage
echo "📊 Checking coverage..."
coverage report --fail-under=80

echo "✅ All checks passed!"
```

Make executable:

```bash
chmod +x .kiro/subagents/scripts/ci.sh
```

Run:

```bash
.kiro/subagents/scripts/ci.sh
```

---

## Docker Setup

### Dockerfile

Create `.kiro/subagents/Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Run tests
RUN pytest -v -m "not integration"

# Default command
CMD ["python", "-m", "pytest", "-v"]
```

### Docker Compose

Create `.kiro/subagents/docker-compose.yml`:

```yaml
version: '3.8'

services:
  test:
    build: .
    volumes:
      - .:/app
    environment:
      - PYTHONPATH=/app
    command: pytest -v -m "not integration"
  
  integration:
    build: .
    volumes:
      - .:/app
    environment:
      - PYTHONPATH=/app
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
    command: pytest -v -m integration
  
  coverage:
    build: .
    volumes:
      - .:/app
    environment:
      - PYTHONPATH=/app
    command: pytest --cov=. --cov-report=html
```

Run:

```bash
# Run tests
docker-compose run test

# Run integration tests
docker-compose run integration

# Generate coverage
docker-compose run coverage
```

---

## Code Quality Badges

### Add to README.md

```markdown
# Subagents System

![Tests](https://github.com/user/repo/workflows/Subagents%20Tests/badge.svg)
![Coverage](https://codecov.io/gh/user/repo/branch/main/graph/badge.svg)
![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
```

---

## Monitoring & Alerts

### GitHub Actions Notifications

Configure in repository settings:
- Email notifications for failed builds
- Slack/Discord webhooks for CI status
- GitHub status checks for PRs

### Coverage Tracking

Use Codecov or Coveralls:

```yaml
# .codecov.yml
coverage:
  status:
    project:
      default:
        target: 80%
        threshold: 5%
    patch:
      default:
        target: 90%
```

---

## Performance Testing

### Benchmark Workflow

Create `.github/workflows/benchmark.yml`:

```yaml
name: Performance Benchmarks

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  benchmark:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest-benchmark
    
    - name: Run benchmarks
      run: |
        cd .kiro/subagents
        pytest tests/benchmarks/ --benchmark-only --benchmark-json=output.json
    
    - name: Store benchmark result
      uses: benchmark-action/github-action-benchmark@v1
      with:
        tool: 'pytest'
        output-file-path: .kiro/subagents/output.json
        github-token: ${{ secrets.GITHUB_TOKEN }}
        auto-push: true
```

---

## Security Scanning

### Dependency Scanning

Add to workflow:

```yaml
- name: Security scan
  run: |
    pip install safety
    safety check --json
```

### Code Scanning

```yaml
- name: Initialize CodeQL
  uses: github/codeql-action/init@v2
  with:
    languages: python

- name: Perform CodeQL Analysis
  uses: github/codeql-action/analyze@v2
```

---

## Deployment

### Automated Deployment

```yaml
name: Deploy

on:
  push:
    branches: [ main ]
    paths:
      - '.kiro/subagents/**'

jobs:
  deploy:
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Deploy to production
      run: |
        # Deployment script
        ./scripts/deploy.sh
      env:
        DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
```

---

## Best Practices

1. **Run CI locally before pushing:**
   ```bash
   .kiro/subagents/scripts/ci.sh
   ```

2. **Use pre-commit hooks:**
   ```bash
   pre-commit install
   ```

3. **Keep workflows fast:**
   - Cache dependencies
   - Run tests in parallel
   - Skip unnecessary steps

4. **Monitor CI health:**
   - Track build times
   - Fix flaky tests
   - Keep dependencies updated

5. **Secure secrets:**
   - Use GitHub Secrets
   - Rotate keys regularly
   - Limit secret access

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Maintainer:** DevOps Team
