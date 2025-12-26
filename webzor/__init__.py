"""
Webzor - Professional Web Analysis & Metadata Extraction Tool

A powerful Python CLI tool for extracting links, email addresses, phone numbers,
social media profiles, images, technology stack, SEO analysis, security headers,
schema.org markup, robots.txt, sitemaps, performance metrics, language detection,
broken link checking, and full website crawling with async/concurrent scanning.

Created by Sanad.CodeX
"""

__version__ = "1.4.0"
__author__ = "Sanad.CodeX"

from webzor.core.scraper import Scraper
from webzor.core.parser import HTMLParser
from webzor.core.extractor import DataExtractor
from webzor.core.async_scraper import AsyncScraper
from webzor.core.crawler import WebCrawler

from webzor.analyzers import (
    RobotsParser,
    SitemapParser,
    SEOAnalyzer,
    SchemaDetector,
    SecurityHeadersChecker,
    BrokenLinksChecker,
    PerformanceAnalyzer,
    LanguageDetector,
)

from webzor.utils.rate_limiter import SmartRateLimiter

__all__ = [
    'Scraper',
    'HTMLParser',
    'DataExtractor',
    'AsyncScraper',
    'WebCrawler',
    'RobotsParser',
    'SitemapParser',
    'SEOAnalyzer',
    'SchemaDetector',
    'SecurityHeadersChecker',
    'BrokenLinksChecker',
    'PerformanceAnalyzer',
    'LanguageDetector',
    'SmartRateLimiter',
    '__version__',
]
