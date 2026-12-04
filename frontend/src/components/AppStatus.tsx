import { Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiGet, type HealthResponse, type SeniorResponse } from "../lib/api";

type Status = {
  demo: boolean;
  mode: "mock" | "real";
} | null;

export function AppStatus() {
  const { t } = useTranslation();
  const [status, setStatus] = useState<Status>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let active = true;
    void Promise.all([
      apiGet<HealthResponse>("/health"),
      apiGet<SeniorResponse>("/api/senior"),
    ])
      .then(([health, senior]) => {
        if (active) setStatus({ demo: senior.demo, mode: health.mode });
      })
      .catch(() => active && setOffline(true));
    return () => {
      active = false;
    };
  }, []);

  return (
    <span className="app-status-pill" role="status">
      <Sparkles size={18} aria-hidden="true" />
      {offline ? (
        <span>{t("status.offline")}</span>
      ) : status ? (
        <span>
          {status.demo
            ? `${t("status.demo")} · ${t(status.mode === "mock" ? "status.mockCompact" : "status.realCompact")}`
            : t(status.mode === "mock" ? "status.mockCompact" : "status.realCompact")}
        </span>
      ) : (
        <span>{t("status.checking")}</span>
      )}
    </span>
  );
}
