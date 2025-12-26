"""
Async web crawler for full website analysis.

This module provides intelligent website crawling with depth control,
URL filtering, sitemap support, and concurrent page scanning.
"""

import asyncio
from typing import Set, List, Dict, Any, Optional, Callable
from urllib.parse import urljoin, urlparse, urldefrag
from bs4 import BeautifulSoup
import re
import logging

from .async_scraper import AsyncScraper
from ..utils.rate_limiter import SmartRateLimiter

logger = logging.getLogger(__name__)


class WebCrawler:
    """
    Intelligent async web crawler with depth control and filtering.
    
    Features:
    - Concurrent page crawling
    - Depth-limited traversal
    - Internal/external link filtering
    - Sitemap.xml parsing
    - Robots.txt respect
    - Duplicate URL detection
    - Progress tracking
    """

    def __init__(
        self,
        start_url: str,
        max_depth: int = 2,
        max_pages: int = 50,
        concurrent_limit: int = 10,
        follow_external: bool = False,
        respect_robots: bool = True,
        rate_limit_delay: float = 1.0,
        user_agent: Optional[str] = None
    ):
        """
        Initialize web crawler.

        Args:
            start_url: Starting URL to crawl from.
            max_depth: Maximum depth to crawl (0 = only start page).
            max_pages: Maximum number of pages to crawl.
            concurrent_limit: Maximum concurrent requests.
            follow_external: Whether to follow external links.
            respect_robots: Whether to respect robots.txt.
            rate_limit_delay: Delay between requests to same domain.
            user_agent: Optional custom user agent.
        """
        self.start_url = start_url
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.follow_external = follow_external
        
        # Parse start domain
        parsed = urlparse(start_url)
        self.start_domain = f"{parsed.scheme}://{parsed.netloc}"
        
        # Initialize components
        self.rate_limiter = SmartRateLimiter(
            default_delay=rate_limit_delay,
            respect_robots_txt=respect_robots,
            adaptive=True
        )
        
        self.scraper = AsyncScraper(
            concurrent_limit=concurrent_limit,
            rate_limiter=self.rate_limiter,
            timeout=15
        )
        
        # Tracking sets
        self.visited_urls: Set[str] = set()
        self.queued_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()
        
        # Results storage
        self.results: List[Dict[str, Any]] = []
        
        # Statistics
        self.stats = {
            'pages_crawled': 0,
            'pages_queued': 0,
            'pages_failed': 0,
            'links_found': 0,
            'start_time': None,
            'end_time': None
        }
        
        # Progress callback
        self.progress_callback: Optional[Callable] = None

    def set_progress_callback(self, callback: Callable):
        """
        Set progress callback function.
        
        Args:
            callback: Function called with (current, total, message)
        """
        self.progress_callback = callback

    def _normalize_url(self, url: str, base_url: str) -> Optional[str]:
        """
        Normalize and validate URL.
        
        Args:
            url: URL to normalize.
            base_url: Base URL for relative links.
            
        Returns:
            Normalized absolute URL, or None if invalid.
        """
        try:
            # Remove fragment
            url, _ = urldefrag(url)
            
            # Convert to absolute URL
            url = urljoin(base_url, url)
            
            # Parse URL
            parsed = urlparse(url)
            
            # Only HTTP/HTTPS
            if parsed.scheme not in ['http', 'https']:
                return None
            
            # Filter out common non-HTML resources
            excluded_extensions = {
                '.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.ico',
                '.pdf', '.zip', '.tar', '.gz', '.rar',
                '.mp3', '.mp4', '.avi', '.mov', '.wmv',
                '.css', '.js', '.woff', '.woff2', '.ttf', '.eot',
                '.xml', '.json', '.txt'
            }
            
            path_lower = parsed.path.lower()
            if any(path_lower.endswith(ext) for ext in excluded_extensions):
                return None
            
            # Reconstruct clean URL
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if parsed.query:
                clean_url += f"?{parsed.query}"
            
            return clean_url
            
        except Exception as e:
            logger.debug(f"Error normalizing URL {url}: {e}")
            return None

    def _is_internal_url(self, url: str) -> bool:
        """Check if URL is internal to start domain."""
        return url.startswith(self.start_domain)

    def _extract_links(self, html: str, base_url: str) -> List[str]:
        """
        Extract all links from HTML content.
        
        Args:
            html: HTML content.
            base_url: Base URL for resolving relative links.
            
        Returns:
            List of normalized absolute URLs.
        """
        links = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Find all <a> tags with href
            for tag in soup.find_all('a', href=True):
                url = self._normalize_url(tag['href'], base_url)
                if url:
                    # Apply internal/external filtering
                    if self.follow_external or self._is_internal_url(url):
                        links.append(url)
            
            self.stats['links_found'] += len(links)
            
        except Exception as e:
            logger.error(f"Error extracting links from {base_url}: {e}")
        
        return links

    async def _crawl_page(self, url: str, depth: int) -> Dict[str, Any]:
        """
        Crawl a single page.
        
        Args:
            url: URL to crawl.
            depth: Current depth level.
            
        Returns:
            Dictionary with page data and extracted links.
        """
        result = {
            'url': url,
            'depth': depth,
            'status': None,
            'title': None,
            'links': [],
            'load_time': 0,
            'error': None,
            'internal': self._is_internal_url(url)
        }
        
        try:
            # Configure rate limiter for domain
            self.rate_limiter.configure_domain(url)
            
            # Fetch page
            response = await self.scraper.fetch(url)
            
            result['status'] = response['status']
            result['load_time'] = response['load_time']
            result['error'] = response['error']
            
            # Report to rate limiter
            if response['error']:
                self.rate_limiter.report_error(url)
                self.failed_urls.add(url)
                self.stats['pages_failed'] += 1
            else:
                self.rate_limiter.report_success(url)
            
            # Parse HTML if successful
            if response['html'] and 200 <= response['status'] < 300:
                soup = BeautifulSoup(response['html'], 'html.parser')
                
                # Extract title
                title_tag = soup.find('title')
                result['title'] = title_tag.get_text(strip=True) if title_tag else None
                
                # Extract links if not at max depth
                if depth < self.max_depth:
                    result['links'] = self._extract_links(response['html'], url)
            
            self.stats['pages_crawled'] += 1
            
        except Exception as e:
            logger.error(f"Error crawling {url}: {e}")
            result['error'] = str(e)
            self.failed_urls.add(url)
            self.stats['pages_failed'] += 1
        
        # Update progress
        if self.progress_callback:
            self.progress_callback(
                len(self.visited_urls),
                min(self.max_pages, len(self.queued_urls)),
                f"Crawling: {url[:50]}..."
            )
        
        return result

    async def _parse_sitemap(self, sitemap_url: str) -> List[str]:
        """
        Parse sitemap.xml for URLs.
        
        Args:
            sitemap_url: URL of sitemap.
            
        Returns:
            List of URLs from sitemap.
        """
        urls = []
        
        try:
            response = await self.scraper.fetch(sitemap_url)
            
            if response['html'] and response['status'] == 200:
                soup = BeautifulSoup(response['html'], 'xml')
                
                # Extract <loc> tags
                for loc in soup.find_all('loc'):
                    url = self._normalize_url(loc.get_text(strip=True), sitemap_url)
                    if url:
                        urls.append(url)
                
                logger.info(f"Found {len(urls)} URLs in sitemap")
        
        except Exception as e:
            logger.debug(f"Error parsing sitemap {sitemap_url}: {e}")
        
        return urls

    async def crawl(self) -> List[Dict[str, Any]]:
        """
        Start crawling from start_url.
        
        Returns:
            List of crawled page results.
        """
        import time
        self.stats['start_time'] = time.time()
        
        # Initialize scraper session
        await self.scraper.create_session()
        
        try:
            # Add start URL to queue
            self.queued_urls.add(self.start_url)
            self.stats['pages_queued'] = 1
            
            # Try to load sitemap
            sitemap_url = f"{self.start_domain}/sitemap.xml"
            logger.info(f"Checking for sitemap at {sitemap_url}")
            sitemap_urls = await self._parse_sitemap(sitemap_url)
            
            # Add sitemap URLs to queue (limited)
            for url in sitemap_urls[:self.max_pages]:
                if url not in self.queued_urls and url not in self.visited_urls:
                    self.queued_urls.add(url)
                    self.stats['pages_queued'] += 1
            
            # BFS crawling with depth tracking
            depth_queue = [(self.start_url, 0)]  # (url, depth)
            
            while depth_queue and len(self.visited_urls) < self.max_pages:
                # Get next batch of URLs at same depth
                current_depth = depth_queue[0][1] if depth_queue else 0
                batch = []
                
                while depth_queue and len(batch) < self.scraper.concurrent_limit:
                    url, depth = depth_queue.pop(0)
                    
                    # Skip if already visited
                    if url in self.visited_urls:
                        continue
                    
                    # Skip if max pages reached
                    if len(self.visited_urls) >= self.max_pages:
                        break
                    
                    batch.append((url, depth))
                    self.visited_urls.add(url)
                
                if not batch:
                    break
                
                # Crawl batch concurrently
                tasks = [self._crawl_page(url, depth) for url, depth in batch]
                batch_results = await asyncio.gather(*tasks)
                
                # Process results and queue new links
                for result in batch_results:
                    self.results.append(result)
                    
                    # Queue discovered links
                    if result['links'] and result['depth'] < self.max_depth:
                        for link in result['links']:
                            if (link not in self.visited_urls and 
                                link not in self.queued_urls and
                                len(self.queued_urls) < self.max_pages * 2):
                                
                                self.queued_urls.add(link)
                                depth_queue.append((link, result['depth'] + 1))
                                self.stats['pages_queued'] += 1
            
            self.stats['end_time'] = time.time()
            
            # Log final statistics
            duration = self.stats['end_time'] - self.stats['start_time']
            logger.info(
                f"Crawl completed: {self.stats['pages_crawled']} pages in {duration:.1f}s "
                f"({self.stats['pages_crawled']/duration:.1f} pages/s)"
            )
            
        finally:
            await self.scraper.close_session()
        
        return self.results

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get crawl statistics.
        
        Returns:
            Dictionary with statistics.
        """
        stats = self.stats.copy()
        
        if stats['start_time'] and stats['end_time']:
            stats['duration'] = stats['end_time'] - stats['start_time']
            stats['pages_per_second'] = (
                stats['pages_crawled'] / stats['duration']
                if stats['duration'] > 0 else 0
            )
        
        stats['unique_urls_found'] = len(self.visited_urls) + len(self.queued_urls)
        stats['success_rate'] = (
            (stats['pages_crawled'] - stats['pages_failed']) / stats['pages_crawled'] * 100
            if stats['pages_crawled'] > 0 else 0
        )
        
        return stats

    def get_url_tree(self) -> Dict[str, List[str]]:
        """
        Get URL tree showing link relationships.
        
        Returns:
            Dictionary mapping URLs to their discovered links.
        """
        tree = {}
        for result in self.results:
            tree[result['url']] = result['links']
        return tree

    def get_failed_urls(self) -> List[Dict[str, Any]]:
        """
        Get list of failed URLs with error details.
        
        Returns:
            List of failed page results.
        """
        return [r for r in self.results if r['error']]

    def get_internal_links(self) -> List[str]:
        """Get list of internal URLs discovered."""
        return [url for url in self.visited_urls if self._is_internal_url(url)]

    def get_external_links(self) -> List[str]:
        """Get list of external URLs discovered."""
        return [url for url in self.visited_urls if not self._is_internal_url(url)]


# Convenience function
async def crawl_website(
    url: str,
    max_depth: int = 2,
    max_pages: int = 50,
    concurrent: int = 10,
    progress_callback: Optional[Callable] = None
) -> List[Dict[str, Any]]:
    """
    Convenience function to crawl a website.
    
    Args:
        url: Starting URL.
        max_depth: Maximum crawl depth.
        max_pages: Maximum pages to crawl.
        concurrent: Concurrent request limit.
        progress_callback: Optional progress callback.
        
    Returns:
        List of crawled page results.
    """
    crawler = WebCrawler(
        start_url=url,
        max_depth=max_depth,
        max_pages=max_pages,
        concurrent_limit=concurrent
    )
    
    if progress_callback:
        crawler.set_progress_callback(progress_callback)
    
    return await crawler.crawl()
