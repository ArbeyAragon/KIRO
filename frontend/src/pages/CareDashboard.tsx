import {
  BadgeCheck,
  Bell,
  ClipboardList,
  Clock3,
  Eye,
  Heart,
  House,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Siren,
  UserRoundCheck,
  UsersRound,
  Wrench,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { EthicsNotice } from "../components/EthicsNotice";
import { useMediaQuery } from "../hooks/useMediaQuery";
import { boardColumn, type BoardColumn, validNextTransitions } from "../lib/actions";
import {
  apiGet,
  apiPost,
  type ActionDetailResponse,
  type ActionResponse,
  type ActionStatus,
  type CareAlertResponse,
} from "../lib/api";
import { fallbackTitleCase, formatCalendarDate, formatRelativeTime } from "../lib/format";

interface PendingTransition {
  action: ActionResponse;
  toStatus: ActionStatus;
}

type Icon = LucideIcon;

const statusIcons: Record<ActionStatus, Icon> = {
  detected: Eye,
  confirmed: BadgeCheck,
  assigned: UserRoundCheck,
  resolved: Wrench,
  verified: ShieldCheck,
  dismissed: XCircle,
};

const alertIcons: Record<string, Icon> = {
  sos: Siren,
  low_mood: Heart,
  scam_high: ShieldAlert,
  unsafe_home: House,
};

function newKey(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `action-transition-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function sourcePath(action: ActionResponse): string {
  return action.kind === "hazard" ? "/scan" : "/scam";
}

export function CareDashboard() {
  const { t, i18n } = useTranslation();
  const mobile = useMediaQuery("(max-width: 47.99rem)");
  const [actions, setActions] = useState<ActionResponse[]>([]);
  const [alerts, setAlerts] = useState<CareAlertResponse[]>([]);
  const [activeColumn, setActiveColumn] = useState<BoardColumn>("pending");
  const [history, setHistory] = useState<ActionDetailResponse | null>(null);
  const [pending, setPending] = useState<PendingTransition | null>(null);
  const [assignee, setAssignee] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const transitionKey = useRef<string | null>(null);

  async function load() {
    setLoading(true);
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
    } finally {
      setLoading(false);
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

  const locale = i18n.resolvedLanguage ?? i18n.language;
  const columnOrder: BoardColumn[] = ["pending", "resolved", "verified"];

  function renderColumn(column: BoardColumn) {
    return (
      <section
        key={column}
        className="action-column"
        aria-labelledby={`${column}-heading`}
        role={mobile ? "tabpanel" : "region"}
        id={`board-panel-${column}`}
      >
        <h3 id={`${column}-heading`}>{t(`dashboard.column.${column}`)}</h3>
        {columns[column].length === 0 && <p className="empty-state">{t("dashboard.emptyColumn")}</p>}
        {columns[column].map((action) => {
          const StatusIcon = statusIcons[action.status];
          return (
            <article key={action.id} className="action-card">
              <span className={`action-status status-${action.status}`}>
                <StatusIcon size={18} aria-hidden="true" />
                {t(`dashboard.status.${action.status}`)}
              </span>
              <h4>{action.title}</h4>
              <div className="action-meta">
                <span>{t(`dashboard.kind.${action.kind}`)}</span>
                <span>{action.assignee ?? t("dashboard.unassigned")}</span>
                <time dateTime={action.updated_at} title={new Date(action.updated_at).toLocaleString(locale)}>
                  {formatCalendarDate(action.updated_at, locale)}
                </time>
              </div>
              <div className="card-links">
                <Link to={sourcePath(action)}>{t("dashboard.viewSource")}</Link>
                <button type="button" onClick={() => void showHistory(action)}>{t("dashboard.viewHistory")}</button>
              </div>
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
          );
        })}
      </section>
    );
  }

  return (
    <section className="feature-page dashboard-page" aria-busy={loading}>
      <header className="page-heading dashboard-heading">
        <span className="page-heading-icon" aria-hidden="true"><UsersRound size={30} /></span>
        <div>
          <p className="eyebrow">{t("dashboard.eyebrow")}</p>
          <h1>{t("dashboard.title")}</h1>
          <p>{t("dashboard.intro")}</p>
        </div>
        <button className="icon-label-button refresh-button" type="button" onClick={() => void load()}>
          <RefreshCw size={20} aria-hidden="true" /> {t("dashboard.refresh")}
        </button>
      </header>
      {error && <p className="form-error" role="alert">{error}</p>}

      <dl className="dashboard-summary" aria-label={t("dashboard.summaryLabel")}>
        <div><ClipboardList aria-hidden="true" /><dt>{t("dashboard.column.pending")}</dt><dd>{columns.pending.length}</dd></div>
        <div><Clock3 aria-hidden="true" /><dt>{t("dashboard.awaitingVerification")}</dt><dd>{columns.resolved.length}</dd></div>
        <div><ShieldCheck aria-hidden="true" /><dt>{t("dashboard.column.verified")}</dt><dd>{columns.verified.length}</dd></div>
        <div><Bell aria-hidden="true" /><dt>{t("dashboard.alertsThisWeek")}</dt><dd>{alerts.length}</dd></div>
      </dl>

      <section aria-labelledby="action-board-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("dashboard.boardEyebrow")}</p>
            <h2 id="action-board-heading">{t("dashboard.actionBoard")}</h2>
          </div>
        </div>

        {mobile && (
          <div className="board-tabs" role="tablist" aria-label={t("dashboard.actionBoard")}>
            {columnOrder.map((column) => (
              <button
                key={column}
                type="button"
                role="tab"
                aria-selected={activeColumn === column}
                aria-controls={`board-panel-${column}`}
                onClick={() => setActiveColumn(column)}
              >
                <span>{t(`dashboard.column.${column}`)}</span>
                <strong>{columns[column].length}</strong>
              </button>
            ))}
          </div>
        )}

        <div className="action-board">
          {(mobile ? [activeColumn] : columnOrder).map(renderColumn)}
        </div>
      </section>

      <section className="alerts-section" aria-labelledby="alerts-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("dashboard.alertsEyebrow")}</p>
            <h2 id="alerts-heading">{t("dashboard.alerts")}</h2>
          </div>
        </div>
        {alerts.length === 0 ? <p className="empty-state">{t("dashboard.emptyAlerts")}</p> : (
          <ol className="alert-feed">
            {alerts.map((alert) => {
              const AlertIcon = alertIcons[alert.type] ?? Bell;
              const labelKey = `dashboard.alertType.${alert.type}`;
              const translated = t(labelKey);
              const label = translated === labelKey ? fallbackTitleCase(alert.type) : translated;
              return (
                <li key={alert.id}>
                  <span className={`alert-icon alert-${alert.type}`} aria-hidden="true"><AlertIcon size={22} /></span>
                  <div><strong>{label}</strong><span>{alert.message}</span></div>
                  <time dateTime={alert.created_at} title={new Date(alert.created_at).toLocaleString(locale)}>
                    {formatRelativeTime(alert.created_at, locale)}
                  </time>
                </li>
              );
            })}
          </ol>
        )}
      </section>

      <EthicsNotice />

      {history && (
        <section className="dialog-backdrop">
          <div className="history-dialog" role="dialog" aria-modal="true" aria-labelledby="history-heading">
            <h2 id="history-heading">{t("dashboard.historyTitle", { title: history.title })}</h2>
            <ol>
              {history.history.map((entry) => (
                <li key={entry.id}>
                  <strong>{t(`dashboard.status.${entry.to_status}`)}</strong> — {entry.actor_type}
                  {entry.note && <p>{entry.note}</p>}
                  <time dateTime={entry.created_at}>{formatCalendarDate(entry.created_at, locale)}</time>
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
              <label>
                {t(pending.toStatus === "verified" ? "dashboard.verificationNote" : "dashboard.note")}
                <textarea required={pending.toStatus === "verified"} value={note} onChange={(event) => setNote(event.target.value)} />
                {pending.toStatus === "verified" && <small>{t("dashboard.verificationHelp")}</small>}
              </label>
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
