"""
Broken links checker for Webzor.

Check all links on a page for HTTP errors, redirects, and timeouts.
"""

import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

logger = logging.getLogger(__name__)


class BrokenLinksChecker:
    """Check links for errors and broken status."""

    def __init__(self, base_url: str, timeout: int = 5, max_workers: int = 10):
        """
        Initialize the broken links checker.

        Args:
            base_url: Base URL of the website.
            timeout: Request timeout in seconds.
            max_workers: Maximum concurrent workers for checking links.
        """
        self.base_url = base_url
        self.timeout = timeout
        self.max_workers = max_workers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Webzor Link Checker/1.1.0'
        })

    def check_links(self, links: List[str], check_external: bool = False) -> Dict[str, any]:
        """
        Check a list of links for broken status.

        Args:
            links: List of URLs to check.
            check_external: Whether to check external links (slower).

        Returns:
            Dictionary with link status information.
        """
        start_time = time.time()
        
        result = {
            'total_checked': 0,
            'working': [],
            'broken': [],
            'redirects': [],
            'timeouts': [],
            'ssl_errors': [],
            'summary': {
                'working_count': 0,
                'broken_count': 0,
                'redirect_count': 0,
                'timeout_count': 0,
                'ssl_error_count': 0,
                'error_rate': 0.0
            }
        }

        # Filter links based on check_external
        links_to_check = self._filter_links(links, check_external)
        result['total_checked'] = len(links_to_check)

        if not links_to_check:
            logger.info("No links to check")
            return result

        logger.info(f"Checking {len(links_to_check)} links with {self.max_workers} workers...")

        # Check links concurrently
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_url = {executor.submit(self._check_link, url): url for url in links_to_check}
            
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    link_status = future.result()
                    
                    if link_status['status'] == 'working':
                        result['working'].append(link_status)
                    elif link_status['status'] == 'broken':
                        result['broken'].append(link_status)
                    elif link_status['status'] == 'redirect':
                        result['redirects'].append(link_status)
                    elif link_status['status'] == 'timeout':
                        result['timeouts'].append(link_status)
                    elif link_status['status'] == 'ssl_error':
                        result['ssl_errors'].append(link_status)
                        
                except Exception as e:
                    logger.error(f"Error checking {url}: {e}")

        # Calculate summary
        result['summary']['working_count'] = len(result['working'])
        result['summary']['broken_count'] = len(result['broken'])
        result['summary']['redirect_count'] = len(result['redirects'])
        result['summary']['timeout_count'] = len(result['timeouts'])
        result['summary']['ssl_error_count'] = len(result['ssl_errors'])
        
        if result['total_checked'] > 0:
            error_count = (result['summary']['broken_count'] + 
                          result['summary']['timeout_count'] + 
                          result['summary']['ssl_error_count'])
            result['summary']['error_rate'] = (error_count / result['total_checked']) * 100

        elapsed = time.time() - start_time
        result['check_time'] = elapsed
        
        logger.info(f"Link check complete in {elapsed:.2f}s - "
                   f"Working: {result['summary']['working_count']}, "
                   f"Broken: {result['summary']['broken_count']}, "
                   f"Redirects: {result['summary']['redirect_count']}")

        return result

    def _filter_links(self, links: List[str], check_external: bool) -> List[str]:
        """Filter links based on checking criteria."""
        base_domain = urlparse(self.base_url).netloc
        filtered = []
        
        for link in links:
            # Skip non-HTTP links
            if not link.startswith(('http://', 'https://')):
                continue
            
            # Skip anchors and javascript
            if link.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
                continue
            
            link_domain = urlparse(link).netloc
            
            # If not checking external, only include same domain
            if not check_external:
                if link_domain == base_domain or not link_domain:
                    filtered.append(link)
            else:
                filtered.append(link)
        
        # Remove duplicates
        return list(set(filtered))

    def _check_link(self, url: str) -> Dict[str, any]:
        """
        Check a single link.

        Args:
            url: URL to check.

        Returns:
            Dictionary with link status.
        """
        link_info = {
            'url': url,
            'status': 'unknown',
            'status_code': None,
            'response_time': None,
            'error': None,
            'redirect_url': None
        }

        try:
            start = time.time()
            response = self.session.head(
                url, 
                timeout=self.timeout, 
                allow_redirects=True,
                verify=True
            )
            response_time = time.time() - start
            
            link_info['status_code'] = response.status_code
            link_info['response_time'] = response_time

            # Check if it's a redirect
            if response.history:
                link_info['status'] = 'redirect'
                link_info['redirect_url'] = response.url
                link_info['redirect_count'] = len(response.history)
            
            # Check status code
            elif 200 <= response.status_code < 300:
                link_info['status'] = 'working'
            elif 400 <= response.status_code < 600:
                link_info['status'] = 'broken'
                link_info['error'] = f"HTTP {response.status_code}"
            else:
                link_info['status'] = 'working'  # 3xx codes

        except requests.exceptions.SSLError as e:
            link_info['status'] = 'ssl_error'
            link_info['error'] = 'SSL Certificate Error'
            
        except requests.exceptions.Timeout:
            link_info['status'] = 'timeout'
            link_info['error'] = f'Timeout after {self.timeout}s'
            
        except requests.exceptions.ConnectionError as e:
            link_info['status'] = 'broken'
            link_info['error'] = 'Connection Error'
            
        except requests.exceptions.RequestException as e:
            link_info['status'] = 'broken'
            link_info['error'] = str(e)[:100]
            
        except Exception as e:
            link_info['status'] = 'broken'
            link_info['error'] = str(e)[:100]

        return link_info

    def get_health_score(self, check_result: Dict) -> int:
        """
        Calculate link health score (0-100).

        Args:
            check_result: Result from check_links().

        Returns:
            Health score.
        """
        if check_result['total_checked'] == 0:
            return 100

        working = check_result['summary']['working_count']
        redirects = check_result['summary']['redirect_count']
        total = check_result['total_checked']

        # Working links get full points, redirects get half points
        score = ((working + (redirects * 0.5)) / total) * 100
        
        return int(score)

    def get_recommendations(self, check_result: Dict) -> List[str]:
        """Generate recommendations based on check results."""
        recommendations = []
        
        summary = check_result['summary']
        
        if summary['broken_count'] > 0:
            recommendations.append(
                f"Fix {summary['broken_count']} broken link(s) to improve user experience"
            )
        
        if summary['timeout_count'] > 0:
            recommendations.append(
                f"Investigate {summary['timeout_count']} slow/timeout link(s)"
            )
        
        if summary['ssl_error_count'] > 0:
            recommendations.append(
                f"Fix SSL certificate issues on {summary['ssl_error_count']} link(s)"
            )
        
        if summary['redirect_count'] > 5:
            recommendations.append(
                f"Update {summary['redirect_count']} redirecting links to point directly to final URLs"
            )
        
        if summary['error_rate'] > 10:
            recommendations.append(
                f"High error rate ({summary['error_rate']:.1f}%) - conduct comprehensive link audit"
            )

        return recommendations
