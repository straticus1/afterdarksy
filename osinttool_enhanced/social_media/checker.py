"""Social media username enumeration across platforms"""

import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from ..utils.config import config
from ..utils.helpers import RateLimiter
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class SocialMediaChecker:
    """Check username existence across social media platforms"""

    PLATFORMS = {
        "instagram": {
            "url": "https://www.instagram.com/{username}/",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "twitter": {
            "url": "https://twitter.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "x": {
            "url": "https://x.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "tiktok": {
            "url": "https://www.tiktok.com/@{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "github": {
            "url": "https://github.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "reddit": {
            "url": "https://www.reddit.com/user/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "linkedin": {
            "url": "https://www.linkedin.com/in/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "youtube": {
            "url": "https://www.youtube.com/@{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "facebook": {
            "url": "https://www.facebook.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "medium": {
            "url": "https://medium.com/@{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "pinterest": {
            "url": "https://www.pinterest.com/{username}/",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "twitch": {
            "url": "https://www.twitch.tv/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "discord": {
            "url": "https://discord.com/users/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "snapchat": {
            "url": "https://www.snapchat.com/add/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "telegram": {
            "url": "https://t.me/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "spotify": {
            "url": "https://open.spotify.com/user/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "soundcloud": {
            "url": "https://soundcloud.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "steam": {
            "url": "https://steamcommunity.com/id/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "patreon": {
            "url": "https://www.patreon.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "vimeo": {
            "url": "https://vimeo.com/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "flickr": {
            "url": "https://www.flickr.com/people/{username}",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
        "tumblr": {
            "url": "https://{username}.tumblr.com",
            "method": "status",
            "exists_code": 200,
            "not_found_code": 404,
        },
    }

    def __init__(self):
        self.rate_limiters: Dict[str, RateLimiter] = {}

    def _get_rate_limiter(self, platform: str) -> RateLimiter:
        """Get or create rate limiter for platform"""
        if platform not in self.rate_limiters:
            delay = config.get_rate_limit(platform)
            self.rate_limiters[platform] = RateLimiter(delay)
        return self.rate_limiters[platform]

    def check_username(
        self,
        username: str,
        platform: str,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Check if username exists on a platform"""

        if platform not in self.PLATFORMS:
            return {
                "platform": platform,
                "username": username,
                "error": f"Unsupported platform: {platform}",
                "exists": None,
            }

        platform_config = self.PLATFORMS[platform]
        url = platform_config["url"].format(username=username)

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        # Rate limiting
        rate_limiter = self._get_rate_limiter(platform)
        rate_limiter.wait()

        # Audit logging
        audit.log('username_check', username=username, platform=platform)

        logger.debug(f"Checking {platform}: {username}")

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.code
                exists = (status == platform_config["exists_code"])

                result = {
                    "platform": platform,
                    "username": username,
                    "url": url,
                    "exists": exists,
                    "status_code": status,
                }

                if exists:
                    logger.info(f"Found: {platform}/{username}")

                return result

        except urllib.error.HTTPError as e:
            exists = False if e.code == platform_config["not_found_code"] else None

            return {
                "platform": platform,
                "username": username,
                "url": url,
                "exists": exists,
                "status_code": e.code,
                "error": str(e) if exists is None else None,
            }

        except Exception as e:
            logger.warning(f"Error checking {platform}/{username}: {e}")
            return {
                "platform": platform,
                "username": username,
                "url": url,
                "exists": None,
                "error": str(e),
            }

    def check_all_platforms(
        self,
        username: str,
        platforms: Optional[List[str]] = None,
        parallel: bool = False
    ) -> List[Dict[str, Any]]:
        """Check username across multiple platforms"""

        if platforms is None:
            platforms = list(self.PLATFORMS.keys())
        else:
            # Validate platforms
            platforms = [p for p in platforms if p in self.PLATFORMS]

        logger.info(f"Checking username '{username}' across {len(platforms)} platforms")

        results = []

        if parallel:
            # TODO: Implement parallel checking with threading
            # For now, fall back to sequential
            pass

        for platform in platforms:
            result = self.check_username(username, platform)
            results.append(result)

        # Summary
        found = sum(1 for r in results if r.get('exists') is True)
        logger.info(f"Username enumeration complete: {found}/{len(platforms)} found")

        return results

    def check_multiple_usernames(
        self,
        usernames: List[str],
        platforms: Optional[List[str]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Check multiple usernames across platforms"""

        results = {}

        for username in usernames:
            results[username] = self.check_all_platforms(username, platforms)

        return results

    def generate_username_variants(self, base: str) -> List[str]:
        """Generate common username variations"""
        variants = [base]

        # Remove special characters
        clean = base.replace('.', '').replace('_', '').replace('-', '')
        if clean != base:
            variants.append(clean)

        # Add underscores/dots
        if '.' not in base and '_' not in base:
            variants.append(base.replace('', '.'))
            variants.append(base.replace('', '_'))

        # Common number suffixes
        for num in ['', '1', '123', '99', '2024', '2025', '2026']:
            if num:
                variants.append(base + num)

        # Leet speak variations (limited)
        leet_map = {'a': '4', 'e': '3', 'i': '1', 'o': '0', 's': '5'}
        leet = base.lower()
        for char, replacement in leet_map.items():
            if char in leet:
                leet = leet.replace(char, replacement)
                if leet != base.lower():
                    variants.append(leet)
                break  # Only one leet variant

        # Deduplicate
        return list(dict.fromkeys(variants))
