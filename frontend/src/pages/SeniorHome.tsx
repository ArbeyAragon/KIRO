import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiGet, type SeniorResponse } from "../lib/api";

export function SeniorHome() {
  const { t } = useTranslation();
  const [senior, setSenior] = useState<SeniorResponse | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    void apiGet<SeniorResponse>("/api/senior")
      .then((response) => {
        if (active) setSenior(response);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const title = senior
    ? t("home.title", { name: senior.name })
    : failed
      ? t("home.welcome")
      : t("home.loading");

  return (
    <section className="page-card" aria-busy={!senior && !failed}>
      <h1>{title}</h1>
      <p>{t("home.intro")}</p>
    </section>
  );
}
