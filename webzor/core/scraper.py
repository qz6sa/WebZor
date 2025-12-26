"""
Main scraping engine for Webzor.

This module handles HTTP requests, async scraping, and Cloudflare bypass.
"""

import asyncio
from typing import Optional, List, Dict, Any
import logging
import time
import requests
import aiohttp
import cloudscraper
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class Scraper:
    """Main web scraper with sync and async support."""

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
        backoff_factor: float = 0.3,
        use_cloudscraper: bool = False
    ):
        """
        Initialize the scraper.

        Args:
            timeout: Request timeout in seconds.
            max_retries: Maximum number of retry attempts.
            backoff_factor: Backoff factor for retries.
            use_cloudscraper: Whether to use cloudscraper for Cloudflare bypass.
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.use_cloudscraper = use_cloudscraper
        
        # Setup session with retry strategy
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry strategy.

        Returns:
            Configured requests session.
        """
        if self.use_cloudscraper:
            session = cloudscraper.create_scraper()
        else:
            session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=self.backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def fetch(self, url: str, headers: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        """
        Fetch a single URL synchronously.

        Args:
            url: URL to fetch.
            headers: Optional custom headers.

        Returns:
            Dictionary with response data or None if failed.
        """
        try:
            # Merge custom headers with defaults
            request_headers = {**self.DEFAULT_HEADERS}
            if headers:
                request_headers.update(headers)

            logger.info(f"Fetching: {url}")
            start_time = time.time()

            response = self.session.get(
                url,
                headers=request_headers,
                timeout=self.timeout,
                allow_redirects=True
            )

            elapsed = time.time() - start_time

            # Check if request was successful
            response.raise_for_status()

            logger.info(f"Successfully fetched {url} in {elapsed:.2f}s "
                       f"(Status: {response.status_code})")

            # Get content - requests should handle decoding automatically
            # But sometimes Brotli encoding causes issues, so we handle it explicitly
            try:
                content = response.text
                # Check if content seems corrupted (contains many non-printable chars)
                if len(content) > 0:
                    non_printable = sum(1 for c in content[:1000] if ord(c) > 127 or (ord(c) < 32 and c not in '\n\r\t'))
                    if non_printable > 500:  # More than 50% non-printable suggests encoding issue
                        # Try to decode manually
                        logger.warning("Content appears corrupted, attempting manual decode")
                        import brotli
                        content = brotli.decompress(response.content).decode('utf-8')
            except Exception as e:
                logger.warning(f"Error handling content encoding: {e}, using response.text")
                content = response.text

            return {
                'url': url,
                'final_url': response.url,
                'status_code': response.status_code,
                'content': content,
                'headers': dict(response.headers),
                'elapsed': elapsed,
                'success': True,
                'error': None,
                'response': response  # Store response object for analyzers
            }

        except requests.exceptions.Timeout:
            logger.error(f"Timeout error for {url}")
            return self._error_response(url, "Timeout")

        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error for {url}")
            return self._error_response(url, "Connection error")

        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error for {url}: {e}")
            return self._error_response(url, f"HTTP {e.response.status_code}")

        except Exception as e:
            logger.error(f"Unexpected error for {url}: {e}")
            return self._error_response(url, str(e))

    async def fetch_async(
        self,
        url: str,
        session: aiohttp.ClientSession,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Fetch a single URL asynchronously.

        Args:
            url: URL to fetch.
            session: aiohttp ClientSession.
            headers: Optional custom headers.

        Returns:
            Dictionary with response data.
        """
        try:
            # Merge custom headers with defaults
            request_headers = {**self.DEFAULT_HEADERS}
            if headers:
                request_headers.update(headers)

            logger.info(f"Async fetching: {url}")
            start_time = time.time()

            async with session.get(
                url,
                headers=request_headers,
                timeout=aiohttp.ClientTimeout(total=self.timeout),
                allow_redirects=True
            ) as response:
                content = await response.text()
                elapsed = time.time() - start_time

                logger.info(f"Successfully fetched {url} in {elapsed:.2f}s "
                           f"(Status: {response.status})")

                return {
                    'url': url,
                    'final_url': str(response.url),
                    'status_code': response.status,
                    'content': content,
                    'headers': dict(response.headers),
                    'elapsed': elapsed,
                    'success': True,
                    'error': None
                }

        except asyncio.TimeoutError:
            logger.error(f"Timeout error for {url}")
            return self._error_response(url, "Timeout")

        except aiohttp.ClientError as e:
            logger.error(f"Client error for {url}: {e}")
            return self._error_response(url, str(e))

        except Exception as e:
            logger.error(f"Unexpected error for {url}: {e}")
            return self._error_response(url, str(e))

    async def fetch_multiple_async(
        self,
        urls: List[str],
        headers: Optional[Dict[str, str]] = None,
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Fetch multiple URLs asynchronously with concurrency limit.

        Args:
            urls: List of URLs to fetch.
            headers: Optional custom headers.
            max_concurrent: Maximum concurrent requests.

        Returns:
            List of response dictionaries.
        """
        async with aiohttp.ClientSession() as session:
            # Create semaphore for concurrency control
            semaphore = asyncio.Semaphore(max_concurrent)

            async def fetch_with_semaphore(url: str):
                async with semaphore:
                    return await self.fetch_async(url, session, headers)

            # Fetch all URLs concurrently
            tasks = [fetch_with_semaphore(url) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Handle exceptions
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Error fetching {urls[i]}: {result}")
                    processed_results.append(self._error_response(urls[i], str(result)))
                else:
                    processed_results.append(result)

            return processed_results

    def fetch_multiple(
        self,
        urls: List[str],
        headers: Optional[Dict[str, str]] = None,
        use_async: bool = True,
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Fetch multiple URLs (async or sync).

        Args:
            urls: List of URLs to fetch.
            headers: Optional custom headers.
            use_async: Whether to use async fetching.
            max_concurrent: Maximum concurrent requests (async only).

        Returns:
            List of response dictionaries.
        """
        if use_async:
            return asyncio.run(self.fetch_multiple_async(urls, headers, max_concurrent))
        else:
            results = []
            for url in urls:
                results.append(self.fetch(url, headers))
            return results

    def _error_response(self, url: str, error: str) -> Dict[str, Any]:
        """
        Create an error response dictionary.

        Args:
            url: The URL that failed.
            error: Error message.

        Returns:
            Error response dictionary.
        """
        return {
            'url': url,
            'final_url': url,
            'status_code': None,
            'content': None,
            'headers': {},
            'elapsed': 0,
            'success': False,
            'error': error
        }

    def close(self):
        """Close the session."""
        self.session.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
