"""
AI-Powered Content Analysis for Webzor.

This module provides NLP-based content analysis including topic extraction,
sentiment analysis, readability scoring, and content quality assessment.
"""

import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from collections import Counter
from bs4 import BeautifulSoup
import math

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False
    logging.warning("TextBlob not available. Install with: pip install textblob")

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize, sent_tokenize
    NLTK_AVAILABLE = True
    
    # Download required NLTK data (silent)
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        try:
            nltk.download('punkt_tab', quiet=True)
        except:
            # Fallback to older punkt if punkt_tab not available
            try:
                nltk.download('punkt', quiet=True)
            except:
                pass
    
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)
        
except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK not available. Install with: pip install nltk")

logger = logging.getLogger(__name__)


class AIContentAnalyzer:
    """
    AI-powered content analysis using NLP techniques.
    
    Features:
    - Topic extraction and modeling
    - Sentiment analysis
    - Readability scoring (Flesch-Kincaid, etc.)
    - Content quality assessment
    - Keyword density analysis
    - Content structure analysis
    - Improvement suggestions
    """

    def __init__(self):
        """Initialize AI content analyzer."""
        self.stop_words = set(stopwords.words('english')) if NLTK_AVAILABLE else set()

    def analyze(self, html: str, url: str = None) -> Dict[str, Any]:
        """
        Perform comprehensive AI content analysis.
        
        Args:
            html: HTML content to analyze.
            url: Optional URL for context.
            
        Returns:
            Dictionary with analysis results.
        """
        result = {
            'text_stats': {},
            'readability': {},
            'sentiment': {},
            'topics': [],
            'keywords': [],
            'content_quality': {},
            'structure': {},
            'seo_content': {},
            'recommendations': []
        }
        
        try:
            # Extract clean text
            soup = BeautifulSoup(html, 'html.parser')
            text = self._extract_text(soup)
            
            if not text or len(text) < 100:
                result['error'] = 'Insufficient content for analysis'
                return result
            
            # Basic text statistics
            result['text_stats'] = self._calculate_text_stats(text)
            
            # Readability scoring
            result['readability'] = self._calculate_readability(text)
            
            # Sentiment analysis
            if TEXTBLOB_AVAILABLE:
                result['sentiment'] = self._analyze_sentiment(text)
            
            # Topic extraction
            if NLTK_AVAILABLE:
                result['topics'] = self._extract_topics(text)
                result['keywords'] = self._extract_keywords(text, top_n=10)
            
            # Content quality
            result['content_quality'] = self._assess_quality(text, soup)
            
            # Structure analysis
            result['structure'] = self._analyze_structure(soup)
            
            # SEO content analysis
            result['seo_content'] = self._analyze_seo_content(soup, text)
            
            # Generate recommendations
            result['recommendations'] = self._generate_recommendations(result)
            
        except Exception as e:
            logger.error(f"Error analyzing content: {e}")
            result['error'] = str(e)
        
        return result

    def _extract_text(self, soup: BeautifulSoup) -> str:
        """Extract clean text from HTML."""
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        
        # Clean up
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text

    def _calculate_text_stats(self, text: str) -> Dict[str, Any]:
        """Calculate basic text statistics."""
        words = text.split()
        sentences = sent_tokenize(text) if NLTK_AVAILABLE else text.split('. ')
        
        # Character count (excluding spaces)
        char_count = len(text.replace(' ', ''))
        
        # Word count
        word_count = len(words)
        
        # Sentence count
        sentence_count = len([s for s in sentences if s.strip()])
        
        # Paragraph count (rough estimate)
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        paragraph_count = len(paragraphs)
        
        # Average lengths
        avg_word_length = char_count / word_count if word_count > 0 else 0
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
        
        return {
            'characters': char_count,
            'words': word_count,
            'sentences': sentence_count,
            'paragraphs': paragraph_count,
            'avg_word_length': round(avg_word_length, 2),
            'avg_sentence_length': round(avg_sentence_length, 2)
        }

    def _calculate_readability(self, text: str) -> Dict[str, Any]:
        """
        Calculate readability scores.
        
        Includes:
        - Flesch Reading Ease
        - Flesch-Kincaid Grade Level
        - Reading time estimate
        """
        stats = self._calculate_text_stats(text)
        
        words = stats['words']
        sentences = stats['sentences']
        syllables = self._count_syllables(text)
        
        readability = {
            'flesch_reading_ease': 0,
            'flesch_kincaid_grade': 0,
            'reading_level': 'Unknown',
            'estimated_reading_time_minutes': 0
        }
        
        if words > 0 and sentences > 0:
            # Flesch Reading Ease: 206.835 - 1.015(words/sentences) - 84.6(syllables/words)
            fre = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
            readability['flesch_reading_ease'] = round(max(0, min(100, fre)), 1)
            
            # Flesch-Kincaid Grade Level: 0.39(words/sentences) + 11.8(syllables/words) - 15.59
            fkg = 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59
            readability['flesch_kincaid_grade'] = round(max(0, fkg), 1)
            
            # Reading level interpretation
            if fre >= 90:
                readability['reading_level'] = 'Very Easy (5th grade)'
            elif fre >= 80:
                readability['reading_level'] = 'Easy (6th grade)'
            elif fre >= 70:
                readability['reading_level'] = 'Fairly Easy (7th grade)'
            elif fre >= 60:
                readability['reading_level'] = 'Standard (8th-9th grade)'
            elif fre >= 50:
                readability['reading_level'] = 'Fairly Difficult (10th-12th grade)'
            elif fre >= 30:
                readability['reading_level'] = 'Difficult (College)'
            else:
                readability['reading_level'] = 'Very Difficult (College graduate)'
            
            # Reading time (average 200-250 words per minute)
            readability['estimated_reading_time_minutes'] = round(words / 225, 1)
        
        return readability

    def _count_syllables(self, text: str) -> int:
        """Count syllables in text (approximate)."""
        words = text.lower().split()
        syllable_count = 0
        
        for word in words:
            # Remove non-alphabetic characters
            word = re.sub(r'[^a-z]', '', word)
            if not word:
                continue
            
            # Count vowel groups
            vowels = 'aeiouy'
            syllables = 0
            previous_was_vowel = False
            
            for char in word:
                is_vowel = char in vowels
                if is_vowel and not previous_was_vowel:
                    syllables += 1
                previous_was_vowel = is_vowel
            
            # Adjust for silent 'e'
            if word.endswith('e'):
                syllables -= 1
            
            # Ensure at least 1 syllable per word
            syllables = max(1, syllables)
            syllable_count += syllables
        
        return syllable_count

    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment using TextBlob.
        
        Returns polarity (-1 to 1) and subjectivity (0 to 1).
        """
        if not TEXTBLOB_AVAILABLE:
            return {'error': 'TextBlob not available'}
        
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            subjectivity = blob.sentiment.subjectivity
            
            # Categorize sentiment
            if polarity > 0.3:
                sentiment_label = 'Positive'
            elif polarity < -0.3:
                sentiment_label = 'Negative'
            else:
                sentiment_label = 'Neutral'
            
            # Categorize subjectivity
            if subjectivity > 0.6:
                subjectivity_label = 'Highly Subjective'
            elif subjectivity > 0.4:
                subjectivity_label = 'Subjective'
            else:
                subjectivity_label = 'Objective'
            
            return {
                'polarity': round(polarity, 3),
                'polarity_label': sentiment_label,
                'polarity_percentage': round((polarity + 1) * 50, 1),  # Convert to 0-100%
                'subjectivity': round(subjectivity, 3),
                'subjectivity_label': subjectivity_label,
                'tone': f'{sentiment_label}, {subjectivity_label}'
            }
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return {'error': str(e)}

    def _extract_topics(self, text: str, max_topics: int = 5) -> List[str]:
        """Extract main topics using simple frequency analysis."""
        if not NLTK_AVAILABLE:
            return []
        
        try:
            # Tokenize and clean
            words = word_tokenize(text.lower())
            words = [w for w in words if w.isalnum() and len(w) > 3]
            words = [w for w in words if w not in self.stop_words]
            
            # Count frequencies
            word_freq = Counter(words)
            
            # Get top topics
            topics = [word for word, count in word_freq.most_common(max_topics)]
            
            return topics
        except Exception as e:
            logger.error(f"Topic extraction error: {e}")
            return []

    def _extract_keywords(self, text: str, top_n: int = 10) -> List[Dict[str, Any]]:
        """Extract keywords with frequency and density."""
        if not NLTK_AVAILABLE:
            return []
        
        try:
            words = word_tokenize(text.lower())
            total_words = len(words)
            
            # Filter words
            words = [w for w in words if w.isalnum() and len(w) > 3]
            words = [w for w in words if w not in self.stop_words]
            
            # Count frequencies
            word_freq = Counter(words)
            
            # Calculate keywords with metrics
            keywords = []
            for word, count in word_freq.most_common(top_n):
                density = (count / total_words) * 100 if total_words > 0 else 0
                keywords.append({
                    'keyword': word,
                    'frequency': count,
                    'density': round(density, 2)
                })
            
            return keywords
        except Exception as e:
            logger.error(f"Keyword extraction error: {e}")
            return []

    def _assess_quality(self, text: str, soup: BeautifulSoup) -> Dict[str, Any]:
        """Assess overall content quality."""
        stats = self._calculate_text_stats(text)
        
        quality_score = 0
        max_score = 100
        issues = []
        
        # Word count (30 points)
        word_count = stats['words']
        if word_count >= 2000:
            quality_score += 30
        elif word_count >= 1000:
            quality_score += 25
        elif word_count >= 500:
            quality_score += 20
        elif word_count >= 300:
            quality_score += 15
        else:
            quality_score += 10
            issues.append(f'Content is short ({word_count} words). Aim for 1000+ words.')
        
        # Sentence structure (20 points)
        avg_sentence_length = stats['avg_sentence_length']
        if 15 <= avg_sentence_length <= 25:
            quality_score += 20
        elif 10 <= avg_sentence_length <= 30:
            quality_score += 15
        else:
            quality_score += 10
            if avg_sentence_length > 30:
                issues.append('Sentences are too long. Break them down for better readability.')
            else:
                issues.append('Sentences are too short. Add more detail.')
        
        # Paragraph count (15 points)
        if stats['paragraphs'] >= 5:
            quality_score += 15
        elif stats['paragraphs'] >= 3:
            quality_score += 10
        else:
            quality_score += 5
            issues.append('Add more paragraphs to break up content.')
        
        # Headings (15 points)
        headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        heading_count = len(headings)
        if heading_count >= 5:
            quality_score += 15
        elif heading_count >= 3:
            quality_score += 10
        else:
            quality_score += 5
            issues.append('Add more headings (H2, H3) to structure content.')
        
        # Lists (10 points)
        lists = soup.find_all(['ul', 'ol'])
        if len(lists) >= 2:
            quality_score += 10
        elif len(lists) >= 1:
            quality_score += 5
        else:
            issues.append('Consider adding bullet points or numbered lists.')
        
        # Links (10 points)
        links = soup.find_all('a', href=True)
        internal_links = [l for l in links if not l['href'].startswith(('http://', 'https://', '//'))]
        if len(internal_links) >= 3:
            quality_score += 10
        elif len(internal_links) >= 1:
            quality_score += 5
        else:
            issues.append('Add internal links to other pages on your site.')
        
        return {
            'score': min(quality_score, max_score),
            'grade': self._score_to_grade(quality_score),
            'word_count': word_count,
            'word_count_status': self._word_count_status(word_count),
            'issues': issues
        }

    def _analyze_structure(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Analyze content structure."""
        return {
            'headings': {
                'h1': len(soup.find_all('h1')),
                'h2': len(soup.find_all('h2')),
                'h3': len(soup.find_all('h3')),
                'h4': len(soup.find_all('h4')),
                'total': len(soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']))
            },
            'lists': {
                'unordered': len(soup.find_all('ul')),
                'ordered': len(soup.find_all('ol')),
                'total': len(soup.find_all(['ul', 'ol']))
            },
            'images': len(soup.find_all('img')),
            'links': len(soup.find_all('a', href=True)),
            'paragraphs': len(soup.find_all('p')),
            'tables': len(soup.find_all('table')),
            'forms': len(soup.find_all('form'))
        }

    def _analyze_seo_content(self, soup: BeautifulSoup, text: str) -> Dict[str, Any]:
        """Analyze content from SEO perspective."""
        # Title
        title = soup.find('title')
        title_text = title.get_text(strip=True) if title else ''
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        meta_desc_text = meta_desc.get('content', '') if meta_desc else ''
        
        # H1
        h1_tags = soup.find_all('h1')
        h1_count = len(h1_tags)
        
        return {
            'title_length': len(title_text),
            'title_optimal': 50 <= len(title_text) <= 60,
            'meta_description_length': len(meta_desc_text),
            'meta_description_optimal': 150 <= len(meta_desc_text) <= 160,
            'h1_count': h1_count,
            'h1_optimal': h1_count == 1,
            'has_title': bool(title_text),
            'has_meta_description': bool(meta_desc_text)
        }

    def _generate_recommendations(self, result: Dict) -> List[str]:
        """Generate content improvement recommendations."""
        recommendations = []
        
        # Quality issues
        quality = result.get('content_quality', {})
        for issue in quality.get('issues', []):
            recommendations.append(f'📝 {issue}')
        
        # Readability
        readability = result.get('readability', {})
        fre = readability.get('flesch_reading_ease', 0)
        if fre < 50:
            recommendations.append('📖 Content is difficult to read. Simplify language and shorten sentences.')
        
        # SEO content
        seo = result.get('seo_content', {})
        if not seo.get('title_optimal'):
            recommendations.append(f'🎯 Title length ({seo.get("title_length", 0)} chars) - Aim for 50-60 characters.')
        if not seo.get('meta_description_optimal'):
            recommendations.append(f'📄 Meta description length ({seo.get("meta_description_length", 0)} chars) - Aim for 150-160 characters.')
        if seo.get('h1_count', 0) != 1:
            recommendations.append(f'⚠️ Use exactly one H1 tag (found {seo.get("h1_count", 0)}).')
        
        # Structure
        structure = result.get('structure', {})
        if structure.get('headings', {}).get('total', 0) < 3:
            recommendations.append('🔖 Add more subheadings (H2, H3) to organize content.')
        
        # Sentiment
        sentiment = result.get('sentiment', {})
        if sentiment and sentiment.get('polarity', 0) < -0.3:
            recommendations.append('😐 Content tone is negative. Consider more positive language.')
        
        if not recommendations:
            recommendations.append('✅ Content quality looks good!')
        
        return recommendations

    # Helper methods
    
    def _score_to_grade(self, score: int) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'

    def _word_count_status(self, word_count: int) -> str:
        """Get word count status."""
        if word_count >= 2000:
            return 'Excellent (2000+ words)'
        elif word_count >= 1000:
            return 'Good (1000+ words)'
        elif word_count >= 500:
            return 'Fair (500+ words)'
        else:
            return 'Low (< 500 words)'
