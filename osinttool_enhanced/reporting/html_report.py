"""HTML report generator with interactive visualizations"""

import json
from datetime import datetime
from typing import Any, Dict, List


class HTMLReportGenerator:
    """Generate comprehensive HTML reports"""

    def generate(self, report_data: Dict[str, Any], output_path: str) -> None:
        """Generate full HTML report"""

        html = self._generate_html(report_data)

        with open(output_path, 'w') as f:
            f.write(html)

    def _generate_html(self, data: Dict[str, Any]) -> str:
        """Build HTML report"""

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>OSINT Report - {datetime.now().strftime('%Y-%m-%d %H:%M')}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f0f0f0; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 8px; margin-bottom: 20px; }}
        .section {{ background: white; padding: 25px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ font-size: 2.5em; margin-bottom: 10px; }}
        h2 {{ color: #667eea; border-bottom: 2px solid #667eea; padding-bottom: 10px; margin-bottom: 15px; }}
        h3 {{ color: #764ba2; margin-top: 15px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}
        .card {{ background: #f9f9f9; padding: 15px; border-radius: 5px; border-left: 4px solid #667eea; }}
        .label {{ font-weight: bold; color: #555; }}
        .value {{ color: #333; margin-left: 10px; }}
        .tag {{ display: inline-block; background: #667eea; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.85em; margin: 2px; }}
        .success {{ background: #4CAF50; }}
        .warning {{ background: #FF9800; }}
        .error {{ background: #F44336; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #667eea; color: white; }}
        tr:hover {{ background: #f5f5f5; }}
        .timestamp {{ color: #999; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>OSINT Investigation Report</h1>
            <div class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</div>
        </div>
"""

        # Seed information
        if 'seed' in data or 'entities' in data:
            html += self._section_seed(data.get('seed', {}), data.get('entities', {}))

        # Social media results
        if 'social_media' in data:
            html += self._section_social_media(data['social_media'])

        # Email intelligence
        if 'email_intelligence' in data:
            html += self._section_email(data['email_intelligence'])

        # Phone intelligence
        if 'phone_intelligence' in data:
            html += self._section_phone(data['phone_intelligence'])

        # Domain intelligence
        if 'domain_intelligence' in data:
            html += self._section_domain(data['domain_intelligence'])

        # Media analysis
        if 'media_analysis' in data:
            html += self._section_media(data['media_analysis'])

        # Matches/correlations
        if 'matches' in data:
            html += self._section_matches(data['matches'])

        html += """
    </div>
</body>
</html>"""

        return html

    def _section_seed(self, seed: Dict[str, Any], entities: Dict[str, Any]) -> str:
        """Generate seed/entities section"""

        html = """
        <div class="section">
            <h2>Target Information</h2>
"""

        if entities.get('name'):
            html += f"<div class='card'><span class='label'>Name:</span><span class='value'>{entities['name']}</span></div>"

        if entities.get('emails'):
            emails = entities['emails'] if isinstance(entities['emails'], list) else [entities['emails']]
            html += f"<div class='card'><span class='label'>Emails:</span><span class='value'>{', '.join(emails)}</span></div>"

        if entities.get('phones'):
            phones = entities['phones'] if isinstance(entities['phones'], list) else [entities['phones']]
            html += f"<div class='card'><span class='label'>Phones:</span><span class='value'>{', '.join(phones)}</span></div>"

        if entities.get('handles'):
            handles = entities['handles'] if isinstance(entities['handles'], list) else [entities['handles']]
            html += "<div class='card'><span class='label'>Handles:</span>"
            for handle in handles:
                html += f"<span class='tag'>@{handle}</span>"
            html += "</div>"

        html += """
        </div>
"""

        return html

    def _section_social_media(self, social_data: Dict[str, Any]) -> str:
        """Generate social media section"""

        html = """
        <div class="section">
            <h2>Social Media Presence</h2>
            <table>
                <tr>
                    <th>Platform</th>
                    <th>Username</th>
                    <th>Status</th>
                    <th>Profile URL</th>
                </tr>
"""

        for platform, data in social_data.items():
            status = "Found" if data.get('exists') else "Not Found"
            status_class = "success" if data.get('exists') else "error"
            url = data.get('url', '')
            username = data.get('username', '')

            html += f"""
                <tr>
                    <td>{platform}</td>
                    <td>@{username}</td>
                    <td><span class='tag {status_class}'>{status}</span></td>
                    <td><a href='{url}' target='_blank'>{url}</a></td>
                </tr>
"""

        html += """
            </table>
        </div>
"""

        return html

    def _section_email(self, email_data: List[Dict[str, Any]]) -> str:
        """Generate email intelligence section"""

        html = """
        <div class="section">
            <h2>Email Intelligence</h2>
"""

        for email_info in email_data:
            email = email_info.get('email', 'Unknown')
            html += f"<h3>{email}</h3><div class='grid'>"

            if email_info.get('gravatar', {}).get('exists'):
                html += "<div class='card'><span class='tag success'>Gravatar Found</span></div>"

            if email_info.get('breaches'):
                breach_count = email_info['breaches'].get('breach_count', 0)
                if breach_count > 0:
                    html += f"<div class='card'><span class='tag error'>Breaches: {breach_count}</span></div>"

            html += "</div>"

        html += """
        </div>
"""

        return html

    def _section_phone(self, phone_data: List[Dict[str, Any]]) -> str:
        """Generate phone intelligence section"""

        html = """
        <div class="section">
            <h2>Phone Intelligence</h2>
"""

        for phone_info in phone_data:
            phone = phone_info.get('phone', 'Unknown')
            html += f"<h3>{phone}</h3><div class='card'>"

            if phone_info.get('valid'):
                html += "<span class='tag success'>Valid</span>"

            if phone_info.get('carrier'):
                html += f"<div><span class='label'>Carrier:</span><span class='value'>{phone_info['carrier']}</span></div>"

            if phone_info.get('location'):
                html += f"<div><span class='label'>Location:</span><span class='value'>{phone_info['location']}</span></div>"

            html += "</div>"

        html += """
        </div>
"""

        return html

    def _section_domain(self, domain_data: List[Dict[str, Any]]) -> str:
        """Generate domain intelligence section"""

        html = """
        <div class="section">
            <h2>Domain Intelligence</h2>
"""

        for domain_info in domain_data:
            domain = domain_info.get('domain', 'Unknown')
            html += f"<h3>{domain}</h3>"

            if domain_info.get('whois'):
                whois = domain_info['whois']
                html += "<div class='card'>"
                if whois.get('creation_date'):
                    html += f"<div><span class='label'>Created:</span><span class='value'>{whois['creation_date']}</span></div>"
                if whois.get('registrar'):
                    html += f"<div><span class='label'>Registrar:</span><span class='value'>{whois['registrar']}</span></div>"
                html += "</div>"

        html += """
        </div>
"""

        return html

    def _section_media(self, media_data: List[Dict[str, Any]]) -> str:
        """Generate media analysis section"""

        html = """
        <div class="section">
            <h2>Media Analysis</h2>
"""

        for media_info in media_data:
            path = media_info.get('path', 'Unknown')
            html += f"<h3>{path}</h3><div class='card'>"

            if media_info.get('gps'):
                gps = media_info['gps']
                html += f"<div><span class='label'>GPS:</span><span class='value'>{gps['lat']}, {gps['lon']}</span></div>"

            html += "</div>"

        html += """
        </div>
"""

        return html

    def _section_matches(self, matches_data: List[Dict[str, Any]]) -> str:
        """Generate matches section"""

        html = """
        <div class="section">
            <h2>Matches & Correlations</h2>
"""

        for match in matches_data:
            html += f"<div class='card'><span class='tag'>{match.get('kind', 'match')}</span> {match.get('description', '')}</div>"

        html += """
        </div>
"""

        return html
