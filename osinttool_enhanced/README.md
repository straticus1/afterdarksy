# OSINT Tool Enhanced

A comprehensive, ethical OSINT (Open Source Intelligence) toolkit for investigators, researchers, and security professionals.

## Features

### 🔍 Social Media Analysis
- **Username Enumeration**: Check username existence across 20+ platforms (Instagram, Twitter/X, TikTok, GitHub, Reddit, LinkedIn, Facebook, YouTube, and more)
- **Profile Scraping**: Extract public profile data including bios, follower counts, posts, and metadata
- **Cross-Platform Correlation**: Link profiles across different platforms

### 📧 Email Intelligence
- **Breach Detection**: Check if emails appear in data breaches (HaveIBeenPwned API)
- **Gravatar Lookup**: Find associated Gravatar profiles and avatars
- **Email Validation**: Verify email format, MX records, and domain reputation
- **Disposable Email Detection**: Identify temporary/disposable email services

### 📞 Phone Number Intelligence
- **Number Validation**: Verify phone number validity and format
- **Carrier Identification**: Determine mobile carrier/operator
- **Geolocation**: Extract country, region, and timezone information
- **Number Type**: Identify mobile, landline, VoIP, toll-free, etc.

### 🌐 Domain & Website Intelligence
- **WHOIS Lookup**: Registration info, registrar, creation/expiration dates
- **DNS Analysis**: A, AAAA, MX, NS, TXT, CNAME records
- **SSL Certificate**: Issuer, validity period, subject alternative names
- **Subdomain Enumeration**: Discover common subdomains
- **Typosquatting Detection**: Generate and check domain variations
- **HTTP Headers**: Security headers and server information

### 🖼️ Media Analysis
- **Image Metadata**: EXIF data extraction including camera settings, timestamps
- **GPS Extraction**: Extract geolocation data from photos
- **Reverse Geocoding**: Convert GPS coordinates to human-readable addresses
- **Perceptual Hashing**: Detect duplicate/similar images (dHash algorithm)
- **Video Analysis**: Extract metadata, codecs, duration, resolution from videos
- **Reverse Image Search**: Generate search URLs for Google, Yandex, TinEye, Bing

### 🤖 Advanced Analysis
- **Fuzzy Matching**: Match names and entities across variations
- **Facial Recognition**: Detect and match faces (requires explicit consent)
- **Timeline Generation**: Build chronological timelines from all sources
- **Network Graphs**: Visualize relationships and connections
- **Entity Correlation**: Automatically match entities across different sources

### 📊 Reporting
- **JSON Export**: Machine-readable structured data
- **HTML Reports**: Interactive, professional reports
- **Timeline Visualization**: HTML timeline with events
- **Network Diagrams**: Interactive network graphs
- **Audit Logging**: Complete audit trail of all operations

## Installation

```bash
# Clone the repository
cd osinttool_enhanced

# Install dependencies
pip install -r requirements.txt

# Optional: Install facial recognition (requires consent for use)
pip install face-recognition
```

## Quick Start

### Username Enumeration

```bash
# Check username across all platforms
python -m osinttool_enhanced.cli --username johndoe

# Check specific platforms only
python -m osinttool_enhanced.cli --username johndoe --platforms instagram,twitter,github

# Scrape full profile data
python -m osinttool_enhanced.cli --username johndoe --scrape-profiles --output-html report.html
```

### Email Intelligence

```bash
# Analyze email address
python -m osinttool_enhanced.cli --email user@example.com

# Multiple emails
python -m osinttool_enhanced.cli --email user1@example.com --email user2@example.com --output analysis.json
```

### Phone Intelligence

```bash
# Analyze phone number
python -m osinttool_enhanced.cli --phone "+1234567890"

# Multiple phones
python -m osinttool_enhanced.cli --phone "+1234567890" --phone "+9876543210"
```

### Image Analysis

```bash
# Analyze image with EXIF and GPS
python -m osinttool_enhanced.cli --image photo.jpg

# With reverse geocoding
python -m osinttool_enhanced.cli --image photo.jpg --geocode --output-html report.html

# Generate reverse image search URLs
python -m osinttool_enhanced.cli --reverse-search photo.jpg
```

### Comprehensive Investigation

```bash
# Full investigation with multiple data sources
python -m osinttool_enhanced.cli \\
  --username johndoe \\
  --email johndoe@example.com \\
  --phone "+1234567890" \\
  --domain example.com \\
  --image profile.jpg \\
  --geocode \\
  --scrape-profiles \\
  --output-html full_report.html \\
  --output-timeline timeline.html \\
  --output-graph network.html \\
  --output data.json
```

## Configuration

Create a `config.yaml` file to customize behavior:

```yaml
# Rate limiting (seconds between requests)
rate_limits:
  instagram: 2.0
  twitter: 1.5
  default: 1.0

# Feature toggles
features:
  username_enumeration: true
  breach_checking: true
  facial_recognition: false  # Requires explicit consent

# API Keys (use environment variables)
api_keys:
  hibp: ${HIBP_API_KEY}
  google_custom_search: ${GOOGLE_CSE_KEY}
  google_custom_search_cx: ${GOOGLE_CSE_CX}

# Privacy settings
privacy:
  redact_by_default: true
  require_consent_for_faces: true
  audit_logging: true
```

### API Keys

