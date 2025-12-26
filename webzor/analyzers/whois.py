"""
WHOIS Domain Information Analyzer for Webzor.

This module provides domain registration information, age calculation,
SSL certificate details, trust scoring, and security checks.
"""

import whois
import socket
import ssl
import datetime
import logging
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse
import re

logger = logging.getLogger(__name__)


class WHOISAnalyzer:
    """
    Analyze domain registration and security information.
    
    Features:
    - Domain registration details
    - Domain age calculation
    - SSL certificate information
    - Trust score calculation
    - Security and blacklist checking
    - Registrar information
    """

    def __init__(self):
        """Initialize WHOIS analyzer."""
        self.domain_info: Optional[Dict] = None
        self.ssl_info: Optional[Dict] = None

    def analyze(self, url: str) -> Dict[str, Any]:
        """
        Perform comprehensive WHOIS and domain analysis.
        
        Args:
            url: URL to analyze.
            
        Returns:
            Dictionary with domain information and security details.
        """
        result = {
            'domain': None,
            'whois': {},
            'ssl': {},
            'age': {},
            'trust_score': 0,
            'security': {},
            'recommendations': []
        }
        
        try:
            # Extract domain from URL
            domain = self._extract_domain(url)
            result['domain'] = domain
            
            # Get WHOIS information
            result['whois'] = self._get_whois_info(domain)
            
            # Get SSL certificate info
            result['ssl'] = self._get_ssl_info(domain)
            
            # Calculate domain age
            result['age'] = self._calculate_age(result['whois'])
            
            # Calculate trust score
            result['trust_score'] = self._calculate_trust_score(
                result['whois'],
                result['ssl'],
                result['age']
            )
            
            # Security checks
            result['security'] = self._security_checks(domain, result['whois'], result['ssl'])
            
            # Generate recommendations
            result['recommendations'] = self._generate_recommendations(result)
            
        except Exception as e:
            logger.error(f"Error analyzing domain {url}: {e}")
            result['error'] = str(e)
        
        return result

    def _extract_domain(self, url: str) -> str:
        """Extract clean domain from URL."""
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Remove port if present
        if ':' in domain:
            domain = domain.split(':')[0]
        
        return domain

    def _get_whois_info(self, domain: str) -> Dict[str, Any]:
        """
        Get WHOIS information for domain.
        
        Args:
            domain: Domain name to query.
            
        Returns:
            Dictionary with WHOIS data.
        """
        info = {
            'registrar': None,
            'creation_date': None,
            'expiration_date': None,
            'updated_date': None,
            'status': [],
            'name_servers': [],
            'owner': None,
            'organization': None,
            'email': None,
            'country': None,
            'privacy_protected': False,
            'available': False
        }
        
        try:
            w = whois.whois(domain)
            
            # Registrar
            info['registrar'] = w.registrar
            
            # Dates
            info['creation_date'] = self._normalize_date(w.creation_date)
            info['expiration_date'] = self._normalize_date(w.expiration_date)
            info['updated_date'] = self._normalize_date(w.updated_date)
            
            # Status
            if w.status:
                if isinstance(w.status, list):
                    info['status'] = w.status
                else:
                    info['status'] = [w.status]
            
            # Name servers
            if w.name_servers:
                if isinstance(w.name_servers, list):
                    info['name_servers'] = w.name_servers
                else:
                    info['name_servers'] = [w.name_servers]
            
            # Owner info
            info['owner'] = w.name if hasattr(w, 'name') else None
            info['organization'] = w.org if hasattr(w, 'org') else None
            info['email'] = self._extract_emails(w)
            info['country'] = w.country if hasattr(w, 'country') else None
            
            # Privacy check
            info['privacy_protected'] = self._check_privacy_protection(w)
            
        except whois.parser.PywhoisError:
            info['available'] = True
            logger.info(f"Domain {domain} appears to be available")
        except Exception as e:
            logger.error(f"Error getting WHOIS info for {domain}: {e}")
            info['error'] = str(e)
        
        return info

    def _get_ssl_info(self, domain: str) -> Dict[str, Any]:
        """
        Get SSL certificate information.
        
        Args:
            domain: Domain name to check.
            
        Returns:
            Dictionary with SSL certificate details.
        """
        info = {
            'valid': False,
            'issuer': None,
            'subject': None,
            'version': None,
            'serial_number': None,
            'not_before': None,
            'not_after': None,
            'days_remaining': None,
            'san': [],
            'protocol': None,
            'cipher': None,
            'error': None
        }
        
        try:
            context = ssl.create_default_context()
            
            with socket.create_connection((domain, 443), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
                    
                    # Basic info
                    info['valid'] = True
                    info['version'] = cert.get('version')
                    info['serial_number'] = cert.get('serialNumber')
                    
                    # Issuer
                    issuer = dict(x[0] for x in cert.get('issuer', []))
                    info['issuer'] = issuer.get('organizationName') or issuer.get('commonName')
                    
                    # Subject
                    subject = dict(x[0] for x in cert.get('subject', []))
                    info['subject'] = subject.get('commonName')
                    
                    # Dates
                    not_before = datetime.datetime.strptime(cert['notBefore'], '%b %d %H:%M:%S %Y %Z')
                    not_after = datetime.datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
                    
                    info['not_before'] = not_before.isoformat()
                    info['not_after'] = not_after.isoformat()
                    
                    # Days remaining
                    days_remaining = (not_after - datetime.datetime.now()).days
                    info['days_remaining'] = days_remaining
                    
                    # SAN (Subject Alternative Names)
                    san = cert.get('subjectAltName', [])
                    info['san'] = [name[1] for name in san]
                    
                    # Protocol and cipher
                    info['protocol'] = ssock.version()
                    info['cipher'] = ssock.cipher()[0] if ssock.cipher() else None
                    
        except ssl.SSLError as e:
            info['error'] = f'SSL Error: {str(e)}'
            logger.warning(f"SSL error for {domain}: {e}")
        except socket.timeout:
            info['error'] = 'Connection timeout'
        except Exception as e:
            info['error'] = str(e)
            logger.error(f"Error getting SSL info for {domain}: {e}")
        
        return info

    def _calculate_age(self, whois_info: Dict) -> Dict[str, Any]:
        """
        Calculate domain age and related metrics.
        
        Args:
            whois_info: WHOIS information dictionary.
            
        Returns:
            Dictionary with age metrics.
        """
        age_info = {
            'created': None,
            'expires': None,
            'years': 0,
            'months': 0,
            'days': 0,
            'total_days': 0,
            'days_until_expiry': None,
            'is_new': True,
            'is_expiring_soon': False
        }
        
        try:
            creation_date = whois_info.get('creation_date')
            expiration_date = whois_info.get('expiration_date')
            
            if creation_date:
                age_info['created'] = creation_date
                
                # Calculate age
                created = datetime.datetime.fromisoformat(creation_date.replace('Z', '+00:00'))
                now = datetime.datetime.now(datetime.timezone.utc)
                delta = now - created
                
                age_info['total_days'] = delta.days
                age_info['years'] = delta.days // 365
                age_info['months'] = (delta.days % 365) // 30
                age_info['days'] = (delta.days % 365) % 30
                
                # Domain is considered "new" if less than 1 year old
                age_info['is_new'] = age_info['years'] < 1
            
            if expiration_date:
                age_info['expires'] = expiration_date
                
                # Calculate days until expiry
                expires = datetime.datetime.fromisoformat(expiration_date.replace('Z', '+00:00'))
                now = datetime.datetime.now(datetime.timezone.utc)
                delta = expires - now
                
                age_info['days_until_expiry'] = delta.days
                
                # Domain is expiring soon if less than 30 days
                age_info['is_expiring_soon'] = delta.days < 30
                
        except Exception as e:
            logger.error(f"Error calculating domain age: {e}")
        
        return age_info

    def _calculate_trust_score(
        self,
        whois_info: Dict,
        ssl_info: Dict,
        age_info: Dict
    ) -> int:
        """
        Calculate domain trust score (0-100).
        
        Args:
            whois_info: WHOIS information.
            ssl_info: SSL certificate information.
            age_info: Domain age information.
            
        Returns:
            Trust score (0-100).
        """
        score = 0
        
        # Domain age (30 points)
        if age_info['total_days'] > 0:
            # More points for older domains
            years = age_info['years']
            if years >= 10:
                score += 30
            elif years >= 5:
                score += 25
            elif years >= 2:
                score += 20
            elif years >= 1:
                score += 15
            else:
                score += 10
        
        # Valid SSL (25 points)
        if ssl_info.get('valid'):
            score += 25
            
            # Bonus for valid issuer
            trusted_issuers = ['Let\'s Encrypt', 'DigiCert', 'GlobalSign', 'Comodo', 'GeoTrust']
            if any(issuer in str(ssl_info.get('issuer', '')) for issuer in trusted_issuers):
                score += 5
        
        # WHOIS info completeness (20 points)
        if whois_info.get('registrar'):
            score += 5
        if whois_info.get('creation_date'):
            score += 5
        if whois_info.get('organization'):
            score += 5
        if not whois_info.get('privacy_protected'):
            score += 5  # Transparency is good
        
        # Domain status (15 points)
        statuses = whois_info.get('status', [])
        if statuses:
            good_statuses = ['clientTransferProhibited', 'clientDeleteProhibited', 'ok']
            if any(status.lower() for status in statuses if any(good in status.lower() for good in good_statuses)):
                score += 15
        
        # Not expiring soon (10 points)
        if age_info.get('days_until_expiry'):
            if age_info['days_until_expiry'] > 90:
                score += 10
            elif age_info['days_until_expiry'] > 30:
                score += 5
        
        return min(score, 100)

    def _security_checks(
        self,
        domain: str,
        whois_info: Dict,
        ssl_info: Dict
    ) -> Dict[str, Any]:
        """
        Perform security checks on domain.
        
        Args:
            domain: Domain name.
            whois_info: WHOIS information.
            ssl_info: SSL information.
            
        Returns:
            Dictionary with security check results.
        """
        checks = {
            'has_ssl': ssl_info.get('valid', False),
            'ssl_expires_soon': False,
            'domain_expires_soon': False,
            'privacy_protected': whois_info.get('privacy_protected', False),
            'dnssec_enabled': False,
            'issues': [],
            'warnings': []
        }
        
        # SSL expiry check
        if ssl_info.get('days_remaining') is not None:
            if ssl_info['days_remaining'] < 30:
                checks['ssl_expires_soon'] = True
                checks['warnings'].append(f"SSL certificate expires in {ssl_info['days_remaining']} days")
        
        # Domain expiry check (already calculated in age_info)
        
        # Check for security issues
        if not ssl_info.get('valid'):
            checks['issues'].append('No valid SSL certificate')
        
        if whois_info.get('available'):
            checks['issues'].append('Domain appears to be available (not registered)')
        
        # Check SSL protocol
        if ssl_info.get('protocol'):
            if 'TLSv1.3' in ssl_info['protocol'] or 'TLSv1.2' in ssl_info['protocol']:
                pass  # Good
            else:
                checks['warnings'].append(f"Outdated SSL protocol: {ssl_info['protocol']}")
        
        return checks

    def _generate_recommendations(self, result: Dict) -> List[str]:
        """Generate recommendations based on analysis."""
        recommendations = []
        
        # Trust score recommendations
        trust_score = result.get('trust_score', 0)
        if trust_score < 50:
            recommendations.append('⚠️ Low trust score - Consider improving domain reputation')
        
        # SSL recommendations
        ssl_info = result.get('ssl', {})
        if not ssl_info.get('valid'):
            recommendations.append('🔒 Install a valid SSL certificate (free with Let\'s Encrypt)')
        
        if ssl_info.get('days_remaining') and ssl_info['days_remaining'] < 30:
            recommendations.append(f'⏰ Renew SSL certificate (expires in {ssl_info["days_remaining"]} days)')
        
        # Age recommendations
        age_info = result.get('age', {})
        if age_info.get('is_new'):
            recommendations.append('📅 Domain is new - Build trust with quality content and time')
        
        if age_info.get('is_expiring_soon'):
            recommendations.append(f'⚠️ Domain expires soon - Renew to avoid losing it!')
        
        # WHOIS recommendations
        whois_info = result.get('whois', {})
        if whois_info.get('privacy_protected'):
            recommendations.append('🔐 Privacy protection enabled - Good for personal sites')
        
        # Security recommendations
        security = result.get('security', {})
        for issue in security.get('issues', []):
            recommendations.append(f'❌ {issue}')
        
        for warning in security.get('warnings', []):
            recommendations.append(f'⚠️ {warning}')
        
        if not recommendations:
            recommendations.append('✅ Domain looks healthy!')
        
        return recommendations

    # Helper methods
    
    def _normalize_date(self, date_value) -> Optional[str]:
        """Normalize date to ISO format."""
        if not date_value:
            return None
        
        try:
            if isinstance(date_value, list):
                date_value = date_value[0]
            
            if isinstance(date_value, datetime.datetime):
                return date_value.isoformat()
            
            return str(date_value)
        except:
            return None

    def _extract_emails(self, whois_data) -> Optional[str]:
        """Extract email from WHOIS data."""
        try:
            if hasattr(whois_data, 'emails'):
                emails = whois_data.emails
                if isinstance(emails, list) and emails:
                    return emails[0]
                elif isinstance(emails, str):
                    return emails
        except:
            pass
        return None

    def _check_privacy_protection(self, whois_data) -> bool:
        """Check if domain has privacy protection."""
        try:
            # Common privacy protection indicators
            privacy_keywords = [
                'privacy', 'protected', 'redacted', 'whoisguard',
                'private', 'proxy', 'anonymized'
            ]
            
            # Check in various fields
            fields_to_check = [
                str(whois_data.name).lower() if hasattr(whois_data, 'name') else '',
                str(whois_data.org).lower() if hasattr(whois_data, 'org') else '',
                str(whois_data.registrar).lower() if hasattr(whois_data, 'registrar') else ''
            ]
            
            for field in fields_to_check:
                if any(keyword in field for keyword in privacy_keywords):
                    return True
            
        except:
            pass
        
        return False
