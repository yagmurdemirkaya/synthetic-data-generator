from setuptools import setup, find_packages

setup(
    name="synthetic-data-generator",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "faker==24.0.0",
        "pandas==2.2.0",
        "openpyxl==3.1.2",
        "python-docx==1.1.0",
        "reportlab==4.1.0",
        "pyyaml==6.0.1",
        "click==8.1.7",
        "colorama==0.4.6",
        "tqdm==4.66.2",
        "lxml==5.1.0",
        "chardet==5.2.0",
        "python-dotenv==1.0.1",
        "tabulate==0.9.0",
    ],
    entry_points={
        "console_scripts": [
            "sdg-generate = scripts.generate:main",
            "sdg-validate = scripts.validate:main",
        ],
    },
)
