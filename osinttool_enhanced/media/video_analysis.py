"""Video analysis with ffmpeg"""

import os
from typing import Any, Dict, Optional

try:
    import ffmpeg
except ImportError:
    ffmpeg = None

from ..utils.helpers import sha256_file
from ..utils.logging import get_logger

logger = get_logger(__name__)


class VideoAnalyzer:
    """Analyze videos for metadata and container information"""

    def __init__(self):
        if ffmpeg is None:
            logger.warning("ffmpeg-python not available. Install: pip install ffmpeg-python")

    def analyze(self, path: str) -> Dict[str, Any]:
        """Comprehensive video analysis"""

        logger.info(f"Analyzing video: {path}")

        result = {
            "type": "video",
            "path": path,
            "sha256": sha256_file(path),
            "bytes": os.path.getsize(path),
        }

        if ffmpeg is None:
            result["error"] = "ffmpeg-python not installed"
            result["note"] = "Install with: pip install ffmpeg-python"
            return result

        try:
            probe = ffmpeg.probe(path)

            # Format information
            fmt = probe.get('format', {})
            result["format"] = {
                "format_name": fmt.get('format_name'),
                "format_long_name": fmt.get('format_long_name'),
                "duration": self._parse_duration(fmt.get('duration')),
                "size": int(fmt.get('size', 0)),
                "bit_rate": int(fmt.get('bit_rate', 0)),
                "tags": fmt.get('tags', {}),
            }

            # Stream information
            streams = probe.get('streams', [])
            result["streams"] = []

            for stream in streams:
                stream_info = {
                    "index": stream.get('index'),
                    "codec_type": stream.get('codec_type'),
                    "codec_name": stream.get('codec_name'),
                    "codec_long_name": stream.get('codec_long_name'),
                }

                # Video-specific fields
                if stream.get('codec_type') == 'video':
                    stream_info.update({
                        "width": stream.get('width'),
                        "height": stream.get('height'),
                        "aspect_ratio": stream.get('display_aspect_ratio'),
                        "frame_rate": stream.get('r_frame_rate'),
                        "pix_fmt": stream.get('pix_fmt'),
                    })

                # Audio-specific fields
                elif stream.get('codec_type') == 'audio':
                    stream_info.update({
                        "sample_rate": stream.get('sample_rate'),
                        "channels": stream.get('channels'),
                        "channel_layout": stream.get('channel_layout'),
                    })

                # Common fields
                stream_info.update({
                    "duration": self._parse_duration(stream.get('duration')),
                    "bit_rate": int(stream.get('bit_rate', 0)) if stream.get('bit_rate') else None,
                    "tags": stream.get('tags', {}),
                })

                result["streams"].append(stream_info)

            # Extract metadata
            result["metadata"] = self._extract_metadata(probe)

            # Video dimensions (from first video stream)
            video_stream = next((s for s in streams if s.get('codec_type') == 'video'), None)
            if video_stream:
                result["width"] = video_stream.get('width')
                result["height"] = video_stream.get('height')
                result["duration_seconds"] = self._parse_duration(video_stream.get('duration'))

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"Error analyzing video {path}: {e}")

        return result

    def _parse_duration(self, duration: Optional[str]) -> Optional[float]:
        """Parse duration string to float seconds"""
        if duration is None:
            return None

        try:
            return float(duration)
        except (ValueError, TypeError):
            return None

    def _extract_metadata(self, probe: Dict[str, Any]) -> Dict[str, Any]:
        """Extract interesting metadata"""
        metadata = {}

        # Format tags
        format_tags = probe.get('format', {}).get('tags', {})
        for key in ['title', 'artist', 'album', 'date', 'comment', 'copyright', 'encoder']:
            if key in format_tags:
                metadata[key] = format_tags[key]

        # Location data (if present)
        if 'location' in format_tags:
            metadata['location'] = format_tags['location']

        # Creation time
        if 'creation_time' in format_tags:
            metadata['creation_time'] = format_tags['creation_time']

        return metadata if metadata else None

    def extract_thumbnail(self, video_path: str, output_path: str, time_seconds: float = 1.0) -> bool:
        """Extract a thumbnail from video at specified time"""
        if ffmpeg is None:
            logger.error("ffmpeg-python not available")
            return False

        try:
            (
                ffmpeg
                .input(video_path, ss=time_seconds)
                .output(output_path, vframes=1)
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            logger.info(f"Thumbnail extracted: {output_path}")
            return True

        except ffmpeg.Error as e:
            logger.error(f"Error extracting thumbnail: {e}")
            return False
