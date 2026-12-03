import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiGet, type HealthResponse } from "../lib/api";

type ModeState = "checking" | "mock" | "real" | "offline";

export function ModeIndicator() {
  const { t } = useTranslation();
  const [mode, setMode] = useState<ModeState>("checking");

  useEffect(() => {
    let active = true;
    void apiGet<HealthResponse>("/health")
      .then((health) => {
        if (active) setMode(health.mode);
      })
      .catch(() => {
        if (active) setMode("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <span className="status-pill" role="status">
      {t(`status.${mode}`)}
    </span>
  );
}
