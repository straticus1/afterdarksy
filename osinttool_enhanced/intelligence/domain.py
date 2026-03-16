"""Domain and website intelligence: WHOIS, DNS, SSL, subdomain enumeration"""

import json
import socket
import ssl
import urllib.parse
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..utils.helpers import RateLimiter, fetch_url_text
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class DomainIntelligence:
    """Analyze domains and websites for intelligence"""

    def __init__(self):
        self.rate_limiter = RateLimiter(1.0)
        self.whois_available = False
        self.dns_available = False

        try:
            import whois
            self.whois = whois
            self.whois_available = True
        except ImportError:
            logger.warning("python-whois not available. Install: pip install python-whois")

        try:
            import dns.resolver
            self.dns = dns
            self.dns_available = True
        except ImportError:
            logger.warning("dnspython not available. Install: pip install dnspython")

    def analyze(self, domain: str) -> Dict[str, Any]:
        """Comprehensive domain analysis"""

        # Clean domain (remove protocol, path, etc.)
        domain = self._clean_domain(domain)

        audit.log('domain_analysis', domain=domain)
        logger.info(f"Analyzing domain: {domain}")

        result = {
            "domain": domain,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # WHOIS lookup
        if self.whois_available:
            whois_data = self._get_whois(domain)
            if whois_data:
                result["whois"] = whois_data

        # DNS records
        if self.dns_available:
            dns_data = self._get_dns_records(domain)
            if dns_data:
                result["dns"] = dns_data

        # SSL Certificate
        ssl_cert = self._get_ssl_certificate(domain)
        if ssl_cert:
            result["ssl"] = ssl_cert

        # HTTP headers check
        headers = self._get_http_headers(domain)
        if headers:
            result["http_headers"] = headers

        # Subdomain hints (common subdomains)
        result["common_subdomains"] = self._check_common_subdomains(domain)

        # Archive.org check
        result["wayback_machine"] = f"https://web.archive.org/web/*/{domain}"

        # Typosquatting domains
        result["typosquatting_variants"] = self._generate_typosquatting_domains(domain)[:10]

        logger.info(f"Domain analysis complete: {domain}")
        return result

    def _clean_domain(self, domain: str) -> str:
        """Extract clean domain from URL or domain string"""
        # Remove protocol
        if '://' in domain:
            domain = domain.split('://', 1)[1]

        # Remove path
        domain = domain.split('/')[0]

        # Remove port
        domain = domain.split(':')[0]

        # Remove www.
        if domain.startswith('www.'):
            domain = domain[4:]

        return domain.lower()

    def _get_whois(self, domain: str) -> Optional[Dict[str, Any]]:
        """Get WHOIS information"""
        if not self.whois_available:
            return None

        try:
            self.rate_limiter.wait()

            w = self.whois.whois(domain)

            # Convert whois object to dict
            whois_dict = {}

            if hasattr(w, 'domain_name'):
                whois_dict['domain_name'] = w.domain_name
            if hasattr(w, 'registrar'):
                whois_dict['registrar'] = w.registrar
            if hasattr(w, 'creation_date'):
                date = w.creation_date
                if isinstance(date, list):
                    date = date[0]
                if date:
                    whois_dict['creation_date'] = date.isoformat() if hasattr(date, 'isoformat') else str(date)
            if hasattr(w, 'expiration_date'):
                date = w.expiration_date
                if isinstance(date, list):
                    date = date[0]
                if date:
                    whois_dict['expiration_date'] = date.isoformat() if hasattr(date, 'isoformat') else str(date)
            if hasattr(w, 'updated_date'):
                date = w.updated_date
                if isinstance(date, list):
                    date = date[0]
                if date:
                    whois_dict['updated_date'] = date.isoformat() if hasattr(date, 'isoformat') else str(date)
            if hasattr(w, 'name_servers'):
                whois_dict['name_servers'] = w.name_servers if w.name_servers else []
            if hasattr(w, 'status'):
                whois_dict['status'] = w.status if w.status else []
            if hasattr(w, 'emails'):
                whois_dict['emails'] = w.emails if w.emails else []

            return whois_dict

        except Exception as e:
            logger.debug(f"WHOIS lookup failed for {domain}: {e}")
            return {"error": str(e)}

    def _get_dns_records(self, domain: str) -> Dict[str, List[str]]:
        """Get DNS records"""
        if not self.dns_available:
            return {}

        records = {}

        record_types = ['A', 'AAAA', 'MX', 'NS', 'TXT', 'CNAME']

        for rtype in record_types:
            try:
                answers = self.dns.resolver.resolve(domain, rtype)
                records[rtype] = [str(rdata) for rdata in answers]
            except Exception:
                pass

        return records

    def _get_ssl_certificate(self, domain: str, port: int = 443) -> Optional[Dict[str, Any]]:
        """Get SSL certificate information"""
        try:
            context = ssl.create_default_context()

            with socket.create_connection((domain, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()

            result = {
                "subject": dict(x[0] for x in cert.get('subject', ())),
                "issuer": dict(x[0] for x in cert.get('issuer', ())),
                "version": cert.get('version'),
                "serial_number": cert.get('serialNumber'),
                "not_before": cert.get('notBefore'),
                "not_after": cert.get('notAfter'),
                "subject_alt_names": [x[1] for x in cert.get('subjectAltName', [])],
            }

            return result

        except Exception as e:
            logger.debug(f"SSL certificate check failed for {domain}: {e}")
            return {"error": str(e)}

    def _get_http_headers(self, domain: str) -> Optional[Dict[str, str]]:
        """Get HTTP response headers"""
        try:
            import urllib.request

            url = f"https://{domain}"

            self.rate_limiter.wait()

            req = urllib.request.Request(
                url,
                method='HEAD',
                headers={"User-Agent": "osinttool-enhanced/0.2"}
            )

            with urllib.request.urlopen(req, timeout=10) as resp:
                headers = dict(resp.headers)

            # Filter to interesting headers
            interesting_headers = [
                'Server', 'X-Powered-By', 'X-Frame-Options',
                'Content-Security-Policy', 'Strict-Transport-Security',
                'X-Content-Type-Options', 'X-XSS-Protection'
            ]

            filtered = {k: v for k, v in headers.items() if k in interesting_headers}

            return filtered

        except Exception as e:
            logger.debug(f"HTTP headers check failed for {domain}: {e}")
            return None

    def _check_common_subdomains(self, domain: str) -> List[str]:
        """Check for common subdomains"""
        common_subs = [
            'www', 'mail', 'ftp', 'localhost', 'webmail', 'smtp',
            'pop', 'ns1', 'webdisk', 'ns2', 'cpanel', 'whm',
            'autodiscover', 'autoconfig', 'mobile', 'm', 'dev',
            'staging', 'api', 'admin', 'blog', 'shop', 'store'
        ]

        found = []

        for sub in common_subs:
            subdomain = f"{sub}.{domain}"
            try:
                socket.gethostbyname(subdomain)
                found.append(subdomain)
            except socket.error:
                pass

            if len(found) >= 10:  # Limit to avoid too many DNS queries
                break

        return found

    def _generate_typosquatting_domains(self, domain: str) -> List[str]:
        """Generate common typosquatting domain variations"""
        if '.' not in domain:
            return []

        name, tld = domain.rsplit('.', 1)

        variants = []

        # Character omission
        for i in range(len(name)):
            variants.append(name[:i] + name[i+1:] + '.' + tld)

        # Character repetition
        for i in range(len(name)):
            variants.append(name[:i] + name[i] * 2 + name[i+1:] + '.' + tld)

        # Adjacent character swap
        for i in range(len(name) - 1):
            variants.append(name[:i] + name[i+1] + name[i] + name[i+2:] + '.' + tld)

        # Common TLD variations
        common_tlds = ['com', 'net', 'org', 'io', 'co', 'info', 'biz']
        if tld in common_tlds:
            for alt_tld in common_tlds:
                if alt_tld != tld:
                    variants.append(name + '.' + alt_tld)

        # Deduplicate and filter out invalid
        seen = set()
        valid_variants = []
        for v in variants:
            if v not in seen and v != domain and '.' in v:
                seen.add(v)
                valid_variants.append(v)

        return valid_variants

    def analyze_multiple(self, domains: List[str]) -> Dict[str, Dict[str, Any]]:
        """Analyze multiple domains"""
        results = {}

        for domain in domains:
            results[domain] = self.analyze(domain)

        return results

    def check_domain_reputation(self, domain: str) -> Dict[str, Any]:
        """Check domain reputation (basic heuristics)"""
        result = {
            "domain": domain,
        }

        # Check if domain is in common blocklists (simplified)
        suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz']

        domain_lower = domain.lower()
        result["suspicious_tld"] = any(domain_lower.endswith(tld) for tld in suspicious_tlds)

        # Check domain age via WHOIS
        if self.whois_available:
            whois_data = self._get_whois(domain)
            if whois_data and 'creation_date' in whois_data:
                result["creation_date"] = whois_data['creation_date']

                # Young domains are sometimes suspicious
                try:
                    creation_date = datetime.fromisoformat(whois_data['creation_date'].replace('Z', '+00:00'))
                    age_days = (datetime.now(creation_date.tzinfo) - creation_date).days
                    result["age_days"] = age_days
                    result["recently_registered"] = age_days < 90
                except Exception:
                    pass

        return result
