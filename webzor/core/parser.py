"""
HTML parsing logic for Webzor.

This module provides HTML parsing functionality using BeautifulSoup with lxml parser.
"""

from typing import Optional
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


class HTMLParser:
    """HTML parser using BeautifulSoup with lxml."""

    def __init__(self, parser: str = "lxml"):
        """
        Initialize the HTML parser.

        Args:
            parser: The parser to use (default: lxml for speed).
        """
        self.parser = parser

    def parse(self, html_content: str) -> Optional[BeautifulSoup]:
        """
        Parse HTML content and return BeautifulSoup object.

        Args:
            html_content: Raw HTML content as string.

        Returns:
            BeautifulSoup object if parsing successful, None otherwise.
        """
        try:
            if not html_content:
                logger.warning("Empty HTML content provided")
                return None

            soup = BeautifulSoup(html_content, self.parser)
            logger.debug(f"Successfully parsed HTML with {self.parser}")
            return soup

        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
            return None

    def get_text(self, soup: BeautifulSoup, strip: bool = True) -> str:
        """
        Extract all text from BeautifulSoup object.

        Args:
            soup: BeautifulSoup object.
            strip: Whether to strip whitespace.

        Returns:
            Extracted text content.
        """
        try:
            if not soup:
                return ""
            
            text = soup.get_text(separator=" ", strip=strip)
            return text

        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            return ""

    def find_all_tags(self, soup: BeautifulSoup, tag: str, **kwargs):
        """
        Find all instances of a specific tag.

        Args:
            soup: BeautifulSoup object.
            tag: HTML tag name to search for.
            **kwargs: Additional filters for tag search.

        Returns:
            List of found tags.
        """
        try:
            if not soup:
                return []
            
            tags = soup.find_all(tag, **kwargs)
            logger.debug(f"Found {len(tags)} {tag} tags")
            return tags

        except Exception as e:
            logger.error(f"Error finding tags: {e}")
            return []
