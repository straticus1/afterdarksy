"""Enhanced Facebook profile scraping"""

import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

from ..utils.config import config
from ..utils.helpers import RateLimiter
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class FacebookScraper:
    """Scrape public Facebook profile data (limited due to Facebook's restrictions)"""

    def __init__(self):
        self.rate_limiter = RateLimiter(config.get_rate_limit('facebook'))

    def scrape_profile(self, username: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Scrape Facebook profile data
        Note: Facebook heavily restricts scraping. This only works for public pages.
        """

        url = f"https://www.facebook.com/{username}"

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        # Rate limiting
        self.rate_limiter.wait()

        # Audit logging
        audit.log('facebook_scrape', username=username)

        logger.info(f"Scraping Facebook profile: {username}")

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                html = resp.read().decode('utf-8', errors='ignore')

            result = {
                "platform": "facebook",
                "username": username,
                "url": url,
                "exists": True,
            }

            # Extract OpenGraph data (most reliable for Facebook)
            og_data = self._extract_opengraph(html)
            if og_data:
                result['opengraph'] = og_data
                result['title'] = og_data.get('og:title')
                result['description'] = og_data.get('og:description')
                result['image'] = og_data.get('og:image')
                result['type'] = og_data.get('og:type')

            # Try to extract structured data
            json_ld = self._extract_json_ld(html)
            if json_ld:
                result['structured_data'] = json_ld

            # Check if it's a page vs profile
            if 'og:type' in og_data:
                result['is_page'] = og_data['og:type'] in ('website', 'article', 'business.business')

            # Try to extract page likes (for public pages)
            likes = self._extract_likes(html)
            if likes:
                result['likes'] = likes

            logger.info(f"Successfully scraped Facebook profile: {username}")
            return result

        except urllib.error.HTTPError as e:
            logger.warning(f"HTTP error scraping {username}: {e.code}")
            return {
                "platform": "facebook",
                "username": username,
                "url": url,
                "error": f"HTTP {e.code}",
                "exists": False if e.code == 404 else None,
            }

        except Exception as e:
            logger.error(f"Error scraping Facebook {username}: {e}")
            return {
                "platform": "facebook",
                "username": username,
                "url": url,
                "error": str(e),
            }

    def _extract_opengraph(self, html: str) -> Dict[str, str]:
        """Extract OpenGraph metadata"""
        og_data = {}

        og_pattern = r'<meta\s+property="(og:[^"]+)"\s+content="([^"]*)"'

        for match in re.finditer(og_pattern, html):
            key = match.group(1)
            value = match.group(2)
            og_data[key] = value

        return og_data

    def _extract_json_ld(self, html: str) -> Optional[Dict[str, Any]]:
        """Extract JSON-LD structured data"""
        matches = re.finditer(
            r'<script type="application/ld\+json">(.+?)</script>',
            html,
            re.DOTALL
        )

        json_ld_data = []

        for match in matches:
            try:
                data = json.loads(match.group(1))
                json_ld_data.append(data)
            except json.JSONDecodeError:
                pass

        return json_ld_data if json_ld_data else None

    def _extract_likes(self, html: str) -> Optional[int]:
        """Try to extract page likes count"""
        # Facebook often shows likes in various formats
        patterns = [
            r'([\d,]+)\s+(?:people )?like this',
            r'"likeCount":\s*(\d+)',
            r'"followerCount":\s*(\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                likes_str = match.group(1).replace(',', '')
                try:
                    return int(likes_str)
                except ValueError:
                    pass

        return None

    def scrape_page_info(self, page_id: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Scrape Facebook page by ID (more reliable than username)
        """
        url = f"https://www.facebook.com/{page_id}"
        return self.scrape_profile(page_id, timeout)

    def scrape_multiple(self, usernames: list[str]) -> Dict[str, Dict[str, Any]]:
        """Scrape multiple Facebook profiles"""
        results = {}

        for username in usernames:
            results[username] = self.scrape_profile(username)

        return results
