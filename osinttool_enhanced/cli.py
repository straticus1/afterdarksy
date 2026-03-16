#!/usr/bin/env python3
"""
OSINT Tool Enhanced - Command Line Interface

A comprehensive OSINT analysis toolkit with:
- Social media username enumeration and profile scraping
- Email intelligence (HIBP, Gravatar, reputation)
- Phone number intelligence (carrier, location, validation)
- Domain intelligence (WHOIS, DNS, SSL, subdomains)
- Image/video metadata analysis with GPS extraction
- Reverse image search URL generation
- Reverse geocoding (GPS to address)
- Fuzzy matching and entity correlation
- Facial recognition (with explicit consent)
- Timeline generation
- Network graph visualization
- HTML report generation
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from .utils.config import config
from .utils.logging import setup_logging, get_logger, get_audit_logger
from .utils.helpers import utc_now_iso

from .social_media import SocialMediaChecker, InstagramScraper
from .intelligence import EmailIntelligence, PhoneIntelligence, DomainIntelligence
from .media import ImageAnalyzer, VideoAnalyzer, ReverseImageSearch, Geocoder
from .matching import FuzzyMatcher
from .reporting import TimelineBuilder, NetworkGraph, HTMLReportGenerator

logger = get_logger(__name__)
audit = get_audit_logger()


def analyze_social_media(args) -> Dict[str, Any]:
    """Run social media analysis"""
    results = {}

    if args.username:
        checker = SocialMediaChecker()

        platforms = args.platforms.split(',') if args.platforms else None

        username_results = checker.check_all_platforms(args.username, platforms)
        results['username_enumeration'] = username_results

        # Scrape profiles where found
        if args.scrape_profiles:
            scraper_map = {
                'instagram': InstagramScraper(),
            }

            profiles = {}
            for result in username_results:
                if result.get('exists'):
                    platform = result['platform']
                    if platform in scraper_map:
                        profile = scraper_map[platform].scrape_profile(args.username)
                        profiles[platform] = profile

            results['profiles'] = profiles

    return results


def analyze_intelligence(args) -> Dict[str, Any]:
    """Run intelligence analysis"""
    results = {}

    # Email intelligence
    if args.email:
        email_intel = EmailIntelligence()
        emails = args.email if isinstance(args.email, list) else [args.email]

        results['emails'] = [email_intel.analyze(email) for email in emails]

    # Phone intelligence
    if args.phone:
        phone_intel = PhoneIntelligence()
        phones = args.phone if isinstance(args.phone, list) else [args.phone]

        results['phones'] = [phone_intel.analyze(phone) for phone in phones]

    # Domain intelligence
    if args.domain:
        domain_intel = DomainIntelligence()
        domains = args.domain if isinstance(args.domain, list) else [args.domain]

        results['domains'] = [domain_intel.analyze(domain) for domain in domains]

    return results


def analyze_media(args) -> Dict[str, Any]:
    """Run media analysis"""
    results = {}

    # Image analysis
    if args.image:
        analyzer = ImageAnalyzer()
        images = args.image if isinstance(args.image, list) else [args.image]

        results['images'] = []
        for image_path in images:
            image_data = analyzer.analyze(image_path)
            results['images'].append(image_data)

            # Reverse geocoding if GPS found
            if image_data.get('gps') and args.geocode:
                geocoder = Geocoder()
                gps = image_data['gps']
                location = geocoder.reverse_geocode(gps['lat'], gps['lon'])
                image_data['location'] = location

    # Video analysis
    if args.video:
        analyzer = VideoAnalyzer()
        videos = args.video if isinstance(args.video, list) else [args.video]

        results['videos'] = [analyzer.analyze(video_path) for video_path in videos]

    # Reverse image search
    if args.reverse_search:
        searcher = ReverseImageSearch()
        results['reverse_search'] = searcher.search(args.reverse_search)

    return results


def generate_reports(data: Dict[str, Any], args) -> None:
    """Generate output reports"""

    # JSON output (default)
    if args.output_json or args.output:
        output_path = args.output_json or args.output

        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

        logger.info(f"JSON report saved: {output_path}")

    # HTML report
    if args.output_html:
        html_gen = HTMLReportGenerator()
        html_gen.generate(data, args.output_html)
        logger.info(f"HTML report saved: {args.output_html}")

    # Timeline
    if args.output_timeline:
        timeline = TimelineBuilder()

        # Add events from images
        for image in data.get('media', {}).get('images', []):
            timeline.add_from_exif(image)

        timeline.export_html(args.output_timeline)
        logger.info(f"Timeline saved: {args.output_timeline}")

    # Network graph
    if args.output_graph:
        graph = NetworkGraph()

        # Add nodes from social media profiles
        for platform, profile in data.get('social_media', {}).get('profiles', {}).items():
            graph.add_from_profile(profile)

        graph.export_html(args.output_graph)
        logger.info(f"Network graph saved: {args.output_graph}")

    # Console output (if no file output specified)
    if not any([args.output, args.output_json, args.output_html, args.output_timeline, args.output_graph]):
        print(json.dumps(data, indent=2, default=str))


def main(argv: List[str] = None) -> int:
    """Main CLI entry point"""

    parser = argparse.ArgumentParser(
        description="OSINT Tool Enhanced - Comprehensive OSINT Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Username enumeration across social media
  python -m osinttool_enhanced.cli --username johndoe

  # Email intelligence
  python -m osinttool_enhanced.cli --email user@example.com

  # Full investigation with HTML report
  python -m osinttool_enhanced.cli \\
    --username johndoe \\
    --email user@example.com \\
    --image photo.jpg \\
    --output-html report.html

  # Image analysis with geocoding
  python -m osinttool_enhanced.cli \\
    --image photo.jpg \\
    --geocode \\
    --output analysis.json
        """
    )

    # Social media options
    social_group = parser.add_argument_group('Social Media Analysis')
    social_group.add_argument('--username', help='Username to search across platforms')
    social_group.add_argument('--platforms', help='Comma-separated platforms (default: all)')
    social_group.add_argument('--scrape-profiles', action='store_true', help='Scrape full profile data')

    # Intelligence options
    intel_group = parser.add_argument_group('Intelligence Analysis')
    intel_group.add_argument('--email', action='append', help='Email address to analyze (repeatable)')
    intel_group.add_argument('--phone', action='append', help='Phone number to analyze (repeatable)')
    intel_group.add_argument('--domain', action='append', help='Domain to analyze (repeatable)')

    # Media options
    media_group = parser.add_argument_group('Media Analysis')
    media_group.add_argument('--image', action='append', help='Image path to analyze (repeatable)')
    media_group.add_argument('--video', action='append', help='Video path to analyze (repeatable)')
    media_group.add_argument('--reverse-search', help='Generate reverse image search URLs')
    media_group.add_argument('--geocode', action='store_true', help='Reverse geocode GPS coordinates')

    # Output options
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument('--output', '-o', help='Output JSON file')
    output_group.add_argument('--output-json', help='Output JSON file (explicit)')
    output_group.add_argument('--output-html', help='Output HTML report')
    output_group.add_argument('--output-timeline', help='Output HTML timeline')
    output_group.add_argument('--output-graph', help='Output network graph HTML')

    # Configuration
    config_group = parser.add_argument_group('Configuration')
    config_group.add_argument('--config', help='Path to config file')
    config_group.add_argument('--log-level', default='INFO', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'])

    args = parser.parse_args(argv)

    # Setup logging
    setup_logging(args.log_level)

    # Load config
    if args.config:
        config.load(args.config)

    logger.info("OSINT Tool Enhanced starting")
    audit.log('session_start', timestamp=utc_now_iso())

    # Build report data
    report = {
        'metadata': {
            'timestamp': utc_now_iso(),
            'version': '0.2.0',
        }
    }

    try:
        # Run analyses
        if args.username or args.scrape_profiles:
            report['social_media'] = analyze_social_media(args)

        if args.email or args.phone or args.domain:
            report['intelligence'] = analyze_intelligence(args)

        if args.image or args.video or args.reverse_search:
            report['media'] = analyze_media(args)

        # Generate reports
        generate_reports(report, args)

        logger.info("Analysis complete")
        audit.log('session_end', status='success')

        return 0

    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        audit.log('session_end', status='interrupted')
        return 130

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        audit.log('session_end', status='error', error=str(e))
        return 1


if __name__ == '__main__':
    sys.exit(main())
