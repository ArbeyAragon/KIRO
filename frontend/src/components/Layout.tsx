import { useState } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet } from "react-router-dom";

import { DemoBanner } from "./DemoBanner";
import { ModeIndicator } from "./ModeIndicator";
import { SosButton } from "./SosButton";

const navigation = [
  { to: "/", label: "nav.home", end: true },
  { to: "/scam", label: "nav.scam", end: false },
  { to: "/scan", label: "nav.scan", end: false },
  { to: "/dashboard", label: "nav.dashboard", end: false },
] as const;

export function Layout() {
  const { t } = useTranslation();
  const [highContrast, setHighContrast] = useState(false);

  function toggleTheme() {
    const next = !highContrast;
    setHighContrast(next);
    document.documentElement.dataset.theme = next ? "high-contrast" : "standard";
  }

  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <div className="app-shell">
        <header className="app-header">
          <p className="brand" aria-label={t("app.tagline")}>
            <strong>{t("app.name")}</strong>
          </p>
          <div className="status-row">
            <DemoBanner />
            <ModeIndicator />
            <button className="theme-button" type="button" onClick={toggleTheme}>
              {t(highContrast ? "theme.standard" : "theme.highContrast")}
            </button>
          </div>
        </header>
        <main id="main-content">
          <Outlet />
        </main>
      </div>
      <SosButton />
      <nav className="bottom-nav" aria-label="Primary navigation">
        {navigation.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end}>
            {t(item.label)}
          </NavLink>
        ))}
      </nav>
    </>
  );
}
