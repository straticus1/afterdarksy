"""Reverse geocoding: convert GPS coordinates to addresses"""

import json
import urllib.parse
from typing import Any, Dict, Optional

from ..utils.helpers import RateLimiter, fetch_url_text
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class Geocoder:
    """Reverse geocode GPS coordinates to human-readable addresses"""

    def __init__(self):
        # Be respectful to free services
        self.rate_limiter = RateLimiter(1.0)

    def reverse_geocode(
        self,
        lat: float,
        lon: float,
        provider: str = 'nominatim'
    ) -> Dict[str, Any]:
        """
        Reverse geocode coordinates to address

        Providers:
        - nominatim: OpenStreetMap Nominatim (free, open)
        - photon: Photon geocoder (free, open)
        """

        audit.log('reverse_geocode', lat=round(lat, 4), lon=round(lon, 4))
        logger.info(f"Reverse geocoding: {lat}, {lon}")

        if provider == 'nominatim':
            return self._nominatim_reverse(lat, lon)
        elif provider == 'photon':
            return self._photon_reverse(lat, lon)
        else:
            return {"error": f"Unknown provider: {provider}"}

    def _nominatim_reverse(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Use OpenStreetMap Nominatim for reverse geocoding
        Free, open, requires attribution
        """

        url = "https://nominatim.openstreetmap.org/reverse"
        params = {
            'lat': lat,
            'lon': lon,
            'format': 'json',
            'addressdetails': 1,
            'zoom': 18,  # Max detail
        }

        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        try:
            self.rate_limiter.wait()

            data = fetch_url_text(
                full_url,
                timeout=15,
                user_agent="osinttool-enhanced/0.2 (https://github.com/yourusername/osinttool)"
            )

            result = json.loads(data)

            address = result.get('address', {})

            return {
                "provider": "nominatim",
                "lat": lat,
                "lon": lon,
                "display_name": result.get('display_name'),
                "address": {
                    "house_number": address.get('house_number'),
                    "road": address.get('road'),
                    "suburb": address.get('suburb'),
                    "city": address.get('city') or address.get('town') or address.get('village'),
                    "county": address.get('county'),
                    "state": address.get('state'),
                    "postcode": address.get('postcode'),
                    "country": address.get('country'),
                    "country_code": address.get('country_code'),
                },
                "type": result.get('type'),
                "importance": result.get('importance'),
                "osm_id": result.get('osm_id'),
                "osm_type": result.get('osm_type'),
            }

        except Exception as e:
            logger.error(f"Nominatim reverse geocoding error: {e}")
            return {
                "provider": "nominatim",
                "lat": lat,
                "lon": lon,
                "error": str(e),
            }

    def _photon_reverse(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Use Photon geocoder for reverse geocoding
        Free, open-source, based on OpenStreetMap
        """

        url = "https://photon.komoot.io/reverse"
        params = {
            'lat': lat,
            'lon': lon,
        }

        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        try:
            self.rate_limiter.wait()

            data = fetch_url_text(full_url, timeout=15)
            result = json.loads(data)

            features = result.get('features', [])
            if not features:
                return {
                    "provider": "photon",
                    "lat": lat,
                    "lon": lon,
                    "error": "No results found",
                }

            # Get first (most relevant) result
            feature = features[0]
            properties = feature.get('properties', {})

            return {
                "provider": "photon",
                "lat": lat,
                "lon": lon,
                "name": properties.get('name'),
                "country": properties.get('country'),
                "state": properties.get('state'),
                "city": properties.get('city'),
                "street": properties.get('street'),
                "housenumber": properties.get('housenumber'),
                "postcode": properties.get('postcode'),
                "type": properties.get('type'),
            }

        except Exception as e:
            logger.error(f"Photon reverse geocoding error: {e}")
            return {
                "provider": "photon",
                "lat": lat,
                "lon": lon,
                "error": str(e),
            }

    def geocode_forward(self, address: str, provider: str = 'nominatim') -> Optional[Dict[str, Any]]:
        """
        Forward geocode: address to coordinates
        """

        if provider == 'nominatim':
            return self._nominatim_forward(address)
        else:
            return {"error": f"Unknown provider: {provider}"}

    def _nominatim_forward(self, address: str) -> Dict[str, Any]:
        """Forward geocode using Nominatim"""

        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'addressdetails': 1,
            'limit': 1,
        }

        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        try:
            self.rate_limiter.wait()

            data = fetch_url_text(
                full_url,
                timeout=15,
                user_agent="osinttool-enhanced/0.2"
            )

            results = json.loads(data)

            if not results:
                return {
                    "provider": "nominatim",
                    "address": address,
                    "error": "No results found",
                }

            result = results[0]

            return {
                "provider": "nominatim",
                "address": address,
                "lat": float(result.get('lat')),
                "lon": float(result.get('lon')),
                "display_name": result.get('display_name'),
                "importance": result.get('importance'),
            }

        except Exception as e:
            logger.error(f"Forward geocoding error: {e}")
            return {
                "provider": "nominatim",
                "address": address,
                "error": str(e),
            }

    def get_map_url(self, lat: float, lon: float, zoom: int = 15) -> Dict[str, str]:
        """Generate map URLs for coordinates"""

        return {
            "google_maps": f"https://www.google.com/maps?q={lat},{lon}&z={zoom}",
            "openstreetmap": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}&zoom={zoom}",
            "bing_maps": f"https://www.bing.com/maps?cp={lat}~{lon}&lvl={zoom}",
            "apple_maps": f"https://maps.apple.com/?ll={lat},{lon}&z={zoom}",
        }

    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two coordinates in kilometers
        Using Haversine formula
        """

        from math import radians, sin, cos, sqrt, atan2

        R = 6371  # Earth's radius in kilometers

        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        dLat = radians(lat2 - lat1)
        dLon = radians(lon2 - lon1)

        a = sin(dLat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dLon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        distance = R * c

        return round(distance, 2)
