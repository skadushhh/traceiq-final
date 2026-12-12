"""Official Google Gemini API client using google-genai SDK with strict validation and bounded retries."""

from __future__ import annotations

import json
import time
from typing import Any

from pydantic import ValidationError

from backend.config import Settings
from backend.models.schemas import RawAIAnalysisPayload


class GeminiUnavailableError(RuntimeError):
    """Raised when Gemini is unconfigured, rate-limited, unreachable, or returns invalid output."""


SYSTEM_INSTRUCTION = """You are TRACEIQ, an SRE root-cause investigation assistant for cloud-native systems.

STRICT RULES:
1. Only cite evidence IDs that appear verbatim in the provided `evidence` array. NEVER invent or guess evidence IDs.
2. Clearly separate observed facts from investigative hypotheses. Never state an unverified root cause as absolute fact.
3. Confidence scores (0.0 to 1.0) are investigative estimates based on telemetry strength, NOT probability guarantees.
4. Provide 2 to 3 ranked hypotheses when evidence exists (or 1 low-confidence inconclusive hypothesis if telemetry is missing).
5. Explicitly list missing evidence, contradicting evidence (if any), alternative explanations, and read-only diagnostic steps.
6. Never recommend automated restarts or unapproved production mutations; all diagnostic steps must be safe, read-only, or explicitly require engineer verification.
7. Return strictly valid JSON matching the requested schema.
"""


class GeminiInvestigatorClient:
    """Thin, safe wrapper around the official google-genai SDK."""

    def __init__(self, cfg: Settings) -> None:
        self.cfg = cfg

    def analyze(self, context_payload: dict[str, Any]) -> RawAIAnalysisPayload:
        if not self.cfg.gemini_configured:
            raise GeminiUnavailableError("GEMINI_API_KEY is not configured in backend environment.")

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise GeminiUnavailableError(f"google-genai SDK unavailable: {exc}") from exc

        prompt = (
            "Analyze the following redacted, OpenTelemetry-normalized incident context and return "
            "structured JSON with keys: executive_summary, hypotheses (array of objects with title, "
            "explanation, affected_service, confidence_score, confidence_rationale, supporting_evidence_ids, "
            "contradicting_evidence_ids, missing_evidence, suggested_diagnostic_steps), "
            "alternative_explanations, uncertainty_notes.\n\n"
            f"INCIDENT CONTEXT:\n{json.dumps(context_payload, indent=2)}"
        )

        last_error: Exception | None = None
        attempts = max(1, self.cfg.gemini_max_retries + 1)

        for attempt in range(attempts):
            try:
                client = genai.Client(
                    api_key=self.cfg.gemini_api_key,
                    http_options=types.HttpOptions(timeout=self.cfg.gemini_timeout_seconds * 1000),
                )
                response = client.models.generate_content(
                    model=self.cfg.gemini_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.2,
                        response_mime_type="application/json",
                        response_schema=RawAIAnalysisPayload,
                    ),
                )
                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise GeminiUnavailableError("Gemini returned an empty response.")
                return RawAIAnalysisPayload.model_validate_json(raw_text)
            except ValidationError as exc:
                last_error = exc
                # Do not endlessly retry schema errors beyond max_retries
            except Exception as exc:  # noqa: BLE001 - capture SDK HTTP, quota, timeout, auth errors
                last_error = exc
                message = str(exc).lower()
                if any(token in message for token in ("api key", "permission", "unauthenticated", "403", "401")):
                    raise GeminiUnavailableError(f"Gemini authentication error: {exc}") from exc

            if attempt < attempts - 1:
                time.sleep(min(2.0, 0.5 * (attempt + 1)))

        raise GeminiUnavailableError(f"Gemini analysis failed after {attempts} attempt(s): {last_error}")
