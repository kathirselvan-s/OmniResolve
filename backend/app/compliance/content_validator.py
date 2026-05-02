"""
OmniResolve v2 — Outbound Content Validator
Rule-based + AI compliance checking for outbound messages.
"""
import logging
import re
from dataclasses import dataclass, field

from app.config import settings
from app.genai.ollama_client import OllamaClient
from app.genai.prompts import COMPLIANCE_CHECK_PROMPT

logger = logging.getLogger(__name__)

# ─── Rule-based banned terms ─────────────────────────────────────────────────
BANNED_TERMS = [
    "guaranteed returns",
    "assured returns",
    "risk-free investment",
    "100% safe",
    "no risk",
    "double your money",
]

DISCLAIMER_REQUIRED_PATTERNS = [
    (r"\d+(\.\d+)?%\s*(interest|return|yield|p\.a\.)", "Interest rate claims require regulatory disclaimer"),
    (r"(loan|credit)\s+offer", "Loan offers require eligibility disclaimer"),
    (r"invest(ment)?", "Investment advice requires risk disclaimer"),
]


@dataclass
class ContentValidationResult:
    compliant: bool
    confidence: float
    flags: list[str] = field(default_factory=list)
    reason: str = ""
    requires_supervisor: bool = False


class ContentValidator:
    """Two-stage content validation: rules first, then AI for edge cases."""

    def __init__(self):
        self._client = OllamaClient(
            base_url=settings.OLLAMA_BASE_URL,
            timeout=settings.OLLAMA_TIMEOUT,
        )

    async def validate(self, message: str) -> ContentValidationResult:
        """Run rule-based checks, then AI if rules don't catch everything."""
        flags: list[str] = []

        # Stage 1: Rule-based checks
        lower = message.lower()
        for term in BANNED_TERMS:
            if term in lower:
                flags.append(f"Banned term detected: '{term}'")

        for pattern, warning in DISCLAIMER_REQUIRED_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                flags.append(warning)

        if flags:
            return ContentValidationResult(
                compliant=False,
                confidence=1.0,
                flags=flags,
                reason="Rule-based compliance check failed",
                requires_supervisor=True,
            )

        # Stage 2: AI check for edge cases
        try:
            result = await self._client.generate_json(
                prompt=COMPLIANCE_CHECK_PROMPT.format(message=message),
                model=settings.OLLAMA_NLP_MODEL,
            )
            compliant = result.get("compliant", True)
            confidence = float(result.get("confidence", 0.9))
            ai_flags = result.get("flags", [])
            reason = result.get("reason", "")

            return ContentValidationResult(
                compliant=compliant,
                confidence=confidence,
                flags=ai_flags,
                reason=reason,
                requires_supervisor=not compliant and confidence < settings.COMPLIANCE_CONFIDENCE_THRESHOLD,
            )
        except Exception as e:
            logger.warning("AI compliance check failed, defaulting to allow: %s", e)
            return ContentValidationResult(
                compliant=True,
                confidence=0.5,
                reason="AI compliance check unavailable; manual review recommended",
            )
