"""
Validation helpers for URLs, emails, and other inputs.

This module provides validation functions for user inputs and extracted data.
"""

import re
from typing import List, Optional
from urllib.parse import urlparse
import validators
import logging

logger = logging.getLogger(__name__)


def validate_url(url: str) -> bool:
    """
    Validate if a string is a valid URL.

    Args:
        url: URL string to validate.

    Returns:
        True if valid, False otherwise.
    """
    try:
        if not url:
            return False

        # Use validators library
        result = validators.url(url)
        return bool(result)

    except Exception as e:
        logger.error(f"Error validating URL {url}: {e}")
        return False


def validate_email(email: str) -> bool:
    """
    Validate if a string is a valid email address.

    Args:
        email: Email string to validate.

    Returns:
        True if valid, False otherwise.
    """
    try:
        if not email:
            return False

        # Use validators library
        result = validators.email(email)
        return bool(result)

    except Exception as e:
        logger.error(f"Error validating email {email}: {e}")
        return False


def validate_domain(domain: str) -> bool:
    """
    Validate if a string is a valid domain.

    Args:
        domain: Domain string to validate.

    Returns:
        True if valid, False otherwise.
    """
    try:
        if not domain:
            return False

        # Use validators library
        result = validators.domain(domain)
        return bool(result)

    except Exception as e:
        logger.error(f"Error validating domain {domain}: {e}")
        return False


def sanitize_url(url: str) -> Optional[str]:
    """
    Sanitize and normalize a URL.

    Args:
        url: URL to sanitize.

    Returns:
        Sanitized URL or None if invalid.
    """
    try:
        url = url.strip()

        # Add scheme if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        # Validate
        if not validate_url(url):
            return None

        return url

    except Exception as e:
        logger.error(f"Error sanitizing URL {url}: {e}")
        return None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing invalid characters.

    Args:
        filename: Filename to sanitize.

    Returns:
        Sanitized filename.
    """
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]

    return filename if filename else 'output'


def validate_file_path(filepath: str) -> bool:
    """
    Validate if a file path is safe (no path traversal).

    Args:
        filepath: File path to validate.

    Returns:
        True if safe, False otherwise.
    """
    try:
        # Check for path traversal attempts
        dangerous_patterns = ['..', '~', '$']
        
        for pattern in dangerous_patterns:
            if pattern in filepath:
                logger.warning(f"Dangerous pattern '{pattern}' found in path: {filepath}")
                return False

        return True

    except Exception as e:
        logger.error(f"Error validating file path {filepath}: {e}")
        return False


def validate_export_format(format_str: str) -> bool:
    """
    Validate export format.

    Args:
        format_str: Export format (json, csv, txt).

    Returns:
        True if valid, False otherwise.
    """
    valid_formats = ['json', 'csv', 'txt']
    return format_str.lower() in valid_formats


def load_urls_from_file(filepath: str) -> List[str]:
    """
    Load and validate URLs from a text file.

    Args:
        filepath: Path to file containing URLs (one per line).

    Returns:
        List of valid URLs.
    """
    urls = []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Skip empty lines and comments
                if not line or line.startswith('#'):
                    continue

                # Sanitize and validate
                url = sanitize_url(line)
                if url:
                    urls.append(url)
                else:
                    logger.warning(f"Invalid URL skipped: {line}")

        logger.info(f"Loaded {len(urls)} valid URLs from {filepath}")

    except FileNotFoundError:
        logger.error(f"File not found: {filepath}")
    except Exception as e:
        logger.error(f"Error loading URLs from file: {e}")

    return urls


def is_valid_region_code(region: str) -> bool:
    """
    Validate if a region code is valid ISO 3166-1 alpha-2.

    Args:
        region: Two-letter region code (e.g., 'US', 'GB').

    Returns:
        True if valid format, False otherwise.
    """
    if not region:
        return False

    # Basic validation: 2 uppercase letters
    pattern = r'^[A-Z]{2}$'
    return bool(re.match(pattern, region.upper()))
