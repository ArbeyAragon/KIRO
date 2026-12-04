import {
  Bell,
  ClipboardList,
  House,
  ScanLine,
  ShieldAlert,
  UsersRound,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { EthicsNotice } from "../components/EthicsNotice";
import { SosButton } from "../components/SosButton";
import {
  apiGet,
  type ActionResponse,
  type CareAlertResponse,
  type RoomResponse,
  type ScanSummaryResponse,
  type SeniorResponse,
} from "../lib/api";
import { formatCalendarDate } from "../lib/format";

interface CircleSummary {
  actions: ActionResponse[];
  alerts: CareAlertResponse[];
  latestScan: ScanSummaryResponse | null;
}

const initialSummary: CircleSummary = {
  actions: [],
  alerts: [],
  latestScan: null,
};

export function SeniorHome() {
  const { t, i18n } = useTranslation();
  const [senior, setSenior] = useState<SeniorResponse | null>(null);
  const [summary, setSummary] = useState<CircleSummary>(initialSummary);
  const [loading, setLoading] = useState(true);
  const [partialError, setPartialError] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      const [seniorResult, actionResult, alertResult, roomResult] = await Promise.allSettled([
        apiGet<SeniorResponse>("/api/senior"),
        apiGet<ActionResponse[]>("/api/actions"),
        apiGet<CareAlertResponse[]>("/api/alerts"),
        apiGet<RoomResponse[]>("/api/rooms"),
      ]);
      if (!active) return;

      if (seniorResult.status === "fulfilled") setSenior(seniorResult.value);
      const actions = actionResult.status === "fulfilled" ? actionResult.value : [];
      const alerts = alertResult.status === "fulfilled" ? alertResult.value : [];
      let latestScan: ScanSummaryResponse | null = null;

      if (roomResult.status === "fulfilled") {
        const scanResults = await Promise.allSettled(
          roomResult.value.map((room) =>
            apiGet<ScanSummaryResponse[]>(`/api/rooms/${room.id}/scans`),
          ),
        );
        if (!active) return;
        const scans = scanResults.flatMap((result) =>
          result.status === "fulfilled" ? result.value : [],
        );
        latestScan = scans.sort(
          (first, second) =>
            new Date(second.created_at).getTime() - new Date(first.created_at).getTime(),
        )[0] ?? null;
        if (scanResults.some((result) => result.status === "rejected")) setPartialError(true);
      }

      if (
        seniorResult.status === "rejected" ||
        actionResult.status === "rejected" ||
        alertResult.status === "rejected" ||
        roomResult.status === "rejected"
      ) {
        setPartialError(true);
      }
      setSummary({ actions, alerts, latestScan });
      setLoading(false);
    })();
    return () => {
      active = false;
    };
  }, []);

  const locale = i18n.resolvedLanguage ?? i18n.language;
  const today = formatCalendarDate(new Date(), locale);
  const openActions = useMemo(
    () => summary.actions.filter((action) => !["verified", "dismissed"].includes(action.status)),
    [summary.actions],
  );
  const latestAlert = summary.alerts[0] ?? null;

  const tiles = [
    {
      to: "/scam",
      icon: ShieldAlert,
      title: t("home.tiles.scam.title"),
      description: t("home.tiles.scam.description"),
    },
    {
      to: "/scan",
      icon: House,
      title: t("home.tiles.scan.title"),
      description: t("home.tiles.scan.description"),
    },
    {
      to: "/dashboard",
      icon: UsersRound,
      title: t("home.tiles.family.title"),
      description: t("home.tiles.family.description"),
    },
  ];

  return (
    <section className="home-page" aria-busy={loading}>
      <header className="home-welcome">
        <p className="eyebrow">{today}</p>
        <h1>{senior ? t("home.title", { name: senior.name }) : t("home.welcome")}</h1>
        <p>{t("home.intro")}</p>
      </header>

      <section className="home-sos-panel" aria-labelledby="home-sos-heading">
        <div>
          <p className="eyebrow">{t("home.sos.eyebrow")}</p>
          <h2 id="home-sos-heading">{t("home.sos.title")}</h2>
          <p>{t("home.sos.description")}</p>
        </div>
        <SosButton variant="home" />
      </section>

      <nav className="home-tiles" aria-label={t("home.quickActions")}>
        {tiles.map(({ to, icon: Icon, title, description }) => (
          <Link key={to} to={to} className="home-tile">
            <span className="home-tile-icon" aria-hidden="true"><Icon size={30} /></span>
            <span>
              <strong>{title}</strong>
              <small>{description}</small>
            </span>
          </Link>
        ))}
      </nav>

      <section className="circle-today" aria-labelledby="circle-today-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("home.circle.eyebrow")}</p>
            <h2 id="circle-today-heading">{t("home.circle.title")}</h2>
          </div>
          <Link to="/dashboard">{t("home.circle.viewAll")}</Link>
        </div>

        {partialError && <p className="inline-notice" role="status">{t("home.circle.partial")}</p>}
        <div className="circle-summary-grid">
          <article className="summary-item">
            <ClipboardList aria-hidden="true" />
            <div>
              <strong>{openActions.length}</strong>
              <span>{t("home.circle.openActions", { count: openActions.length })}</span>
            </div>
          </article>
          <article className="summary-item">
            <Bell aria-hidden="true" />
            <div>
              <strong>{latestAlert ? t("home.circle.latestAlert") : t("home.circle.noAlerts")}</strong>
              <span>{latestAlert?.message ?? t("home.circle.allQuiet")}</span>
            </div>
          </article>
          <article className="summary-item">
            <ScanLine aria-hidden="true" />
            <div>
              <strong>
                {summary.latestScan
                  ? t("home.circle.indexValue", { value: summary.latestScan.open_observations_index })
                  : t("home.circle.noScan")}
              </strong>
              <span>{t("home.circle.indexNote")}</span>
            </div>
          </article>
        </div>
      </section>

      <EthicsNotice />
    </section>
  );
}
