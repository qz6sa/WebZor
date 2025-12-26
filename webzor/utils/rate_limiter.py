"""
Smart rate limiting implementation for Webzor.

This module provides intelligent rate limiting with robots.txt support,
domain-specific limits, adaptive throttling, and exponential backoff.
"""

import time
import asyncio
from typing import Optional, Dict
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import logging

logger = logging.getLogger(__name__)


class SmartRateLimiter:
    """
    Smart rate limiter with domain-specific rules and robots.txt support.
    
    Features:
    - Per-domain rate limiting
    - Robots.txt crawl-delay parsing
    - Adaptive throttling on errors
    - Exponential backoff
    - Request tracking per domain
    """

    def __init__(
        self,
        default_delay: float = 1.0,
        max_requests_per_minute: int = 60,
        respect_robots_txt: bool = True,
        adaptive: bool = True
    ):
        """
        Initialize smart rate limiter.

        Args:
            default_delay: Default delay in seconds between requests.
            max_requests_per_minute: Default max requests per minute.
            respect_robots_txt: Whether to parse and respect robots.txt.
            adaptive: Whether to use adaptive throttling on errors.
        """
        self.default_delay = default_delay
        self.max_requests_per_minute = max_requests_per_minute
        self.respect_robots_txt = respect_robots_txt
        self.adaptive = adaptive
        
        # Per-domain tracking
        self.domain_limits: Dict[str, Dict] = {}  # domain -> {delay, max_rpm, last_time, timestamps}
        self.robots_cache: Dict[str, RobotFileParser] = {}  # domain -> RobotFileParser
        self.error_counts: Dict[str, int] = {}  # domain -> error count
        self.backoff_multipliers: Dict[str, float] = {}  # domain -> backoff multiplier

    def _get_domain(self, url: str) -> str:
        """Extract domain from URL."""
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"

    def _get_domain_limits(self, domain: str) -> Dict:
        """
        Get or create rate limit config for a domain.
        
        Returns:
            Dict with keys: delay, max_rpm, last_time, timestamps
        """
        if domain not in self.domain_limits:
            self.domain_limits[domain] = {
                'delay': self.default_delay,
                'max_rpm': self.max_requests_per_minute,
                'last_time': 0,
                'timestamps': []
            }
        return self.domain_limits[domain]

    def _parse_robots_txt(self, domain: str) -> Optional[float]:
        """
        Parse robots.txt for crawl-delay directive.
        
        Args:
            domain: Domain URL.
            
        Returns:
            Crawl delay in seconds, or None if not found.
        """
        if not self.respect_robots_txt:
            return None

        # Check cache
        if domain in self.robots_cache:
            rp = self.robots_cache[domain]
            crawl_delay = rp.crawl_delay('*')
            return float(crawl_delay) if crawl_delay else None

        # Fetch and parse robots.txt
        try:
            rp = RobotFileParser()
            rp.set_url(f"{domain}/robots.txt")
            rp.read()
            self.robots_cache[domain] = rp
            
            crawl_delay = rp.crawl_delay('*')
            if crawl_delay:
                logger.info(f"Found crawl-delay={crawl_delay}s in robots.txt for {domain}")
                return float(crawl_delay)
        except Exception as e:
            logger.debug(f"Could not parse robots.txt for {domain}: {e}")
            # Cache empty parser to avoid repeated failures
            self.robots_cache[domain] = RobotFileParser()
        
        return None

    def configure_domain(self, url: str):
        """
        Configure rate limits for a domain based on robots.txt.
        
        Args:
            url: URL to configure domain for.
        """
        domain = self._get_domain(url)
        limits = self._get_domain_limits(domain)
        
        # Check robots.txt for crawl-delay
        crawl_delay = self._parse_robots_txt(domain)
        if crawl_delay:
            limits['delay'] = max(limits['delay'], crawl_delay)
            logger.info(f"Set delay={limits['delay']}s for {domain}")

    def report_error(self, url: str):
        """
        Report an error for adaptive throttling.
        
        Args:
            url: URL that caused the error.
        """
        if not self.adaptive:
            return
        
        domain = self._get_domain(url)
        self.error_counts[domain] = self.error_counts.get(domain, 0) + 1
        
        # Apply exponential backoff
        error_count = self.error_counts[domain]
        self.backoff_multipliers[domain] = min(2 ** (error_count - 1), 16)  # Max 16x slowdown
        
        logger.warning(
            f"Domain {domain} has {error_count} errors, "
            f"applying {self.backoff_multipliers[domain]}x backoff"
        )

    def report_success(self, url: str):
        """
        Report successful request to reduce throttling.
        
        Args:
            url: URL that succeeded.
        """
        if not self.adaptive:
            return
        
        domain = self._get_domain(url)
        
        # Gradually reduce error count
        if domain in self.error_counts:
            self.error_counts[domain] = max(0, self.error_counts[domain] - 1)
            if self.error_counts[domain] == 0:
                self.backoff_multipliers.pop(domain, None)
                logger.info(f"Removed throttling for {domain}")

    def wait(self, url: str):
        """
        Wait if necessary to respect rate limit (synchronous).
        
        Args:
            url: URL being requested.
        """
        domain = self._get_domain(url)
        limits = self._get_domain_limits(domain)
        current_time = time.time()

        # Get effective delay with backoff
        effective_delay = limits['delay']
        if domain in self.backoff_multipliers:
            effective_delay *= self.backoff_multipliers[domain]

        # Check requests per minute limit
        if limits['max_rpm']:
            # Remove timestamps older than 1 minute
            limits['timestamps'] = [
                ts for ts in limits['timestamps']
                if current_time - ts < 60
            ]

            # Wait if we've exceeded the limit
            if len(limits['timestamps']) >= limits['max_rpm']:
                oldest = limits['timestamps'][0]
                wait_time = 60 - (current_time - oldest)
                if wait_time > 0:
                    logger.debug(f"Rate limit for {domain}: waiting {wait_time:.2f}s")
                    time.sleep(wait_time)
                    current_time = time.time()

        # Apply minimum delay between requests
        time_since_last = current_time - limits['last_time']
        if time_since_last < effective_delay:
            sleep_time = effective_delay - time_since_last
            logger.debug(f"Rate limiting {domain}: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)

        # Update tracking
        limits['last_time'] = time.time()
        limits['timestamps'].append(limits['last_time'])

    async def wait_async(self, url: str):
        """
        Wait if necessary to respect rate limit (asynchronous).
        
        Args:
            url: URL being requested.
        """
        domain = self._get_domain(url)
        limits = self._get_domain_limits(domain)
        current_time = time.time()

        # Get effective delay with backoff
        effective_delay = limits['delay']
        if domain in self.backoff_multipliers:
            effective_delay *= self.backoff_multipliers[domain]

        # Check requests per minute limit
        if limits['max_rpm']:
            # Remove timestamps older than 1 minute
            limits['timestamps'] = [
                ts for ts in limits['timestamps']
                if current_time - ts < 60
            ]

            # Wait if we've exceeded the limit
            if len(limits['timestamps']) >= limits['max_rpm']:
                oldest = limits['timestamps'][0]
                wait_time = 60 - (current_time - oldest)
                if wait_time > 0:
                    logger.debug(f"Rate limit for {domain}: waiting {wait_time:.2f}s")
                    await asyncio.sleep(wait_time)
                    current_time = time.time()

        # Apply minimum delay between requests
        time_since_last = current_time - limits['last_time']
        if time_since_last < effective_delay:
            sleep_time = effective_delay - time_since_last
            logger.debug(f"Rate limiting {domain}: sleeping {sleep_time:.2f}s")
            await asyncio.sleep(sleep_time)

        # Update tracking
        limits['last_time'] = time.time()
        limits['timestamps'].append(limits['last_time'])

    def reset(self, domain: Optional[str] = None):
        """
        Reset rate limiter state.
        
        Args:
            domain: Optional specific domain to reset, or None for all domains.
        """
        if domain:
            self.domain_limits.pop(domain, None)
            self.robots_cache.pop(domain, None)
            self.error_counts.pop(domain, None)
            self.backoff_multipliers.pop(domain, None)
        else:
            self.domain_limits.clear()
            self.robots_cache.clear()
            self.error_counts.clear()
            self.backoff_multipliers.clear()

    def get_stats(self, domain: Optional[str] = None) -> Dict:
        """
        Get rate limiter statistics.
        
        Args:
            domain: Optional specific domain, or None for all domains.
            
        Returns:
            Dictionary with statistics.
        """
        if domain:
            return {
                'domain': domain,
                'limits': self.domain_limits.get(domain, {}),
                'errors': self.error_counts.get(domain, 0),
                'backoff': self.backoff_multipliers.get(domain, 1.0)
            }
        else:
            return {
                'total_domains': len(self.domain_limits),
                'domains_with_errors': len(self.error_counts),
                'domains_throttled': len(self.backoff_multipliers),
                'domains': list(self.domain_limits.keys())
            }


# Backward compatibility alias
RateLimiter = SmartRateLimiter
