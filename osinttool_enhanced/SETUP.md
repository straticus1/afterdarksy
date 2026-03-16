# OSINT Tool Enhanced - Setup Guide

## Quick Setup (5 minutes)

### 1. Install Dependencies

```bash
cd osinttool_enhanced
pip install -r requirements.txt
```

### 2. Test Basic Functionality

```bash
# Test username enumeration
python -m osinttool_enhanced.cli --username testuser

# Test email analysis
python -m osinttool_enhanced.cli --email test@example.com
```

### 3. (Optional) Configure API Keys

```bash
# Copy config template
cp config.yaml config.local.yaml

# Edit with your API keys
nano config.local.yaml

# Set environment variables
export HIBP_API_KEY="your_key_here"
```

## Full Installation

### Prerequisites

- Python 3.8+
- pip
- (Optional) cmake for face_recognition

### Step-by-Step Installation

```bash
# 1. Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install base requirements
pip install -r requirements.txt

# 3. (Optional) Install facial recognition
# Note: Requires explicit consent for use
pip install face-recognition

# 4. Verify installation
python -m osinttool_enhanced.cli --help
```

## Configuration

### Basic Configuration

The default `config.yaml` works out of the box. To customize:

```bash
cp config.yaml my_config.yaml
# Edit my_config.yaml
python -m osinttool_enhanced.cli --config my_config.yaml --username test
```

### API Keys

#### HaveIBeenPwned (Breach Detection)

1. Get API key: https://haveibeenpwned.com/API/Key ($3.50/month)
2. Set environment variable:

```bash
export HIBP_API_KEY="your_key_here"
```

#### Google Custom Search (Optional - Advanced Image Search)

1. Create project: https://console.developers.google.com/
2. Enable Custom Search API
3. Create Custom Search Engine: https://cse.google.com/
4. Get API key and Search Engine ID

```bash
export GOOGLE_CSE_KEY="your_api_key"
export GOOGLE_CSE_CX="your_search_engine_id"
```

## Usage Examples

### Example 1: Basic Username Search

```bash
python -m osinttool_enhanced.cli \\
  --username johndoe \\
  --output results.json
```

### Example 2: Email Investigation

```bash
python -m osinttool_enhanced.cli \\
  --email suspicious@example.com \\
  --output-html email_report.html
```

### Example 3: Image Analysis with Geocoding

```bash
python -m osinttool_enhanced.cli \\
  --image photo.jpg \\
  --geocode \\
  --output-json analysis.json
```

### Example 4: Full Investigation

```bash
python -m osinttool_enhanced.cli \\
  --username johndoe \\
  --email johndoe@example.com \\
  --phone "+1234567890" \\
  --domain example.com \\
  --image profile.jpg \\
  --scrape-profiles \\
  --geocode \\
  --output-html full_report.html \\
  --output-timeline timeline.html \\
  --output-graph network.html \\
  --output data.json
```

## Troubleshooting

### Issue: "Pillow not installed"

```bash
pip install Pillow
```

### Issue: "ffmpeg-python not installed"

```bash
pip install ffmpeg-python
```

### Issue: "face_recognition installation fails"

Face recognition requires cmake and dlib:

```bash
# macOS
brew install cmake

# Ubuntu/Debian
sudo apt-get install cmake

# Then install
pip install face-recognition
```

### Issue: "Rate limited by platform"

Increase delays in config.yaml:

```yaml
rate_limits:
  instagram: 3.0  # Increase from 2.0
  twitter: 2.5    # Increase from 1.5
```

### Issue: "WHOIS lookup fails"

Some domains may not have public WHOIS data or may be protected:

```bash
# Try manual WHOIS
whois example.com
```

## Performance Tips

1. **Use specific platforms**: `--platforms instagram,twitter` (faster than all)
2. **Disable unused features**: Edit `config.yaml` feature flags
3. **Parallel processing**: Run multiple instances for different targets
4. **Cache results**: Reuse JSON output to avoid re-querying

## Security Considerations

### Audit Logs

All operations are logged in `.osinttool-audit/`:

```bash
# View audit logs
cat .osinttool-audit/audit_$(date +%Y%m%d).jsonl
```

### Privacy

- Data is stored locally only
- No external services called except those you configure
- Audit trail tracks all operations

### Best Practices

1. **Always obtain proper authorization** before investigating individuals
2. **Use rate limiting** to respect service providers
3. **Review audit logs** regularly
4. **Secure API keys** (use environment variables, never commit)
5. **Comply with local laws** (GDPR, CCPA, etc.)

## Advanced Usage

### Python API

```python
from osinttool_enhanced import SocialMediaChecker, EmailIntelligence

# Username enumeration
checker = SocialMediaChecker()
results = checker.check_all_platforms("johndoe")

# Email analysis
email_intel = EmailIntelligence()
data = email_intel.analyze("user@example.com")

print(f"Breaches: {data.get('breaches', {}).get('breach_count', 0)}")
```

### Custom Integrations

```python
from osinttool_enhanced.utils.config import config
from osinttool_enhanced.reporting import HTMLReportGenerator

# Load custom config
config.load('my_config.yaml')

# Generate custom reports
report_gen = HTMLReportGenerator()
report_gen.generate(my_data, 'custom_report.html')
```

## Next Steps

1. ✅ Read `README.md` for full feature documentation
2. ✅ Review ethical guidelines in README
3. ✅ Try example commands above
4. ✅ Configure API keys for advanced features
5. ✅ Explore Python API for custom integrations

## Support

- Documentation: See `README.md`
- Issues: GitHub Issues
- Examples: See example commands above

---

**Ready to start? Try this:**

```bash
python -m osinttool_enhanced.cli --username yourname --output-html my_first_report.html
```
