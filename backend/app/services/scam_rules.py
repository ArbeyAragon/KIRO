"""Deterministic warning-sign rules that models cannot override."""

import re
from dataclasses import dataclass

from app.models import Language, ScamRisk


@dataclass(frozen=True)
class RuleMatch:
    """One deterministic warning sign."""

    rule_id: str
    risk: ScamRisk
    warning_en: str
    warning_es: str

    def warning(self, language: Language) -> str:
        return self.warning_es if language is Language.ES else self.warning_en


_PATTERNS: tuple[tuple[str, re.Pattern[str], ScamRisk, str, str], ...] = (
    (
        "credential_request",
        re.compile(r"\b(password|passcode|pin|one[- ]?time code|verification code|otp)\b", re.I),
        ScamRisk.HIGH,
        "It asks for a password, PIN or security code.",
        "Solicita una contraseña, PIN o código de seguridad.",
    ),
    (
        "bank_detail_request",
        re.compile(r"\b(bank details?|account number|card number|cvv|routing number|bank transfer)\b", re.I),
        ScamRisk.HIGH,
        "It asks for banking or card details.",
        "Solicita datos bancarios o de la tarjeta.",
    ),
    (
        "unusual_payment",
        re.compile(r"\b(gift cards?|bitcoin|crypto(?:currency)?|ethereum|usdt)\b", re.I),
        ScamRisk.HIGH,
        "It requests gift cards or cryptocurrency.",
        "Solicita tarjetas de regalo o criptomonedas.",
    ),
    (
        "urgent_pressure",
        re.compile(r"\b(urgent|immediately|act now|right now|today only|account (?:will be )?(?:closed|suspended|locked)|final warning)\b", re.I),
        ScamRisk.MEDIUM,
        "It pressures you to act urgently.",
        "Te presiona para actuar con urgencia.",
    ),
    (
        "external_link",
        re.compile(r"(?:https?://|www\.|\b[a-z0-9-]+\.(?:com|net|org|co|io|link|click)\b)", re.I),
        ScamRisk.MEDIUM,
        "It includes a link that should be checked independently.",
        "Incluye un enlace que debe verificarse por separado.",
    ),
)

_RISK_ORDER = {ScamRisk.LOW: 0, ScamRisk.MEDIUM: 1, ScamRisk.HIGH: 2}


def max_risk(*risks: ScamRisk) -> ScamRisk:
    """Return the strongest bounded risk."""

    return max(risks, key=_RISK_ORDER.__getitem__, default=ScamRisk.LOW)


def check_scam_rules(text: str) -> tuple[ScamRisk, list[RuleMatch]]:
    """Return deterministic evidence and its minimum risk."""

    matches = [
        RuleMatch(rule_id, risk, warning_en, warning_es)
        for rule_id, pattern, risk, warning_en, warning_es in _PATTERNS
        if pattern.search(text)
    ]
    ids = {match.rule_id for match in matches}
    floor = max_risk(*(match.risk for match in matches))
    if {"urgent_pressure", "external_link"}.issubset(ids):
        floor = ScamRisk.HIGH
    return floor, matches
