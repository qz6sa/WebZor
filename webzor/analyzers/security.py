"""
Security headers checker for Webzor.

Check and analyze HTTP security headers including CSP, HSTS,
X-Frame-Options, and other security-related headers.
"""

import logging
from typing import Dict, List, Optional
import requests

logger = logging.getLogger(__name__)


class SecurityHeadersChecker:
    """Check and analyze HTTP security headers."""

    # Security headers to check
    SECURITY_HEADERS = {
        'Strict-Transport-Security': {
            'description': 'HTTP Strict Transport Security (HSTS)',
            'severity': 'high',
            'recommendation': 'Enable HSTS to enforce HTTPS connections'
        },
        'Content-Security-Policy': {
            'description': 'Content Security Policy',
            'severity': 'high',
            'recommendation': 'Implement CSP to prevent XSS and injection attacks'
        },
        'X-Frame-Options': {
            'description': 'Clickjacking protection',
            'severity': 'medium',
            'recommendation': 'Set X-Frame-Options to DENY or SAMEORIGIN'
        },
        'X-Content-Type-Options': {
            'description': 'MIME-sniffing protection',
            'severity': 'medium',
            'recommendation': 'Set X-Content-Type-Options to nosniff'
        },
        'X-XSS-Protection': {
            'description': 'XSS filter (deprecated but still useful)',
            'severity': 'low',
            'recommendation': 'Set X-XSS-Protection to 1; mode=block'
        },
        'Referrer-Policy': {
            'description': 'Referrer information control',
            'severity': 'medium',
            'recommendation': 'Set appropriate Referrer-Policy'
        },
        'Permissions-Policy': {
            'description': 'Feature and API permissions',
            'severity': 'medium',
            'recommendation': 'Configure Permissions-Policy for browser features'
        },
        'Cross-Origin-Embedder-Policy': {
            'description': 'Cross-origin resource loading',
            'severity': 'low',
            'recommendation': 'Consider setting COEP for enhanced security'
        },
        'Cross-Origin-Opener-Policy': {
            'description': 'Cross-origin window isolation',
            'severity': 'low',
            'recommendation': 'Consider setting COOP for window isolation'
        },
        'Cross-Origin-Resource-Policy': {
            'description': 'Cross-origin resource protection',
            'severity': 'low',
            'recommendation': 'Set CORP to control resource loading'
        }
    }

    def __init__(self, url: str):
        """
        Initialize the security headers checker.

        Args:
            url: URL to check.
        """
        self.url = url

    def check(self, response: Optional[requests.Response] = None) -> Dict[str, any]:
        """
        Check security headers.

        Args:
            response: Optional existing response object.

        Returns:
            Dictionary containing security analysis.
        """
        if response is None:
            try:
                response = requests.get(self.url, timeout=10, allow_redirects=True)
            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching headers: {e}")
                return {
                    'error': str(e),
                    'score': 0
                }

        headers = response.headers
        
        analysis = {
            'url': self.url,
            'status_code': response.status_code,
            'present': {},
            'missing': {},
            'issues': [],
            'warnings': [],
            'recommendations': [],
            'score': 0
        }

        # Check each security header
        for header_name, header_info in self.SECURITY_HEADERS.items():
            if header_name in headers:
                header_value = headers[header_name]
                analysis['present'][header_name] = {
                    'value': header_value,
                    'description': header_info['description'],
                    'analysis': self._analyze_header(header_name, header_value)
                }
            else:
                analysis['missing'][header_name] = {
                    'description': header_info['description'],
                    'severity': header_info['severity'],
                    'recommendation': header_info['recommendation']
                }

        # Analyze additional headers
        analysis['additional_headers'] = self._check_additional_headers(headers)

        # Check HTTPS
        analysis['https'] = self._check_https(response)

        # Calculate security score
        analysis['score'] = self._calculate_score(analysis)

        # Generate issues and recommendations
        self._generate_issues_and_recommendations(analysis)

        logger.info(f"Security check complete. Score: {analysis['score']}/100, "
                   f"Present: {len(analysis['present'])}, Missing: {len(analysis['missing'])}")

        return analysis

    def _analyze_header(self, header_name: str, header_value: str) -> Dict[str, any]:
        """Analyze specific security header value."""
        analysis = {
            'valid': True,
            'issues': [],
            'recommendations': []
        }

        header_value_lower = header_value.lower()

        if header_name == 'Strict-Transport-Security':
            # Check max-age
            if 'max-age=' not in header_value_lower:
                analysis['issues'].append('Missing max-age directive')
                analysis['valid'] = False
            else:
                # Extract max-age value
                try:
                    max_age = int(header_value.split('max-age=')[1].split(';')[0])
                    if max_age < 31536000:  # 1 year
                        analysis['recommendations'].append('Increase max-age to at least 31536000 (1 year)')
                except:
                    pass

            if 'includesubdomains' not in header_value_lower:
                analysis['recommendations'].append('Consider adding includeSubDomains directive')

            if 'preload' not in header_value_lower:
                analysis['recommendations'].append('Consider adding preload directive')

        elif header_name == 'Content-Security-Policy':
            # Check for unsafe directives
            if 'unsafe-inline' in header_value_lower:
                analysis['warnings'] = ['CSP contains unsafe-inline directive']
            if 'unsafe-eval' in header_value_lower:
                analysis['warnings'] = analysis.get('warnings', []) + ['CSP contains unsafe-eval directive']

            # Check for basic directives
            if 'default-src' not in header_value_lower:
                analysis['recommendations'].append('Add default-src directive')

        elif header_name == 'X-Frame-Options':
            valid_values = ['deny', 'sameorigin']
            if header_value_lower not in valid_values and not header_value_lower.startswith('allow-from'):
                analysis['issues'].append(f'Invalid value: {header_value}')
                analysis['valid'] = False

        elif header_name == 'X-Content-Type-Options':
            if header_value_lower != 'nosniff':
                analysis['issues'].append(f'Should be "nosniff", got: {header_value}')
                analysis['valid'] = False

        elif header_name == 'X-XSS-Protection':
            if '1' not in header_value:
                analysis['recommendations'].append('Set to "1; mode=block" for better protection')

        elif header_name == 'Referrer-Policy':
            strict_policies = ['no-referrer', 'same-origin', 'strict-origin', 'strict-origin-when-cross-origin']
            if header_value_lower not in strict_policies:
                analysis['recommendations'].append('Consider using a stricter referrer policy')

        return analysis

    def _check_additional_headers(self, headers: Dict) -> Dict[str, any]:
        """Check additional security-related headers."""
        additional = {}

        # Check Server header (information disclosure)
        if 'Server' in headers:
            additional['server'] = {
                'value': headers['Server'],
                'issue': 'Server header reveals information about the web server',
                'recommendation': 'Consider removing or obscuring the Server header'
            }

        # Check X-Powered-By header (information disclosure)
        if 'X-Powered-By' in headers:
            additional['x_powered_by'] = {
                'value': headers['X-Powered-By'],
                'issue': 'X-Powered-By header reveals technology stack information',
                'recommendation': 'Remove X-Powered-By header'
            }

        # Check for deprecated headers
        deprecated_headers = ['X-WebKit-CSP', 'X-Content-Security-Policy']
        for deprecated in deprecated_headers:
            if deprecated in headers:
                additional[deprecated.lower()] = {
                    'value': headers[deprecated],
                    'issue': f'{deprecated} is deprecated',
                    'recommendation': f'Use Content-Security-Policy instead of {deprecated}'
                }

        return additional

    def _check_https(self, response: requests.Response) -> Dict[str, any]:
        """Check if site uses HTTPS."""
        is_https = response.url.startswith('https://')
        
        return {
            'enabled': is_https,
            'url': response.url,
            'issue': None if is_https else 'Site is not using HTTPS',
            'recommendation': None if is_https else 'Enable HTTPS for all pages'
        }

    def _calculate_score(self, analysis: Dict) -> int:
        """Calculate overall security score (0-100)."""
        score = 0
        max_score = 100

        # HTTPS (20 points)
        if analysis['https']['enabled']:
            score += 20

        # Present headers (60 points total)
        present_count = len(analysis['present'])
        total_headers = len(self.SECURITY_HEADERS)
        
        # Weight by severity
        for header_name, header_data in analysis['present'].items():
            severity = self.SECURITY_HEADERS[header_name]['severity']
            if severity == 'high':
                score += 8
            elif severity == 'medium':
                score += 5
            else:  # low
                score += 3

        # Cap at 60 points for headers
        score = min(20 + min(60, score), 80)

        # Deduct points for issues in present headers
        for header_name, header_data in analysis['present'].items():
            header_analysis = header_data.get('analysis', {})
            if not header_analysis.get('valid', True):
                score -= 5

        # Bonus points for no information disclosure (10 points)
        if not analysis['additional_headers'].get('server') and \
           not analysis['additional_headers'].get('x_powered_by'):
            score += 10

        # Bonus for HSTS with good configuration (10 points)
        if 'Strict-Transport-Security' in analysis['present']:
            hsts_value = analysis['present']['Strict-Transport-Security']['value'].lower()
            if 'max-age=' in hsts_value and 'includesubdomains' in hsts_value:
                score += 10

        return min(score, max_score)

    def _generate_issues_and_recommendations(self, analysis: Dict):
        """Generate issues and recommendations lists."""
        # Critical issues
        if not analysis['https']['enabled']:
            analysis['issues'].append('HTTPS not enabled - All traffic is unencrypted')

        # Missing high-severity headers
        for header_name, header_data in analysis['missing'].items():
            if header_data['severity'] == 'high':
                analysis['issues'].append(f"Missing critical header: {header_name}")

        # Issues from present headers
        for header_name, header_data in analysis['present'].items():
            header_analysis = header_data.get('analysis', {})
            for issue in header_analysis.get('issues', []):
                analysis['issues'].append(f"{header_name}: {issue}")

        # Recommendations from missing headers
        for header_name, header_data in analysis['missing'].items():
            analysis['recommendations'].append(header_data['recommendation'])

        # Recommendations from present headers
        for header_name, header_data in analysis['present'].items():
            header_analysis = header_data.get('analysis', {})
            for rec in header_analysis.get('recommendations', []):
                analysis['recommendations'].append(f"{header_name}: {rec}")

        # Additional headers recommendations
        for header_name, header_data in analysis['additional_headers'].items():
            if 'recommendation' in header_data:
                analysis['recommendations'].append(header_data['recommendation'])

    def get_grade(self, score: int) -> str:
        """
        Convert score to letter grade.

        Args:
            score: Security score (0-100).

        Returns:
            Letter grade (A+ to F).
        """
        if score >= 95:
            return 'A+'
        elif score >= 90:
            return 'A'
        elif score >= 85:
            return 'A-'
        elif score >= 80:
            return 'B+'
        elif score >= 75:
            return 'B'
        elif score >= 70:
            return 'B-'
        elif score >= 65:
            return 'C+'
        elif score >= 60:
            return 'C'
        elif score >= 55:
            return 'C-'
        elif score >= 50:
            return 'D'
        else:
            return 'F'
