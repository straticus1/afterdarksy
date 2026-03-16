"""Fuzzy matching for names, text, and entity matching"""

from typing import Any, Dict, List, Tuple

try:
    from fuzzywuzzy import fuzz, process
except ImportError:
    fuzz = None
    process = None

from ..utils.helpers import tokenize
from ..utils.logging import get_logger

logger = get_logger(__name__)


class FuzzyMatcher:
    """Fuzzy string matching for entity correlation"""

    def __init__(self):
        if fuzz is None:
            logger.warning("fuzzywuzzy not available. Install: pip install fuzzywuzzy python-Levenshtein")
        self.available = fuzz is not None

    def match_name(self, name1: str, name2: str) -> float:
        """
        Match two names with fuzzy logic
        Returns similarity score (0-100)
        """

        if not self.available:
            # Fallback to simple comparison
            return 100.0 if name1.lower() == name2.lower() else 0.0

        # Use token sort ratio (handles name order variations)
        return float(fuzz.token_sort_ratio(name1.lower(), name2.lower()))

    def match_text(self, text1: str, text2: str) -> float:
        """
        Match two text strings
        Returns similarity score (0-100)
        """

        if not self.available:
            return 100.0 if text1.lower() == text2.lower() else 0.0

        return float(fuzz.ratio(text1.lower(), text2.lower()))

    def match_partial(self, substring: str, full_string: str) -> float:
        """
        Check if substring matches part of full string
        Returns similarity score (0-100)
        """

        if not self.available:
            return 100.0 if substring.lower() in full_string.lower() else 0.0

        return float(fuzz.partial_ratio(substring.lower(), full_string.lower()))

    def find_best_match(
        self,
        query: str,
        choices: List[str],
        threshold: float = 70.0
    ) -> Tuple[str, float]:
        """
        Find best matching string from choices
        Returns (best_match, score)
        """

        if not self.available:
            for choice in choices:
                if query.lower() == choice.lower():
                    return (choice, 100.0)
            return ("", 0.0)

        result = process.extractOne(query, choices, scorer=fuzz.token_sort_ratio)

        if result and result[1] >= threshold:
            return (result[0], float(result[1]))

        return ("", 0.0)

    def find_all_matches(
        self,
        query: str,
        choices: List[str],
        threshold: float = 70.0,
        limit: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Find all matching strings from choices above threshold
        Returns list of (match, score) tuples
        """

        if not self.available:
            exact = [(c, 100.0) for c in choices if query.lower() == c.lower()]
            return exact[:limit]

        results = process.extract(
            query,
            choices,
            scorer=fuzz.token_sort_ratio,
            limit=limit
        )

        return [(match, float(score)) for match, score in results if score >= threshold]

    def match_entities(
        self,
        seed_entities: Dict[str, Any],
        observed_data: Dict[str, Any],
        threshold: float = 80.0
    ) -> List[Dict[str, Any]]:
        """
        Match seed entities against observed data
        Returns list of matches
        """

        matches = []

        # Match names
        seed_names = seed_entities.get('name_variants', [])
        if isinstance(seed_names, str):
            seed_names = [seed_names]

        for name in seed_names:
            if not name:
                continue

            # Check if name appears in observed data (flattened)
            for key, value in self._flatten_dict(observed_data).items():
                if not isinstance(value, str):
                    continue

                score = self.match_partial(name, value)
                if score >= threshold:
                    matches.append({
                        "kind": "name",
                        "seed_value": name,
                        "observed_value": value,
                        "observed_field": key,
                        "score": score,
                    })

        # Match handles/usernames
        seed_handles = seed_entities.get('handle_variants', [])
        if isinstance(seed_handles, str):
            seed_handles = [seed_handles]

        for handle in seed_handles:
            if not handle:
                continue

            for key, value in self._flatten_dict(observed_data).items():
                if not isinstance(value, str):
                    continue

                score = self.match_text(handle, value)
                if score >= threshold:
                    matches.append({
                        "kind": "handle",
                        "seed_value": handle,
                        "observed_value": value,
                        "observed_field": key,
                        "score": score,
                    })

        # Remove duplicates
        seen = set()
        unique_matches = []
        for match in matches:
            key = (match['seed_value'], match['observed_value'])
            if key not in seen:
                seen.add(key)
                unique_matches.append(match)

        # Sort by score
        unique_matches.sort(key=lambda x: x['score'], reverse=True)

        return unique_matches

    def _flatten_dict(self, d: Dict[str, Any], parent_key: str = '') -> Dict[str, Any]:
        """Flatten nested dictionary"""
        items = []

        for k, v in d.items():
            new_key = f"{parent_key}.{k}" if parent_key else k

            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key).items())
            elif isinstance(v, list):
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        items.extend(self._flatten_dict(item, f"{new_key}[{i}]").items())
                    else:
                        items.append((f"{new_key}[{i}]", item))
            else:
                items.append((new_key, v))

        return dict(items)

    def calculate_name_similarity(self, name1: str, name2: str) -> Dict[str, float]:
        """
        Calculate multiple similarity metrics for names
        Returns dict with different similarity scores
        """

        if not self.available:
            exact = 100.0 if name1.lower() == name2.lower() else 0.0
            return {
                "exact": exact,
                "simple": exact,
                "token_sort": exact,
                "token_set": exact,
            }

        return {
            "exact": 100.0 if name1 == name2 else 0.0,
            "simple": float(fuzz.ratio(name1.lower(), name2.lower())),
            "token_sort": float(fuzz.token_sort_ratio(name1.lower(), name2.lower())),
            "token_set": float(fuzz.token_set_ratio(name1.lower(), name2.lower())),
        }
