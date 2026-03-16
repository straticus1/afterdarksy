"""Timeline builder for chronological event visualization"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional


class TimelineBuilder:
    """Build chronological timelines from OSINT data"""

    def __init__(self):
        self.events: List[Dict[str, Any]] = []

    def add_event(
        self,
        timestamp: str,
        event_type: str,
        description: str,
        source: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add an event to the timeline"""

        event = {
            "timestamp": timestamp,
            "type": event_type,
            "description": description,
        }

        if source:
            event["source"] = source

        if metadata:
            event["metadata"] = metadata

        self.events.append(event)

    def add_from_exif(self, image_data: Dict[str, Any]) -> None:
        """Add event from image EXIF data"""

        exif = image_data.get('exif', {})
        datetime_str = exif.get('DateTime') or exif.get('DateTimeOriginal')

        if datetime_str:
            self.add_event(
                timestamp=datetime_str,
                event_type="photo_taken",
                description=f"Photo taken: {image_data.get('path', 'unknown')}",
                source="EXIF",
                metadata={
                    "path": image_data.get('path'),
                    "format": image_data.get('format'),
                    "gps": image_data.get('gps'),
                }
            )

    def add_from_profile(self, profile_data: Dict[str, Any]) -> None:
        """Add event from social media profile data"""

        created_at = profile_data.get('created_at')

        if created_at:
            platform = profile_data.get('platform', 'unknown')
            username = profile_data.get('username', 'unknown')

            self.add_event(
                timestamp=created_at,
                event_type="account_created",
                description=f"{platform} account created: @{username}",
                source=platform,
                metadata=profile_data
            )

    def sort_events(self) -> None:
        """Sort events chronologically"""

        def parse_timestamp(ts: str) -> datetime:
            # Try multiple date formats
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y:%m:%d %H:%M:%S',
                '%Y-%m-%dT%H:%M:%S',
                '%Y-%m-%dT%H:%M:%SZ',
                '%Y-%m-%d',
            ]

            for fmt in formats:
                try:
                    return datetime.strptime(ts, fmt)
                except ValueError:
                    continue

            # Fallback: try ISO format
            try:
                return datetime.fromisoformat(ts.replace('Z', '+00:00'))
            except Exception:
                return datetime.min

        self.events.sort(key=lambda e: parse_timestamp(e['timestamp']))

    def get_timeline(self) -> List[Dict[str, Any]]:
        """Get sorted timeline"""
        self.sort_events()
        return self.events

    def export_json(self, output_path: str) -> None:
        """Export timeline to JSON"""

        self.sort_events()

        timeline_data = {
            "event_count": len(self.events),
            "events": self.events,
        }

        with open(output_path, 'w') as f:
            json.dump(timeline_data, f, indent=2)

    def export_html(self, output_path: str) -> None:
        """Export timeline to interactive HTML"""

        self.sort_events()

        html = """<!DOCTYPE html>
<html>
<head>
    <title>OSINT Timeline</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .timeline { max-width: 800px; margin: 0 auto; background: white; padding: 20px; }
        .event { border-left: 3px solid #4CAF50; padding: 10px 20px; margin: 10px 0; }
        .event:hover { background: #f9f9f9; }
        .timestamp { color: #666; font-size: 0.9em; }
        .type { display: inline-block; background: #4CAF50; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.8em; }
        .description { margin: 5px 0; }
        .source { color: #999; font-size: 0.85em; }
    </style>
</head>
<body>
    <div class="timeline">
        <h1>OSINT Timeline</h1>
        <p>Total Events: """ + str(len(self.events)) + """</p>
"""

        for event in self.events:
            html += f"""
        <div class="event">
            <div class="timestamp">{event['timestamp']}</div>
            <div class="type">{event['type']}</div>
            <div class="description">{event['description']}</div>
"""
            if event.get('source'):
                html += f"""            <div class="source">Source: {event['source']}</div>\n"""

            html += "        </div>\n"

        html += """
    </div>
</body>
</html>"""

        with open(output_path, 'w') as f:
            f.write(html)
