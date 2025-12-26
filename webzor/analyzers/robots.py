"""
Robots.txt parser for Webzor.

Parse and analyze robots.txt files to extract allowed/disallowed paths,
crawl delays, and sitemap URLs.
"""

import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
import requests

logger = logging.getLogger(__name__)


class RobotsParser:
    """Parse and analyze robots.txt files."""

    def __init__(self, base_url: str):
        """
        Initialize the robots.txt parser.

        Args:
            base_url: Base URL of the website.
        """
        self.base_url = base_url
        self.robots_url = urljoin(base_url, '/robots.txt')

    def parse(self) -> Dict[str, any]:
        """
        Parse robots.txt file.

        Returns:
            Dictionary containing robots.txt analysis.
        """
        try:
            response = requests.get(self.robots_url, timeout=10)
            
            if response.status_code == 404:
                return {
                    'exists': False,
                    'url': self.robots_url,
                    'error': 'robots.txt not found'
                }
            
            if response.status_code != 200:
                return {
                    'exists': False,
                    'url': self.robots_url,
                    'error': f'HTTP {response.status_code}'
                }

            content = response.text
            analysis = self._analyze_content(content)
            analysis['exists'] = True
            analysis['url'] = self.robots_url
            analysis['size'] = len(content)

            logger.info(f"Parsed robots.txt: {len(analysis.get('sitemaps', []))} sitemaps, "
                       f"{len(analysis.get('disallowed', []))} disallowed paths")

            return analysis

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching robots.txt: {e}")
            return {
                'exists': False,
                'url': self.robots_url,
                'error': str(e)
            }

    def _analyze_content(self, content: str) -> Dict[str, any]:
        """
        Analyze robots.txt content.

        Args:
            content: robots.txt file content.

        Returns:
            Dictionary with parsed information.
        """
        lines = content.split('\n')
        
        result = {
            'user_agents': [],
            'disallowed': [],
            'allowed': [],
            'sitemaps': [],
            'crawl_delay': None,
            'rules_count': 0
        }

        current_user_agent = None

        for line in lines:
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue

            # Split on first colon
            if ':' not in line:
                continue

            directive, value = line.split(':', 1)
            directive = directive.strip().lower()
            value = value.strip()

            if directive == 'user-agent':
                current_user_agent = value
                if value not in result['user_agents']:
                    result['user_agents'].append(value)

            elif directive == 'disallow':
                if value:
                    result['disallowed'].append({
                        'path': value,
                        'user_agent': current_user_agent or '*'
                    })
                    result['rules_count'] += 1

            elif directive == 'allow':
                if value:
                    result['allowed'].append({
                        'path': value,
                        'user_agent': current_user_agent or '*'
                    })
                    result['rules_count'] += 1

            elif directive == 'sitemap':
                if value:
                    result['sitemaps'].append(value)

            elif directive == 'crawl-delay':
                try:
                    result['crawl_delay'] = float(value)
                except ValueError:
                    pass

        return result

    def get_sitemaps(self) -> List[str]:
        """
        Get sitemap URLs from robots.txt.

        Returns:
            List of sitemap URLs.
        """
        analysis = self.parse()
        return analysis.get('sitemaps', [])

    def is_path_allowed(self, path: str, user_agent: str = '*') -> bool:
        """
        Check if a path is allowed for crawling.

        Args:
            path: Path to check.
            user_agent: User agent string.

        Returns:
            True if path is allowed, False otherwise.
        """
        analysis = self.parse()
        
        if not analysis.get('exists'):
            return True  # If no robots.txt, everything is allowed

        # Check disallowed paths
        for rule in analysis.get('disallowed', []):
            if rule['user_agent'] in [user_agent, '*']:
                if path.startswith(rule['path']):
                    return False

        # Check allowed paths
        for rule in analysis.get('allowed', []):
            if rule['user_agent'] in [user_agent, '*']:
                if path.startswith(rule['path']):
                    return True

        return True
