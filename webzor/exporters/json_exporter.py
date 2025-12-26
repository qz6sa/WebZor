"""
JSON exporter for Webzor results.

This module exports extracted data to JSON format.
"""

import json
from typing import Dict, Any
from pathlib import Path
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class JSONExporter:
    """Export data to JSON format."""

    def export(self, data: Dict[str, Any], output_path: str, indent: int = 2) -> bool:
        """
        Export data to JSON file.

        Args:
            data: Data dictionary to export.
            output_path: Path to output JSON file.
            indent: JSON indentation level.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Ensure directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            # Add metadata
            export_data = {
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'tool': 'Webzor',
                    'version': '1.0.0'
                },
                'results': data
            }

            # Write to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=indent, ensure_ascii=False)

            logger.info(f"Successfully exported to JSON: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")
            return False

    def export_string(self, data: Dict[str, Any], indent: int = 2) -> str:
        """
        Export data to JSON string.

        Args:
            data: Data dictionary to export.
            indent: JSON indentation level.

        Returns:
            JSON string.
        """
        try:
            return json.dumps(data, indent=indent, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error converting to JSON string: {e}")
            return "{}"
