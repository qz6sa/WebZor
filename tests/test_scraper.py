"""
Unit tests for the scraper module.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from webzor.core.scraper import Scraper


class TestScraper:
    """Test cases for Scraper class."""

    def test_scraper_initialization(self):
        """Test scraper initialization with default parameters."""
        scraper = Scraper()
        assert scraper.timeout == 10
        assert scraper.max_retries == 3
        assert scraper.use_cloudscraper == False

    def test_scraper_custom_parameters(self):
        """Test scraper initialization with custom parameters."""
        scraper = Scraper(timeout=20, max_retries=5, use_cloudscraper=True)
        assert scraper.timeout == 20
        assert scraper.max_retries == 5
        assert scraper.use_cloudscraper == True

    @patch('webzor.core.scraper.requests.Session.get')
    def test_fetch_success(self, mock_get):
        """Test successful page fetch."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = '<html><body>Test</body></html>'
        mock_response.url = 'https://example.com'
        mock_response.headers = {'Content-Type': 'text/html'}
        mock_get.return_value = mock_response

        scraper = Scraper()
        result = scraper.fetch('https://example.com')

        assert result is not None
        assert result['success'] == True
        assert result['status_code'] == 200
        assert result['content'] == '<html><body>Test</body></html>'
        assert result['url'] == 'https://example.com'

    @patch('webzor.core.scraper.requests.Session.get')
    def test_fetch_timeout(self, mock_get):
        """Test fetch with timeout error."""
        from requests.exceptions import Timeout
        mock_get.side_effect = Timeout()

        scraper = Scraper()
        result = scraper.fetch('https://example.com')

        assert result is not None
        assert result['success'] == False
        assert result['error'] == 'Timeout'

    @patch('webzor.core.scraper.requests.Session.get')
    def test_fetch_connection_error(self, mock_get):
        """Test fetch with connection error."""
        from requests.exceptions import ConnectionError
        mock_get.side_effect = ConnectionError()

        scraper = Scraper()
        result = scraper.fetch('https://example.com')

        assert result is not None
        assert result['success'] == False
        assert result['error'] == 'Connection error'

    def test_error_response(self):
        """Test error response creation."""
        scraper = Scraper()
        result = scraper._error_response('https://example.com', 'Test error')

        assert result['url'] == 'https://example.com'
        assert result['success'] == False
        assert result['error'] == 'Test error'
        assert result['content'] is None

    def test_context_manager(self):
        """Test scraper as context manager."""
        with Scraper() as scraper:
            assert scraper is not None
        # Session should be closed after exiting context
