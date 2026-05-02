"""
OmniResolve v2 — Agent Copilot
Real-time AI assistance panel for agents handling complaints.
"""
import json
import logging
from dataclasses import dataclass, field

from app.config import settings
from app.genai.ollama_client import OllamaClient
from app.genai.prompts import (
    CONVERSATION_SUMMARY_PROMPT,
    NEXT_BEST_ACTIONS_PROMPT,
    DRAFT_RESPONSE_PROMPT,
)

logger = logging.getLogger(__name__)


@dataclass
class CopilotAssist:
    conversation_summary: str = ""
    suggested_response: str = ""
    next_best_actions: list[dict] = field(default_factory=list)
    similar_resolved: list[dict] = field(default_factory=list)
    knowledge_snippets: list[str] = field(default_factory=list)
    compliance_flags: list[str] = field(default_factory=list)


class AgentCopilot:
    """Provides real-time AI assistance for complaint handling agents."""

    KNOWLEDGE_BASE = {
        "Cards": [
            "Chargeback requests must be initiated within 60 days of the transaction.",
            "Lost/stolen card disputes are resolved within 10 business days.",
        ],
        "Fraud": [
            "Suspected fraud must be escalated to the Fraud Investigation Team immediately.",
            "Customer liability in unauthorized transactions is limited per RBI guidelines.",
        ],
        "Loans": [
            "EMI restructuring requests require documentation and supervisor approval.",
            "Prepayment charges are waived for floating rate home loans per RBI directive.",
        ],
        "Account": [
            "Account freezes require 24h notice unless due to legal/fraud reasons.",
            "Minimum balance charges can be reversed once per year as a goodwill gesture.",
        ],
        "Digital_Banking": [
            "UPI disputes must be raised with NPCI within 30 days.",
            "Internet banking lockouts are resolved within 2 business hours.",
        ],
    }

    def __init__(self):
        self._client = OllamaClient(
            base_url=settings.OLLAMA_BASE_URL,
            timeout=settings.OLLAMA_TIMEOUT,
        )

    async def get_assist(
        self,
        complaint_id: str,
        complaint_text: str,
        category: str,
        priority: str,
        sentiment: str,
        entities: dict,
        summary: str,
        conversation_history: list[dict],
        similar_resolved: list[dict] | None = None,
        customer_name: str = "Customer",
    ) -> CopilotAssist:
        """Build a complete copilot assist object for an agent."""
        result = CopilotAssist()
        result.similar_resolved = similar_resolved or []
        result.knowledge_snippets = self.KNOWLEDGE_BASE.get(category, self.KNOWLEDGE_BASE.get("Account", []))

        # 1. Conversation summary
        try:
            conv_text = "\n".join(
                f"[{m.get('sender_type', 'unknown')}]: {m.get('content', '')}"
                for m in conversation_history
            )
            raw = await self._client.generate_json(
                prompt=CONVERSATION_SUMMARY_PROMPT.format(conversation=conv_text),
                model=settings.OLLAMA_NLP_MODEL,
                system="Return valid JSON only.",
            )
            result.conversation_summary = raw.get("summary", summary)
        except Exception as e:
            logger.warning("Copilot: conversation summary failed: %s", e)
            result.conversation_summary = summary

        # 2. Next-best actions
        try:
            raw = await self._client.generate_json(
                prompt=NEXT_BEST_ACTIONS_PROMPT.format(
                    category=category,
                    priority=priority,
                    sentiment=sentiment,
                    entities=json.dumps(entities),
                    summary=summary,
                ),
                model=settings.OLLAMA_NLP_MODEL,
            )
            result.next_best_actions = raw.get("actions", [])
        except Exception as e:
            logger.warning("Copilot: next-best-actions failed: %s", e)

        # 3. Draft response
        try:
            history_str = "\n".join(
                f"{m.get('sender_type')}: {m.get('content', '')}"
                for m in conversation_history[-5:]  # last 5 messages
            )
            raw = await self._client.generate_json(
                prompt=DRAFT_RESPONSE_PROMPT.format(
                    customer_name=customer_name,
                    category=category,
                    complaint_text=complaint_text,
                    history=history_str,
                    actions=json.dumps(result.next_best_actions),
                ),
                model=settings.OLLAMA_NLP_MODEL,
            )
            result.suggested_response = raw.get("response", "")
        except Exception as e:
            logger.warning("Copilot: draft response failed: %s", e)

        return result
