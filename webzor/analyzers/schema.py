"""
Schema.org markup detector for Webzor.

Detect and analyze structured data (Schema.org) in various formats:
JSON-LD, Microdata, and RDFa.
"""

import logging
import json
import re
from typing import Dict, List, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class SchemaDetector:
    """Detect and analyze Schema.org structured data."""

    def __init__(self):
        """Initialize the schema detector."""
        pass

    def detect(self, soup: BeautifulSoup) -> Dict[str, any]:
        """
        Detect all types of Schema.org markup.

        Args:
            soup: BeautifulSoup object of the page.

        Returns:
            Dictionary containing detected schemas.
        """
        result = {
            'has_schema': False,
            'json_ld': [],
            'microdata': [],
            'rdfa': [],
            'total_schemas': 0,
            'types': []
        }

        # Detect JSON-LD
        json_ld_schemas = self._detect_json_ld(soup)
        if json_ld_schemas:
            result['json_ld'] = json_ld_schemas
            result['has_schema'] = True

        # Detect Microdata
        microdata_schemas = self._detect_microdata(soup)
        if microdata_schemas:
            result['microdata'] = microdata_schemas
            result['has_schema'] = True

        # Detect RDFa
        rdfa_schemas = self._detect_rdfa(soup)
        if rdfa_schemas:
            result['rdfa'] = rdfa_schemas
            result['has_schema'] = True

        # Calculate totals
        result['total_schemas'] = (len(result['json_ld']) + 
                                   len(result['microdata']) + 
                                   len(result['rdfa']))

        # Extract unique schema types
        all_types = []
        for schema in result['json_ld']:
            if 'type' in schema:
                all_types.append(schema['type'])
        for schema in result['microdata']:
            if 'type' in schema:
                all_types.append(schema['type'])
        for schema in result['rdfa']:
            if 'type' in schema:
                all_types.append(schema['type'])
        
        result['types'] = list(set(all_types))

        logger.info(f"Detected {result['total_schemas']} schemas: "
                   f"{len(result['json_ld'])} JSON-LD, "
                   f"{len(result['microdata'])} Microdata, "
                   f"{len(result['rdfa'])} RDFa")

        return result

    def _detect_json_ld(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Detect JSON-LD structured data.

        Args:
            soup: BeautifulSoup object.

        Returns:
            List of JSON-LD schemas.
        """
        schemas = []
        
        # Find all script tags with type="application/ld+json"
        json_ld_scripts = soup.find_all('script', type='application/ld+json')

        for script in json_ld_scripts:
            try:
                # Parse JSON content
                json_content = json.loads(script.string)
                
                # Handle @graph arrays
                if isinstance(json_content, dict) and '@graph' in json_content:
                    for item in json_content['@graph']:
                        schema_info = self._extract_json_ld_info(item)
                        if schema_info:
                            schemas.append(schema_info)
                elif isinstance(json_content, list):
                    for item in json_content:
                        schema_info = self._extract_json_ld_info(item)
                        if schema_info:
                            schemas.append(schema_info)
                else:
                    schema_info = self._extract_json_ld_info(json_content)
                    if schema_info:
                        schemas.append(schema_info)

            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON-LD: {e}")
                continue
            except Exception as e:
                logger.warning(f"Error parsing JSON-LD: {e}")
                continue

        return schemas

    def _extract_json_ld_info(self, data: Dict) -> Optional[Dict]:
        """Extract information from JSON-LD object."""
        if not isinstance(data, dict):
            return None

        schema_type = data.get('@type', 'Unknown')
        
        # Extract common properties
        info = {
            'format': 'JSON-LD',
            'type': schema_type,
            'properties': {}
        }

        # Common properties to extract
        common_props = ['name', 'description', 'url', 'image', 'author', 
                       'datePublished', 'dateModified', 'headline']

        for prop in common_props:
            if prop in data:
                info['properties'][prop] = data[prop]

        # Count total properties
        info['property_count'] = len([k for k in data.keys() if not k.startswith('@')])

        return info

    def _detect_microdata(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Detect Microdata structured data.

        Args:
            soup: BeautifulSoup object.

        Returns:
            List of Microdata schemas.
        """
        schemas = []
        
        # Find all elements with itemscope
        items = soup.find_all(attrs={'itemscope': True})

        for item in items:
            itemtype = item.get('itemtype', '')
            
            if not itemtype:
                continue

            # Extract schema type from URL
            schema_type = itemtype.split('/')[-1] if '/' in itemtype else itemtype

            # Extract properties
            properties = {}
            prop_elements = item.find_all(attrs={'itemprop': True})
            
            for prop_elem in prop_elements:
                prop_name = prop_elem.get('itemprop')
                
                # Get property value
                if prop_elem.get('content'):
                    prop_value = prop_elem.get('content')
                elif prop_elem.get('href'):
                    prop_value = prop_elem.get('href')
                elif prop_elem.get('src'):
                    prop_value = prop_elem.get('src')
                else:
                    prop_value = prop_elem.get_text().strip()
                
                properties[prop_name] = prop_value

            schema_info = {
                'format': 'Microdata',
                'type': schema_type,
                'itemtype': itemtype,
                'properties': properties,
                'property_count': len(properties)
            }

            schemas.append(schema_info)

        return schemas

    def _detect_rdfa(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Detect RDFa structured data.

        Args:
            soup: BeautifulSoup object.

        Returns:
            List of RDFa schemas.
        """
        schemas = []
        
        # Find all elements with typeof attribute (RDFa)
        items = soup.find_all(attrs={'typeof': True})

        for item in items:
            typeof = item.get('typeof', '')
            
            if not typeof:
                continue

            # Extract schema type
            schema_type = typeof.split('/')[-1] if '/' in typeof else typeof

            # Extract properties
            properties = {}
            
            # RDFa uses 'property' attribute
            prop_elements = item.find_all(attrs={'property': True})
            
            for prop_elem in prop_elements:
                prop_name = prop_elem.get('property')
                
                # Get property value
                if prop_elem.get('content'):
                    prop_value = prop_elem.get('content')
                elif prop_elem.get('href'):
                    prop_value = prop_elem.get('href')
                elif prop_elem.get('src'):
                    prop_value = prop_elem.get('src')
                else:
                    prop_value = prop_elem.get_text().strip()
                
                properties[prop_name] = prop_value

            schema_info = {
                'format': 'RDFa',
                'type': schema_type,
                'typeof': typeof,
                'properties': properties,
                'property_count': len(properties)
            }

            schemas.append(schema_info)

        return schemas

    def validate_schema(self, schema_data: Dict) -> Dict[str, any]:
        """
        Basic validation of schema structure.

        Args:
            schema_data: Schema data to validate.

        Returns:
            Validation results.
        """
        issues = []
        warnings = []

        # Check if type is specified
        if not schema_data.get('type') or schema_data['type'] == 'Unknown':
            issues.append('Schema type not specified')

        # Check if there are properties
        property_count = schema_data.get('property_count', 0)
        if property_count == 0:
            warnings.append('No properties found in schema')
        elif property_count < 3:
            warnings.append('Very few properties (< 3) in schema')

        # Check for required properties based on type
        schema_type = schema_data.get('type', '')
        required_props = self._get_required_properties(schema_type)
        
        if required_props:
            properties = schema_data.get('properties', {})
            missing_props = [prop for prop in required_props if prop not in properties]
            
            if missing_props:
                warnings.append(f'Missing recommended properties: {", ".join(missing_props)}')

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings
        }

    def _get_required_properties(self, schema_type: str) -> List[str]:
        """Get required/recommended properties for schema type."""
        # Common required properties for popular schema types
        required_map = {
            'Article': ['headline', 'author', 'datePublished'],
            'BlogPosting': ['headline', 'author', 'datePublished'],
            'NewsArticle': ['headline', 'author', 'datePublished'],
            'Person': ['name'],
            'Organization': ['name', 'url'],
            'Product': ['name', 'image', 'description'],
            'Recipe': ['name', 'image', 'author'],
            'Event': ['name', 'startDate', 'location'],
            'LocalBusiness': ['name', 'address', 'telephone'],
            'WebSite': ['name', 'url'],
            'BreadcrumbList': ['itemListElement'],
        }

        return required_map.get(schema_type, [])

    def get_schema_summary(self, detection_result: Dict) -> str:
        """
        Generate human-readable summary of detected schemas.

        Args:
            detection_result: Result from detect() method.

        Returns:
            Summary string.
        """
        if not detection_result['has_schema']:
            return "No Schema.org markup detected"

        summary_parts = []
        
        total = detection_result['total_schemas']
        summary_parts.append(f"Found {total} schema(s)")

        if detection_result['json_ld']:
            summary_parts.append(f"{len(detection_result['json_ld'])} JSON-LD")
        
        if detection_result['microdata']:
            summary_parts.append(f"{len(detection_result['microdata'])} Microdata")
        
        if detection_result['rdfa']:
            summary_parts.append(f"{len(detection_result['rdfa'])} RDFa")

        if detection_result['types']:
            types_str = ', '.join(detection_result['types'][:5])
            if len(detection_result['types']) > 5:
                types_str += f" and {len(detection_result['types']) - 5} more"
            summary_parts.append(f"Types: {types_str}")

        return " | ".join(summary_parts)
