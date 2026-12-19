from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async client for local Ollama inference with honest health checks and graceful fallback."""

    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.primary_model = settings.OLLAMA_MODEL
        self.fallback_model = settings.OLLAMA_FALLBACK_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT_SECONDS

    async def check_health(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "service": "ollama",
            "base_url": self.base_url,
            "reachable": False,
            "configured_model": self.primary_model,
            "fallback_model": self.fallback_model,
            "active_model": None,
            "installed_models": [],
            "mode": "guided_fallback",
            "message": "",
        }
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                result["reachable"] = True
                result["installed_models"] = models
                for candidate in (self.primary_model, self.fallback_model):
                    if any(m == candidate or m.startswith(candidate.split(":")[0]) for m in models):
                        result["active_model"] = candidate
                        result["mode"] = "ollama"
                        break
                if result["active_model"]:
                    result["message"] = f"Ollama reachable with model '{result['active_model']}'."
                else:
                    result["message"] = (
                        f"Ollama is running, but neither '{self.primary_model}' nor "
                        f"'{self.fallback_model}' is pulled yet. Using verified guided assistant."
                    )
        except Exception as exc:
            result["message"] = (
                f"Ollama daemon not reachable ({exc.__class__.__name__}). "
                "Using verified deterministic guided assistant."
            )
        return result

    async def chat_json(
        self,
        *,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
    ) -> Optional[Dict[str, Any]]:
        health = await self.check_health()
        if not health["active_model"]:
            return None

        payload = {
            "model": health["active_model"],
            "messages": [{"role": "system", "content": system_prompt}, *messages[-10:]],
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature},
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                content = resp.json().get("message", {}).get("content", "")
                parsed = json.loads(content)
                if isinstance(parsed, dict):
                    parsed["_model"] = health["active_model"]
                    return parsed
        except Exception as exc:
            logger.warning("Ollama inference failed, falling back to guided engine: %s", exc)
        return None


ollama_client = OllamaClient()
