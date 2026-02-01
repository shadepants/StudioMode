"""
Setup script for Property-Based Testing Power
"""

from setuptools import setup, find_packages

with open("POWER.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="property-based-testing-power",
    version="0.1.0",
    author="Kiro Team",
    author_email="team@kiro.dev",
    description="Generate and execute property-based tests automatically from Python code",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/kiro/powers/property-based-testing",
    project_urls={
        "Bug Tracker": "https://github.com/kiro/powers/property-based-testing/issues",
        "Documentation": "https://kiro.dev/powers/pbt/docs",
        "Source Code": "https://github.com/kiro/powers/property-based-testing",
    },
    packages=["property_based_testing", "property_based_testing.adapters"],
    package_dir={"property_based_testing": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "hypothesis>=6.0.0",
        "pytest>=7.0.0",
        "pydantic>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "pylint>=2.17.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={},
    include_package_data=True,
    package_data={
        "property_based_testing": [
            "py.typed",
        ],
    },
    zip_safe=False,
)