- **HaveIBeenPwned**: Get API key from https://haveibeenpwned.com/API/Key
- **Google Custom Search**: For advanced image search (optional)

Set environment variables:

```bash
export HIBP_API_KEY="your_key_here"
export GOOGLE_CSE_KEY="your_key_here"
export GOOGLE_CSE_CX="your_cx_here"
```

## Programmatic Usage

```python
from osinttool_enhanced import (
    SocialMediaChecker,
    EmailIntelligence,
    PhoneIntelligence,
    DomainIntelligence,
    ImageAnalyzer,
    Geocoder,
)

# Username enumeration
checker = SocialMediaChecker()
results = checker.check_all_platforms("johndoe")

for result in results:
    if result['exists']:
        print(f"Found on {result['platform']}: {result['url']}")

# Email intelligence
email_intel = EmailIntelligence()
email_data = email_intel.analyze("user@example.com")

if email_data.get('breaches', {}).get('found'):
    print(f"Email found in {email_data['breaches']['breach_count']} breaches")

# Image analysis with geocoding
analyzer = ImageAnalyzer()
image_data = analyzer.analyze("photo.jpg")

if image_data.get('gps'):
    geocoder = Geocoder()
    location = geocoder.reverse_geocode(
        image_data['gps']['lat'],
        image_data['gps']['lon']
    )
    print(f"Photo taken at: {location['display_name']}")
```

## Module Overview

```
osinttool_enhanced/
├── cli.py                  # Main CLI interface
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
│
├── utils/                  # Utilities
│   ├── config.py          # Configuration management
│   ├── logging.py         # Logging and audit trail
│   └── helpers.py         # Common helper functions
│
├── social_media/          # Social media analysis
│   ├── checker.py         # Username enumeration
│   ├── instagram.py       # Instagram scraper
│   ├── facebook.py        # Facebook scraper
│   ├── twitter.py         # Twitter/X scraper
│   └── linkedin.py        # LinkedIn scraper
│
├── intelligence/          # Intelligence modules
│   ├── email.py          # Email intelligence
│   ├── phone.py          # Phone intelligence
│   └── domain.py         # Domain intelligence
│
├── media/                 # Media analysis
│   ├── image_analysis.py # Image EXIF and GPS
│   ├── video_analysis.py # Video metadata
│   ├── reverse_search.py # Reverse image search
│   └── geocoding.py      # GPS to address
│
├── matching/              # Matching and correlation
│   ├── fuzzy.py          # Fuzzy string matching
│   └── facial.py         # Facial recognition
│
└── reporting/             # Report generation
    ├── timeline.py       # Timeline builder
    ├── network_graph.py  # Network visualization
    └── html_report.py    # HTML report generator
```

## Ethical Use & Legal Compliance

### ⚠️ IMPORTANT: This tool must be used ethically and legally

**Appropriate Use Cases:**
- Authorized security investigations
- Missing persons investigations
- Protecting vulnerable individuals (parental monitoring with consent)
- Academic research with proper ethics board approval
- CTF competitions and educational purposes
- Defensive security and threat intelligence

**Prohibited Uses:**
- Stalking, harassment, or intimidation
- Unauthorized surveillance
- Identity theft or impersonation
- Violation of privacy laws (GDPR, CCPA, etc.)
- Accessing non-public data without authorization

### Privacy & Consent

1. **Facial Recognition**: Requires explicit user consent before activation
2. **Audit Logging**: All operations are logged for accountability
3. **Data Minimization**: Only collect what's necessary
4. **Redaction**: Sensitive data can be automatically redacted

### Rate Limiting

The tool implements respectful rate limiting to avoid overloading services:
- Configurable delays between requests
- Exponential backoff on errors
- Respect for robots.txt

## Limitations

- **Scraping Restrictions**: Many platforms actively block automated access
- **API Requirements**: Some features require API keys (HIBP, Google CSE)
- **Accuracy**: Data from public sources may be outdated or incorrect
- **Legal Constraints**: Always comply with local laws and platform ToS

## Supported Platforms

- Instagram
- Twitter/X
- TikTok
- GitHub
- Reddit
- LinkedIn
- Facebook (limited due to restrictions)
- YouTube
- Medium
- Pinterest
- Twitch
- Spotify
- SoundCloud
- Steam
- Patreon
- Vimeo
- Flickr
- Tumblr
- And more...

## Dependencies

See `requirements.txt` for full list. Key dependencies:
- Pillow: Image processing
- ffmpeg-python: Video analysis
- phonenumbers: Phone number parsing
- python-whois: WHOIS lookups
- dnspython: DNS queries
- BeautifulSoup4: HTML parsing
- fuzzywuzzy: Fuzzy matching
- face-recognition: Facial recognition (optional)
- networkx: Graph analysis

## Contributing

Contributions are welcome! Please:
1. Follow ethical guidelines
2. Add tests for new features
3. Update documentation
4. Respect privacy and legal requirements

## License

[Your License Here]

## Disclaimer

This tool is provided for educational and authorized investigative purposes only. Users are responsible for ensuring their use complies with all applicable laws and regulations. The authors assume no liability for misuse.

## Support

- Issues: [GitHub Issues](https://github.com/yourusername/osinttool-enhanced/issues)
- Documentation: See `/docs` directory
- Examples: See `/examples` directory

---

**Remember: With great power comes great responsibility. Use this tool ethically.**
