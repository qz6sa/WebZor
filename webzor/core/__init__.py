"""
Core modules for Webzor.

This package contains the main scraping, parsing, and extraction functionality.
"""

from webzor.core.scraper import Scraper
from webzor.core.parser import HTMLParser
from webzor.core.extractor import DataExtractor

__all__ = [
    'Scraper',
    'HTMLParser',
    'DataExtractor',
]
