"""Setup script for code-complexity-analyzer power."""

from setuptools import setup, find_packages

setup(
    name="code-complexity-analyzer",
    version="0.1.0",
    description="Code complexity analysis power for Kiro",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=[
        "radon>=6.0.1",
        "lizard>=1.17.10",
        "mcp>=0.9.0",
        "pydantic>=2.5.0",
        "pyyaml>=6.0.1",
        "jinja2>=3.1.2",
        "markdown>=3.5.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "hypothesis>=6.92.0",
            "black>=23.0.0",
            "mypy>=1.7.0",
            "ruff>=0.1.0",
        ],
    },
)
