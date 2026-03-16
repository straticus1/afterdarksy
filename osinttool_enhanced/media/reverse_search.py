"""Reverse image search across multiple engines"""

import base64
import urllib.parse
from typing import Any, Dict, List, Optional

from ..utils.config import config
from ..utils.helpers import RateLimiter, fetch_url, sha256_file
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class ReverseImageSearch:
    """Reverse image search using multiple engines"""

    def __init__(self):
        self.rate_limiter = RateLimiter(2.0)

    def search(self, image_path: str) -> Dict[str, Any]:
        """
        Perform reverse image search
        Returns URLs for manual verification (automated scraping not reliable)
        """

        audit.log('reverse_image_search', image=image_path)
        logger.info(f"Generating reverse image search URLs for: {image_path}")

        result = {
            "image": image_path,
            "image_hash": sha256_file(image_path),
            "search_urls": {},
        }

        # Generate search URLs for manual use
        result["search_urls"]["google"] = self._google_reverse_url(image_path)
        result["search_urls"]["yandex"] = self._yandex_reverse_url(image_path)
        result["search_urls"]["tineye"] = "https://tineye.com/"
        result["search_urls"]["bing"] = "https://www.bing.com/visualsearch"

        # Note about automated scraping
        result["note"] = (
            "Automated reverse image search is restricted by most services. "
            "Use the provided URLs for manual verification."
        )

        return result

    def _google_reverse_url(self, image_path: str) -> str:
        """Generate Google Images reverse search URL"""
        # Google Images reverse search requires uploading or URL
        # For now, return the base URL
        return "https://images.google.com/searchbyimage"

    def _yandex_reverse_url(self, image_path: str) -> str:
        """Generate Yandex Images reverse search URL"""
        # Yandex also requires upload
        return "https://yandex.com/images/"

    def search_by_url(self, image_url: str) -> Dict[str, Any]:
        """Generate reverse search URLs for an image URL"""

        audit.log('reverse_image_search_url', url=image_url)
        logger.info(f"Generating reverse image search URLs for URL: {image_url}")

        result = {
            "image_url": image_url,
            "search_urls": {},
        }

        # Google Images by URL
        encoded_url = urllib.parse.quote(image_url, safe='')
        result["search_urls"]["google"] = (
            f"https://www.google.com/searchbyimage?image_url={encoded_url}"
        )

        # Yandex by URL
        result["search_urls"]["yandex"] = (
            f"https://yandex.com/images/search?rpt=imageview&url={encoded_url}"
        )

        # TinEye (requires manual paste)
        result["search_urls"]["tineye"] = "https://tineye.com/"

        # Bing Visual Search
        result["search_urls"]["bing"] = (
            f"https://www.bing.com/images/search?view=detailv2&iss=sbi&form=SBIVSP&sbisrc=UrlPaste&q=imgurl:{encoded_url}"
        )

        return result

    def pimeyes_search_url(self, image_path: Optional[str] = None) -> str:
        """
        Return PimEyes URL (face search - requires explicit consent)

        WARNING: PimEyes is a face recognition service. Use only with explicit consent
        and for legitimate purposes (missing persons, etc.)
        """

        if not config.get('privacy.require_consent_for_faces', True):
            logger.warning("Face recognition search requested")
            audit.log('face_search_attempt', consent_required=True)

        return "https://pimeyes.com/en"

    def google_custom_search(
        self,
        query: str,
        search_type: str = 'image'
    ) -> Optional[Dict[str, Any]]:
        """
        Use Google Custom Search API for image search
        Requires API key and Custom Search Engine ID
        """

        api_key = config.get_api_key('google_custom_search')
        cse_id = config.get_api_key('google_custom_search_cx')

        if not api_key or not cse_id:
            return {
                "error": "Google Custom Search API key not configured",
                "note": "Set GOOGLE_CSE_KEY and GOOGLE_CSE_CX environment variables"
            }

        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            'key': api_key,
            'cx': cse_id,
            'q': query,
            'searchType': search_type,
            'num': 10,
        }

        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"

        try:
            self.rate_limiter.wait()

            data = fetch_url(full_url, timeout=15)
            import json
            results = json.loads(data)

            return {
                "query": query,
                "total_results": results.get('searchInformation', {}).get('totalResults'),
                "items": [
                    {
                        "title": item.get('title'),
                        "link": item.get('link'),
                        "snippet": item.get('snippet'),
                        "image": item.get('image', {}) if 'image' in item else None,
                    }
                    for item in results.get('items', [])
                ]
            }

        except Exception as e:
            logger.error(f"Google Custom Search error: {e}")
            return {"error": str(e)}

    def similar_image_search(
        self,
        image_path: str,
        search_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Find similar images online
        Combines reverse search URLs with optional text query
        """

        result = self.search(image_path)

        if search_query:
            # Add text-based image search
            result["text_search"] = {
                "query": search_query,
                "google": f"https://www.google.com/search?q={urllib.parse.quote(search_query)}&tbm=isch",
                "bing": f"https://www.bing.com/images/search?q={urllib.parse.quote(search_query)}",
            }

        return result
