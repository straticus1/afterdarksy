"""Enhanced LinkedIn profile scraping"""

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


class LinkedInScraper:
    """
    Scrape public LinkedIn profile data
    Note: LinkedIn aggressively blocks scraping. This only works for public profiles.
    """

    def __init__(self):
        self.rate_limiter = RateLimiter(config.get_rate_limit('linkedin'))

    def scrape_profile(self, username: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Scrape LinkedIn profile data
        Note: LinkedIn heavily restricts unauthenticated access
        """

        url = f"https://www.linkedin.com/in/{username}"

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        # Rate limiting
        self.rate_limiter.wait()

        # Audit logging
        audit.log('linkedin_scrape', username=username)

        logger.info(f"Scraping LinkedIn profile: {username}")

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
                "platform": "linkedin",
                "username": username,
                "url": url,
                "exists": True,
            }

            # Extract OpenGraph data (most reliable for LinkedIn)
            og_data = self._extract_opengraph(html)
            if og_data:
                result['opengraph'] = og_data
                result['title'] = og_data.get('og:title')
                result['description'] = og_data.get('og:description')
                result['image'] = og_data.get('og:image')

                # Parse title for name and headline
                title = og_data.get('og:title', '')
                if ' - ' in title:
                    parts = title.split(' - ', 1)
                    result['name'] = parts[0].strip()
                    if len(parts) > 1:
                        result['headline'] = parts[1].strip()
                elif ' | ' in title:
                    parts = title.split(' | ', 1)
                    result['name'] = parts[0].strip()
                    if len(parts) > 1:
                        result['headline'] = parts[1].strip()

            # Try to extract JSON-LD structured data
            json_ld = self._extract_json_ld(html)
            if json_ld:
                result['structured_data'] = json_ld

                # Parse structured data
                if isinstance(json_ld, list):
                    for item in json_ld:
                        if isinstance(item, dict) and item.get('@type') == 'Person':
                            result['name'] = item.get('name')
                            result['job_title'] = item.get('jobTitle')
                            result['works_for'] = item.get('worksFor', {}).get('name') if isinstance(item.get('worksFor'), dict) else None

            # Try to extract from embedded data
            embedded_data = self._extract_embedded_data(html)
            if embedded_data:
                result.update(embedded_data)

            logger.info(f"Successfully scraped LinkedIn profile: {username}")
            return result

        except urllib.error.HTTPError as e:
            logger.warning(f"HTTP error scraping {username}: {e.code}")
            return {
                "platform": "linkedin",
                "username": username,
                "url": url,
                "error": f"HTTP {e.code}",
                "exists": False if e.code == 404 else None,
                "note": "LinkedIn may be blocking automated access" if e.code == 999 else None,
            }

        except Exception as e:
            logger.error(f"Error scraping LinkedIn {username}: {e}")
            return {
                "platform": "linkedin",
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

    def _extract_json_ld(self, html: str) -> Optional[Any]:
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

        if len(json_ld_data) == 1:
            return json_ld_data[0]
        elif len(json_ld_data) > 1:
            return json_ld_data

        return None

    def _extract_embedded_data(self, html: str) -> Dict[str, Any]:
        """Extract embedded profile data"""
        result = {}

        # LinkedIn sometimes embeds profile data in <code> tags
        # Look for various data patterns
        patterns = {
            'connection_count': r'"connectionCount":\s*(\d+)',
            'follower_count': r'"followerCount":\s*(\d+)',
            'company': r'"companyName":"([^"]+)"',
            'location': r'"location[Nn]ame":"([^"]+)"',
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, html)
            if match:
                value = match.group(1)
                if key.endswith('_count'):
                    try:
                        value = int(value)
                    except ValueError:
                        pass
                result[key] = value

        return result

    def scrape_company(self, company_name: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """Scrape LinkedIn company page"""
        url = f"https://www.linkedin.com/company/{company_name}"

        if timeout is None:
            timeout = config.get_timeout('profile_fetch')

        self.rate_limiter.wait()

        audit.log('linkedin_company_scrape', company=company_name)

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                html = resp.read().decode('utf-8', errors='ignore')

            result = {
                "type": "company",
                "platform": "linkedin",
                "company": company_name,
                "url": url,
                "exists": True,
            }

            og_data = self._extract_opengraph(html)
            if og_data:
                result['opengraph'] = og_data
                result['title'] = og_data.get('og:title')
                result['description'] = og_data.get('og:description')

            return result

        except Exception as e:
            return {
                "type": "company",
                "platform": "linkedin",
                "company": company_name,
                "url": url,
                "error": str(e),
            }

    def scrape_multiple(self, usernames: list[str]) -> Dict[str, Dict[str, Any]]:
        """Scrape multiple LinkedIn profiles"""
        results = {}

        for username in usernames:
            results[username] = self.scrape_profile(username)

        return results
