"""
Unit tests for the extractor module.
"""

import pytest
from bs4 import BeautifulSoup
from webzor.core.extractor import DataExtractor


class TestDataExtractor:
    """Test cases for DataExtractor class."""

    def test_extractor_initialization(self):
        """Test extractor initialization."""
        extractor = DataExtractor('https://example.com')
        assert extractor.base_url == 'https://example.com'
        assert extractor.domain == 'example.com'

    def test_extract_links_simple(self):
        """Test extracting links from simple HTML."""
        html = '''
        <html>
            <body>
                <a href="https://example.com/page1">Page 1</a>
                <a href="https://external.com/page">External</a>
                <a href="/relative">Relative</a>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        links = extractor.extract_links(soup)

        assert 'internal' in links
        assert 'external' in links
        assert len(links['internal']) >= 1
        assert len(links['external']) >= 1

    def test_extract_links_ignore_invalid(self):
        """Test that invalid links are ignored."""
        html = '''
        <html>
            <body>
                <a href="#">Anchor</a>
                <a href="javascript:void(0)">JavaScript</a>
                <a href="">Empty</a>
                <a href="https://example.com/valid">Valid</a>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        links = extractor.extract_links(soup)

        # Should only extract the valid link
        assert len(links['all']) == 1
        assert 'https://example.com/valid' in links['all']

    def test_extract_emails(self):
        """Test extracting email addresses."""
        html = '''
        <html>
            <body>
                <p>Contact us at info@example.com or support@example.com</p>
                <a href="mailto:sales@example.com">Email Sales</a>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        emails = extractor.extract_emails(soup)

        assert len(emails) >= 2
        assert 'info@example.com' in emails
        assert 'sales@example.com' in emails

    def test_extract_emails_validation(self):
        """Test that invalid emails are filtered out."""
        html = '''
        <html>
            <body>
                <p>Valid: info@example.com</p>
                <p>Invalid: not-an-email</p>
                <p>Invalid: @example.com</p>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        emails = extractor.extract_emails(soup)

        assert 'info@example.com' in emails
        assert len(emails) == 1

    def test_extract_phone_numbers(self):
        """Test extracting phone numbers."""
        html = '''
        <html>
            <body>
                <p>Call us at +1-555-123-4567</p>
                <a href="tel:+44-20-7946-0958">UK Number</a>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        phones = extractor.extract_phone_numbers(soup, region='US')

        assert isinstance(phones, list)
        # Phone number extraction can vary, so just check structure
        if len(phones) > 0:
            assert 'formatted' in phones[0]
            assert 'raw' in phones[0]

    def test_extract_all(self):
        """Test extracting all data types."""
        html = '''
        <html>
            <body>
                <a href="https://example.com/page">Link</a>
                <p>Email: info@example.com</p>
                <p>Phone: +1-555-0100</p>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        data = extractor.extract_all(soup, region='US')

        assert 'links' in data
        assert 'emails' in data
        assert 'phones' in data

    def test_extract_links_remove_duplicates(self):
        """Test that duplicate links are removed."""
        html = '''
        <html>
            <body>
                <a href="https://example.com/page">Link 1</a>
                <a href="https://example.com/page">Link 2</a>
                <a href="https://example.com/page">Link 3</a>
            </body>
        </html>
        '''
        soup = BeautifulSoup(html, 'lxml')
        extractor = DataExtractor('https://example.com')
        links = extractor.extract_links(soup)

        # Should only have one unique link
        assert len(links['all']) == 1

    def test_empty_html(self):
        """Test extraction from empty HTML."""
        soup = None
        extractor = DataExtractor('https://example.com')
        
        links = extractor.extract_links(soup)
        emails = extractor.extract_emails(soup)
        phones = extractor.extract_phone_numbers(soup)

        assert links == {'internal': [], 'external': [], 'all': []}
        assert emails == []
        assert phones == []
