"""Configuration contract for the future shared OpenAI-compatible transport.

No SDK, HTTP request, model selection or credential discovery runs here.
"""
from dataclasses import dataclass, field
from typing import Mapping, Protocol, Sequence
from urllib.parse import urlsplit


@dataclass(frozen=True)
class ProviderConfig:
    provider: str = "groq"
    model: str = ""
    base_url: str = ""
    api_key: str = field(default="", repr=False)
    external_enabled: bool = False

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "ProviderConfig":
        provider = env.get("LLM_PROVIDER", "groq").strip().lower()
        if provider not in ("groq", "openrouter"):
            raise ValueError("LLM_PROVIDER_INVALID")
        flag = env.get("LLM_EXTERNAL_ENABLED", "false").lower()
        if flag not in ("true", "false"):
            raise ValueError("LLM_ENABLE_FLAG_INVALID")
        base = env.get("LLM_BASE_URL", "").strip()
        if base:
            parsed = urlsplit(base)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise ValueError("LLM_BASE_URL_INVALID")
        return cls(provider, env.get("LLM_MODEL", "").strip(), base,
                   env.get("LLM_API_KEY", ""), flag == "true")


class OpenAICompatibleTransport(Protocol):
    """One future transport boundary; no network implementation in Phase 1B."""
    def complete(self, messages: Sequence[Mapping[str, str]], config: ProviderConfig) -> Mapping[str, object]: ...
