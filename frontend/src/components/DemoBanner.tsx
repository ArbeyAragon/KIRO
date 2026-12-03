import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiGet, type SeniorResponse } from "../lib/api";

export function DemoBanner() {
  const { t } = useTranslation();
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    let active = true;
    void apiGet<SeniorResponse>("/api/senior")
      .then((senior) => {
        if (active) setIsDemo(senior.demo);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  if (!isDemo) return null;
  return <span className="status-pill">{t("status.demo")}</span>;
}
