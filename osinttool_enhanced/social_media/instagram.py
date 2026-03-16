"""Enhanced Instagram profile scraping"""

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


class InstagramScraper:
    """Scrape public Instagram profile data"""

    def __init__(self):
        self.rate_limiter = RateLimiter(config.get_rate_limit('instagram'))

    def scrape_profile(self, username: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """Scrape Instagram profile data"""

        url = f"https://www.instagram.com/{username}/"

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        # Rate limiting
        self.rate_limiter.wait()

        # Audit logging
        audit.log('instagram_scrape', username=username)

        logger.info(f"Scraping Instagram profile: {username}")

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
                html = resp.read().decode('utf-8')

            result = {
                "platform": "instagram",
                "username": username,
                "url": url,
            }

            # Try to extract JSON-LD structured data
            json_ld = self._extract_json_ld(html)
            if json_ld:
                result.update(self._parse_json_ld(json_ld))

            # Try to extract shared data
            shared_data = self._extract_shared_data(html)
            if shared_data:
                result.update(self._parse_shared_data(shared_data))

            # Fallback: BeautifulSoup parsing
            if BeautifulSoup and not json_ld and not shared_data:
                result.update(self._parse_with_bs4(html))

            # Extract OpenGraph metadata
            og_data = self._extract_opengraph(html)
            if og_data:
                result['opengraph'] = og_data

            logger.info(f"Successfully scraped Instagram profile: {username}")
            return result

        except urllib.error.HTTPError as e:
            logger.warning(f"HTTP error scraping {username}: {e.code}")
            return {
                "platform": "instagram",
                "username": username,
                "url": url,
                "error": f"HTTP {e.code}",
                "exists": False if e.code == 404 else None,
            }

        except Exception as e:
            logger.error(f"Error scraping Instagram {username}: {e}")
            return {
                "platform": "instagram",
                "username": username,
                "url": url,
                "error": str(e),
            }

    def _extract_json_ld(self, html: str) -> Optional[Dict[str, Any]]:
        """Extract JSON-LD structured data"""
        match = re.search(
            r'<script type="application/ld\+json">(.+?)</script>',
            html,
            re.DOTALL
        )

        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        return None

    def _parse_json_ld(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse JSON-LD data"""
        parsed = {}

        if 'name' in data:
            parsed['name'] = data['name']

        if 'description' in data:
            parsed['bio'] = data['description']

        if 'image' in data:
            parsed['profile_pic_url'] = data['image']

        if 'interactionStatistic' in data:
            for stat in data['interactionStatistic']:
                interaction_type = stat.get('@type') or stat.get('interactionType', '')
                user_count = stat.get('userInteractionCount')

                if 'FollowAction' in str(interaction_type):
                    parsed['followers'] = user_count
                elif 'LikeAction' in str(interaction_type):
                    parsed['likes'] = user_count

        return parsed

    def _extract_shared_data(self, html: str) -> Optional[Dict[str, Any]]:
        """Extract window._sharedData"""
        match = re.search(
            r'window\._sharedData\s*=\s*({.+?});</script>',
            html,
            re.DOTALL
        )

        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        return None

    def _parse_shared_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse shared data structure"""
        parsed = {}

        try:
            # Navigate the nested structure
            entry_data = data.get('entry_data', {})
            profile_page = entry_data.get('ProfilePage', [{}])[0]
            graphql = profile_page.get('graphql', {})
            user = graphql.get('user', {})

            if user:
                parsed['user_id'] = user.get('id')
                parsed['full_name'] = user.get('full_name')
                parsed['bio'] = user.get('biography')
                parsed['followers'] = user.get('edge_followed_by', {}).get('count')
                parsed['following'] = user.get('edge_follow', {}).get('count')
                parsed['posts'] = user.get('edge_owner_to_timeline_media', {}).get('count')
                parsed['profile_pic_url'] = user.get('profile_pic_url_hd') or user.get('profile_pic_url')
                parsed['is_verified'] = user.get('is_verified')
                parsed['is_private'] = user.get('is_private')
                parsed['external_url'] = user.get('external_url')

        except Exception as e:
            logger.debug(f"Error parsing shared data: {e}")

        return parsed

    def _parse_with_bs4(self, html: str) -> Dict[str, Any]:
        """Fallback parsing with BeautifulSoup"""
        if BeautifulSoup is None:
            return {}

        try:
            soup = BeautifulSoup(html, 'html.parser')
            parsed = {}

            # Try to find meta tags
            og_title = soup.find('meta', property='og:title')
            if og_title:
                content = og_title.get('content', '')
                # Format: "Name (@username) • Instagram photos and videos"
                if '(@' in content:
                    name = content.split('(@')[0].strip()
                    parsed['full_name'] = name

            og_description = soup.find('meta', property='og:description')
            if og_description:
                content = og_description.get('content', '')
                # Try to extract follower count from description
                match = re.search(r'([\d,]+)\s+Followers', content)
                if match:
                    followers_str = match.group(1).replace(',', '')
                    parsed['followers'] = int(followers_str)

            return parsed

        except Exception as e:
            logger.debug(f"Error in BeautifulSoup parsing: {e}")
            return {}

    def _extract_opengraph(self, html: str) -> Dict[str, str]:
        """Extract OpenGraph metadata"""
        og_data = {}

        og_pattern = r'<meta\s+property="(og:[^"]+)"\s+content="([^"]*)"'

        for match in re.finditer(og_pattern, html):
            key = match.group(1)
            value = match.group(2)
            og_data[key] = value

        return og_data

    def scrape_multiple(self, usernames: list[str]) -> Dict[str, Dict[str, Any]]:
        """Scrape multiple Instagram profiles"""
        results = {}

        for username in usernames:
            results[username] = self.scrape_profile(username)

        return results
