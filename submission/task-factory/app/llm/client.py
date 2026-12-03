"""Provider-independent LLM client with JSON validation, retries, and usage tracking."""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

from app.config import LLMConfig
from app.llm.providers import LLMConfigurationError, redact_secret, resolve_litellm_model

logger = logging.getLogger(__name__)


@dataclass
class LLMUsageStats:
    """Accumulated token and cost metrics across LLM calls."""

    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    call_history: list[dict[str, Any]] = field(default_factory=list)

    def record(
        self,
        *,
        stage: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cost_usd: float = 0.0,
        duration_sec: float = 0.0,
    ) -> None:
        self.calls += 1
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.total_tokens += prompt_tokens + completion_tokens
        self.estimated_cost_usd += cost_usd
        self.call_history.append(
            {
                "stage": stage,
                "model": model,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost_usd": round(cost_usd, 6),
                "duration_sec": round(duration_sec, 3),
            }
        )


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from an LLM response, stripping markdown code fences if present."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fence_match:
        text = fence_match.group(1).strip()
    return json.loads(text)


class LLMClient:
    """Sequential, retry-capable LLM client backed by litellm."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.usage = LLMUsageStats()

    def ensure_ready(self) -> str:
        """Validate configuration and return resolved litellm model name."""
        return resolve_litellm_model(self.config)

    def complete_json(
        self,
        *,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        required_keys: tuple[str, ...] = (),
    ) -> Any:
        """Call the configured LLM and return validated JSON."""
        model_name = self.ensure_ready()
        try:
            import litellm

            litellm.drop_params = True
        except ImportError as exc:
            raise LLMConfigurationError("litellm is not installed in the active environment.") from exc

        logger.info(
            "LLM call stage=%s model=%s key=%s",
            stage,
            model_name,
            redact_secret(self.config.api_key),
        )

        last_error: Exception | None = None
        for attempt in range(1, self.config.max_retries + 1):
            start = time.perf_counter()
            try:
                kwargs: dict[str, Any] = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "api_key": self.config.api_key,
                    "temperature": self.config.temperature,
                    "timeout": self.config.timeout_sec,
                    "response_format": {"type": "json_object"},
                }
                if self.config.base_url:
                    kwargs["api_base"] = self.config.base_url

                response = litellm.completion(**kwargs)
                duration = time.perf_counter() - start
                content = response.choices[0].message.content or ""
                parsed = extract_json_payload(content)

                if required_keys and isinstance(parsed, dict):
                    missing = [k for k in required_keys if k not in parsed]
                    if missing:
                        raise ValueError(f"LLM JSON missing required keys: {missing}")

                usage = getattr(response, "usage", None)
                prompt_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
                comp_tok = int(getattr(usage, "completion_tokens", 0) or 0)
                cost = 0.0
                try:
                    cost = float(litellm.completion_cost(completion_response=response) or 0.0)
                except Exception:
                    cost = 0.0

                self.usage.record(
                    stage=stage,
                    model=model_name,
                    prompt_tokens=prompt_tok,
                    completion_tokens=comp_tok,
                    cost_usd=cost,
                    duration_sec=duration,
                )
                return parsed
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "LLM call failed stage=%s attempt=%d/%d error=%s",
                    stage,
                    attempt,
                    self.config.max_retries,
                    type(exc).__name__,
                )
                if attempt < self.config.max_retries:
                    time.sleep(min(4.0 * attempt, 20.0))

        raise RuntimeError(
            f"LLM stage '{stage}' failed after {self.config.max_retries} attempts: {last_error}"
        ) from last_error
