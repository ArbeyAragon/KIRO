import { FormEvent, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiGet,
  apiPost,
  type ActionDetailResponse,
  type ActionResponse,
  type ActionStatus,
  type CareAlertResponse,
} from "../lib/api";
import { boardColumn, type BoardColumn, validNextTransitions } from "../lib/actions";

interface PendingTransition {
  action: ActionResponse;
  toStatus: ActionStatus;
}

function newKey(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `action-transition-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function sourcePath(action: ActionResponse): string {
  return action.kind === "hazard" ? "/scan" : "/scam";
}

export function CareDashboard() {
  const { t } = useTranslation();
  const [actions, setActions] = useState<ActionResponse[]>([]);
  const [alerts, setAlerts] = useState<CareAlertResponse[]>([]);
  const [history, setHistory] = useState<ActionDetailResponse | null>(null);
  const [pending, setPending] = useState<PendingTransition | null>(null);
  const [assignee, setAssignee] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const transitionKey = useRef<string | null>(null);

  async function load() {
    try {
      const [actionData, alertData] = await Promise.all([
        apiGet<ActionResponse[]>("/api/actions"),
        apiGet<CareAlertResponse[]>("/api/alerts"),
      ]);
      setActions(actionData);
      setAlerts(alertData);
      setError(null);
    } catch {
      setError(t("dashboard.loadFailed"));
    }
  }

  useEffect(() => {
    void load();
  }, []);

  function openTransition(action: ActionResponse, toStatus: ActionStatus) {
    setPending({ action, toStatus });
    setAssignee(action.assignee ?? "");
    setNote("");
    setError(null);
    transitionKey.current = newKey();
  }

  async function applyTransition(event: FormEvent) {
    event.preventDefault();
    if (!pending) return;
    try {
      await apiPost<ActionResponse>(
        `/api/actions/${pending.action.id}/transition`,
        {
          to_status: pending.toStatus,
          actor_type: "caregiver",
          assignee: pending.toStatus === "assigned" ? assignee : null,
          note: note || null,
        },
        { "Idempotency-Key": transitionKey.current ?? newKey() },
      );
      setPending(null);
      await load();
    } catch {
      setError(t("dashboard.transitionFailed"));
    }
  }

  async function showHistory(action: ActionResponse) {
    try {
      setHistory(await apiGet<ActionDetailResponse>(`/api/actions/${action.id}`));
    } catch {
      setError(t("dashboard.loadFailed"));
    }
  }

  const columns: Record<BoardColumn, ActionResponse[]> = {
    pending: [],
    resolved: [],
    verified: [],
  };
  for (const action of actions) {
    const column = boardColumn(action.status);
    if (column) columns[column].push(action);
  }

  return (
    <section className="page-card dashboard-page">
      <div className="dashboard-title-row">
        <div>
          <h1>{t("dashboard.title")}</h1>
          <p>{t("dashboard.intro")}</p>
        </div>
        <button type="button" onClick={() => void load()}>{t("dashboard.refresh")}</button>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}

      <section aria-labelledby="action-board-heading">
        <h2 id="action-board-heading">{t("dashboard.actionBoard")}</h2>
        <div className="action-board">
          {(["pending", "resolved", "verified"] as BoardColumn[]).map((column) => (
            <section key={column} className="action-column" aria-labelledby={`${column}-heading`}>
              <h3 id={`${column}-heading`}>{t(`dashboard.column.${column}`)}</h3>
              {columns[column].length === 0 && <p>{t("dashboard.emptyColumn")}</p>}
              {columns[column].map((action) => (
                <article key={action.id} className="action-card">
                  <p className="action-status">{t(`dashboard.status.${action.status}`)}</p>
                  <h4>{action.title}</h4>
                  <dl>
                    <div><dt>{t("dashboard.type")}</dt><dd>{action.kind}</dd></div>
                    <div><dt>{t("dashboard.assignee")}</dt><dd>{action.assignee ?? t("dashboard.unassigned")}</dd></div>
                    <div><dt>{t("dashboard.updated")}</dt><dd>{new Date(action.updated_at).toLocaleDateString()}</dd></div>
                  </dl>
                  <Link to={sourcePath(action)}>{t("dashboard.viewSource")}</Link>
                  <button type="button" onClick={() => void showHistory(action)}>{t("dashboard.viewHistory")}</button>
                  <div className="action-card-buttons">
                    {validNextTransitions(action).map((status) => (
                      <button
                        key={status}
                        className={status === "dismissed" ? "danger-outline" : ""}
                        type="button"
                        onClick={() => openTransition(action, status)}
                      >
                        {t(`dashboard.transition.${status}`)}
                      </button>
                    ))}
                  </div>
                  {action.status === "resolved" && action.kind === "hazard" && (
                    <p className="verification-note">{t("dashboard.rescanRequired")}</p>
                  )}
                </article>
              ))}
            </section>
          ))}
        </div>
      </section>

      <section aria-labelledby="alerts-heading">
        <h2 id="alerts-heading">{t("dashboard.alerts")}</h2>
        {alerts.length === 0 ? <p>{t("dashboard.emptyAlerts")}</p> : (
          <ol className="alert-feed">
            {alerts.map((alert) => (
              <li key={alert.id}>
                <strong>{alert.type.replaceAll("_", " ")}</strong>
                <span>{alert.message}</span>
                <time dateTime={alert.created_at}>{new Date(alert.created_at).toLocaleString()}</time>
              </li>
            ))}
          </ol>
        )}
      </section>

      {history && (
        <section className="dialog-backdrop">
          <div className="history-dialog" role="dialog" aria-modal="true" aria-labelledby="history-heading">
            <h2 id="history-heading">{t("dashboard.historyTitle", { title: history.title })}</h2>
            <ol>
              {history.history.map((entry) => (
                <li key={entry.id}>
                  <strong>{entry.to_status}</strong> — {entry.actor_type}
                  {entry.note && <p>{entry.note}</p>}
                  <time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time>
                </li>
              ))}
            </ol>
            <button type="button" onClick={() => setHistory(null)}>{t("dashboard.close")}</button>
          </div>
        </section>
      )}

      {pending && (
        <section className="dialog-backdrop">
          <form className="history-dialog" role="dialog" aria-modal="true" aria-labelledby="transition-heading" onSubmit={(event) => void applyTransition(event)}>
            <h2 id="transition-heading">{t("dashboard.confirmTransition", { status: t(`dashboard.status.${pending.toStatus}`) })}</h2>
            <p>{pending.action.title}</p>
            {pending.toStatus === "assigned" && (
              <label>{t("dashboard.assignee")}<input required value={assignee} onChange={(event) => setAssignee(event.target.value)} /></label>
            )}
            {["resolved", "verified", "dismissed"].includes(pending.toStatus) && (
              <label>{t("dashboard.note")}<textarea required={pending.toStatus === "verified"} value={note} onChange={(event) => setNote(event.target.value)} /></label>
            )}
            <div className="dialog-actions">
              <button type="button" onClick={() => setPending(null)}>{t("dashboard.cancel")}</button>
              <button type="submit">{t("dashboard.confirm")}</button>
            </div>
          </form>
        </section>
      )}
    </section>
  );
}
