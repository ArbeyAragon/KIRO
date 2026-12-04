export function formatCalendarDate(
  value: string | Date,
  locale: string,
): string {
  const date = typeof value === "string" ? new Date(value) : value;
  const calendarLocale = locale.startsWith("en")
    ? "en-GB"
    : locale.startsWith("es")
      ? "es-ES"
      : locale;
  return new Intl.DateTimeFormat(calendarLocale, {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(date);
}

export function formatRelativeTime(
  value: string | Date,
  locale: string,
  now = new Date(),
): string {
  const date = typeof value === "string" ? new Date(value) : value;
  const seconds = (date.getTime() - now.getTime()) / 1000;
  const absolute = Math.abs(seconds);
  const formatter = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });

  if (absolute < 60) return formatter.format(0, "second");
  if (absolute < 3600) return formatter.format(Math.round(seconds / 60), "minute");
  if (absolute < 86_400) return formatter.format(Math.round(seconds / 3600), "hour");
  if (absolute < 604_800) return formatter.format(Math.round(seconds / 86_400), "day");
  if (absolute < 2_629_800) return formatter.format(Math.round(seconds / 604_800), "week");
  if (absolute < 31_557_600) return formatter.format(Math.round(seconds / 2_629_800), "month");
  return formatter.format(Math.round(seconds / 31_557_600), "year");
}

export function fallbackTitleCase(value: string): string {
  if (value.toLowerCase() === "sos") return "SOS";
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}
