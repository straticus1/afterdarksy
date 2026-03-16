"""Facial recognition and comparison (requires explicit consent)"""

import sys
from typing import Any, Dict, List, Optional, Tuple

try:
    import face_recognition
except ImportError:
    face_recognition = None

from ..utils.config import config
from ..utils.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit = get_audit_logger()


class FacialRecognition:
    """
    Facial recognition with strict consent requirements

    WARNING: This module uses facial recognition technology. Use only with:
    - Explicit consent from subjects
    - Legitimate purposes (missing persons, authorized investigations)
    - Compliance with local laws and regulations
    """

    def __init__(self):
        self.available = face_recognition is not None

        if not self.available:
            logger.warning("face_recognition not available. Install: pip install face-recognition")

        self.consent_given = False

    def require_consent(self) -> bool:
        """
        Require explicit user consent before proceeding
        Returns True if consent given, False otherwise
        """

        if not config.get('privacy.require_consent_for_faces', True):
            # Consent requirement disabled in config (not recommended)
            logger.warning("Facial recognition consent requirement disabled in config")
            audit.log('facial_recognition_consent_bypassed', config_disabled=True)
            return True

        if self.consent_given:
            return True

        print("\n" + "=" * 70)
        print("FACIAL RECOGNITION CONSENT REQUIRED")
        print("=" * 70)
        print("\nThis feature uses facial recognition technology.")
        print("\nYou must have:")
        print("  - Explicit consent from all subjects")
        print("  - A legitimate purpose (missing persons, authorized investigation)")
        print("  - Compliance with local privacy laws")
        print("\nImproper use may violate privacy laws and ethical guidelines.")
        print("\nDo you understand and agree to these terms?")
        print("=" * 70)

        response = input("\nType 'I CONSENT' to proceed: ")

        if response.strip() == 'I CONSENT':
            self.consent_given = True
            audit.log('facial_recognition_consent', granted=True)
            logger.info("Facial recognition consent granted")
            return True
        else:
            audit.log('facial_recognition_consent', granted=False)
            logger.info("Facial recognition consent denied")
            return False

    def detect_faces(self, image_path: str) -> Dict[str, Any]:
        """
        Detect faces in an image
        Returns face locations and encodings
        """

        if not self.available:
            return {"error": "face_recognition library not installed"}

        if not self.require_consent():
            return {"error": "Consent required for facial recognition"}

        audit.log('face_detection', image=image_path)
        logger.info(f"Detecting faces in: {image_path}")

        try:
            # Load image
            image = face_recognition.load_image_file(image_path)

            # Find face locations
            face_locations = face_recognition.face_locations(image)

            # Get face encodings
            face_encodings = face_recognition.face_encodings(image, face_locations)

            result = {
                "image": image_path,
                "face_count": len(face_locations),
                "faces": [],
            }

            for i, (location, encoding) in enumerate(zip(face_locations, face_encodings)):
                top, right, bottom, left = location

                result["faces"].append({
                    "id": i,
                    "location": {
                        "top": top,
                        "right": right,
                        "bottom": bottom,
                        "left": left,
                        "width": right - left,
                        "height": bottom - top,
                    },
                    "encoding": encoding.tolist(),  # Convert numpy array to list
                })

            logger.info(f"Detected {len(face_locations)} faces")
            return result

        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return {
                "image": image_path,
                "error": str(e),
            }

    def compare_faces(
        self,
        known_encoding: List[float],
        unknown_image_path: str,
        tolerance: float = 0.6
    ) -> Dict[str, Any]:
        """
        Compare known face encoding against faces in unknown image
        Lower tolerance = more strict matching
        """

        if not self.available:
            return {"error": "face_recognition library not installed"}

        if not self.require_consent():
            return {"error": "Consent required for facial recognition"}

        audit.log('face_comparison', image=unknown_image_path)

        try:
            import numpy as np

            # Convert encoding back to numpy array
            known_encoding_np = np.array(known_encoding)

            # Load unknown image
            unknown_image = face_recognition.load_image_file(unknown_image_path)

            # Find faces in unknown image
            unknown_face_locations = face_recognition.face_locations(unknown_image)
            unknown_face_encodings = face_recognition.face_encodings(
                unknown_image,
                unknown_face_locations
            )

            if not unknown_face_encodings:
                return {
                    "image": unknown_image_path,
                    "match_found": False,
                    "message": "No faces found in image",
                }

            # Compare known face with all faces in unknown image
            matches = face_recognition.compare_faces(
                unknown_face_encodings,
                known_encoding_np,
                tolerance=tolerance
            )

            # Calculate face distances (lower = more similar)
            face_distances = face_recognition.face_distance(
                unknown_face_encodings,
                known_encoding_np
            )

            result = {
                "image": unknown_image_path,
                "faces_found": len(unknown_face_encodings),
                "match_found": any(matches),
                "matches": [],
            }

            for i, (match, distance) in enumerate(zip(matches, face_distances)):
                if match:
                    location = unknown_face_locations[i]
                    top, right, bottom, left = location

                    result["matches"].append({
                        "face_id": i,
                        "distance": float(distance),
                        "confidence": float(1.0 - distance),
                        "location": {
                            "top": top,
                            "right": right,
                            "bottom": bottom,
                            "left": left,
                        },
                    })

            # Sort matches by confidence (best first)
            result["matches"].sort(key=lambda x: x['confidence'], reverse=True)

            return result

        except Exception as e:
            logger.error(f"Face comparison error: {e}")
            return {
                "image": unknown_image_path,
                "error": str(e),
            }

    def find_face_in_images(
        self,
        reference_image: str,
        search_images: List[str],
        tolerance: float = 0.6
    ) -> Dict[str, Any]:
        """
        Find a face from reference image in a collection of search images
        """

        if not self.available:
            return {"error": "face_recognition library not installed"}

        if not self.require_consent():
            return {"error": "Consent required for facial recognition"}

        logger.info(f"Searching for face from {reference_image} in {len(search_images)} images")

        # First, extract face from reference image
        reference_result = self.detect_faces(reference_image)

        if reference_result.get('error') or reference_result.get('face_count', 0) == 0:
            return {
                "reference_image": reference_image,
                "error": "No face found in reference image",
            }

        # Use first face as reference
        reference_encoding = reference_result['faces'][0]['encoding']

        # Search through all images
        results = {
            "reference_image": reference_image,
            "searched_images": len(search_images),
            "matches": [],
        }

        for search_image in search_images:
            comparison = self.compare_faces(
                reference_encoding,
                search_image,
                tolerance=tolerance
            )

            if comparison.get('match_found'):
                results["matches"].append({
                    "image": search_image,
                    **comparison,
                })

        results["match_count"] = len(results["matches"])

        logger.info(f"Found {results['match_count']} matching images")
        return results

    def cluster_faces(self, image_paths: List[str], tolerance: float = 0.6) -> Dict[str, Any]:
        """
        Cluster faces from multiple images
        Groups similar faces together
        """

        if not self.available:
            return {"error": "face_recognition library not installed"}

        if not self.require_consent():
            return {"error": "Consent required for facial recognition"}

        logger.info(f"Clustering faces from {len(image_paths)} images")

        # Collect all face encodings with metadata
        all_faces = []

        for image_path in image_paths:
            result = self.detect_faces(image_path)

            if not result.get('error') and result.get('faces'):
                for face in result['faces']:
                    all_faces.append({
                        "image": image_path,
                        "face_id": face['id'],
                        "encoding": face['encoding'],
                        "location": face['location'],
                    })

        if not all_faces:
            return {"error": "No faces found in any images"}

        # Simple clustering: compare all faces
        clusters = []
        used = set()

        for i, face1 in enumerate(all_faces):
            if i in used:
                continue

            cluster = [face1]
            used.add(i)

            for j, face2 in enumerate(all_faces):
                if j in used or i == j:
                    continue

                # Compare faces
                import numpy as np
                distance = face_recognition.face_distance(
                    [np.array(face1['encoding'])],
                    np.array(face2['encoding'])
                )[0]

                if distance <= tolerance:
                    cluster.append(face2)
                    used.add(j)

            clusters.append(cluster)

        result = {
            "total_faces": len(all_faces),
            "cluster_count": len(clusters),
            "clusters": [
                {
                    "id": i,
                    "face_count": len(cluster),
                    "faces": [
                        {
                            "image": face['image'],
                            "face_id": face['face_id'],
                            "location": face['location'],
                        }
                        for face in cluster
                    ]
                }
                for i, cluster in enumerate(clusters)
            ],
        }

        logger.info(f"Created {len(clusters)} face clusters")
        return result
