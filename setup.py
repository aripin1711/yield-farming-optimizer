"""Setup configuration for YieldFarmingOptimizer."""

from setuptools import setup, find_packages

setup(
    name="yield-farming-optimizer",
    version="1.0.0",
    description="Intelligent multi-agent DeFi yield farming optimizer",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="YieldFarmingOptimizer Team",
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial",
    ],
)
