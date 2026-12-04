import {
  AlertOctagon,
  AlertTriangle,
  Info,
  Search,
  Sparkles,
  UsersRound,
} from "lucide-react";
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

  const examples = ["bank", "prize", "legit"] as const;

  function updateText(value: string) {
    setText(value);
    setError(null);
    setResult(null);
    setActionState("idle");
    actionKey.current = null;
  }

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

  const RiskIcon = result?.risk === "high"
    ? AlertOctagon
    : result?.risk === "medium"
      ? AlertTriangle
      : Info;

  return (
    <section className="feature-page scam-page">
      <header className="page-heading">
        <span className="page-heading-icon" aria-hidden="true"><Search size={30} /></span>
        <div>
          <p className="eyebrow">{t("scam.eyebrow")}</p>
          <h1>{t("scam.title")}</h1>
          <p>{t("scam.intro")}</p>
        </div>
      </header>

      <div className="scam-workspace">
        <form className="input-panel" onSubmit={(event) => void checkMessage(event)}>
          <div className="example-section">
            <span><Sparkles size={20} aria-hidden="true" /> {t("scam.examples.title")}</span>
            <div className="example-chips">
              {examples.map((example) => (
                <button
                  key={example}
                  type="button"
                  className="example-chip"
                  onClick={() => updateText(t(`scam.examples.${example}.text`))}
                >
                  {t(`scam.examples.${example}.label`)}
                </button>
              ))}
            </div>
          </div>

          <label htmlFor="scam-text">{t("scam.label")}</label>
          <textarea
            id="scam-text"
            rows={8}
            maxLength={5001}
            value={text}
            onChange={(event) => updateText(event.target.value)}
            aria-describedby="scam-character-count"
          />
          <p id="scam-character-count" className="character-count">
            {t("scam.characters", { count: text.length })}
          </p>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="primary-button" type="submit" disabled={checking}>
            <Search size={22} aria-hidden="true" />
            {t(checking ? "scam.checking" : "scam.check")}
          </button>
        </form>

        {result && (
          <section className={`result-panel risk-result risk-${result.risk}`} aria-labelledby="scam-result-heading" aria-live="polite">
            <div className="result-heading-row">
              <div className="risk-heading">
                <span className="risk-icon" aria-hidden="true"><RiskIcon size={30} /></span>
                <div>
                  <span className="risk-kicker">{t("scam.resultLabel")}</span>
                  <h2 id="scam-result-heading">{t(`scam.risk.${result.risk}`)}</h2>
                </div>
              </div>
              <SourceBadge source={result.source} />
            </div>
            <p className="result-summary">{result.summary}</p>
            {result.rule_hits.length > 0 && (
              <p className="rule-evidence">
                {t("scam.ruleEvidence", { count: result.rule_hits.length })}
              </p>
            )}
            {result.warning_signs.length > 0 && (
              <div className="result-section">
                <h3>{t("scam.warningSigns")}</h3>
                <ul className="warning-list">
                  {result.warning_signs.map((warning) => (
                    <li key={warning}><AlertTriangle size={20} aria-hidden="true" /> <span>{warning}</span></li>
                  ))}
                </ul>
              </div>
            )}
            <div className="recommended-action">
              <h3>{t("scam.nextStep")}</h3>
              <p>{result.recommended_action}</p>
            </div>

            {result.risk === "high" && actionState !== "created" && (
              <button
                className="family-help-button"
                type="button"
                disabled={actionState === "sending"}
                onClick={() => void askFamily()}
              >
                <UsersRound size={22} aria-hidden="true" />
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
      </div>
    </section>
  );
}
