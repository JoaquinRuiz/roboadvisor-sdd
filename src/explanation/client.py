"""Cliente del LLM local (Ollama) en localhost.

Es inyectable y mockeable: los tests nunca requieren un modelo arrancado.
Lanza errores tipados que el servicio traduce en degradación limpia (FR-017).
"""

from __future__ import annotations

from typing import Protocol

import httpx


class LLMUnavailable(RuntimeError):
    """El modelo local no está disponible."""


class LLMTimeout(RuntimeError):
    """El modelo local no respondió a tiempo."""


class LLMClient(Protocol):
    def generate(self, prompt: str) -> str: ...


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout_s: int = 30):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s

    def generate(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": False}
        try:
            resp = httpx.post(url, json=payload, timeout=self.timeout_s)
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMTimeout(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailable(str(exc)) from exc
        data = resp.json()
        return data.get("response", "").strip()
