import { useTranslation } from "react-i18next";

export function EthicsNotice() {
  const { t } = useTranslation();
  return (
    <p className="ethics-notice" role="note">
      {t("ethics.informational")}
    </p>
  );
}
