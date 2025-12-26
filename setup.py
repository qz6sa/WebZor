from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

setup(
    name="webzor",
    version="1.4.0",
    author="Sanad.CodeX",
    description="Professional web analysis tool with async crawling, SEO, security, performance, AI content analysis, competitor comparison, WHOIS lookup and comprehensive metadata extraction",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/qz6sa/webzor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Internet :: WWW/HTTP :: Indexing/Search",
        "Topic :: Security",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.31.0",
        "beautifulsoup4>=4.12.2",
        "lxml>=4.9.3",
        "validators>=0.22.0",
        "phonenumbers>=8.13.26",
        "httpx>=0.25.2",
        "aiohttp>=3.9.1",
        "aiodns>=3.1.0",
        "cloudscraper>=1.2.71",
        "click>=8.1.7",
        "rich>=13.7.0",
        "colorama>=0.4.6",
        "brotli>=1.1.0",
        "python-whois>=0.8.0",
        "textblob>=0.17.1",
        "nltk>=3.8.1",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "pytest-cov>=4.1.0",
            "pytest-mock>=3.12.0",
            "pytest-asyncio>=0.21.1",
            "black>=23.12.1",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
            "isort>=5.13.2",
        ],
    },
    entry_points={
        "console_scripts": [
            "webzor=webzor.cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords="web scraping metadata extraction links emails phone numbers cli",
)
