"""
Competitor Analysis Module for Webzor.

This module provides comprehensive competitor website analysis with
side-by-side comparisons of SEO, performance, technology, and content metrics.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse
from bs4 import BeautifulSoup

from ..core.async_scraper import AsyncScraper
from ..core.parser import HTMLParser
from ..analyzers.seo import SEOAnalyzer
from ..analyzers.performance import PerformanceAnalyzer
from ..analyzers.language import LanguageDetector
from ..analyzers.security import SecurityHeadersChecker
from ..analyzers.whois import WHOISAnalyzer
from ..analyzers.ai_content import AIContentAnalyzer

logger = logging.getLogger(__name__)


class CompetitorAnalyzer:
    """
    Analyze and compare multiple competitor websites.
    
    Features:
    - Side-by-side website comparison
    - SEO metrics comparison
    - Performance benchmarking
    - Technology stack analysis
    - Content quality comparison
    - WHOIS and trust comparison
    - Gap analysis and recommendations
    """

    def __init__(self, timeout: int = 15, concurrent_limit: int = 5):
        """
        Initialize competitor analyzer.
        
        Args:
            timeout: Request timeout in seconds.
            concurrent_limit: Max concurrent requests.
        """
        self.timeout = timeout
        self.concurrent_limit = concurrent_limit
        
        # Initialize analyzers that don't need URL in __init__
        self.whois_analyzer = WHOISAnalyzer()
        self.ai_content_analyzer = AIContentAnalyzer()

    async def analyze_competitors(
        self,
        your_site: str,
        competitor_sites: List[str],
        deep_analysis: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze your site vs competitors.
        
        Args:
            your_site: Your website URL.
            competitor_sites: List of competitor URLs.
            deep_analysis: Whether to include AI content analysis.
            
        Returns:
            Comprehensive comparison report.
        """
        result = {
            'your_site': your_site,
            'competitors': competitor_sites,
            'timestamp': None,
            'sites_data': {},
            'comparison': {},
            'gaps': [],
            'opportunities': [],
            'recommendations': []
        }
        
        try:
            # Analyze all sites
            all_sites = [your_site] + competitor_sites
            sites_data = await self._analyze_sites(all_sites, deep_analysis)
            result['sites_data'] = sites_data
            
            # Compare metrics
            result['comparison'] = self._compare_sites(your_site, sites_data)
            
            # Identify gaps and opportunities
            result['gaps'] = self._identify_gaps(your_site, sites_data)
            result['opportunities'] = self._identify_opportunities(your_site, sites_data)
            
            # Generate recommendations
            result['recommendations'] = self._generate_recommendations(
                your_site,
                sites_data,
                result['gaps'],
                result['opportunities']
            )
            
        except Exception as e:
            logger.error(f"Error analyzing competitors: {e}", exc_info=True)
            result['error'] = str(e)
        
        return result

    async def _analyze_sites(
        self,
        urls: List[str],
        deep_analysis: bool
    ) -> Dict[str, Dict[str, Any]]:
        """Analyze multiple sites concurrently."""
        sites_data = {}
        
        async with AsyncScraper(
            timeout=self.timeout,
            concurrent_limit=self.concurrent_limit
        ) as scraper:
            # Fetch all sites
            results = await scraper.fetch_many(urls)
            
            # Analyze each site
            for i, result in enumerate(results):
                url = urls[i]
                site_data = await self._analyze_single_site(
                    url,
                    result,
                    deep_analysis
                )
                sites_data[url] = site_data
        
        return sites_data

    async def _analyze_single_site(
        self,
        url: str,
        fetch_result: Dict,
        deep_analysis: bool
    ) -> Dict[str, Any]:
        """Analyze a single site comprehensively."""
        data = {
            'url': url,
            'domain': self._extract_domain(url),
            'status': fetch_result.get('status'),
            'load_time': fetch_result.get('load_time', 0),
            'error': fetch_result.get('error'),
            'seo': {},
            'performance': {},
            'security': {},
            'language': {},
            'whois': {},
            'content': {},
            'technologies': [],
            'score': 0
        }
        
        if not fetch_result.get('html') or fetch_result.get('error'):
            return data
        
        try:
            # Parse HTML
            parser = HTMLParser()
            soup = parser.parse(fetch_result['html'])
            
            if not soup:
                return data
            
            # SEO Analysis (create analyzer with URL)
            seo_analyzer = SEOAnalyzer(url)
            data['seo'] = seo_analyzer.analyze(soup, fetch_result['html'])
            
            # Performance Analysis (create analyzer with URL)
            response_data = {
                'load_time': fetch_result['load_time'],
                'headers': fetch_result.get('headers', {})
            }
            performance_analyzer = PerformanceAnalyzer(url)
            data['performance'] = performance_analyzer.analyze(
                soup,
                response_data,
                fetch_result['html']
            )
            
            # Security Analysis (create checker with URL)
            security_checker = SecurityHeadersChecker(url)
            # SecurityHeadersChecker.check() method already exists
            data['security'] = security_checker.check()
            
            # Language Detection (create analyzer with URL)
            language_detector = LanguageDetector(url)
            data['language'] = language_detector.detect(soup, fetch_result['html'])
            
            # WHOIS Analysis
            data['whois'] = self.whois_analyzer.analyze(url)
            
            # Technology Detection (basic from HTML)
            data['technologies'] = self._detect_basic_technologies(soup, fetch_result.get('headers', {}))
            
            # AI Content Analysis (optional, slower)
            if deep_analysis:
                data['content'] = self.ai_content_analyzer.analyze(fetch_result['html'], url)
            
            # Calculate overall score
            data['score'] = self._calculate_overall_score(data)
            
        except Exception as e:
            logger.error(f"Error analyzing site {url}: {e}")
            data['error'] = str(e)
        
        return data

    def _detect_basic_technologies(self, soup: BeautifulSoup, headers: Dict) -> List[str]:
        """Detect basic technologies from HTML and headers."""
        technologies = []
        
        # Check meta tags
        for meta in soup.find_all('meta'):
            generator = meta.get('name', '').lower()
            if 'generator' in generator:
                content = meta.get('content', '')
                if content:
                    technologies.append(content)
        
        # Check script sources
        for script in soup.find_all('script', src=True):
            src = script['src'].lower()
            if 'jquery' in src:
                technologies.append('jQuery')
            if 'react' in src:
                technologies.append('React')
            if 'vue' in src:
                technologies.append('Vue.js')
            if 'angular' in src:
                technologies.append('Angular')
        
        # Check headers
        server = headers.get('server', '')
        if server:
            technologies.append(f"Server: {server}")
        
        powered_by = headers.get('x-powered-by', '')
        if powered_by:
            technologies.append(f"Powered by: {powered_by}")
        
        return list(set(technologies))

    def _compare_sites(
        self,
        your_site: str,
        sites_data: Dict[str, Dict]
    ) -> Dict[str, Any]:
        """Compare your site with competitors."""
        comparison = {
            'seo': {},
            'performance': {},
            'security': {},
            'content_quality': {},
            'domain_trust': {},
            'technology': {},
            'overall_scores': {}
        }
        
        your_data = sites_data.get(your_site, {})
        
        # SEO Comparison
        comparison['seo'] = self._compare_seo(your_site, sites_data)
        
        # Performance Comparison
        comparison['performance'] = self._compare_performance(your_site, sites_data)
        
        # Security Comparison
        comparison['security'] = self._compare_security(your_site, sites_data)
        
        # Content Quality Comparison
        comparison['content_quality'] = self._compare_content(your_site, sites_data)
        
        # Domain Trust Comparison
        comparison['domain_trust'] = self._compare_trust(your_site, sites_data)
        
        # Technology Comparison
        comparison['technology'] = self._compare_technology(your_site, sites_data)
        
        # Overall Scores
        for url, data in sites_data.items():
            comparison['overall_scores'][url] = data.get('score', 0)
        
        return comparison

    def _compare_seo(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare SEO metrics."""
        seo_comparison = {
            'your_score': 0,
            'best_score': 0,
            'average_score': 0,
            'ranking': 0,
            'details': {}
        }
        
        try:
            scores = []
            for url, data in sites_data.items():
                seo = data.get('seo', {})
                score = seo.get('score', 0)
                if not isinstance(score, (int, float)):
                    score = 0
                scores.append((url, score))
                
                # Safely get headings count
                headings = seo.get('headings', {})
                headings_count = 0
                if isinstance(headings, dict):
                    headings_count = sum(v for v in headings.values() if isinstance(v, (int, float)))
                
                seo_comparison['details'][url] = {
                    'score': score,
                    'title_length': seo.get('title_length', 0),
                    'meta_description_length': seo.get('meta_description_length', 0),
                    'headings_count': headings_count,
                    'has_og_tags': seo.get('has_og_tags', False),
                    'has_twitter_cards': seo.get('has_twitter_cards', False)
                }
            
            # Calculate metrics
            if scores:
                seo_comparison['your_score'] = next((s for u, s in scores if u == your_site), 0)
                seo_comparison['best_score'] = max(s for _, s in scores)
                seo_comparison['average_score'] = round(sum(s for _, s in scores) / len(scores), 1)
                
                # Ranking
                sorted_scores = sorted(scores, key=lambda x: x[1], reverse=True)
                seo_comparison['ranking'] = next((i + 1 for i, (u, _) in enumerate(sorted_scores) if u == your_site), 0)
        
        except Exception as e:
            logger.error(f"Error comparing SEO: {e}", exc_info=True)
        
        return seo_comparison

    def _compare_performance(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare performance metrics."""
        perf_comparison = {
            'your_score': 0,
            'best_score': 0,
            'average_score': 0,
            'ranking': 0,
            'details': {}
        }
        
        scores = []
        for url, data in sites_data.items():
            perf = data.get('performance', {})
            score = perf.get('score', 0)
            scores.append((url, score))
            perf_comparison['details'][url] = {
                'score': score,
                'load_time': data.get('load_time', 0),
                'load_time_category': perf.get('load_time_category', 'unknown'),
                'page_size_kb': perf.get('page_size', {}).get('html_size_kb', 0),
                'resource_count': perf.get('resources', {}).get('total', 0),
                'has_compression': perf.get('compression', {}).get('enabled', False)
            }
        
        if scores:
            perf_comparison['your_score'] = next((s for u, s in scores if u == your_site), 0)
            perf_comparison['best_score'] = max(s for _, s in scores)
            perf_comparison['average_score'] = round(sum(s for _, s in scores) / len(scores), 1)
            
            sorted_scores = sorted(scores, key=lambda x: x[1], reverse=True)
            perf_comparison['ranking'] = next((i + 1 for i, (u, _) in enumerate(sorted_scores) if u == your_site), 0)
        
        return perf_comparison

    def _compare_security(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare security headers."""
        security_comparison = {
            'your_score': 0,
            'best_score': 0,
            'average_score': 0,
            'details': {}
        }
        
        scores = []
        for url, data in sites_data.items():
            security = data.get('security', {})
            score = security.get('score', 0)
            scores.append(score)
            security_comparison['details'][url] = {
                'score': score,
                'headers_present': security.get('headers_present', 0),
                'has_hsts': security.get('headers', {}).get('strict-transport-security', {}).get('present', False),
                'has_csp': security.get('headers', {}).get('content-security-policy', {}).get('present', False)
            }
        
        if scores:
            security_comparison['your_score'] = security_comparison['details'][your_site]['score']
            security_comparison['best_score'] = max(scores)
            security_comparison['average_score'] = round(sum(scores) / len(scores), 1)
        
        return security_comparison

    def _compare_content(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare content quality."""
        content_comparison = {
            'your_score': 0,
            'best_score': 0,
            'details': {}
        }
        
        scores = []
        for url, data in sites_data.items():
            content = data.get('content', {})
            quality = content.get('content_quality', {})
            score = quality.get('score', 0)
            if score > 0:  # Only if analysis was performed
                scores.append(score)
                content_comparison['details'][url] = {
                    'score': score,
                    'word_count': quality.get('word_count', 0),
                    'readability': content.get('readability', {}).get('flesch_reading_ease', 0),
                    'sentiment': content.get('sentiment', {}).get('polarity_label', 'Unknown')
                }
        
        if scores:
            content_comparison['your_score'] = content_comparison['details'].get(your_site, {}).get('score', 0)
            content_comparison['best_score'] = max(scores)
            content_comparison['average_score'] = round(sum(scores) / len(scores), 1)
        
        return content_comparison

    def _compare_trust(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare domain trust scores."""
        trust_comparison = {
            'your_score': 0,
            'best_score': 0,
            'details': {}
        }
        
        scores = []
        for url, data in sites_data.items():
            whois = data.get('whois', {})
            trust_score = whois.get('trust_score', 0)
            scores.append(trust_score)
            trust_comparison['details'][url] = {
                'trust_score': trust_score,
                'domain_age_years': whois.get('age', {}).get('years', 0),
                'has_ssl': whois.get('ssl', {}).get('valid', False),
                'ssl_issuer': whois.get('ssl', {}).get('issuer', 'Unknown')
            }
        
        if scores:
            trust_comparison['your_score'] = trust_comparison['details'][your_site]['trust_score']
            trust_comparison['best_score'] = max(scores)
            trust_comparison['average_score'] = round(sum(scores) / len(scores), 1)
        
        return trust_comparison

    def _compare_technology(self, your_site: str, sites_data: Dict) -> Dict[str, Any]:
        """Compare technology stacks."""
        tech_comparison = {
            'common_technologies': [],
            'unique_to_competitors': [],
            'details': {}
        }
        
        your_tech = set(sites_data.get(your_site, {}).get('technologies', []))
        competitor_techs = []
        
        for url, data in sites_data.items():
            techs = data.get('technologies', [])
            tech_comparison['details'][url] = techs
            if url != your_site:
                competitor_techs.extend(techs)
        
        # Find common technologies among competitors
        if competitor_techs:
            from collections import Counter
            tech_counts = Counter(competitor_techs)
            tech_comparison['common_technologies'] = [
                tech for tech, count in tech_counts.most_common(10)
            ]
            
            # Find technologies competitors use but you don't
            competitor_tech_set = set(competitor_techs)
            tech_comparison['unique_to_competitors'] = list(
                competitor_tech_set - your_tech
            )[:10]
        
        return tech_comparison

    def _identify_gaps(self, your_site: str, sites_data: Dict) -> List[Dict[str, str]]:
        """Identify areas where you're behind competitors."""
        gaps = []
        your_data = sites_data.get(your_site, {})
        
        # SEO gaps
        your_seo_score = your_data.get('seo', {}).get('score', 0)
        best_seo = max((d.get('seo', {}).get('score', 0) for u, d in sites_data.items() if u != your_site), default=0)
        if best_seo > your_seo_score + 10:
            gaps.append({
                'category': 'SEO',
                'gap': f'{best_seo - your_seo_score} points behind best competitor',
                'severity': 'high' if best_seo - your_seo_score > 20 else 'medium'
            })
        
        # Performance gaps
        your_perf_score = your_data.get('performance', {}).get('score', 0)
        best_perf = max((d.get('performance', {}).get('score', 0) for u, d in sites_data.items() if u != your_site), default=0)
        if best_perf > your_perf_score + 10:
            gaps.append({
                'category': 'Performance',
                'gap': f'{best_perf - your_perf_score} points behind best competitor',
                'severity': 'high' if best_perf - your_perf_score > 20 else 'medium'
            })
        
        # Content gaps
        your_word_count = your_data.get('content', {}).get('content_quality', {}).get('word_count', 0)
        avg_word_count = sum(
            d.get('content', {}).get('content_quality', {}).get('word_count', 0)
            for u, d in sites_data.items() if u != your_site
        ) / max(len(sites_data) - 1, 1)
        
        if avg_word_count > your_word_count * 1.5:
            gaps.append({
                'category': 'Content Length',
                'gap': f'Your content ({your_word_count} words) is shorter than competitors (avg {int(avg_word_count)} words)',
                'severity': 'medium'
            })
        
        return gaps

    def _identify_opportunities(self, your_site: str, sites_data: Dict) -> List[Dict[str, str]]:
        """Identify opportunities based on competitor analysis."""
        opportunities = []
        your_data = sites_data.get(your_site, {})
        
        # Technology opportunities
        competitor_techs = set()
        for url, data in sites_data.items():
            if url != your_site:
                competitor_techs.update(data.get('technologies', []))
        
        your_techs = set(your_data.get('technologies', []))
        missing_techs = competitor_techs - your_techs
        
        if 'Google Analytics' in missing_techs:
            opportunities.append({
                'category': 'Analytics',
                'opportunity': 'Add Google Analytics for better insights',
                'priority': 'high'
            })
        
        if any('CDN' in tech for tech in missing_techs):
            opportunities.append({
                'category': 'Performance',
                'opportunity': 'Implement CDN for faster global delivery',
                'priority': 'high'
            })
        
        # Security opportunities
        your_security = your_data.get('security', {}).get('score', 0)
        if your_security < 70:
            opportunities.append({
                'category': 'Security',
                'opportunity': 'Improve security headers to match competitors',
                'priority': 'high'
            })
        
        return opportunities

    def _generate_recommendations(
        self,
        your_site: str,
        sites_data: Dict,
        gaps: List[Dict],
        opportunities: List[Dict]
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Based on gaps
        for gap in gaps:
            if gap['severity'] == 'high':
                recommendations.append(f"🔴 HIGH PRIORITY: {gap['category']} - {gap['gap']}")
            else:
                recommendations.append(f"🟡 {gap['category']} - {gap['gap']}")
        
        # Based on opportunities
        for opp in opportunities:
            if opp['priority'] == 'high':
                recommendations.append(f"💡 OPPORTUNITY: {opp['opportunity']}")
        
        if not recommendations:
            recommendations.append('✅ Your site is competitive with analyzed competitors!')
        
        return recommendations

    def _calculate_overall_score(self, data: Dict) -> int:
        """Calculate overall site score."""
        try:
            scores = []
            
            # SEO (30%)
            seo_data = data.get('seo', {})
            seo_score = seo_data.get('score', 0) if isinstance(seo_data, dict) else 0
            scores.append(float(seo_score) * 0.3)
            
            # Performance (25%)
            perf_data = data.get('performance', {})
            perf_score = perf_data.get('score', 0) if isinstance(perf_data, dict) else 0
            scores.append(float(perf_score) * 0.25)
            
            # Security (20%)
            security_data = data.get('security', {})
            security_score = security_data.get('score', 0) if isinstance(security_data, dict) else 0
            scores.append(float(security_score) * 0.2)
            
            # Trust (15%)
            whois_data = data.get('whois', {})
            trust_score = whois_data.get('trust_score', 0) if isinstance(whois_data, dict) else 0
            scores.append(float(trust_score) * 0.15)
            
            # Content (10%)
            content_data = data.get('content', {})
            if isinstance(content_data, dict):
                quality_data = content_data.get('content_quality', {})
                if isinstance(quality_data, dict):
                    content_score = quality_data.get('score', 0)
                    scores.append(float(content_score) * 0.1)
            
            return round(sum(scores))
        except Exception as e:
            logger.error(f"Error calculating overall score: {e}")
            return 0

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        parsed = urlparse(url)
        return parsed.netloc or parsed.path
