"""
EquationForge - Package Setup
Mathematical Equation Discovery and Management Tool

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

from setuptools import setup, find_packages

setup(
    name="equationforge",
    version="1.0.0",
    description="Mathematical equation discovery and management for data-driven analysis",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Logan Smith / Metaphy LLC",
    author_email="logan@metaphy.com",
    license="MIT",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[],  # Zero mandatory dependencies
    extras_require={
        "performance": ["numpy>=1.21.0", "scipy>=1.7.0"],
    },
    entry_points={
        "console_scripts": [
            "equationforge=equationforge:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Mathematics",
        "Topic :: Office/Business :: Financial",
    ],
    keywords=["equation", "regression", "symbolic", "finai", "manipulation", "forensics"],
)
