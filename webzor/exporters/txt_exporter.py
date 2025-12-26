"""
TXT exporter for Webzor results.

This module exports extracted data to plain text format.
"""

from typing import Dict, Any
from pathlib import Path
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class TXTExporter:
    """Export data to plain text format."""

    def export(self, data: Dict[str, Any], output_path: str) -> bool:
        """
        Export data to text file.

        Args:
            data: Data dictionary to export.
            output_path: Path to output text file.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Ensure directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                # Write header
                f.write("=" * 70 + "\n")
                f.write("WEBZOR - Web Metadata Extraction Results\n")
                f.write("=" * 70 + "\n\n")

                # Metadata
                f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                
                # Handle results structure (for v1.4.0 commands)
                if 'results' in data:
                    results = data['results']
                    f.write(f"Tool: {data.get('metadata', {}).get('tool', 'Webzor')}\n")
                    f.write(f"Version: {data.get('metadata', {}).get('version', 'N/A')}\n")
                    f.write("\n" + "=" * 70 + "\n\n")
                    
                    # Export all data recursively
                    self._export_nested_dict(f, results)
                else:
                    # Legacy format
                    f.write(f"URL: {data.get('url', 'N/A')}\n")
                    f.write(f"Status: {data.get('status', 'N/A')}\n")
                    f.write("\n")

                    # Links section
                    if 'links' in data and data['links']:
                        links_data = data['links']
                        
                        if isinstance(links_data, dict):
                            total_links = len(links_data.get('all', []))
                            internal_count = len(links_data.get('internal', []))
                            external_count = len(links_data.get('external', []))
                            
                            f.write("-" * 70 + "\n")
                            f.write(f"LINKS ({total_links} total)\n")
                            f.write("-" * 70 + "\n\n")

                            # Internal links
                            if links_data.get('internal'):
                                f.write(f"Internal Links ({internal_count}):\n")
                                for i, link in enumerate(links_data['internal'], 1):
                                    f.write(f"{i}. {link}\n")
                                f.write("\n")

                            # External links
                            if links_data.get('external'):
                                f.write(f"External Links ({external_count}):\n")
                                for i, link in enumerate(links_data['external'], 1):
                                    f.write(f"{i}. {link}\n")
                                f.write("\n")

                    # Emails section
                    if 'emails' in data and data['emails']:
                        emails = data['emails']
                        f.write("-" * 70 + "\n")
                        f.write(f"EMAIL ADDRESSES ({len(emails)} found)\n")
                        f.write("-" * 70 + "\n\n")
                        
                        for i, email in enumerate(emails, 1):
                            f.write(f"{i}. {email}\n")
                        f.write("\n")

                    # Phone numbers section
                    if 'phones' in data and data['phones']:
                        phones = data['phones']
                        f.write("-" * 70 + "\n")
                        f.write(f"PHONE NUMBERS ({len(phones)} found)\n")
                        f.write("-" * 70 + "\n\n")
                        
                        for i, phone in enumerate(phones, 1):
                            f.write(f"{i}. {phone.get('formatted', phone.get('raw', ''))}\n")
                            if phone.get('country_code'):
                                f.write(f"   Country Code: {phone['country_code']}\n")
                            if phone.get('national'):
                                f.write(f"   National: {phone['national']}\n")
                            f.write("\n")

                # Footer
                f.write("=" * 70 + "\n")
                f.write("End of Report\n")
                f.write("=" * 70 + "\n")

            logger.info(f"Successfully exported to TXT: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to TXT: {e}")
            return False

    def _export_nested_dict(self, f, data: Dict[str, Any], indent: int = 0) -> None:
        """Helper to export nested dictionaries to text format."""
        for key, value in data.items():
            prefix = "  " * indent
            
            if isinstance(value, dict):
                f.write(f"{prefix}{key.upper()}:\n")
                self._export_nested_dict(f, value, indent + 1)
                f.write("\n")
            elif isinstance(value, list):
                if not value:
                    f.write(f"{prefix}{key}: []\n")
                elif isinstance(value[0], dict):
                    # List of dictionaries
                    f.write(f"{prefix}{key.upper()}:\n")
                    for i, item in enumerate(value, 1):
                        f.write(f"{prefix}  {i}.\n")
                        self._export_nested_dict(f, item, indent + 2)
                else:
                    # Simple list
                    f.write(f"{prefix}{key}: {', '.join(map(str, value))}\n")
            else:
                f.write(f"{prefix}{key}: {value}\n")
