"""
Analyzers modules for Webzor.

This package contains various analyzers for website analysis including
SEO, security, robots.txt, sitemap, schema.org detection, broken links,
performance metrics, language detection, WHOIS/domain info, AI content analysis,
and competitor comparison.
"""

from webzor.analyzers.robots import RobotsParser
from webzor.analyzers.sitemap import SitemapParser
from webzor.analyzers.seo import SEOAnalyzer
from webzor.analyzers.schema import SchemaDetector
from webzor.analyzers.security import SecurityHeadersChecker
from webzor.analyzers.links import BrokenLinksChecker
from webzor.analyzers.performance import PerformanceAnalyzer
from webzor.analyzers.language import LanguageDetector
from webzor.analyzers.whois import WHOISAnalyzer
from webzor.analyzers.ai_content import AIContentAnalyzer
from webzor.analyzers.competitor import CompetitorAnalyzer

__all__ = [
    'RobotsParser',
    'SitemapParser',
    'SEOAnalyzer',
    'SchemaDetector',
    'SecurityHeadersChecker',
    'BrokenLinksChecker',
    'PerformanceAnalyzer',
    'LanguageDetector',
    'WHOISAnalyzer',
    'AIContentAnalyzer',
    'CompetitorAnalyzer',
]
