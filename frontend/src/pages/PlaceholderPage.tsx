import { useTranslation } from "react-i18next";

interface PlaceholderPageProps {
  titleKey: string;
  bodyKey: string;
}

export function PlaceholderPage({ titleKey, bodyKey }: PlaceholderPageProps) {
  const { t } = useTranslation();
  return (
    <section className="page-card">
      <h1>{t(titleKey)}</h1>
      <p>{t(bodyKey)}</p>
    </section>
  );
}
