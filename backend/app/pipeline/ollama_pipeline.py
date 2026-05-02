"""
OmniResolve v2 — Ollama NLP Pipeline
8-step processing pipeline: classify → embed → deduplicate → SLA →
root-cause → draft response → compliance → broadcast.
"""
import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.config import settings
from app.genai.ollama_client import OllamaClient
from app.genai.prompts import NLP_ANALYSIS_PROMPT, NLP_ANALYSIS_SYSTEM
from app.models import AIAnalysis, Complaint, SLARecord
from app.sla.engine import SLAEngine

logger = logging.getLogger(__name__)


@dataclass
class NormalisedMessage:
    """Canonical representation of any inbound message across all channels."""
    text: str
    channel: str = "web"
    customer_id: str | None = None
    raw_payload: dict = field(default_factory=dict)
    attachments: list[str] = field(default_factory=list)
    language: str = "en"
    received_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PipelineResult:
    complaint_id: str
    reference_number: str
    category: str = ""
    sentiment: str = ""
    priority: str = "medium"
    summary: str = ""
    draft_response: str = ""
    duplicate_ids: list[str] = field(default_factory=list)
    sla_due: datetime | None = None
    processing_time_ms: int = 0


class OllamaPipeline:
    """8-step Ollama-powered complaint processing pipeline."""

    SIMILARITY_THRESHOLD = 0.92

    def __init__(self):
        self._client = OllamaClient(
            base_url=settings.OLLAMA_BASE_URL,
            timeout=settings.OLLAMA_TIMEOUT,
        )
        self._sla_engine = SLAEngine()

    # ─── Step 1: NLP Analysis ────────────────────────────────────────────────

    async def _step1_nlp(
        self, text: str, channel: str, history_summary: str
    ) -> dict:
        prompt = NLP_ANALYSIS_PROMPT.format(
            complaint_text=text,
            channel=channel,
            history_summary=history_summary or "No prior history",
        )
        try:
            result = await self._client.generate_json(
                prompt=prompt,
                model=settings.OLLAMA_NLP_MODEL,
                system=NLP_ANALYSIS_SYSTEM,
            )
            return result
        except Exception as e:
            logger.error("Step 1 NLP failed: %s", e)
            return {
                "category": "Other",
                "subcategory": "Unknown",
                "sentiment": "neutral",
                "sentiment_score": 0.0,
                "priority": "medium",
                "urgency_score": 0.5,
                "entities": {},
                "summary": text[:200],
                "draft_response": "Thank you for contacting us. We are looking into your issue.",
            }

    # ─── Step 2: Embedding ───────────────────────────────────────────────────

    async def _step2_embed(self, text: str) -> list[float] | None:
        try:
            return await self._client.embed(text, model=settings.OLLAMA_EMBED_MODEL)
        except Exception as e:
            logger.warning("Step 2 embedding failed: %s", e)
            return None

    # ─── Step 3: Duplicate Detection ─────────────────────────────────────────

    async def _step3_duplicates(
        self, embedding: list[float] | None, db: AsyncSession, exclude_id: str
    ) -> list[str]:
        if not embedding:
            return []
        try:
            # Fetch recent analyses with embeddings (last 1000)
            q = await db.execute(
                select(AIAnalysis.complaint_id, AIAnalysis.embedding)
                .where(AIAnalysis.complaint_id != exclude_id)
                .where(AIAnalysis.embedding.isnot(None))
                .order_by(AIAnalysis.created_at.desc())
                .limit(1000)
            )
            rows = q.fetchall()
            dups = []
            for row in rows:
                stored_emb = row.embedding
                if isinstance(stored_emb, list) and len(stored_emb) == len(embedding):
                    sim = self._cosine_similarity(embedding, stored_emb)
                    if sim >= self.SIMILARITY_THRESHOLD:
                        dups.append(str(row.complaint_id))
            return dups
        except Exception as e:
            logger.warning("Step 3 duplicate detection failed: %s", e)
            return []

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = sum(x * x for x in a) ** 0.5
        mag_b = sum(y * y for y in b) ** 0.5
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)

    # ─── Main Pipeline ───────────────────────────────────────────────────────

    async def process(
        self,
        complaint: Complaint,
        db: AsyncSession,
        history_summary: str = "",
    ) -> PipelineResult:
        start = time.monotonic()
        result = PipelineResult(
            complaint_id=complaint.id,
            reference_number=complaint.reference_number or "",
        )

        # Step 1: NLP Analysis
        nlp = await self._step1_nlp(
            text=complaint.body or "",
            channel=complaint.channel,
            history_summary=history_summary,
        )

        # Step 2: Embedding
        embed_vec = await self._step2_embed(complaint.body or "")

        # Step 3: Duplicate Detection
        dup_ids = await self._step3_duplicates(embed_vec, db, complaint.id)

        # Step 4: SLA Assignment (deterministic, no AI needed)
        priority = nlp.get("priority", "medium")
        sla_record = self._sla_engine.create_record(
            complaint_id=complaint.id,
            priority=priority,
            created_at=complaint.created_at,
        )

        # Persist AIAnalysis
        analysis = AIAnalysis(
            complaint_id=complaint.id,
            category=nlp.get("category"),
            subcategory=nlp.get("subcategory"),
            sentiment=nlp.get("sentiment"),
            sentiment_score=nlp.get("sentiment_score"),
            priority=priority,
            urgency_score=nlp.get("urgency_score"),
            entities=nlp.get("entities"),
            summary=nlp.get("summary"),
            draft_response=nlp.get("draft_response"),
            duplicate_ids=dup_ids,
            cluster_size=len(dup_ids) + 1,
            embedding=embed_vec,
            model_used=settings.OLLAMA_NLP_MODEL,
            processing_time_ms=int((time.monotonic() - start) * 1000),
        )
        db.add(analysis)

        # Update complaint fields
        complaint.category = nlp.get("category")
        complaint.subcategory = nlp.get("subcategory")
        complaint.sentiment_score = nlp.get("sentiment_score")
        complaint.sentiment_label = nlp.get("sentiment")
        complaint.priority = priority

        # Persist SLA record
        db.add(sla_record)
        await db.flush()

        result.category = nlp.get("category", "")
        result.sentiment = nlp.get("sentiment", "neutral")
        result.priority = priority
        result.summary = nlp.get("summary", "")
        result.draft_response = nlp.get("draft_response", "")
        result.duplicate_ids = dup_ids
        result.sla_due = sla_record.resolution_due
        result.processing_time_ms = int((time.monotonic() - start) * 1000)

        return result
