"""
Sitemap parser and generator for Webzor.

Parse XML sitemaps and generate sitemaps from extracted links.
"""

import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
import requests
from datetime import datetime

logger = logging.getLogger(__name__)


class SitemapParser:
    """Parse and generate XML sitemaps."""

    def __init__(self, base_url: str):
        """
        Initialize the sitemap parser.

        Args:
            base_url: Base URL of the website.
        """
        self.base_url = base_url
        self.sitemap_url = urljoin(base_url, '/sitemap.xml')

    def parse(self, sitemap_url: Optional[str] = None) -> Dict[str, any]:
        """
        Parse sitemap XML file.

        Args:
            sitemap_url: Optional specific sitemap URL.

        Returns:
            Dictionary containing sitemap analysis.
        """
        url = sitemap_url or self.sitemap_url

        try:
            response = requests.get(url, timeout=10)
            
            if response.status_code == 404:
                return {
                    'exists': False,
                    'url': url,
                    'error': 'Sitemap not found'
                }
            
            if response.status_code != 200:
                return {
                    'exists': False,
                    'url': url,
                    'error': f'HTTP {response.status_code}'
                }

            content = response.text
            analysis = self._analyze_xml(content, url)
            
            logger.info(f"Parsed sitemap: {analysis.get('url_count', 0)} URLs, "
                       f"Type: {analysis.get('type', 'unknown')}")

            return analysis

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching sitemap: {e}")
            return {
                'exists': False,
                'url': url,
                'error': str(e)
            }

    def _analyze_xml(self, content: str, url: str) -> Dict[str, any]:
        """
        Analyze sitemap XML content.

        Args:
            content: Sitemap XML content.
            url: Sitemap URL.

        Returns:
            Dictionary with parsed information.
        """
        try:
            root = ET.fromstring(content)
            
            # Detect sitemap type
            if 'sitemapindex' in root.tag:
                return self._parse_sitemap_index(root, url)
            else:
                return self._parse_urlset(root, url)

        except ET.ParseError as e:
            logger.error(f"XML parse error: {e}")
            return {
                'exists': True,
                'url': url,
                'error': f'Invalid XML: {e}',
                'type': 'invalid'
            }

    def _parse_sitemap_index(self, root: ET.Element, url: str) -> Dict[str, any]:
        """Parse sitemap index file."""
        sitemaps = []
        
        # Handle namespaces
        ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        
        for sitemap in root.findall('.//ns:sitemap', ns):
            loc = sitemap.find('ns:loc', ns)
            lastmod = sitemap.find('ns:lastmod', ns)
            
            if loc is not None:
                sitemap_info = {'url': loc.text}
                if lastmod is not None:
                    sitemap_info['lastmod'] = lastmod.text
                sitemaps.append(sitemap_info)

        return {
            'exists': True,
            'url': url,
            'type': 'index',
            'sitemaps': sitemaps,
            'sitemap_count': len(sitemaps)
        }

    def _parse_urlset(self, root: ET.Element, url: str) -> Dict[str, any]:
        """Parse regular sitemap file."""
        urls = []
        
        # Handle namespaces
        ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        
        for url_elem in root.findall('.//ns:url', ns):
            loc = url_elem.find('ns:loc', ns)
            lastmod = url_elem.find('ns:lastmod', ns)
            changefreq = url_elem.find('ns:changefreq', ns)
            priority = url_elem.find('ns:priority', ns)
            
            if loc is not None:
                url_info = {'loc': loc.text}
                if lastmod is not None:
                    url_info['lastmod'] = lastmod.text
                if changefreq is not None:
                    url_info['changefreq'] = changefreq.text
                if priority is not None:
                    url_info['priority'] = priority.text
                urls.append(url_info)

        return {
            'exists': True,
            'url': url,
            'type': 'urlset',
            'urls': urls,
            'url_count': len(urls)
        }

    def generate(self, urls: List[str]) -> str:
        """
        Generate sitemap XML from URLs.

        Args:
            urls: List of URLs to include in sitemap.

        Returns:
            XML sitemap as string.
        """
        # Create root element
        urlset = ET.Element('urlset')
        urlset.set('xmlns', 'http://www.sitemaps.org/schemas/sitemap/0.9')

        # Add URLs
        for url in urls:
            url_elem = ET.SubElement(urlset, 'url')
            loc = ET.SubElement(url_elem, 'loc')
            loc.text = url
            
            # Add lastmod (current date)
            lastmod = ET.SubElement(url_elem, 'lastmod')
            lastmod.text = datetime.now().strftime('%Y-%m-%d')

        # Convert to string
        tree = ET.ElementTree(urlset)
        ET.indent(tree, space='  ')
        
        xml_string = ET.tostring(urlset, encoding='unicode', method='xml')
        return f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_string}'

    def discover_sitemaps(self, robots_sitemaps: List[str] = None) -> List[str]:
        """
        Discover all sitemaps for a website.

        Args:
            robots_sitemaps: Sitemaps found in robots.txt.

        Returns:
            List of discovered sitemap URLs.
        """
        discovered = []
        
        # Check default sitemap.xml
        result = self.parse()
        if result.get('exists'):
            discovered.append(self.sitemap_url)

        # Add sitemaps from robots.txt
        if robots_sitemaps:
            discovered.extend(robots_sitemaps)

        # Remove duplicates
        discovered = list(set(discovered))
        
        logger.info(f"Discovered {len(discovered)} sitemaps")
        return discovered
