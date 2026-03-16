"""Enhanced Twitter/X profile scraping"""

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


class TwitterScraper:
    """Scrape public Twitter/X profile data"""

    def __init__(self):
        self.rate_limiter = RateLimiter(config.get_rate_limit('twitter'))

    def scrape_profile(self, username: str, use_x_domain: bool = True, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Scrape Twitter/X profile data
        Note: Twitter heavily restricts unauthenticated scraping after Elon's acquisition
        """

        domain = "x.com" if use_x_domain else "twitter.com"
        url = f"https://{domain}/{username}"

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        # Rate limiting
        self.rate_limiter.wait()

        # Audit logging
        audit.log('twitter_scrape', username=username)

        logger.info(f"Scraping Twitter profile: {username}")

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
                "platform": "twitter",
                "username": username,
                "url": url,
                "exists": True,
            }

            # Extract OpenGraph data
            og_data = self._extract_opengraph(html)
            if og_data:
                result['opengraph'] = og_data
                result['title'] = og_data.get('og:title')
                result['description'] = og_data.get('og:description')
                result['image'] = og_data.get('og:image')

                # Parse title for name
                title = og_data.get('og:title', '')
                if '(@' in title:
                    name = title.split('(@')[0].strip()
                    result['name'] = name

            # Try to extract Twitter Card metadata
            twitter_card = self._extract_twitter_card(html)
            if twitter_card:
                result['twitter_card'] = twitter_card

            # Try to parse initial state data (if available)
            initial_state = self._extract_initial_state(html)
            if initial_state:
                user_data = self._parse_initial_state(initial_state, username)
                if user_data:
                    result.update(user_data)

            logger.info(f"Successfully scraped Twitter profile: {username}")
            return result

        except urllib.error.HTTPError as e:
            logger.warning(f"HTTP error scraping {username}: {e.code}")
            return {
                "platform": "twitter",
                "username": username,
                "url": url,
                "error": f"HTTP {e.code}",
                "exists": False if e.code == 404 else None,
            }

        except Exception as e:
            logger.error(f"Error scraping Twitter {username}: {e}")
            return {
                "platform": "twitter",
                "username": username,
                "url": url,
                "error": str(e),
            }

    def _extract_opengraph(self, html: str) -> Dict[str, str]:
        """Extract OpenGraph metadata"""
        og_data = {}

        og_pattern = r'<meta\s+(?:property|name)="(og:[^"]+)"\s+content="([^"]*)"'

        for match in re.finditer(og_pattern, html):
            key = match.group(1)
            value = match.group(2)
            og_data[key] = value

        return og_data

    def _extract_twitter_card(self, html: str) -> Dict[str, str]:
        """Extract Twitter Card metadata"""
        card_data = {}

        card_pattern = r'<meta\s+(?:property|name)="(twitter:[^"]+)"\s+content="([^"]*)"'

        for match in re.finditer(card_pattern, html):
            key = match.group(1)
            value = match.group(2)
            card_data[key] = value

        return card_data

    def _extract_initial_state(self, html: str) -> Optional[Dict[str, Any]]:
        """Extract initial state data (if available)"""
        # Twitter/X embeds data in <script id="__NEXT_DATA__">
        match = re.search(
            r'<script id="__NEXT_DATA__"[^>]*>(.+?)</script>',
            html,
            re.DOTALL
        )

        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        return None

    def _parse_initial_state(self, state: Dict[str, Any], username: str) -> Optional[Dict[str, Any]]:
        """Parse initial state to extract user data"""
        try:
            # Navigate the complex nested structure
            props = state.get('props', {})
            page_props = props.get('pageProps', {})

            # Look for user data in various locations
            user_data = None

            if 'user' in page_props:
                user_data = page_props['user']
            elif 'initialState' in page_props:
                initial_state = page_props['initialState']
                users = initial_state.get('users', {})
                # Find user by username
                for user_id, user in users.items():
                    if user.get('screen_name', '').lower() == username.lower():
                        user_data = user
                        break

            if user_data:
                return {
                    'user_id': user_data.get('id_str'),
                    'name': user_data.get('name'),
                    'bio': user_data.get('description'),
                    'location': user_data.get('location'),
                    'created_at': user_data.get('created_at'),
                    'followers': user_data.get('followers_count'),
                    'following': user_data.get('friends_count'),
                    'tweets': user_data.get('statuses_count'),
                    'verified': user_data.get('verified'),
                    'profile_image': user_data.get('profile_image_url_https'),
                    'banner_image': user_data.get('profile_banner_url'),
                }

        except Exception as e:
            logger.debug(f"Error parsing initial state: {e}")

        return None

    def scrape_with_nitter(self, username: str, nitter_instance: str = "nitter.net") -> Dict[str, Any]:
        """
        Scrape using Nitter (alternative Twitter frontend)
        More reliable but requires a working Nitter instance
        """
        url = f"https://{nitter_instance}/{username}"

        self.rate_limiter.wait()

        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode('utf-8')

            if BeautifulSoup is None:
                return {"error": "BeautifulSoup required for Nitter parsing"}

            soup = BeautifulSoup(html, 'html.parser')

            result = {
                "platform": "twitter",
                "username": username,
                "url": f"https://twitter.com/{username}",
                "source": "nitter",
            }

            # Parse Nitter HTML structure
            profile_card = soup.find('div', class_='profile-card')
            if profile_card:
                name_elem = profile_card.find('a', class_='profile-card-fullname')
                if name_elem:
                    result['name'] = name_elem.text.strip()

                bio_elem = profile_card.find('p', class_='profile-bio')
                if bio_elem:
                    result['bio'] = bio_elem.text.strip()

                # Stats
                stats = profile_card.find_all('span', class_='profile-stat-num')
                if len(stats) >= 3:
                    result['tweets'] = stats[0].text.strip()
                    result['following'] = stats[1].text.strip()
                    result['followers'] = stats[2].text.strip()

            return result

        except Exception as e:
            return {
                "platform": "twitter",
                "username": username,
                "error": f"Nitter error: {e}",
            }

    def scrape_multiple(self, usernames: list[str]) -> Dict[str, Dict[str, Any]]:
        """Scrape multiple Twitter profiles"""
        results = {}

        for username in usernames:
            results[username] = self.scrape_profile(username)

        return results
