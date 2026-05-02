"""
OmniResolve v2 — Ollama AI Client
Wraps the Ollama REST API with retry logic and structured JSON output.
"""
import json
import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, before_sleep_log

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async Ollama client with retry and JSON extraction."""

    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=timeout)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def generate_json(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.1,
        system: str | None = None,
    ) -> dict:
        """Generate a structured JSON response from Ollama."""
        payload: dict = {
            "model": model,
            "prompt": prompt,
            "format": "json",
            "options": {"temperature": temperature},
            "stream": False,
        }
        if system:
            payload["system"] = system

        response = await self.client.post(
            f"{self.base_url}/api/generate", json=payload
        )
        response.raise_for_status()
        raw = response.json()["response"]

        # Strip markdown code fences if model adds them
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        return json.loads(raw)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def generate_text(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.3,
        system: str | None = None,
    ) -> str:
        """Generate a free-text response from Ollama."""
        payload: dict = {
            "model": model,
            "prompt": prompt,
            "options": {"temperature": temperature},
            "stream": False,
        }
        if system:
            payload["system"] = system

        response = await self.client.post(
            f"{self.base_url}/api/generate", json=payload
        )
        response.raise_for_status()
        return response.json()["response"].strip()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        """Generate an embedding vector from Ollama."""
        response = await self.client.post(
            f"{self.base_url}/api/embeddings",
            json={"model": model, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]

    async def health_check(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False

    async def aclose(self):
        await self.client.aclose()
