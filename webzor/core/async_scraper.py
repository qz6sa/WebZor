"""
Async scraping engine for Webzor.

This module provides high-performance async HTTP requests with connection pooling,
smart retries, and concurrent request handling.
"""

import asyncio
import aiohttp
import time
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse
import logging
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class AsyncScraper:
    """High-performance async web scraper with connection pooling."""

    DEFAULT_HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                     '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }

    def __init__(
        self,
        timeout: int = 10,
        max_retries: int = 3,
        concurrent_limit: int = 10,
        rate_limiter=None
    ):
        """
        Initialize async scraper.

        Args:
            timeout: Request timeout in seconds.
            max_retries: Maximum retry attempts per request.
            concurrent_limit: Maximum concurrent connections.
            rate_limiter: Optional rate limiter instance.
        """
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.max_retries = max_retries
        self.concurrent_limit = concurrent_limit
        self.rate_limiter = rate_limiter
        self.session: Optional[aiohttp.ClientSession] = None
        self._semaphore = asyncio.Semaphore(concurrent_limit)

    async def __aenter__(self):
        """Context manager entry."""
        await self.create_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        await self.close_session()

    async def create_session(self):
        """Create aiohttp session with connection pooling."""
        if self.session is None:
            connector = aiohttp.TCPConnector(
                limit=self.concurrent_limit,
                limit_per_host=5,
                ttl_dns_cache=300,
                enable_cleanup_closed=True
            )
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=self.timeout,
                headers=self.DEFAULT_HEADERS,
                trust_env=True
            )
            logger.debug(f"Created async session with limit={self.concurrent_limit}")

    async def close_session(self):
        """Close aiohttp session."""
        if self.session:
            await self.session.close()
            # Give time for connections to close gracefully
            await asyncio.sleep(0.1)
            self.session = None
            logger.debug("Closed async session")

    async def fetch(
        self,
        url: str,
        method: str = 'GET',
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Fetch a single URL asynchronously with retries.

        Args:
            url: URL to fetch.
            method: HTTP method (GET, POST, etc).
            headers: Optional custom headers.
            **kwargs: Additional arguments for aiohttp request.

        Returns:
            Dictionary with response data:
            {
                'url': str,
                'status': int,
                'html': str,
                'headers': dict,
                'load_time': float,
                'error': Optional[str]
            }
        """
        if not self.session:
            await self.create_session()

        # Merge headers
        request_headers = {**self.DEFAULT_HEADERS}
        if headers:
            request_headers.update(headers)

        result = {
            'url': url,
            'status': None,
            'html': None,
            'headers': {},
            'load_time': 0,
            'error': None
        }

        async with self._semaphore:
            # Apply rate limiting
            if self.rate_limiter:
                await self.rate_limiter.wait_async(url)

            # Retry loop
            for attempt in range(self.max_retries):
                start_time = time.time()
                try:
                    async with self.session.request(
                        method,
                        url,
                        headers=request_headers,
                        allow_redirects=True,
                        **kwargs
                    ) as response:
                        result['status'] = response.status
                        result['headers'] = dict(response.headers)
                        result['load_time'] = time.time() - start_time

                        # Only read content for successful responses
                        if 200 <= response.status < 300:
                            try:
                                result['html'] = await response.text()
                            except UnicodeDecodeError:
                                # Try with latin-1 encoding
                                content = await response.read()
                                result['html'] = content.decode('latin-1', errors='ignore')

                        logger.debug(
                            f"Fetched {url} - Status: {result['status']}, "
                            f"Time: {result['load_time']:.2f}s, Attempt: {attempt + 1}"
                        )
                        return result

                except asyncio.TimeoutError:
                    result['error'] = 'Timeout'
                    logger.warning(f"Timeout fetching {url} (attempt {attempt + 1})")

                except aiohttp.ClientError as e:
                    result['error'] = f'Client error: {str(e)}'
                    logger.warning(f"Client error fetching {url}: {e} (attempt {attempt + 1})")

                except Exception as e:
                    result['error'] = f'Unexpected error: {str(e)}'
                    logger.error(f"Unexpected error fetching {url}: {e}")
                    break  # Don't retry on unexpected errors

                # Exponential backoff before retry
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)

        return result

    async def fetch_many(
        self,
        urls: List[str],
        method: str = 'GET',
        headers: Optional[Dict[str, str]] = None,
        progress_callback=None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Fetch multiple URLs concurrently.

        Args:
            urls: List of URLs to fetch.
            method: HTTP method.
            headers: Optional custom headers.
            progress_callback: Optional callback(completed, total) for progress updates.
            **kwargs: Additional arguments for requests.

        Returns:
            List of result dictionaries.
        """
        if not self.session:
            await self.create_session()

        total = len(urls)
        completed = 0
        results = []

        async def fetch_with_progress(url):
            nonlocal completed
            result = await self.fetch(url, method, headers, **kwargs)
            completed += 1
            if progress_callback:
                progress_callback(completed, total)
            return result

        # Create tasks for all URLs
        tasks = [fetch_with_progress(url) for url in urls]
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle any exceptions
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error fetching {urls[i]}: {result}")
                final_results.append({
                    'url': urls[i],
                    'status': None,
                    'html': None,
                    'headers': {},
                    'load_time': 0,
                    'error': str(result)
                })
            else:
                final_results.append(result)

        return final_results

    async def fetch_with_soup(
        self,
        url: str,
        parser: str = 'html.parser',
        **kwargs
    ) -> Dict[str, Any]:
        """
        Fetch URL and parse HTML with BeautifulSoup.

        Args:
            url: URL to fetch.
            parser: BeautifulSoup parser (html.parser, lxml, html5lib).
            **kwargs: Additional arguments for fetch().

        Returns:
            Dictionary with response data and 'soup' key containing BeautifulSoup object.
        """
        result = await self.fetch(url, **kwargs)
        
        if result['html']:
            try:
                result['soup'] = BeautifulSoup(result['html'], parser)
            except Exception as e:
                logger.error(f"Error parsing HTML from {url}: {e}")
                result['soup'] = None
        else:
            result['soup'] = None

        return result

    async def check_url(self, url: str) -> Dict[str, Any]:
        """
        Quick HEAD request to check URL status.

        Args:
            url: URL to check.

        Returns:
            Dictionary with status info:
            {
                'url': str,
                'status': int,
                'reachable': bool,
                'response_time': float,
                'error': Optional[str]
            }
        """
        start_time = time.time()
        result = {
            'url': url,
            'status': None,
            'reachable': False,
            'response_time': 0,
            'error': None
        }

        try:
            async with self._semaphore:
                if self.rate_limiter:
                    await self.rate_limiter.wait_async(url)

                async with self.session.head(
                    url,
                    allow_redirects=True,
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    result['status'] = response.status
                    result['reachable'] = 200 <= response.status < 400
                    result['response_time'] = time.time() - start_time

        except asyncio.TimeoutError:
            result['error'] = 'Timeout'
        except aiohttp.ClientError as e:
            result['error'] = f'Client error: {str(e)}'
        except Exception as e:
            result['error'] = f'Error: {str(e)}'

        result['response_time'] = time.time() - start_time
        return result

    def get_stats(self) -> Dict[str, Any]:
        """
        Get current session statistics.

        Returns:
            Dictionary with session stats.
        """
        if not self.session or not self.session.connector:
            return {
                'active': False,
                'connections': 0
            }

        connector = self.session.connector
        return {
            'active': True,
            'connections': len(connector._conns),
            'concurrent_limit': self.concurrent_limit,
            'available_semaphore': self._semaphore._value
        }


# Convenience function for simple async fetching
async def fetch_url(
    url: str,
    timeout: int = 10,
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Convenience function to fetch a single URL asynchronously.

    Args:
        url: URL to fetch.
        timeout: Request timeout in seconds.
        max_retries: Maximum retry attempts.

    Returns:
        Dictionary with response data.
    """
    async with AsyncScraper(timeout=timeout, max_retries=max_retries) as scraper:
        return await scraper.fetch(url)


async def fetch_urls(
    urls: List[str],
    timeout: int = 10,
    concurrent_limit: int = 10,
    rate_limiter=None
) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch multiple URLs concurrently.

    Args:
        urls: List of URLs to fetch.
        timeout: Request timeout in seconds.
        concurrent_limit: Maximum concurrent connections.
        rate_limiter: Optional rate limiter instance.

    Returns:
        List of result dictionaries.
    """
    async with AsyncScraper(
        timeout=timeout,
        concurrent_limit=concurrent_limit,
        rate_limiter=rate_limiter
    ) as scraper:
        return await scraper.fetch_many(urls)
