"""Enhanced image analysis with EXIF, GPS, perceptual hashing"""

import os
from typing import Any, Dict, List, Optional

try:
    from PIL import Image, ExifTags
except ImportError:
    Image = None
    ExifTags = None

from ..utils.helpers import sha256_file
from ..utils.logging import get_logger

logger = get_logger(__name__)


class ImageAnalyzer:
    """Analyze images for metadata, EXIF, GPS, and perceptual hashes"""

    def __init__(self):
        if Image is None:
            logger.warning("Pillow not available. Install: pip install Pillow")

    def analyze(self, path: str) -> Dict[str, Any]:
        """Comprehensive image analysis"""

        if Image is None:
            return {
                "type": "image",
                "path": path,
                "error": "Pillow not installed",
            }

        logger.info(f"Analyzing image: {path}")

        result = {
            "type": "image",
            "path": path,
            "sha256": sha256_file(path),
            "bytes": os.path.getsize(path),
        }

        try:
            with Image.open(path) as img:
                result["format"] = img.format
                result["mode"] = img.mode
                result["width"] = img.size[0]
                result["height"] = img.size[1]

                # EXIF data
                exif = self._extract_exif(img)
                if exif:
                    result["exif"] = exif

                    # GPS coordinates
                    gps = self._extract_gps(exif)
                    if gps:
                        result["gps"] = gps

                # Perceptual hash
                dhash = self._compute_dhash(img)
                if dhash:
                    result["dhash"] = dhash

                # Image statistics
                result["aspect_ratio"] = round(img.size[0] / img.size[1], 2) if img.size[1] > 0 else None

                # Check for transparency
                result["has_alpha"] = img.mode in ('RGBA', 'LA', 'PA')

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"Error analyzing image {path}: {e}")

        return result

    def _extract_exif(self, img: Image.Image) -> Optional[Dict[str, Any]]:
        """Extract EXIF data from image"""
        if ExifTags is None:
            return None

        try:
            exif_raw = img.getexif()
            if not exif_raw:
                return None

            exif = {}
            tag_map = ExifTags.TAGS
            gps_map = ExifTags.GPSTAGS

            gps_raw = None

            for tag_id, value in exif_raw.items():
                tag_name = tag_map.get(tag_id, str(tag_id))

                if tag_name == "GPSInfo":
                    gps_raw = value
                    continue

                # Make JSON-serializable
                try:
                    import json
                    json.dumps(value)
                    exif[tag_name] = value
                except (TypeError, ValueError):
                    exif[tag_name] = str(value)

            # Process GPS info
            if gps_raw:
                gps_info = {}
                for k, v in gps_raw.items():
                    gps_tag = gps_map.get(k, str(k))
                    gps_info[gps_tag] = v
                exif["GPSInfo"] = gps_info

            return exif if exif else None

        except Exception as e:
            logger.debug(f"EXIF extraction error: {e}")
            return None

    def _extract_gps(self, exif: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Extract GPS coordinates from EXIF"""
        gps_info = exif.get("GPSInfo")
        if not gps_info:
            return None

        try:
            lat = self._gps_to_decimal(
                gps_info.get("GPSLatitude"),
                gps_info.get("GPSLatitudeRef")
            )
            lon = self._gps_to_decimal(
                gps_info.get("GPSLongitude"),
                gps_info.get("GPSLongitudeRef")
            )

            if lat is not None and lon is not None:
                return {"lat": lat, "lon": lon}

        except Exception as e:
            logger.debug(f"GPS extraction error: {e}")

        return None

    def _gps_to_decimal(self, coord: Any, ref: Any) -> Optional[float]:
        """Convert GPS coordinate to decimal degrees"""
        if coord is None or ref is None:
            return None

        def rat_to_float(r):
            try:
                return float(r)
            except (TypeError, ValueError):
                pass
            try:
                return float(r[0]) / float(r[1])
            except (TypeError, ValueError, ZeroDivisionError, IndexError):
                return float('nan')

        try:
            d = rat_to_float(coord[0])
            m = rat_to_float(coord[1])
            s = rat_to_float(coord[2])

            deg = d + (m / 60.0) + (s / 3600.0)

            if str(ref).upper() in ('S', 'W'):
                deg = -deg

            return deg if deg == deg else None  # Check for NaN

        except Exception:
            return None

    def _compute_dhash(self, img: Image.Image, hash_size: int = 8) -> Optional[str]:
        """Compute difference hash (dHash) for perceptual similarity"""
        try:
            # Convert to grayscale and resize
            img_gray = img.convert('L').resize((hash_size + 1, hash_size))
            pixels = list(img_gray.getdata())

            # Build rows
            rows = [
                pixels[i * (hash_size + 1):(i + 1) * (hash_size + 1)]
                for i in range(hash_size)
            ]

            # Compute differences
            bits = []
            for row in rows:
                for col in range(hash_size):
                    bits.append(1 if row[col] > row[col + 1] else 0)

            # Convert to hex
            hex_str = ""
            for i in range(0, len(bits), 4):
                nibble = (bits[i] << 3) | (bits[i + 1] << 2) | (bits[i + 2] << 1) | bits[i + 3]
                hex_str += format(nibble, "x")

            return hex_str

        except Exception as e:
            logger.debug(f"dHash computation error: {e}")
            return None

    def compare_images(self, hash1: str, hash2: str) -> float:
        """
        Compare two dHash values
        Returns similarity score (0.0 = identical, 1.0 = completely different)
        """
        if not hash1 or not hash2 or len(hash1) != len(hash2):
            return 1.0

        # Hamming distance
        distance = sum(c1 != c2 for c1, c2 in zip(hash1, hash2))

        # Normalize to 0-1
        max_distance = len(hash1) * 4  # Each hex char represents 4 bits
        return distance / max_distance

    def find_similar_images(
        self,
        target_hash: str,
        candidates: List[Dict[str, Any]],
        threshold: float = 0.2
    ) -> List[Dict[str, Any]]:
        """Find similar images based on perceptual hash"""
        similar = []

        for candidate in candidates:
            cand_hash = candidate.get('dhash')
            if not cand_hash:
                continue

            similarity = self.compare_images(target_hash, cand_hash)

            if similarity <= threshold:
                similar.append({
                    **candidate,
                    "similarity_score": 1.0 - similarity,  # Convert to similarity (1.0 = identical)
                })

        # Sort by similarity (highest first)
        similar.sort(key=lambda x: x['similarity_score'], reverse=True)

        return similar
