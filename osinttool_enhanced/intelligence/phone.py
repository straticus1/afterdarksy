"""Phone number intelligence: validation, carrier, location"""

from typing import Any, Dict, List, Optional

from ..utils.helpers import digits_only
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class PhoneIntelligence:
    """Analyze phone numbers for intelligence"""

    def __init__(self):
        self.phonenumbers_available = False
        try:
            import phonenumbers
            from phonenumbers import geocoder, carrier, timezone as pn_timezone
            self.phonenumbers = phonenumbers
            self.geocoder = geocoder
            self.carrier = carrier
            self.pn_timezone = pn_timezone
            self.phonenumbers_available = True
        except ImportError:
            logger.warning("phonenumbers library not available. Install: pip install phonenumbers")

    def analyze(self, phone: str, default_region: str = 'US') -> Dict[str, Any]:
        """Comprehensive phone number analysis"""

        audit.log('phone_analysis', phone='***' + phone[-4:] if len(phone) >= 4 else '***')
        logger.info(f"Analyzing phone number")

        result = {
            "phone": phone,
            "digits": digits_only(phone),
        }

        if not self.phonenumbers_available:
            result["error"] = "phonenumbers library not installed"
            result["note"] = "Install with: pip install phonenumbers"
            return result

        try:
            # Parse phone number
            parsed = self.phonenumbers.parse(phone, default_region)

            result["valid"] = self.phonenumbers.is_valid_number(parsed)
            result["possible"] = self.phonenumbers.is_possible_number(parsed)

            if result["valid"]:
                # Country information
                result["country_code"] = parsed.country_code
                result["national_number"] = parsed.national_number

                # Geographic location
                location = self.geocoder.description_for_number(parsed, "en")
                if location:
                    result["location"] = location

                # Carrier information
                carrier_name = self.carrier.name_for_number(parsed, "en")
                if carrier_name:
                    result["carrier"] = carrier_name

                # Number type
                number_type = self.phonenumbers.number_type(parsed)
                result["type"] = self._get_number_type_string(number_type)

                # Timezones
                timezones = self.pn_timezone.time_zones_for_number(parsed)
                if timezones:
                    result["timezones"] = list(timezones)

                # Formatted versions
                result["international_format"] = self.phonenumbers.format_number(
                    parsed, self.phonenumbers.PhoneNumberFormat.INTERNATIONAL
                )
                result["national_format"] = self.phonenumbers.format_number(
                    parsed, self.phonenumbers.PhoneNumberFormat.NATIONAL
                )
                result["e164_format"] = self.phonenumbers.format_number(
                    parsed, self.phonenumbers.PhoneNumberFormat.E164
                )

        except Exception as e:
            result["error"] = str(e)
            result["valid"] = False

        logger.info(f"Phone analysis complete")
        return result

    def _get_number_type_string(self, number_type: int) -> str:
        """Convert phonenumbers type enum to string"""
        type_map = {
            0: "FIXED_LINE",
            1: "MOBILE",
            2: "FIXED_LINE_OR_MOBILE",
            3: "TOLL_FREE",
            4: "PREMIUM_RATE",
            5: "SHARED_COST",
            6: "VOIP",
            7: "PERSONAL_NUMBER",
            8: "PAGER",
            9: "UAN",
            10: "VOICEMAIL",
            99: "UNKNOWN",
        }
        return type_map.get(number_type, "UNKNOWN")

    def validate_bulk(self, phones: List[str], default_region: str = 'US') -> Dict[str, bool]:
        """Validate multiple phone numbers quickly"""

        if not self.phonenumbers_available:
            return {phone: False for phone in phones}

        results = {}

        for phone in phones:
            try:
                parsed = self.phonenumbers.parse(phone, default_region)
                results[phone] = self.phonenumbers.is_valid_number(parsed)
            except Exception:
                results[phone] = False

        return results

    def analyze_multiple(self, phones: List[str], default_region: str = 'US') -> Dict[str, Dict[str, Any]]:
        """Analyze multiple phone numbers"""
        results = {}

        for phone in phones:
            results[phone] = self.analyze(phone, default_region)

        return results

    def extract_country_info(self, phone: str, default_region: str = 'US') -> Optional[Dict[str, Any]]:
        """Extract just country information from phone number"""

        if not self.phonenumbers_available:
            return None

        try:
            parsed = self.phonenumbers.parse(phone, default_region)

            if self.phonenumbers.is_valid_number(parsed):
                region_code = self.phonenumbers.region_code_for_number(parsed)

                return {
                    "country_code": parsed.country_code,
                    "region_code": region_code,
                    "location": self.geocoder.description_for_number(parsed, "en"),
                }

        except Exception as e:
            logger.debug(f"Country extraction error: {e}")

        return None
