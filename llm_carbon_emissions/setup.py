from setuptools import setup, find_packages

setup(
    name="llm_carbon_emissions",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.25.1",
        "streamlit>=1.10.0",
        "pandas>=1.3.0",
        "python-dotenv>=0.19.0",
        "plotly>=5.3.0",
    ],
    entry_points={
        "console_scripts": [
            "llm-carbon-calc=llm_carbon_emissions.main:main",
        ],
    },
    python_requires=">=3.8",
)
