import {
  Contrast,
  HeartHandshake,
  Home,
  House,
  ShieldAlert,
  UsersRound,
} from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet } from "react-router-dom";

import { AppStatus } from "./AppStatus";
import { SosButton } from "./SosButton";

const navigation = [
  { to: "/", short: "nav.home", long: "nav.homeLong", icon: Home, end: true },
  { to: "/scam", short: "nav.scamsShort", long: "nav.scam", icon: ShieldAlert, end: false },
  { to: "/scan", short: "nav.homeScanShort", long: "nav.scan", icon: House, end: false },
  { to: "/dashboard", short: "nav.familyShort", long: "nav.dashboard", icon: UsersRound, end: false },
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
        {t("app.skipToContent")}
      </a>
      <div className="app-frame">
        <div className="app-rail">
          <header className="app-header">
            <Link className="brand" to="/" aria-label={`${t("app.name")}: ${t("app.tagline")}`}>
              <span className="brand-mark" aria-hidden="true"><HeartHandshake size={28} /></span>
              <span className="brand-copy">
                <strong>{t("app.name")}</strong>
                <small>{t("app.tagline")}</small>
              </span>
            </Link>
            <div className="header-actions">
              <AppStatus />
              <button
                className="icon-label-button contrast-button"
                type="button"
                aria-pressed={highContrast}
                aria-label={t(highContrast ? "theme.standardShort" : "theme.highContrastShort")}
                onClick={toggleTheme}
              >
                <Contrast size={22} aria-hidden="true" />
                <span>{t(highContrast ? "theme.standardShort" : "theme.highContrastShort")}</span>
              </button>
              <SosButton />
            </div>
          </header>

          <nav className="primary-nav" aria-label={t("app.primaryNavigation")}>
            {navigation.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink key={item.to} to={item.to} end={item.end} aria-label={t(item.long)}>
                  <Icon size={24} aria-hidden="true" />
                  <span className="nav-label-short">{t(item.short)}</span>
                  <span className="nav-label-long">{t(item.long)}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="app-content-column">
          <main id="main-content" className="app-main">
            <Outlet />
          </main>
        </div>
      </div>
    </>
  );
}
