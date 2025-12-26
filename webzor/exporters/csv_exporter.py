"""
CSV exporter for Webzor results.

This module exports extracted data to CSV format.
"""

import csv
from typing import Dict, Any, List
from pathlib import Path
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class CSVExporter:
    """Export data to CSV format."""

    def export(self, data: Dict[str, Any], output_path: str) -> bool:
        """
        Export data to CSV file.

        Args:
            data: Data dictionary to export.
            output_path: Path to output CSV file.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Ensure directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # Write metadata
                writer.writerow(['Webzor Export'])
                writer.writerow(['Exported:', datetime.now().isoformat()])
                
                # Handle results structure (for v1.4.0 commands)
                if 'results' in data:
                    results = data['results']
                    writer.writerow(['Tool:', data.get('metadata', {}).get('tool', 'Webzor')])
                    writer.writerow(['Version:', data.get('metadata', {}).get('version', 'N/A')])
                    writer.writerow([])
                    
                    # Flatten and export all key-value pairs
                    self._export_nested_dict(writer, results)
                else:
                    # Legacy format
                    writer.writerow(['URL:', data.get('url', 'N/A')])
                    writer.writerow([])

                    # Export links
                    if 'links' in data and data['links']:
                        writer.writerow(['Links'])
                        writer.writerow(['Type', 'URL'])
                        
                        links_data = data['links']
                        if isinstance(links_data, dict):
                            for link in links_data.get('internal', []):
                                writer.writerow(['Internal', link])
                            for link in links_data.get('external', []):
                                writer.writerow(['External', link])
                        
                        writer.writerow([])

                    # Export emails
                    if 'emails' in data and data['emails']:
                        writer.writerow(['Email Addresses'])
                        writer.writerow(['Email'])
                        
                        for email in data['emails']:
                            writer.writerow([email])
                        
                        writer.writerow([])

                    # Export phone numbers
                    if 'phones' in data and data['phones']:
                        writer.writerow(['Phone Numbers'])
                        writer.writerow(['Raw', 'Formatted', 'Country Code', 'National'])
                        
                        for phone in data['phones']:
                            writer.writerow([
                                phone.get('raw', ''),
                                phone.get('formatted', ''),
                                phone.get('country_code', ''),
                                phone.get('national', '')
                            ])

            logger.info(f"Successfully exported to CSV: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False

    def _export_nested_dict(self, writer: csv.writer, data: Dict[str, Any], prefix: str = "") -> None:
        """Helper to export nested dictionaries to CSV."""
        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, dict):
                writer.writerow([f"[{full_key.upper()}]"])
                self._export_nested_dict(writer, value, full_key)
                writer.writerow([])
            elif isinstance(value, list):
                if value and isinstance(value[0], dict):
                    # List of dictionaries - export as table
                    writer.writerow([f"[{full_key.upper()}]"])
                    if value:
                        headers = list(value[0].keys())
                        writer.writerow(headers)
                        for item in value:
                            writer.writerow([str(item.get(h, '')) for h in headers])
                else:
                    # Simple list
                    writer.writerow([full_key, ', '.join(map(str, value))])
            else:
                writer.writerow([full_key, str(value)])

    def export_links_only(self, links: List[str], output_path: str) -> bool:
        """
        Export only links to CSV file.

        Args:
            links: List of links.
            output_path: Path to output CSV file.

        Returns:
            True if successful, False otherwise.
        """
        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['URL'])
                
                for link in links:
                    writer.writerow([link])

            logger.info(f"Successfully exported links to CSV: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting links to CSV: {e}")
            return False
