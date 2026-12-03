"""State-free Scam Shield analysis service."""

import hashlib
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Protocol

from app.config import Settings
from app.models import (
    Language,
    NewScamCheck,
    ResultSource,
    ScamCheckResponse,
    ScamModelOutput,
    ScamRisk,
    SourceKind,
)
from app.repo import Repository
from app.services.scam_rules import check_scam_rules, max_risk
from app.services.scam_security import ScamPrompt, build_scam_prompt

LOW_SUMMARY_EN = "No strong warning signs found. Verify through an official channel."
LOW_SUMMARY_ES = "No se encontraron señales de alerta claras. Verifica mediante un canal oficial."
FALLBACK_MESSAGE = "AI analysis unavailable, showing demo data"


class ScamExplainer(Protocol):
    """Read-only model boundary; implementations receive no state tools."""

    def explain(self, prompt: ScamPrompt) -> Mapping[str, object]: ...


def _summary(risk: ScamRisk, language: Language) -> str:
    if risk is ScamRisk.LOW:
        return LOW_SUMMARY_ES if language is Language.ES else LOW_SUMMARY_EN
    if risk is ScamRisk.MEDIUM:
        return (
            "Se encontraron señales de alerta. Pausa y verifica."
            if language is Language.ES
            else "Warning signs found. Pause and verify."
        )
    return (
        "Se encontraron señales de alerta graves. No respondas ni pagues."
        if language is Language.ES
        else "Strong warning signs found. Do not reply or pay."
    )


def _recommended_action(risk: ScamRisk, language: Language) -> str:
    if language is Language.ES:
        return {
            ScamRisk.LOW: "Usa los datos de contacto de una fuente oficial para verificarlo.",
            ScamRisk.MEDIUM: "No uses el enlace. Contacta a la organización por un canal oficial.",
            ScamRisk.HIGH: "Detente, no compartas datos y pide ayuda a tu familia.",
        }[risk]
    return {
        ScamRisk.LOW: "Use contact details from an official source to verify it.",
        ScamRisk.MEDIUM: "Do not use the link. Contact the organization through an official channel.",
        ScamRisk.HIGH: "Stop, share no details, and ask your family for help.",
    }[risk]


def _redacted_excerpt(text: str) -> str:
    excerpt = text[:200]
    excerpt = re.sub(r"https?://\S+|www\.\S+", "[link]", excerpt, flags=re.I)
    excerpt = re.sub(r"\b\d{4,}\b", "[number]", excerpt)
    return excerpt


class ScamService:
    """Combine deterministic rules with an optional read-only explanation."""

    def __init__(
        self,
        repository: Repository,
        settings: Settings,
        explainer: ScamExplainer | None = None,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._explainer = explainer

    def check(self, text: str, language: Language) -> ScamCheckResponse:
        floor, rule_matches = check_scam_rules(text)
        deterministic_warnings = [match.warning(language) for match in rule_matches]
        risk = floor
        warnings = deterministic_warnings.copy()
        recommended_action = _recommended_action(risk, language)

        if self._settings.mock_mode:
            source = ResultSource(kind=SourceKind.MOCK, label="Demo result")
        else:
            source = self._live_or_fallback(
                text,
                language,
                floor,
                deterministic_warnings,
            )
            if source[0] is not None:
                output, provenance = source
                assert output is not None
                risk = max_risk(floor, output.risk)
                warnings = list(dict.fromkeys(deterministic_warnings + output.warning_signs))
                recommended_action = output.recommended_action
                source = provenance
            else:
                _, provenance = source
                source = provenance

        if risk is not ScamRisk.LOW and not warnings:
            # This cannot happen for deterministic medium/high results. It also
            # protects against future explainers producing unsupported output.
            warnings = [
                "Review this message through an official channel."
                if language is Language.EN
                else "Revisa este mensaje mediante un canal oficial."
            ]

        created_at = datetime.now(timezone.utc)
        persisted = self._repository.add_scam_check(
            NewScamCheck(
                input_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                excerpt=_redacted_excerpt(text),
                risk=risk,
                rule_hits=[match.rule_id for match in rule_matches],
                summary=_summary(risk, language),
                warning_signs=warnings,
                recommended_action=(
                    _recommended_action(risk, language)
                    if source.kind is not SourceKind.REAL
                    else recommended_action
                ),
                source=source,
                created_at=created_at,
            )
        )
        return ScamCheckResponse(
            id=persisted.id,
            risk=persisted.risk,
            rule_hits=persisted.rule_hits,
            summary=persisted.summary,
            warning_signs=persisted.warning_signs,
            recommended_action=persisted.recommended_action,
            source=persisted.source,
        )

    def _live_or_fallback(
        self,
        text: str,
        language: Language,
        floor: ScamRisk,
        deterministic_warnings: list[str],
    ) -> tuple[ScamModelOutput | None, ResultSource]:
        try:
            if self._explainer is None:
                raise RuntimeError("No live Scam explainer is configured.")
            raw = self._explainer.explain(build_scam_prompt(text, language))
            output = ScamModelOutput.model_validate(raw)
            final_risk = max_risk(floor, output.risk)
            if final_risk is not ScamRisk.LOW and not (
                deterministic_warnings or output.warning_signs
            ):
                raise ValueError("A non-low result requires a warning sign.")
            return output, ResultSource(
                kind=SourceKind.REAL,
                label="Live AI",
                model_id=self._settings.bedrock_model_id,
            )
        except Exception:
            # The provider boundary fails closed into visibly labelled demo data.
            return None, ResultSource(
                kind=SourceKind.FALLBACK,
                label="Demo result",
                message=FALLBACK_MESSAGE,
            )
