"""
SEO analyzer for Webzor.

Analyze website SEO factors including title, meta tags, headings,
keyword density, and page structure.
"""

import logging
import re
from typing import Dict, List, Optional
from collections import Counter
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class SEOAnalyzer:
    """Analyze website SEO factors."""

    def __init__(self, url: str):
        """
        Initialize the SEO analyzer.

        Args:
            url: URL being analyzed.
        """
        self.url = url

    def analyze(self, soup: BeautifulSoup, html_content: str = None) -> Dict[str, any]:
        """
        Perform comprehensive SEO analysis.

        Args:
            soup: BeautifulSoup object of the page.
            html_content: Optional raw HTML content.

        Returns:
            Dictionary containing SEO analysis results.
        """
        analysis = {
            'title': self._analyze_title(soup),
            'meta_description': self._analyze_meta_description(soup),
            'meta_keywords': self._analyze_meta_keywords(soup),
            'headings': self._analyze_headings(soup),
            'images': self._analyze_images(soup),
            'links': self._analyze_links(soup),
            'content': self._analyze_content(soup),
            'open_graph': self._analyze_open_graph(soup),
            'twitter_card': self._analyze_twitter_card(soup),
            'canonical': self._analyze_canonical(soup),
            'lang': self._analyze_language(soup),
            'score': 0  # Will be calculated
        }

        # Calculate overall SEO score
        analysis['score'] = self._calculate_score(analysis)
        analysis['issues'] = self._identify_issues(analysis)
        analysis['recommendations'] = self._generate_recommendations(analysis)

        logger.info(f"SEO analysis complete. Score: {analysis['score']}/100")

        return analysis

    def _analyze_title(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze page title."""
        title_tag = soup.find('title')
        
        if not title_tag:
            return {
                'exists': False,
                'text': None,
                'length': 0,
                'status': 'missing'
            }

        title_text = title_tag.get_text().strip()
        length = len(title_text)

        # Ideal title length: 50-60 characters
        if length == 0:
            status = 'empty'
        elif length < 30:
            status = 'too_short'
        elif length > 60:
            status = 'too_long'
        else:
            status = 'good'

        return {
            'exists': True,
            'text': title_text,
            'length': length,
            'status': status
        }

    def _analyze_meta_description(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze meta description."""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        
        if not meta_desc or not meta_desc.get('content'):
            return {
                'exists': False,
                'text': None,
                'length': 0,
                'status': 'missing'
            }

        description = meta_desc.get('content', '').strip()
        length = len(description)

        # Ideal description length: 150-160 characters
        if length == 0:
            status = 'empty'
        elif length < 120:
            status = 'too_short'
        elif length > 160:
            status = 'too_long'
        else:
            status = 'good'

        return {
            'exists': True,
            'text': description,
            'length': length,
            'status': status
        }

    def _analyze_meta_keywords(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze meta keywords (deprecated but still checked)."""
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        
        if not meta_keywords or not meta_keywords.get('content'):
            return {
                'exists': False,
                'keywords': [],
                'count': 0,
                'note': 'Meta keywords are deprecated by major search engines'
            }

        keywords = meta_keywords.get('content', '').split(',')
        keywords = [k.strip() for k in keywords if k.strip()]

        return {
            'exists': True,
            'keywords': keywords,
            'count': len(keywords),
            'note': 'Meta keywords are deprecated by major search engines'
        }

    def _analyze_headings(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze heading structure (H1-H6)."""
        headings = {
            'h1': [],
            'h2': [],
            'h3': [],
            'h4': [],
            'h5': [],
            'h6': []
        }

        for level in range(1, 7):
            tags = soup.find_all(f'h{level}')
            headings[f'h{level}'] = [tag.get_text().strip() for tag in tags]

        # Check H1 status
        h1_count = len(headings['h1'])
        if h1_count == 0:
            h1_status = 'missing'
        elif h1_count == 1:
            h1_status = 'good'
        else:
            h1_status = 'multiple'

        return {
            'structure': headings,
            'counts': {f'h{i}': len(headings[f'h{i}']) for i in range(1, 7)},
            'h1_status': h1_status,
            'total': sum(len(headings[f'h{i}']) for i in range(1, 7))
        }

    def _analyze_images(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze images for SEO."""
        images = soup.find_all('img')
        total = len(images)
        
        with_alt = sum(1 for img in images if img.get('alt'))
        without_alt = total - with_alt
        
        empty_alt = sum(1 for img in images if img.get('alt') == '')

        return {
            'total': total,
            'with_alt': with_alt,
            'without_alt': without_alt,
            'empty_alt': empty_alt,
            'alt_ratio': (with_alt / total * 100) if total > 0 else 0
        }

    def _analyze_links(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze links for SEO."""
        links = soup.find_all('a')
        total = len(links)
        
        with_title = sum(1 for link in links if link.get('title'))
        nofollow = sum(1 for link in links if 'nofollow' in link.get('rel', []))
        external = sum(1 for link in links if self._is_external(link.get('href', '')))

        return {
            'total': total,
            'with_title': with_title,
            'nofollow': nofollow,
            'external': external,
            'internal': total - external
        }

    def _analyze_content(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze page content."""
        # Get text content
        text = soup.get_text()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Word count
        words = text.split()
        word_count = len(words)

        # Calculate keyword density for top words
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'is', 'it', 'this', 'that', 'by', 'from', 'as'}
        
        filtered_words = [w.lower() for w in words if len(w) > 3 and w.lower() not in stop_words]
        
        if filtered_words:
            word_freq = Counter(filtered_words)
            top_keywords = word_freq.most_common(10)
        else:
            top_keywords = []

        return {
            'word_count': word_count,
            'character_count': len(text),
            'top_keywords': [{'word': word, 'count': count} for word, count in top_keywords],
            'reading_level': self._estimate_reading_level(word_count, len(text))
        }

    def _analyze_open_graph(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze Open Graph meta tags."""
        og_tags = {}
        
        for tag in soup.find_all('meta', property=re.compile(r'^og:')):
            property_name = tag.get('property', '').replace('og:', '')
            og_tags[property_name] = tag.get('content', '')

        return {
            'exists': len(og_tags) > 0,
            'tags': og_tags,
            'count': len(og_tags)
        }

    def _analyze_twitter_card(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze Twitter Card meta tags."""
        twitter_tags = {}
        
        for tag in soup.find_all('meta', attrs={'name': re.compile(r'^twitter:')}):
            name = tag.get('name', '').replace('twitter:', '')
            twitter_tags[name] = tag.get('content', '')

        return {
            'exists': len(twitter_tags) > 0,
            'tags': twitter_tags,
            'count': len(twitter_tags)
        }

    def _analyze_canonical(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze canonical URL."""
        canonical = soup.find('link', rel='canonical')
        
        if not canonical:
            return {
                'exists': False,
                'url': None
            }

        return {
            'exists': True,
            'url': canonical.get('href', '')
        }

    def _analyze_language(self, soup: BeautifulSoup) -> Dict[str, any]:
        """Analyze language declaration."""
        html_tag = soup.find('html')
        
        if not html_tag:
            return {
                'declared': False,
                'lang': None
            }

        lang = html_tag.get('lang')
        
        return {
            'declared': lang is not None,
            'lang': lang
        }

    def _is_external(self, href: str) -> bool:
        """Check if link is external."""
        if not href or href.startswith('#') or href.startswith('mailto:') or href.startswith('tel:'):
            return False
        return href.startswith('http') and self.url not in href

    def _estimate_reading_level(self, word_count: int, char_count: int) -> str:
        """Estimate reading difficulty level."""
        if word_count == 0:
            return 'unknown'
        
        avg_word_length = char_count / word_count
        
        if avg_word_length < 4:
            return 'easy'
        elif avg_word_length < 5:
            return 'moderate'
        else:
            return 'difficult'

    def _calculate_score(self, analysis: Dict) -> int:
        """Calculate overall SEO score (0-100)."""
        score = 0
        
        # Title (15 points)
        if analysis['title']['status'] == 'good':
            score += 15
        elif analysis['title']['status'] in ['too_short', 'too_long']:
            score += 10
        
        # Meta description (15 points)
        if analysis['meta_description']['status'] == 'good':
            score += 15
        elif analysis['meta_description']['status'] in ['too_short', 'too_long']:
            score += 10
        
        # H1 tag (10 points)
        if analysis['headings']['h1_status'] == 'good':
            score += 10
        elif analysis['headings']['h1_status'] == 'multiple':
            score += 5
        
        # Images with alt tags (10 points)
        if analysis['images']['total'] > 0:
            score += int(analysis['images']['alt_ratio'] / 10)
        else:
            score += 5  # No images is okay
        
        # Content length (15 points)
        word_count = analysis['content']['word_count']
        if word_count >= 300:
            score += 15
        elif word_count >= 150:
            score += 10
        elif word_count >= 50:
            score += 5
        
        # Open Graph (10 points)
        if analysis['open_graph']['exists'] and analysis['open_graph']['count'] >= 4:
            score += 10
        elif analysis['open_graph']['exists']:
            score += 5
        
        # Canonical URL (5 points)
        if analysis['canonical']['exists']:
            score += 5
        
        # Language declaration (5 points)
        if analysis['lang']['declared']:
            score += 5
        
        # Heading structure (10 points)
        if analysis['headings']['total'] >= 3:
            score += 10
        elif analysis['headings']['total'] >= 1:
            score += 5
        
        # Twitter Card (5 points)
        if analysis['twitter_card']['exists']:
            score += 5

        return min(score, 100)

    def _identify_issues(self, analysis: Dict) -> List[str]:
        """Identify SEO issues."""
        issues = []
        
        if analysis['title']['status'] == 'missing':
            issues.append('Missing page title')
        elif analysis['title']['status'] == 'too_short':
            issues.append('Page title is too short (< 30 characters)')
        elif analysis['title']['status'] == 'too_long':
            issues.append('Page title is too long (> 60 characters)')
        
        if analysis['meta_description']['status'] == 'missing':
            issues.append('Missing meta description')
        elif analysis['meta_description']['status'] == 'too_short':
            issues.append('Meta description is too short (< 120 characters)')
        elif analysis['meta_description']['status'] == 'too_long':
            issues.append('Meta description is too long (> 160 characters)')
        
        if analysis['headings']['h1_status'] == 'missing':
            issues.append('Missing H1 heading')
        elif analysis['headings']['h1_status'] == 'multiple':
            issues.append('Multiple H1 headings found (should be only one)')
        
        if analysis['images']['without_alt'] > 0:
            issues.append(f'{analysis["images"]["without_alt"]} images missing alt text')
        
        if analysis['content']['word_count'] < 300:
            issues.append('Content is too short (< 300 words)')
        
        if not analysis['open_graph']['exists']:
            issues.append('Missing Open Graph tags')
        
        if not analysis['canonical']['exists']:
            issues.append('Missing canonical URL')
        
        if not analysis['lang']['declared']:
            issues.append('Language not declared in HTML tag')

        return issues

    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """Generate SEO recommendations."""
        recommendations = []
        
        if analysis['title']['status'] != 'good':
            recommendations.append('Optimize page title to 50-60 characters')
        
        if analysis['meta_description']['status'] != 'good':
            recommendations.append('Optimize meta description to 120-160 characters')
        
        if analysis['headings']['h1_status'] != 'good':
            recommendations.append('Add exactly one H1 heading to the page')
        
        if analysis['images']['alt_ratio'] < 90:
            recommendations.append('Add alt text to all images for better accessibility and SEO')
        
        if analysis['content']['word_count'] < 300:
            recommendations.append('Increase content length to at least 300 words')
        
        if not analysis['open_graph']['exists']:
            recommendations.append('Add Open Graph meta tags for better social media sharing')
        
        if not analysis['twitter_card']['exists']:
            recommendations.append('Add Twitter Card meta tags for better Twitter integration')
        
        if not analysis['canonical']['exists']:
            recommendations.append('Add canonical URL to prevent duplicate content issues')
        
        if analysis['headings']['total'] < 3:
            recommendations.append('Add more headings (H2, H3) to improve content structure')

        return recommendations
