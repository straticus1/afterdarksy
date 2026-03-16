"""Email intelligence: breaches, validation, Gravatar, etc."""

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from ..utils.config import config
from ..utils.helpers import RateLimiter, fetch_url, fetch_url_text
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class EmailIntelligence:
    """Analyze email addresses for intelligence"""

    # Common disposable email domains
    DISPOSABLE_DOMAINS = {
        '10minutemail.com', 'guerrillamail.com', 'mailinator.com',
        'temp-mail.org', 'throwaway.email', 'yopmail.com',
        'maildrop.cc', 'trashmail.com', 'getnada.com',
    }

    def __init__(self):
        self.rate_limiter = RateLimiter(1.5)  # Be respectful to services

    def analyze(self, email: str) -> Dict[str, Any]:
        """Comprehensive email analysis"""

        audit.log('email_analysis', email=email)
        logger.info(f"Analyzing email: {email}")

        result = {
            "email": email,
            "valid_format": self._validate_format(email),
        }

        if not result["valid_format"]:
            result["error"] = "Invalid email format"
            return result

        local, domain = email.split('@', 1)

        result["local_part"] = local
        result["domain"] = domain
        result["disposable"] = self._is_disposable(domain)

        # DNS/MX records
        mx_records = self._get_mx_records(domain)
        if mx_records:
            result["mx_records"] = mx_records
            result["domain_accepts_mail"] = True
        else:
            result["domain_accepts_mail"] = False

        # Gravatar check
        gravatar = self._check_gravatar(email)
        if gravatar:
            result["gravatar"] = gravatar

        # Have I Been Pwned (if API key available)
        if config.is_feature_enabled('breach_checking'):
            hibp_api_key = config.get_api_key('hibp')
            if hibp_api_key:
                breaches = self._check_hibp(email, hibp_api_key)
                if breaches is not None:
                    result["breaches"] = breaches
            else:
                result["breaches"] = {"note": "HIBP API key not configured"}

        # Google account check (indirect)
        result["possible_google_account"] = domain in ('gmail.com', 'googlemail.com') or self._has_google_profile(email)

        logger.info(f"Email analysis complete: {email}")
        return result

    def _validate_format(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    def _is_disposable(self, domain: str) -> bool:
        """Check if domain is a known disposable email provider"""
        return domain.lower() in self.DISPOSABLE_DOMAINS

    def _get_mx_records(self, domain: str) -> Optional[List[str]]:
        """Get MX records for domain"""
        try:
            import dns.resolver
            answers = dns.resolver.resolve(domain, 'MX')
            return sorted([str(rdata.exchange) for rdata in answers])
        except ImportError:
            logger.debug("dnspython not available, skipping MX lookup")
            return None
        except Exception as e:
            logger.debug(f"MX lookup failed for {domain}: {e}")
            return None

    def _check_gravatar(self, email: str) -> Optional[Dict[str, Any]]:
        """Check if email has a Gravatar profile"""

        # Calculate MD5 hash of email (Gravatar requirement)
        email_hash = hashlib.md5(email.lower().strip().encode('utf-8')).hexdigest()

        # Check if profile exists
        profile_url = f"https://www.gravatar.com/avatar/{email_hash}?d=404"

        self.rate_limiter.wait()

        req = urllib.request.Request(
            profile_url,
            headers={"User-Agent": "osinttool-enhanced/0.2"}
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                status = resp.code

            if status == 200:
                # Profile exists, try to get JSON data
                json_url = f"https://www.gravatar.com/{email_hash}.json"

                try:
                    json_data = fetch_url_text(json_url, timeout=10)
                    data = json.loads(json_data)

                    entry = data.get('entry', [{}])[0]

                    return {
                        "exists": True,
                        "profile_url": f"https://www.gravatar.com/{email_hash}",
                        "avatar_url": f"https://www.gravatar.com/avatar/{email_hash}",
                        "display_name": entry.get('displayName'),
                        "profile_url_user": entry.get('profileUrl'),
                        "photos": entry.get('photos', []),
                        "urls": entry.get('urls', []),
                    }
                except Exception:
                    return {
                        "exists": True,
                        "profile_url": f"https://www.gravatar.com/{email_hash}",
                        "avatar_url": f"https://www.gravatar.com/avatar/{email_hash}",
                    }

            return {"exists": False}

        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"exists": False}
            return {"exists": None, "error": str(e)}
        except Exception as e:
            logger.debug(f"Gravatar check error: {e}")
            return None

    def _check_hibp(self, email: str, api_key: str) -> Optional[Dict[str, Any]]:
        """
        Check Have I Been Pwned for breaches
        Requires API key: https://haveibeenpwned.com/API/Key
        """

        url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}"

        self.rate_limiter.wait()
        time.sleep(1.5)  # HIBP requires delay between requests

        req = urllib.request.Request(
            url,
            headers={
                "hibp-api-key": api_key,
                "User-Agent": "osinttool-enhanced/0.2"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read().decode('utf-8')
                breaches = json.loads(data)

            return {
                "found": True,
                "breach_count": len(breaches),
                "breaches": [
                    {
                        "name": b.get('Name'),
                        "title": b.get('Title'),
                        "domain": b.get('Domain'),
                        "breach_date": b.get('BreachDate'),
                        "added_date": b.get('AddedDate'),
                        "pwn_count": b.get('PwnCount'),
                        "description": b.get('Description', '')[:200],
                        "data_classes": b.get('DataClasses', []),
                    }
                    for b in breaches
                ]
            }

        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"found": False, "breach_count": 0}
            logger.warning(f"HIBP API error: {e.code}")
            return {"error": f"HTTP {e.code}"}
        except Exception as e:
            logger.error(f"HIBP check error: {e}")
            return {"error": str(e)}

    def _has_google_profile(self, email: str) -> bool:
        """Check if email might have a Google profile (indirect check)"""
        # This is a heuristic check, not definitive
        # Could check if visiting the Google+ profile URL redirects or returns 404

        google_profile_url = f"https://plus.google.com/find/{email}"

        try:
            self.rate_limiter.wait()

            req = urllib.request.Request(
                google_profile_url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(req, timeout=10) as resp:
                # If we get a 200, there might be a profile
                return resp.code == 200

        except Exception:
            return False

    def check_email_reputation(self, email: str) -> Dict[str, Any]:
        """Check email reputation (spam, abuse)"""

        domain = email.split('@')[1] if '@' in email else ''

        result = {
            "email": email,
            "domain": domain,
        }

        # Check if domain is blacklisted (simple check against common spam domains)
        spam_indicators = [
            'spam', 'temp', 'fake', 'trash', 'disposable',
            'throwaway', 'tempmail', 'guerrilla'
        ]

        domain_lower = domain.lower()
        result["spam_indicators"] = [ind for ind in spam_indicators if ind in domain_lower]
        result["likely_spam"] = len(result["spam_indicators"]) > 0

        return result

    def analyze_multiple(self, emails: List[str]) -> Dict[str, Dict[str, Any]]:
        """Analyze multiple emails"""
        results = {}

        for email in emails:
            results[email] = self.analyze(email)

        return results
