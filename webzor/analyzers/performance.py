"""
Performance metrics analyzer for Webzor.

Measure website performance including load time, page size, resource count,
and generate performance scores.
"""

import logging
from typing import Dict, List, Optional
import time
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class PerformanceAnalyzer:
    """Analyze website performance metrics."""

    def __init__(self, url: str):
        """
        Initialize the performance analyzer.

        Args:
            url: URL being analyzed.
        """
        self.url = url

    def analyze(self, soup: BeautifulSoup, response_data: Dict, 
                html_content: str = None) -> Dict[str, any]:
        """
        Analyze website performance.

        Args:
            soup: BeautifulSoup object.
            response_data: Response data with timing information.
            html_content: Raw HTML content.

        Returns:
            Dictionary with performance metrics.
        """
        metrics = {
            'load_time': self._get_load_time(response_data),
            'page_size': self._calculate_page_size(html_content, response_data),
            'resource_count': self._count_resources(soup),
            'dom_size': self._analyze_dom(soup),
            'compression': self._check_compression(response_data),
            'caching': self._analyze_caching(response_data),
            'http_version': self._get_http_version(response_data),
            'score': 0,  # Will be calculated
            'grade': 'F'
        }

        # Calculate performance score
        metrics['score'] = self._calculate_score(metrics)
        metrics['grade'] = self._get_grade(metrics['score'])
        
        # Generate recommendations
        metrics['issues'] = self._identify_issues(metrics)
        metrics['recommendations'] = self._generate_recommendations(metrics)

        logger.info(f"Performance analysis complete. Score: {metrics['score']}/100, Grade: {metrics['grade']}")

        return metrics

    def _get_load_time(self, response_data: Dict) -> Dict[str, any]:
        """Get page load time metrics."""
        elapsed = response_data.get('elapsed', 0)
        
        # Categorize load time
        if elapsed < 1.0:
            status = 'excellent'
        elif elapsed < 2.0:
            status = 'good'
        elif elapsed < 3.0:
            status = 'moderate'
        else:
            status = 'slow'

        return {
            'total_seconds': elapsed,
            'milliseconds': int(elapsed * 1000),
            'status': status
        }

    def _calculate_page_size(self, html_content: str, response_data: Dict) -> Dict[str, any]:
        """Calculate page size and transfer size."""
        if html_content:
            html_size = len(html_content.encode('utf-8'))
        else:
            html_size = 0

        # Get actual transfer size from headers if available
        headers = response_data.get('headers', {})
        content_length = headers.get('Content-Length')
        
        if content_length:
            try:
                transfer_size = int(content_length)
            except:
                transfer_size = html_size
        else:
            transfer_size = html_size

        # Calculate compression ratio
        if html_size > 0 and transfer_size > 0:
            compression_ratio = (1 - (transfer_size / html_size)) * 100
        else:
            compression_ratio = 0

        # Size categories
        size_mb = html_size / (1024 * 1024)
        if size_mb < 0.5:
            size_status = 'excellent'
        elif size_mb < 1.0:
            size_status = 'good'
        elif size_mb < 2.0:
            size_status = 'moderate'
        else:
            size_status = 'large'

        return {
            'html_bytes': html_size,
            'html_kb': html_size / 1024,
            'html_mb': size_mb,
            'transfer_bytes': transfer_size,
            'transfer_kb': transfer_size / 1024,
            'compression_ratio': compression_ratio,
            'status': size_status
        }

    def _count_resources(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Count page resources."""
        resources = {
            'scripts': len(soup.find_all('script', src=True)),
            'stylesheets': len(soup.find_all('link', rel='stylesheet')),
            'images': len(soup.find_all('img')),
            'iframes': len(soup.find_all('iframe')),
            'videos': len(soup.find_all('video')),
            'audios': len(soup.find_all('audio')),
            'links': len(soup.find_all('a')),
            'forms': len(soup.find_all('form'))
        }

        resources['total_external'] = (resources['scripts'] + 
                                       resources['stylesheets'] + 
                                       resources['images'])
        
        resources['total_all'] = sum(resources.values())

        # Assess resource count
        if resources['total_external'] < 20:
            resources['status'] = 'excellent'
        elif resources['total_external'] < 40:
            resources['status'] = 'good'
        elif resources['total_external'] < 60:
            resources['status'] = 'moderate'
        else:
            resources['status'] = 'excessive'

        return resources

    def _analyze_dom(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze DOM structure and size."""
        all_elements = soup.find_all()
        
        # Calculate DOM depth
        max_depth = self._calculate_max_depth(soup)

        # Count different element types
        element_counts = {}
        for elem in all_elements:
            tag = elem.name
            element_counts[tag] = element_counts.get(tag, 0) + 1

        dom_size = len(all_elements)

        # Assess DOM size
        if dom_size < 500:
            status = 'excellent'
        elif dom_size < 1000:
            status = 'good'
        elif dom_size < 1500:
            status = 'moderate'
        else:
            status = 'large'

        return {
            'total_elements': dom_size,
            'max_depth': max_depth,
            'unique_tags': len(element_counts),
            'status': status
        }

    def _calculate_max_depth(self, element, depth=0) -> int:
        """Calculate maximum depth of DOM tree."""
        if not hasattr(element, 'children'):
            return depth
        
        max_child_depth = depth
        for child in element.children:
            if hasattr(child, 'name'):
                child_depth = self._calculate_max_depth(child, depth + 1)
                max_child_depth = max(max_child_depth, child_depth)
        
        return max_child_depth

    def _check_compression(self, response_data: Dict) -> Dict[str, any]:
        """Check if compression is enabled."""
        headers = response_data.get('headers', {})
        content_encoding = headers.get('Content-Encoding', '').lower()

        enabled = content_encoding in ['gzip', 'deflate', 'br', 'brotli']

        return {
            'enabled': enabled,
            'type': content_encoding if enabled else None,
            'status': 'good' if enabled else 'missing'
        }

    def _analyze_caching(self, response_data: Dict) -> Dict[str, any]:
        """Analyze caching headers."""
        headers = response_data.get('headers', {})
        
        cache_control = headers.get('Cache-Control', '')
        expires = headers.get('Expires', '')
        etag = headers.get('ETag', '')
        last_modified = headers.get('Last-Modified', '')

        has_cache_control = bool(cache_control)
        has_expires = bool(expires)
        has_etag = bool(etag)
        has_last_modified = bool(last_modified)

        # Check if caching is properly configured
        if has_cache_control or has_expires:
            if 'no-cache' in cache_control.lower() or 'no-store' in cache_control.lower():
                status = 'disabled'
            else:
                status = 'enabled'
        else:
            status = 'missing'

        return {
            'cache_control': cache_control,
            'expires': expires,
            'etag': etag,
            'last_modified': last_modified,
            'has_cache_headers': has_cache_control or has_expires,
            'has_validation_headers': has_etag or has_last_modified,
            'status': status
        }

    def _get_http_version(self, response_data: Dict) -> str:
        """Get HTTP version used."""
        # Try to get from response object
        response = response_data.get('response')
        if response and hasattr(response, 'raw') and hasattr(response.raw, 'version'):
            version = response.raw.version
            if version == 11:
                return 'HTTP/1.1'
            elif version == 20:
                return 'HTTP/2'
            elif version == 30:
                return 'HTTP/3'
        
        return 'HTTP/1.1'  # Default assumption

    def _calculate_score(self, metrics: Dict) -> int:
        """Calculate overall performance score (0-100)."""
        score = 0

        # Load time (30 points)
        load_time = metrics['load_time']['total_seconds']
        if load_time < 1.0:
            score += 30
        elif load_time < 2.0:
            score += 25
        elif load_time < 3.0:
            score += 20
        else:
            score += 10

        # Page size (20 points)
        size_mb = metrics['page_size']['html_mb']
        if size_mb < 0.5:
            score += 20
        elif size_mb < 1.0:
            score += 15
        elif size_mb < 2.0:
            score += 10
        else:
            score += 5

        # Resource count (15 points)
        resource_count = metrics['resource_count']['total_external']
        if resource_count < 20:
            score += 15
        elif resource_count < 40:
            score += 12
        elif resource_count < 60:
            score += 8
        else:
            score += 4

        # DOM size (10 points)
        dom_size = metrics['dom_size']['total_elements']
        if dom_size < 500:
            score += 10
        elif dom_size < 1000:
            score += 8
        elif dom_size < 1500:
            score += 5
        else:
            score += 2

        # Compression (15 points)
        if metrics['compression']['enabled']:
            score += 15

        # Caching (10 points)
        if metrics['caching']['status'] == 'enabled':
            score += 10
        elif metrics['caching']['has_validation_headers']:
            score += 5

        return min(score, 100)

    def _get_grade(self, score: int) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'

    def _identify_issues(self, metrics: Dict) -> List[str]:
        """Identify performance issues."""
        issues = []

        # Load time issues
        if metrics['load_time']['status'] == 'slow':
            issues.append(f"Slow load time: {metrics['load_time']['total_seconds']:.2f}s")

        # Page size issues
        if metrics['page_size']['status'] in ['moderate', 'large']:
            issues.append(f"Large page size: {metrics['page_size']['html_mb']:.2f} MB")

        # Resource count issues
        if metrics['resource_count']['status'] in ['moderate', 'excessive']:
            issues.append(f"Too many resources: {metrics['resource_count']['total_external']} external files")

        # DOM size issues
        if metrics['dom_size']['status'] in ['moderate', 'large']:
            issues.append(f"Large DOM: {metrics['dom_size']['total_elements']} elements")

        # Compression issues
        if not metrics['compression']['enabled']:
            issues.append("Compression not enabled")

        # Caching issues
        if metrics['caching']['status'] == 'missing':
            issues.append("No caching headers found")

        return issues

    def _generate_recommendations(self, metrics: Dict) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []

        if metrics['load_time']['status'] in ['moderate', 'slow']:
            recommendations.append("Optimize server response time and reduce page load time")

        if metrics['page_size']['status'] in ['moderate', 'large']:
            recommendations.append("Minimize HTML size by removing unused code and whitespace")

        if not metrics['compression']['enabled']:
            recommendations.append("Enable Gzip or Brotli compression on the server")

        if metrics['resource_count']['total_external'] > 40:
            recommendations.append("Reduce number of external resources (combine CSS/JS files)")

        if metrics['resource_count']['images'] > 20:
            recommendations.append("Optimize images (use modern formats like WebP, lazy loading)")

        if metrics['dom_size']['total_elements'] > 1000:
            recommendations.append("Simplify DOM structure and remove unnecessary elements")

        if metrics['caching']['status'] == 'missing':
            recommendations.append("Add Cache-Control headers for static resources")

        if metrics['http_version'] == 'HTTP/1.1':
            recommendations.append("Consider upgrading to HTTP/2 for better performance")

        return recommendations
