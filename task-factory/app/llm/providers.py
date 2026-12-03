"""Provider normalization and credential resolution without exposing secrets."""

from __future__ import annotations

from app.config import LLMConfig

PROVIDER_PREFIXES = {
    "openai": "openai",
    "anthropic": "anthropic",
    "gemini": "gemini",
    "google": "gemini",
    "azure": "azure",
    "groq": "groq",
    "mistral": "mistral",
    "openrouter": "openrouter",
    "ollama": "ollama",
    "deepseek": "deepseek",
}


class LLMConfigurationError(RuntimeError):
    """Raised when required LLM credentials or model settings are missing."""


def resolve_litellm_model(config: LLMConfig) -> str:
    """Return a litellm-compatible model identifier (e.g., 'openai/gpt-4o')."""
    if not config.is_configured:
        missing = ", ".join(config.missing_fields())
        raise LLMConfigurationError(
            f"Missing required LLM configuration: {missing}. "
            "Set them in task-factory/.env or environment variables."
        )

    provider = config.provider.strip().lower()
    model = config.model.strip()
    if "/" in model:
        return model
    prefix = PROVIDER_PREFIXES.get(provider, provider)
    return f"{prefix}/{model}"


def redact_secret(value: str) -> str:
    """Redact API keys for safe logging."""
    if not value:
        return "<unset>"
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-2:]}"
