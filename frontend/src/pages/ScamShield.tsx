import { FormEvent, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { EthicsNotice } from "../components/EthicsNotice";
import { SourceBadge } from "../components/SourceBadge";
import {
  apiPost,
  type ActionResponse,
  type ScamCheckResponse,
} from "../lib/api";

function newKey(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `scam-action-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function ScamShield() {
  const { t, i18n } = useTranslation();
  const [text, setText] = useState("");
  const [result, setResult] = useState<ScamCheckResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [actionState, setActionState] = useState<"idle" | "sending" | "created" | "failed">("idle");
  const actionKey = useRef<string | null>(null);

  async function checkMessage(event: FormEvent) {
    event.preventDefault();
    const normalized = text.trim();
    if (!normalized || normalized.length > 5000) {
      setError(t(normalized.length > 5000 ? "scam.tooLong" : "scam.required"));
      return;
    }
    setChecking(true);
    setError(null);
    setResult(null);
    setActionState("idle");
    actionKey.current = null;
    try {
      const response = await apiPost<ScamCheckResponse>("/api/scam/check", {
        text: normalized,
        lang: i18n.language.startsWith("es") ? "es" : "en",
      });
      setResult(response);
    } catch {
      setError(t("scam.checkFailed"));
    } finally {
      setChecking(false);
    }
  }

  async function askFamily() {
    if (!result || result.risk !== "high") return;
    const key = actionKey.current ?? newKey();
    actionKey.current = key;
    setActionState("sending");
    try {
      await apiPost<ActionResponse>(
        "/api/actions",
        {
          source_type: "scam_check",
          source_id: result.id,
          title: t("scam.actionTitle"),
          actor_type: "senior",
        },
        { "Idempotency-Key": key },
      );
      setActionState("created");
    } catch {
      setActionState("failed");
    }
  }

  return (
    <section className="page-card scam-page">
      <h1>{t("scam.title")}</h1>
      <p>{t("scam.intro")}</p>
      <form onSubmit={(event) => void checkMessage(event)}>
        <label htmlFor="scam-text">{t("scam.label")}</label>
        <textarea
          id="scam-text"
          rows={8}
          maxLength={5001}
          value={text}
          onChange={(event) => setText(event.target.value)}
          aria-describedby="scam-character-count"
        />
        <p id="scam-character-count" className="character-count">
          {t("scam.characters", { count: text.length })}
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary-button" type="submit" disabled={checking}>
          {t(checking ? "scam.checking" : "scam.check")}
        </button>
      </form>

      {result && (
        <section className="result-panel" aria-labelledby="scam-result-heading">
          <div className="result-heading-row">
            <h2 id="scam-result-heading">{t(`scam.risk.${result.risk}`)}</h2>
            <SourceBadge source={result.source} />
          </div>
          <p className="result-summary">{result.summary}</p>
          {result.rule_hits.length > 0 && (
            <p className="rule-evidence">
              {t("scam.ruleEvidence", { count: result.rule_hits.length })}
            </p>
          )}
          {result.warning_signs.length > 0 && (
            <>
              <h3>{t("scam.warningSigns")}</h3>
              <ul>
                {result.warning_signs.map((warning) => <li key={warning}>{warning}</li>)}
              </ul>
            </>
          )}
          <h3>{t("scam.nextStep")}</h3>
          <p>{result.recommended_action}</p>

          {result.risk === "high" && actionState !== "created" && (
            <button
              className="family-help-button"
              type="button"
              disabled={actionState === "sending"}
              onClick={() => void askFamily()}
            >
              {t(actionState === "failed" ? "scam.retryFamily" : "scam.askFamily")}
            </button>
          )}
          {actionState === "created" && (
            <p className="action-confirmation" role="status">{t("scam.familyCreated")}</p>
          )}
          {actionState === "failed" && (
            <p className="form-error" role="alert">{t("scam.familyFailed")}</p>
          )}
          <EthicsNotice />
        </section>
      )}
    </section>
  );
}
