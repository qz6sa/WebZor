"""
Unit tests for the validators module.
"""

import pytest
from webzor.utils.validators import (
    validate_url,
    validate_email,
    validate_domain,
    sanitize_url,
    sanitize_filename,
    validate_file_path,
    validate_export_format,
    is_valid_region_code
)


class TestValidators:
    """Test cases for validator functions."""

    def test_validate_url_valid(self):
        """Test URL validation with valid URLs."""
        assert validate_url('https://example.com') == True
        assert validate_url('http://example.com') == True
        assert validate_url('https://sub.example.com/path') == True

    def test_validate_url_invalid(self):
        """Test URL validation with invalid URLs."""
        assert validate_url('not-a-url') == False
        assert validate_url('') == False
        assert validate_url('ftp://example.com') == False

    def test_validate_email_valid(self):
        """Test email validation with valid emails."""
        assert validate_email('test@example.com') == True
        assert validate_email('user.name@example.co.uk') == True
        assert validate_email('info+tag@example.com') == True

    def test_validate_email_invalid(self):
        """Test email validation with invalid emails."""
        assert validate_email('not-an-email') == False
        assert validate_email('@example.com') == False
        assert validate_email('test@') == False
        assert validate_email('') == False

    def test_validate_domain_valid(self):
        """Test domain validation with valid domains."""
        assert validate_domain('example.com') == True
        assert validate_domain('sub.example.com') == True

    def test_validate_domain_invalid(self):
        """Test domain validation with invalid domains."""
        assert validate_domain('not a domain') == False
        assert validate_domain('') == False

    def test_sanitize_url_add_scheme(self):
        """Test that sanitize_url adds https:// if missing."""
        result = sanitize_url('example.com')
        assert result == 'https://example.com'

    def test_sanitize_url_preserve_scheme(self):
        """Test that sanitize_url preserves existing scheme."""
        result = sanitize_url('http://example.com')
        assert result == 'http://example.com'

    def test_sanitize_url_invalid(self):
        """Test sanitize_url with invalid URL."""
        result = sanitize_url('not a url')
        assert result is None

    def test_sanitize_filename(self):
        """Test filename sanitization."""
        result = sanitize_filename('file<name>with:invalid*chars.txt')
        assert '<' not in result
        assert '>' not in result
        assert ':' not in result
        assert '*' not in result

    def test_sanitize_filename_length(self):
        """Test that long filenames are truncated."""
        long_name = 'a' * 300
        result = sanitize_filename(long_name)
        assert len(result) <= 200

    def test_validate_file_path_safe(self):
        """Test file path validation with safe paths."""
        assert validate_file_path('output/file.txt') == True
        assert validate_file_path('data.json') == True

    def test_validate_file_path_dangerous(self):
        """Test file path validation with dangerous paths."""
        assert validate_file_path('../etc/passwd') == False
        assert validate_file_path('~/secret') == False
        assert validate_file_path('$HOME/file') == False

    def test_validate_export_format_valid(self):
        """Test export format validation with valid formats."""
        assert validate_export_format('json') == True
        assert validate_export_format('csv') == True
        assert validate_export_format('txt') == True
        assert validate_export_format('JSON') == True  # Case insensitive

    def test_validate_export_format_invalid(self):
        """Test export format validation with invalid formats."""
        assert validate_export_format('xml') == False
        assert validate_export_format('pdf') == False
        assert validate_export_format('') == False

    def test_is_valid_region_code_valid(self):
        """Test region code validation with valid codes."""
        assert is_valid_region_code('US') == True
        assert is_valid_region_code('GB') == True
        assert is_valid_region_code('us') == True  # Should accept lowercase

    def test_is_valid_region_code_invalid(self):
        """Test region code validation with invalid codes."""
        assert is_valid_region_code('USA') == False  # Too long
        assert is_valid_region_code('U') == False    # Too short
        assert is_valid_region_code('12') == False   # Numbers
        assert is_valid_region_code('') == False     # Empty
