"""
Multi-language detection for Webzor.

Detect and analyze languages used in website content, including
primary language, alternate languages, and multi-lingual support.
"""

import logging
from typing import Dict, List, Optional, Set
import re
from bs4 import BeautifulSoup
from collections import Counter

logger = logging.getLogger(__name__)


class LanguageDetector:
    """Detect languages used in website content."""

    # Common language codes
    LANGUAGE_NAMES = {
        'en': 'English',
        'ar': 'Arabic',
        'es': 'Spanish',
        'fr': 'French',
        'de': 'German',
        'it': 'Italian',
        'pt': 'Portuguese',
        'ru': 'Russian',
        'ja': 'Japanese',
        'zh': 'Chinese',
        'ko': 'Korean',
        'hi': 'Hindi',
        'tr': 'Turkish',
        'nl': 'Dutch',
        'pl': 'Polish',
        'sv': 'Swedish',
        'no': 'Norwegian',
        'da': 'Danish',
        'fi': 'Finnish',
        'cs': 'Czech',
        'el': 'Greek',
        'he': 'Hebrew',
        'th': 'Thai',
        'vi': 'Vietnamese',
        'id': 'Indonesian',
        'ms': 'Malay',
        'uk': 'Ukrainian',
        'ro': 'Romanian',
        'hu': 'Hungarian',
        'bg': 'Bulgarian',
    }

    # Character ranges for different scripts
    SCRIPT_PATTERNS = {
        'arabic': r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]',
        'cyrillic': r'[\u0400-\u04FF]',
        'greek': r'[\u0370-\u03FF]',
        'hebrew': r'[\u0590-\u05FF]',
        'chinese': r'[\u4E00-\u9FFF]',
        'japanese': r'[\u3040-\u309F\u30A0-\u30FF]',
        'korean': r'[\uAC00-\uD7AF\u1100-\u11FF]',
        'thai': r'[\u0E00-\u0E7F]',
        'devanagari': r'[\u0900-\u097F]',  # Hindi and others
    }

    def __init__(self, url: str):
        """
        Initialize the language detector.

        Args:
            url: URL being analyzed.
        """
        self.url = url

    def detect(self, soup: BeautifulSoup, html_content: str = None) -> Dict[str, any]:
        """
        Detect languages used on the page.

        Args:
            soup: BeautifulSoup object.
            html_content: Raw HTML content.

        Returns:
            Dictionary with language detection results.
        """
        result = {
            'declared': self._get_declared_languages(soup),
            'detected': self._detect_from_content(soup),
            'alternate_pages': self._find_alternate_languages(soup),
            'multi_lingual': False,
            'scripts': self._detect_scripts(soup),
            'language_switcher': self._detect_language_switcher(soup),
            'primary_language': None,
            'total_languages': 0
        }

        # Determine primary language
        result['primary_language'] = self._determine_primary_language(result)

        # Check if multi-lingual
        result['multi_lingual'] = len(result['alternate_pages']) > 0 or len(result['detected']) > 1

        # Count total languages
        all_langs = set()
        if result['declared'].get('html_lang'):
            all_langs.add(result['declared']['html_lang'].split('-')[0])
        all_langs.update(result['detected'])
        all_langs.update([lang['lang'] for lang in result['alternate_pages']])
        result['total_languages'] = len(all_langs)

        logger.info(f"Language detection complete. Primary: {result['primary_language']}, "
                   f"Total languages: {result['total_languages']}")

        return result

    def _get_declared_languages(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Get languages declared in HTML."""
        result = {
            'html_lang': None,
            'meta_language': None,
            'content_language': None,
        }

        # HTML lang attribute
        html_tag = soup.find('html')
        if html_tag and html_tag.get('lang'):
            result['html_lang'] = html_tag.get('lang')

        # Meta language tag
        meta_lang = soup.find('meta', attrs={'name': 'language'})
        if meta_lang and meta_lang.get('content'):
            result['meta_language'] = meta_lang.get('content')

        # Content-Language meta tag
        meta_content_lang = soup.find('meta', attrs={'http-equiv': re.compile(r'content-language', re.I)})
        if meta_content_lang and meta_content_lang.get('content'):
            result['content_language'] = meta_content_lang.get('content')

        return result

    def _detect_from_content(self, soup: BeautifulSoup) -> List[str]:
        """Detect languages from actual content using heuristics."""
        # Get text content
        text = soup.get_text()
        detected_scripts = []

        # Check for different scripts
        for script_name, pattern in self.SCRIPT_PATTERNS.items():
            if re.search(pattern, text):
                detected_scripts.append(script_name)

        # Map scripts to potential languages
        language_codes = []
        
        if 'arabic' in detected_scripts:
            language_codes.append('ar')
        if 'cyrillic' in detected_scripts:
            language_codes.extend(['ru', 'uk', 'bg'])
        if 'greek' in detected_scripts:
            language_codes.append('el')
        if 'hebrew' in detected_scripts:
            language_codes.append('he')
        if 'chinese' in detected_scripts:
            language_codes.append('zh')
        if 'japanese' in detected_scripts:
            language_codes.append('ja')
        if 'korean' in detected_scripts:
            language_codes.append('ko')
        if 'thai' in detected_scripts:
            language_codes.append('th')
        if 'devanagari' in detected_scripts:
            language_codes.append('hi')

        # If no special script detected, assume Latin script (multiple possible languages)
        if not language_codes:
            # Check for common words/patterns
            text_lower = text.lower()
            
            # Simple heuristics for common languages
            if any(word in text_lower for word in ['the', 'and', 'for', 'with', 'this']):
                language_codes.append('en')

        return list(set(language_codes))

    def _find_alternate_languages(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Find alternate language pages declared in HTML."""
        alternates = []

        # Find hreflang links
        hreflang_links = soup.find_all('link', rel='alternate', hreflang=True)
        
        for link in hreflang_links:
            hreflang = link.get('hreflang')
            href = link.get('href')
            
            if hreflang and href:
                lang_code = hreflang.split('-')[0]
                alternates.append({
                    'lang': lang_code,
                    'lang_full': hreflang,
                    'url': href,
                    'lang_name': self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
                })

        return alternates

    def _detect_scripts(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Detect and count different writing scripts in content."""
        text = soup.get_text()
        script_counts = {}

        for script_name, pattern in self.SCRIPT_PATTERNS.items():
            matches = re.findall(pattern, text)
            if matches:
                script_counts[script_name] = len(matches)

        # Count Latin characters (everything else)
        latin_count = len(re.findall(r'[a-zA-Z]', text))
        if latin_count > 0:
            script_counts['latin'] = latin_count

        return script_counts

    def _detect_language_switcher(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Detect if page has a language switcher."""
        # Look for common language switcher patterns
        switcher_indicators = [
            soup.find(class_=re.compile(r'lang.*switch', re.I)),
            soup.find(id=re.compile(r'lang.*switch', re.I)),
            soup.find('select', attrs={'name': re.compile(r'lang', re.I)}),
            soup.find(attrs={'aria-label': re.compile(r'language', re.I)}),
        ]

        has_switcher = any(indicator is not None for indicator in switcher_indicators)

        # Find language links
        lang_links = []
        for link in soup.find_all('a', href=True):
            # Check for language codes in URL
            href = link.get('href', '')
            text = link.get_text().strip()
            
            # Common patterns: /en/, /ar/, ?lang=en, etc.
            lang_pattern = r'/([a-z]{2})(/|$)|\?lang=([a-z]{2})|&lang=([a-z]{2})'
            match = re.search(lang_pattern, href)
            
            if match:
                lang_code = match.group(1) or match.group(3) or match.group(4)
                if lang_code in self.LANGUAGE_NAMES:
                    lang_links.append({
                        'lang': lang_code,
                        'text': text,
                        'url': href
                    })

        return {
            'detected': has_switcher or len(lang_links) > 0,
            'links': lang_links[:10],  # Limit to first 10
            'link_count': len(lang_links)
        }

    def _determine_primary_language(self, detection_result: Dict) -> Optional[str]:
        """Determine the primary language of the page."""
        # Priority:
        # 1. HTML lang attribute
        # 2. Meta language
        # 3. Content-Language
        # 4. Most common detected language

        declared = detection_result['declared']
        
        # Check HTML lang
        if declared.get('html_lang'):
            lang_code = declared['html_lang'].split('-')[0]
            return self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())

        # Check meta language
        if declared.get('meta_language'):
            lang_code = declared['meta_language'].split('-')[0]
            return self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())

        # Check Content-Language
        if declared.get('content_language'):
            lang_code = declared['content_language'].split('-')[0]
            return self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())

        # Use detected languages
        if detection_result['detected']:
            lang_code = detection_result['detected'][0]
            return self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())

        return None

    def get_language_summary(self, detection_result: Dict) -> str:
        """Generate human-readable language summary."""
        primary = detection_result['primary_language']
        total = detection_result['total_languages']
        multi = detection_result['multi_lingual']

        if not primary:
            return "Language not detected"

        summary = f"Primary: {primary}"

        if multi:
            summary += f" | Multi-lingual ({total} languages)"
            if detection_result['alternate_pages']:
                alt_langs = [alt['lang_name'] for alt in detection_result['alternate_pages'][:3]]
                summary += f" | Alternates: {', '.join(alt_langs)}"

        if detection_result['language_switcher']['detected']:
            summary += " | Has language switcher"

        return summary

    def get_recommendations(self, detection_result: Dict) -> List[str]:
        """Generate recommendations for language implementation."""
        recommendations = []

        declared = detection_result['declared']

        # Check if language is declared
        if not declared.get('html_lang'):
            recommendations.append("Add lang attribute to <html> tag for accessibility and SEO")

        # Check for multi-lingual support
        if detection_result['multi_lingual']:
            if not detection_result['alternate_pages']:
                recommendations.append(
                    "Add hreflang tags to help search engines understand alternate language pages"
                )

            if not detection_result['language_switcher']['detected']:
                recommendations.append(
                    "Add a visible language switcher for better user experience"
                )

        # Check for mixed scripts
        scripts = detection_result['scripts']
        if len(scripts) > 1:
            recommendations.append(
                f"Multiple scripts detected ({len(scripts)}) - ensure proper font support and RTL handling if needed"
            )

        return recommendations
