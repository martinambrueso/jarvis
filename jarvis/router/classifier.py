import logging
from enum import IntEnum

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class Tier(IntEnum):
    LOCAL = 1
    MEDIUM = 2
    PREMIUM = 3


COMPLEXITY_KEYWORDS_SIMPLE = [
    "qué es", "what is", "define", "quién", "who is",
    "traducí", "translate", "convertí", "convert",
    "reformul", "rephrase", "simplific",
]

COMPLEXITY_KEYWORDS_MEDIUM = [
    "resum", "summar", "email", "mail", "correo",
    "explic", "explain", "debug", "error", "script",
    "código", "code", "genera", "generate",
]

COMPLEXITY_KEYWORDS_PREMIUM = [
    "arquitectura", "architecture", "diseñ", "design",
    "analiz", "analy", "planific", "plan",
    "compar", "compar", "optimi", "refactor",
    "investig", "research", "evalua", "evaluat",
]


class ComplexityClassifier:
    def __init__(self, config: Config):
        self.config = config
        self._threshold = config.get("router.confidence_threshold", 0.7)

    def classify(self, text: str) -> tuple[Tier, float]:
        lower = text.lower()
        word_count = len(lower.split())

        premium_score = sum(1 for kw in COMPLEXITY_KEYWORDS_PREMIUM if kw in lower)
        medium_score = sum(1 for kw in COMPLEXITY_KEYWORDS_MEDIUM if kw in lower)
        simple_score = sum(1 for kw in COMPLEXITY_KEYWORDS_SIMPLE if kw in lower)

        if premium_score > 0 or word_count > 50:
            confidence = min(0.5 + premium_score * 0.15, 1.0)
            return Tier.PREMIUM, confidence

        if medium_score > 0 or word_count > 20:
            confidence = min(0.5 + medium_score * 0.15, 1.0)
            return Tier.MEDIUM, confidence

        confidence = min(0.6 + simple_score * 0.15, 1.0)
        return Tier.LOCAL, confidence
