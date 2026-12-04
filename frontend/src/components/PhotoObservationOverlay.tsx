import { useTranslation } from "react-i18next";

import type { ObservationResponse } from "../lib/api";
import { bboxToOverlay } from "../lib/observations";

interface PhotoObservationOverlayProps {
  scanId: string;
  observations: ObservationResponse[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function PhotoObservationOverlay({
  scanId,
  observations,
  selectedId,
  onSelect,
}: PhotoObservationOverlayProps) {
  const { t } = useTranslation();
  return (
    <figure className="photo-observation-figure">
      <div className="photo-overlay-frame">
        <img src={`/api/scans/${scanId}/image`} alt={t("scan.photoAlt")} />
        <svg viewBox="0 0 1000 1000" aria-hidden="true" preserveAspectRatio="none">
          {observations.map((observation) => {
            const box = bboxToOverlay(observation.bbox);
            return (
              <rect
                key={observation.id}
                x={box.x}
                y={box.y}
                width={box.width}
                height={box.height}
                className={`observation-box severity-${observation.severity} ${selectedId === observation.id ? "is-selected" : ""}`}
              />
            );
          })}
        </svg>
        <div className="photo-marker-layer">
          {observations.map((observation, index) => {
            const box = bboxToOverlay(observation.bbox);
            return (
              <button
                key={observation.id}
                type="button"
                className={`photo-marker severity-${observation.severity}`}
                style={{ left: `${box.centerX / 10}%`, top: `${box.centerY / 10}%` }}
                aria-label={t("scan.selectObservation", {
                  number: index + 1,
                  type: observation.type.replaceAll("_", " "),
                })}
                aria-pressed={selectedId === observation.id}
                onClick={() => onSelect(observation.id)}
              >
                {index + 1}
              </button>
            );
          })}
        </div>
      </div>
      <figcaption>{t("scan.photoCaption")}</figcaption>
    </figure>
  );
}
