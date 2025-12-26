"""
Data extraction logic for links, emails, and phone numbers.

This module extracts and validates URLs, email addresses, and phone numbers
from HTML content with advanced deep scanning capabilities.
"""

from typing import List, Set, Dict, Optional
from urllib.parse import urljoin, urlparse, parse_qs, unquote
import re
import logging
import validators
import phonenumbers
from bs4 import BeautifulSoup
import html

from webzor.analyzers import (
    RobotsParser,
    SitemapParser,
    SEOAnalyzer,
    SchemaDetector,
    SecurityHeadersChecker,
    BrokenLinksChecker,
    PerformanceAnalyzer,
    LanguageDetector,
)

logger = logging.getLogger(__name__)


class DataExtractor:
    """Extract links, emails, and phone numbers from HTML with deep scanning."""

    # Enhanced regex patterns for better detection
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    # Multiple phone patterns for better coverage
    PHONE_PATTERNS = [
        r'\+?\d{1,4}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',  # (123) 456-7890
        r'\d{3}[-.\s]\d{3}[-.\s]\d{4}',     # 123-456-7890
        r'\+\d{1,4}\s?\d{6,14}',             # +1 1234567890
        r'\d{10,15}',                         # 1234567890
    ]
    
    # Pattern for obfuscated emails
    EMAIL_OBFUSCATED_PATTERNS = [
        r'([a-zA-Z0-9._%+-]+)\s*\[\s*at\s*\]\s*([a-zA-Z0-9.-]+)\s*\[\s*dot\s*\]\s*([a-zA-Z]{2,})',
        r'([a-zA-Z0-9._%+-]+)\s*@\s*([a-zA-Z0-9.-]+)\s*\.\s*([a-zA-Z]{2,})',
        r'([a-zA-Z0-9._%+-]+)\s*\(at\)\s*([a-zA-Z0-9.-]+)\s*\(dot\)\s*([a-zA-Z]{2,})',
    ]

    def __init__(self, base_url: str, deep_scan: bool = False, region: Optional[str] = None):
        """
        Initialize the data extractor.

        Args:
            base_url: Base URL for resolving relative links.
            deep_scan: Enable deep scanning for more thorough extraction.
            region: Region code for phone number parsing (e.g., 'JO', 'US', 'GB').
        """
        self.base_url = base_url
        self.domain = urlparse(base_url).netloc
        self.deep_scan = deep_scan
        self.region = region  # Store region for phone number parsing

    def extract_links(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """
        Extract all links from the page with deep scanning.

        Args:
            soup: BeautifulSoup object.

        Returns:
            Dictionary with 'internal' and 'external' link lists.
        """
        links = {
            'internal': set(),
            'external': set(),
            'all': set()
        }

        try:
            if not soup:
                return self._convert_sets_to_lists(links)

            # 1. Extract from anchor tags (standard method)
            self._extract_from_anchors(soup, links)
            
            # 2. Extract from other HTML attributes if deep scan enabled
            if self.deep_scan:
                self._extract_from_src_attributes(soup, links)
                self._extract_from_meta_tags(soup, links)
                self._extract_from_link_tags(soup, links)
                self._extract_from_scripts(soup, links)
                self._extract_from_css(soup, links)
                self._extract_from_data_attributes(soup, links)
                self._extract_from_iframes(soup, links)
            
            # 3. Extract from text content (URLs in plain text)
            self._extract_urls_from_text(soup, links)

            # Convert sets to sorted lists
            result = self._convert_sets_to_lists(links)
            
            logger.info(f"Extracted {len(result['all'])} unique links "
                       f"({len(result['internal'])} internal, {len(result['external'])} external)")

        except Exception as e:
            logger.error(f"Error extracting links: {e}")
            import traceback
            traceback.print_exc()
            result = {'internal': [], 'external': [], 'all': []}

        return result

    def _extract_from_anchors(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract links from anchor tags."""
        anchors = soup.find_all('a', href=True)
        logger.debug(f"Found {len(anchors)} anchor tags with href")
        processed = 0
        skipped = 0
        for link in anchors:
            href = link.get('href', '').strip()
            before = len(links['all'])
            self._process_url(href, links)
            if len(links['all']) > before:
                processed += 1
            else:
                skipped += 1
        logger.debug(f"Processed {processed} links, skipped {skipped}")

    def _extract_from_src_attributes(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from src attributes (img, script, video, audio, etc.)."""
        for tag in soup.find_all(['img', 'script', 'video', 'audio', 'source', 'embed', 'object']):
            src = tag.get('src', '').strip()
            if src:
                self._process_url(src, links)

    def _extract_from_meta_tags(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from meta tags."""
        for meta in soup.find_all('meta'):
            content = meta.get('content', '')
            # Check for URLs in content
            if 'http://' in content or 'https://' in content:
                urls = re.findall(r'https?://[^\s\'"<>]+', content)
                for url in urls:
                    self._process_url(url, links)

    def _extract_from_link_tags(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from link tags (stylesheets, etc.)."""
        for link in soup.find_all('link', href=True):
            href = link.get('href', '').strip()
            self._process_url(href, links)

    def _extract_from_scripts(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from script content."""
        for script in soup.find_all('script'):
            script_content = script.string
            if script_content:
                # Find URLs in JavaScript code
                urls = re.findall(r'["\']?(https?://[^\s\'"<>]+)["\']?', script_content)
                for url in urls:
                    url = url.strip('"\'')
                    self._process_url(url, links)

    def _extract_from_css(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from CSS (inline styles and style tags)."""
        # From style tags
        for style in soup.find_all('style'):
            style_content = style.string
            if style_content:
                urls = re.findall(r'url\(["\']?([^"\'()]+)["\']?\)', style_content)
                for url in urls:
                    self._process_url(url, links)
        
        # From inline styles
        for tag in soup.find_all(style=True):
            style_attr = tag.get('style', '')
            urls = re.findall(r'url\(["\']?([^"\'()]+)["\']?\)', style_attr)
            for url in urls:
                self._process_url(url, links)

    def _extract_from_data_attributes(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from data-* attributes."""
        for tag in soup.find_all():
            for attr, value in tag.attrs.items():
                if attr.startswith('data-') and isinstance(value, str):
                    if 'http://' in value or 'https://' in value:
                        urls = re.findall(r'https?://[^\s\'"<>]+', value)
                        for url in urls:
                            self._process_url(url, links)

    def _extract_from_iframes(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from iframes."""
        for iframe in soup.find_all('iframe'):
            src = iframe.get('src', '').strip()
            if src:
                self._process_url(src, links)

    def _extract_urls_from_text(self, soup: BeautifulSoup, links: Dict[str, Set[str]]):
        """Extract URLs from plain text content."""
        text = soup.get_text()
        # Find URLs in text
        urls = re.findall(r'https?://[^\s<>"\'\)]+', text)
        for url in urls:
            # Clean URL
            url = url.rstrip('.,;:!?')
            self._process_url(url, links)

    def _process_url(self, href: str, links: Dict[str, Set[str]]):
        """Process and categorize a URL."""
        if not href or href.startswith('#') or href.startswith('javascript:') or href.startswith('mailto:') or href.startswith('tel:'):
            return

        # Decode URL if encoded
        try:
            href = unquote(href)
        except Exception:
            pass
        
        # Resolve relative URLs
        try:
            absolute_url = urljoin(self.base_url, href)
        except Exception as e:
            logger.debug(f"Failed to join URL {href}: {e}")
            return

        # Validate URL - be more lenient
        try:
            # First check if it looks like a URL
            if not (absolute_url.startswith('http://') or absolute_url.startswith('https://')):
                return
                
            # Try validators, but don't be too strict
            parsed = urlparse(absolute_url)
            if not parsed.netloc:
                return
                
            # Add to appropriate set
            links['all'].add(absolute_url)
            
            if parsed.netloc == self.domain or parsed.netloc == '' or parsed.netloc.endswith(f'.{self.domain}'):
                links['internal'].add(absolute_url)
            else:
                links['external'].add(absolute_url)
                
        except Exception as e:
            logger.debug(f"Failed to process URL {absolute_url}: {e}")

    def _convert_sets_to_lists(self, links: Dict[str, Set[str]]) -> Dict[str, List[str]]:
        """Convert sets to sorted lists."""
        return {
            'internal': sorted(list(links['internal'])),
            'external': sorted(list(links['external'])),
            'all': sorted(list(links['all']))
        }

    def extract_emails(self, soup: BeautifulSoup) -> List[str]:
        """
        Extract all email addresses from the page with advanced detection.

        Args:
            soup: BeautifulSoup object.

        Returns:
            List of unique valid email addresses.
        """
        emails: Set[str] = set()

        try:
            if not soup:
                return []

            # 1. Extract from text content
            text = soup.get_text()
            self._extract_emails_from_text(text, emails)
            
            # 2. Extract from mailto links
            self._extract_emails_from_mailto(soup, emails)
            
            # 3. Extract from HTML attributes if deep scan enabled
            if self.deep_scan:
                self._extract_emails_from_attributes(soup, emails)
                self._extract_emails_from_scripts(soup, emails)
                self._extract_obfuscated_emails(text, emails)
            
            # 4. Extract from comments
            self._extract_emails_from_comments(soup, emails)

            logger.info(f"Extracted {len(emails)} unique email addresses")

        except Exception as e:
            logger.error(f"Error extracting emails: {e}")

        return sorted(list(emails))

    def _extract_emails_from_text(self, text: str, emails: Set[str]):
        """Extract emails from plain text."""
        matches = re.findall(self.EMAIL_PATTERN, text)
        for email in matches:
            email = email.lower().strip()
            if validators.email(email):
                emails.add(email)

    def _extract_emails_from_mailto(self, soup: BeautifulSoup, emails: Set[str]):
        """Extract emails from mailto links."""
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if href.startswith('mailto:'):
                # Handle multiple emails and parameters
                email_part = href.replace('mailto:', '').split('?')[0]
                # Split by comma or semicolon for multiple emails
                email_list = re.split(r'[,;]', email_part)
                for email in email_list:
                    email = email.strip().lower()
                    if validators.email(email):
                        emails.add(email)

    def _extract_emails_from_attributes(self, soup: BeautifulSoup, emails: Set[str]):
        """Extract emails from data-* and other attributes."""
        for tag in soup.find_all():
            for attr, value in tag.attrs.items():
                if isinstance(value, str) and '@' in value:
                    matches = re.findall(self.EMAIL_PATTERN, value)
                    for email in matches:
                        email = email.lower().strip()
                        if validators.email(email):
                            emails.add(email)

    def _extract_emails_from_scripts(self, soup: BeautifulSoup, emails: Set[str]):
        """Extract emails from JavaScript code."""
        for script in soup.find_all('script'):
            script_content = script.string
            if script_content and '@' in script_content:
                # Decode HTML entities
                decoded = html.unescape(script_content)
                matches = re.findall(self.EMAIL_PATTERN, decoded)
                for email in matches:
                    email = email.lower().strip()
                    if validators.email(email):
                        emails.add(email)

    def _extract_obfuscated_emails(self, text: str, emails: Set[str]):
        """Extract obfuscated emails (e.g., user [at] domain [dot] com)."""
        for pattern in self.EMAIL_OBFUSCATED_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple) and len(match) >= 3:
                    # Reconstruct email
                    email = f"{match[0]}@{match[1]}.{match[2]}".lower().strip()
                    # Remove spaces
                    email = re.sub(r'\s+', '', email)
                    if validators.email(email):
                        emails.add(email)

    def _extract_emails_from_comments(self, soup: BeautifulSoup, emails: Set[str]):
        """Extract emails from HTML comments."""
        from bs4 import Comment
        comments = soup.find_all(string=lambda text: isinstance(text, Comment))
        for comment in comments:
            if '@' in comment:
                matches = re.findall(self.EMAIL_PATTERN, comment)
                for email in matches:
                    email = email.lower().strip()
                    if validators.email(email):
                        emails.add(email)

    def extract_phone_numbers(self, soup: BeautifulSoup, region: Optional[str] = None) -> List[Dict[str, str]]:
        """
        Extract and format phone numbers from the page with advanced detection.

        Args:
            soup: BeautifulSoup object.
            region: ISO country code for phone number parsing (e.g., 'US', 'GB', 'JO').

        Returns:
            List of dictionaries containing raw and formatted phone numbers.
        """
        # Use instance region if not provided
        if region is None:
            region = self.region
            
        phone_numbers: List[Dict[str, str]] = []
        seen_numbers: Set[str] = set()

        try:
            if not soup:
                return []

            # Get all text content
            text = soup.get_text()

            # 1. Extract from tel: links first (most reliable)
            self._extract_phones_from_tel_links(soup, phone_numbers, seen_numbers, region)
            
            # 2. Extract from data attributes if deep scan enabled
            if self.deep_scan:
                self._extract_phones_from_attributes(soup, text, region)
                self._extract_phones_from_scripts(soup, text, region)
            
            # 3. Extract from plain text using multiple patterns
            self._extract_phones_from_text(text, phone_numbers, seen_numbers, region)

            logger.info(f"Extracted {len(phone_numbers)} valid phone numbers")

        except Exception as e:
            logger.error(f"Error extracting phone numbers: {e}")

        return phone_numbers

    def _extract_phones_from_tel_links(self, soup: BeautifulSoup, phone_numbers: List, seen_numbers: Set, region: str):
        """Extract phone numbers from tel: links."""
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if href.startswith('tel:'):
                phone = href.replace('tel:', '').strip()
                self._validate_and_add_phone(phone, phone_numbers, seen_numbers, region)

    def _extract_phones_from_attributes(self, soup: BeautifulSoup, text: str, region: str):
        """Extract phone numbers from data-* attributes."""
        for tag in soup.find_all():
            for attr, value in tag.attrs.items():
                if isinstance(value, str) and ('phone' in attr.lower() or 'tel' in attr.lower()):
                    text += f" {value}"

    def _extract_phones_from_scripts(self, soup: BeautifulSoup, text: str, region: str):
        """Extract phone numbers from JavaScript."""
        for script in soup.find_all('script'):
            script_content = script.string
            if script_content:
                text += f" {script_content}"

    def _extract_phones_from_text(self, text: str, phone_numbers: List, seen_numbers: Set, region: str):
        """Extract phone numbers from text using multiple patterns."""
        # Try each phone pattern
        for pattern in self.PHONE_PATTERNS:
            matches = re.findall(pattern, text)
            for match in matches:
                # Combine tuple elements if needed
                if isinstance(match, tuple):
                    phone_raw = ''.join(match).strip()
                else:
                    phone_raw = match.strip()

                self._validate_and_add_phone(phone_raw, phone_numbers, seen_numbers, region)

    def _validate_and_add_phone(self, phone_raw: str, phone_numbers: List, seen_numbers: Set, region: str):
        """Validate and add a phone number to the list."""
        # Clean the number
        phone_raw = phone_raw.strip()
        
        # Skip if too short or too long
        digits_only = re.sub(r'\D', '', phone_raw)
        if len(digits_only) < 7 or len(digits_only) > 15:
            return

        # Skip common false positives
        if self._is_false_positive(phone_raw, digits_only):
            return

        # Try to parse with phonenumbers library
        try:
            # Try multiple region codes if not specified
            regions_to_try = [region] if region else ['US', 'GB', 'JO', 'AE', 'SA', None]
            
            for try_region in regions_to_try:
                try:
                    parsed = phonenumbers.parse(phone_raw, try_region)
                    
                    # Validate the number
                    if phonenumbers.is_valid_number(parsed):
                        formatted = phonenumbers.format_number(
                            parsed, 
                            phonenumbers.PhoneNumberFormat.INTERNATIONAL
                        )
                        
                        # Avoid duplicates
                        if formatted not in seen_numbers:
                            seen_numbers.add(formatted)
                            phone_numbers.append({
                                'raw': phone_raw,
                                'formatted': formatted,
                                'country_code': f"+{parsed.country_code}",
                                'national': phonenumbers.format_number(
                                    parsed,
                                    phonenumbers.PhoneNumberFormat.NATIONAL
                                ),
                                'type': self._get_phone_type(parsed)
                            })
                            break  # Successfully parsed, no need to try other regions
                except Exception:
                    continue

        except Exception:
            pass

    def _is_false_positive(self, phone_raw: str, digits_only: str) -> bool:
        """Check if a number is likely a false positive."""
        # Skip numbers that look like dates
        if re.match(r'\d{4}-\d{2}-\d{2}', phone_raw):
            return True
        if re.match(r'\d{2}/\d{2}/\d{4}', phone_raw):
            return True
        
        # Skip numbers with all same digits
        if len(set(digits_only)) == 1:
            return True
        
        # Skip sequential numbers
        if digits_only in '0123456789' or digits_only in '9876543210':
            return True
        
        return False

    def _get_phone_type(self, parsed_number) -> str:
        """Get the type of phone number (mobile, fixed line, etc.)."""
        try:
            number_type = phonenumbers.number_type(parsed_number)
            type_map = {
                phonenumbers.PhoneNumberType.MOBILE: 'Mobile',
                phonenumbers.PhoneNumberType.FIXED_LINE: 'Fixed Line',
                phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: 'Fixed Line or Mobile',
                phonenumbers.PhoneNumberType.TOLL_FREE: 'Toll Free',
                phonenumbers.PhoneNumberType.PREMIUM_RATE: 'Premium Rate',
                phonenumbers.PhoneNumberType.VOIP: 'VoIP',
            }
            return type_map.get(number_type, 'Unknown')
        except Exception:
            return 'Unknown'

    def extract_social_media(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """
        Extract social media profile links.

        Args:
            soup: BeautifulSoup object.

        Returns:
            Dictionary with social media platforms and their URLs.
        """
        social_media = {
            'facebook': set(),
            'twitter': set(),
            'instagram': set(),
            'linkedin': set(),
            'youtube': set(),
            'tiktok': set(),
            'snapchat': set(),
            'pinterest': set(),
            'whatsapp': set(),
            'telegram': set(),
            'reddit': set(),
            'github': set(),
        }

        # Social media URL patterns
        patterns = {
            'facebook': [r'facebook\.com/[^/\s"\'<>]+', r'fb\.com/[^/\s"\'<>]+', r'fb\.me/[^/\s"\'<>]+'],
            'twitter': [r'twitter\.com/[^/\s"\'<>]+', r'x\.com/[^/\s"\'<>]+'],
            'instagram': [r'instagram\.com/[^/\s"\'<>]+', r'instagr\.am/[^/\s"\'<>]+'],
            'linkedin': [r'linkedin\.com/(in|company)/[^/\s"\'<>]+'],
            'youtube': [r'youtube\.com/(c|channel|user)/[^/\s"\'<>]+', r'youtu\.be/[^/\s"\'<>]+'],
            'tiktok': [r'tiktok\.com/@[^/\s"\'<>]+'],
            'snapchat': [r'snapchat\.com/(add|discover)/[^/\s"\'<>]+'],
            'pinterest': [r'pinterest\.com/[^/\s"\'<>]+'],
            'whatsapp': [r'wa\.me/[^/\s"\'<>]+', r'api\.whatsapp\.com/send\?phone=[^&\s"\'<>]+'],
            'telegram': [r't\.me/[^/\s"\'<>]+'],
            'reddit': [r'reddit\.com/(r|u|user)/[^/\s"\'<>]+'],
            'github': [r'github\.com/[^/\s"\'<>]+'],
        }

        try:
            # Get all text and HTML
            full_html = str(soup)
            
            for platform, pattern_list in patterns.items():
                for pattern in pattern_list:
                    matches = re.findall(pattern, full_html, re.IGNORECASE)
                    for match in matches:
                        # Construct full URL
                        if not match.startswith('http'):
                            url = f"https://{match}"
                        else:
                            url = match
                        # Clean URL
                        url = url.split('"')[0].split("'")[0].split('<')[0].split('>')[0]
                        social_media[platform].add(url)

            # Convert sets to sorted lists
            result = {k: sorted(list(v)) for k, v in social_media.items() if v}
            
            total = sum(len(v) for v in result.values())
            logger.info(f"Extracted {total} social media links across {len(result)} platforms")

        except Exception as e:
            logger.error(f"Error extracting social media: {e}")
            result = {}

        return result

    def extract_images(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """
        Extract all image URLs with metadata.

        Args:
            soup: BeautifulSoup object.

        Returns:
            List of dictionaries containing image data.
        """
        images = []
        seen_urls = set()

        try:
            if not soup:
                return []

            # Extract from img tags
            for img in soup.find_all('img'):
                src = img.get('src', '').strip()
                if not src:
                    continue

                # Resolve relative URLs
                try:
                    absolute_url = urljoin(self.base_url, src)
                except Exception:
                    continue

                if absolute_url in seen_urls:
                    continue
                seen_urls.add(absolute_url)

                images.append({
                    'url': absolute_url,
                    'alt': img.get('alt', ''),
                    'title': img.get('title', ''),
                    'width': img.get('width', ''),
                    'height': img.get('height', ''),
                })

            # Extract from srcset if deep scan
            if self.deep_scan:
                for img in soup.find_all('img', srcset=True):
                    srcset = img.get('srcset', '')
                    # Parse srcset
                    for item in srcset.split(','):
                        parts = item.strip().split()
                        if parts:
                            src = parts[0]
                            try:
                                absolute_url = urljoin(self.base_url, src)
                                if absolute_url not in seen_urls:
                                    seen_urls.add(absolute_url)
                                    images.append({
                                        'url': absolute_url,
                                        'alt': img.get('alt', ''),
                                        'title': img.get('title', ''),
                                        'width': parts[1] if len(parts) > 1 else '',
                                        'height': '',
                                    })
                            except Exception:
                                continue

            logger.info(f"Extracted {len(images)} unique images")

        except Exception as e:
            logger.error(f"Error extracting images: {e}")

        return images

    def detect_technologies(self, soup: BeautifulSoup, headers: Dict = None) -> Dict[str, List[str]]:
        """
        Detect technologies used on the website.

        Args:
            soup: BeautifulSoup object.
            headers: Response headers.

        Returns:
            Dictionary with detected technologies.
        """
        technologies = {
            'cms': [],
            'analytics': [],
            'frameworks': [],
            'cdn': [],
            'server': [],
            'programming': [],
        }

        try:
            full_html = str(soup).lower()

            # CMS Detection
            cms_patterns = {
                'WordPress': ['wp-content', 'wp-includes', 'wordpress'],
                'Shopify': ['shopify.com', 'cdn.shopify.com'],
                'Wix': ['wix.com', 'wixstatic.com'],
                'Joomla': ['joomla', '/components/com_'],
                'Drupal': ['drupal', '/sites/all/'],
                'Magento': ['magento', 'mage/cookies.js'],
                'PrestaShop': ['prestashop', '/modules/'],
                'Squarespace': ['squarespace.com'],
                'Webflow': ['webflow.com', 'webflow.io'],
            }

            for cms, patterns in cms_patterns.items():
                if any(pattern in full_html for pattern in patterns):
                    technologies['cms'].append(cms)

            # Analytics Detection
            analytics_patterns = {
                'Google Analytics': ['google-analytics.com', 'googletagmanager.com'],
                'Facebook Pixel': ['facebook.net/en_us/fbevents.js', 'connect.facebook.net'],
                'Hotjar': ['hotjar.com'],
                'Mixpanel': ['mixpanel.com'],
                'Segment': ['segment.com', 'cdn.segment.com'],
            }

            for analytics, patterns in analytics_patterns.items():
                if any(pattern in full_html for pattern in patterns):
                    technologies['analytics'].append(analytics)

            # Framework Detection
            framework_patterns = {
                'React': ['react', '_reactRoot'],
                'Vue.js': ['vue.js', '__vue__'],
                'Angular': ['ng-version', 'angular.js'],
                'jQuery': ['jquery'],
                'Bootstrap': ['bootstrap.css', 'bootstrap.js'],
                'Tailwind CSS': ['tailwindcss'],
            }

            for framework, patterns in framework_patterns.items():
                if any(pattern in full_html for pattern in patterns):
                    technologies['frameworks'].append(framework)

            # CDN Detection
            cdn_patterns = {
                'Cloudflare': ['cloudflare.com', 'cdnjs.cloudflare.com'],
                'Amazon CloudFront': ['cloudfront.net'],
                'Fastly': ['fastly.net'],
                'Akamai': ['akamai.net', 'akamaitechnologies.com'],
            }

            for cdn, patterns in cdn_patterns.items():
                if any(pattern in full_html for pattern in patterns):
                    technologies['cdn'].append(cdn)

            # Server/Header Detection
            if headers:
                server = headers.get('Server', headers.get('server', ''))
                if server:
                    technologies['server'].append(server)
                
                powered_by = headers.get('X-Powered-By', headers.get('x-powered-by', ''))
                if powered_by:
                    technologies['programming'].append(powered_by)

            # Remove duplicates
            technologies = {k: list(set(v)) for k, v in technologies.items() if v}
            
            total = sum(len(v) for v in technologies.values())
            logger.info(f"Detected {total} technologies across {len(technologies)} categories")

        except Exception as e:
            logger.error(f"Error detecting technologies: {e}")

        return technologies

    def extract_all(self, soup: BeautifulSoup, region: str = None, headers: Dict = None, 
                    response=None, html_content: str = None, response_data: Dict = None,
                    check_links: bool = False) -> Dict:
        """
        Extract all data (links, emails, phones, social media, images, technologies, 
        analyzers) from the page.

        Args:
            soup: BeautifulSoup object.
            region: ISO country code for phone number parsing.
            headers: Response headers for technology detection.
            response: HTTP response object for security analysis.
            html_content: Raw HTML content for SEO analysis.
            response_data: Complete response data for performance analysis.
            check_links: Whether to check links for broken status (slower).

        Returns:
            Dictionary containing all extracted data.
        """
        result = {
            'links': self.extract_links(soup),
            'emails': self.extract_emails(soup),
            'phones': self.extract_phone_numbers(soup, region),
            'social_media': self.extract_social_media(soup),
            'images': self.extract_images(soup),
            'technologies': self.detect_technologies(soup, headers)
        }

        # Add new analyzers
        try:
            # Robots.txt Parser
            robots_parser = RobotsParser(self.base_url)
            result['robots'] = robots_parser.parse()

            # Sitemap Parser
            sitemap_parser = SitemapParser(self.base_url)
            robots_sitemaps = result['robots'].get('sitemaps', [])
            result['sitemap'] = sitemap_parser.parse()
            result['sitemap']['all_sitemaps'] = sitemap_parser.discover_sitemaps(robots_sitemaps)

            # SEO Analyzer
            seo_analyzer = SEOAnalyzer(self.base_url)
            result['seo'] = seo_analyzer.analyze(soup, html_content)

            # Schema.org Detector
            schema_detector = SchemaDetector()
            result['schema'] = schema_detector.detect(soup)

            # Security Headers Checker
            if response:
                security_checker = SecurityHeadersChecker(self.base_url)
                result['security'] = security_checker.check(response)
            else:
                result['security'] = {'note': 'Response object not provided'}

            # Performance Analyzer
            if response_data:
                performance_analyzer = PerformanceAnalyzer(self.base_url)
                result['performance'] = performance_analyzer.analyze(soup, response_data, html_content)
            else:
                result['performance'] = {'note': 'Response data not provided'}

            # Language Detector
            language_detector = LanguageDetector(self.base_url)
            result['language'] = language_detector.detect(soup, html_content)

            # Broken Links Checker (optional, can be slow)
            if check_links:
                links_checker = BrokenLinksChecker(self.base_url, timeout=5, max_workers=10)
                all_links = result['links'].get('all', [])
                result['broken_links'] = links_checker.check_links(all_links, check_external=False)
            else:
                result['broken_links'] = {'note': 'Link checking disabled (use --check-links to enable)'}

            logger.info("All analyzers completed successfully")

        except Exception as e:
            logger.error(f"Error running analyzers: {e}")
            import traceback
            traceback.print_exc()

        return result

