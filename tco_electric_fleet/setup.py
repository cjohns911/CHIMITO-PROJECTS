from setuptools import setup, find_packages

setup(
    name="tco_electric_fleet",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pydantic>=2.0",
        "click>=8.0",
        "pandas>=2.0",
        "matplotlib>=3.7",
        "numpy>=1.24",
        "rich>=13.0",
    ],
    entry_points={
        "console_scripts": [
            "tco=tco_fleet.cli.main:cli",
        ],
    },
)
