import type { ObservationResponse } from "../lib/api";
import { bboxToOverlay } from "../lib/observations";

interface PhotoObservationOverlayProps {
  scanId: string;
  observations: ObservationResponse[];
}

export function PhotoObservationOverlay({ scanId, observations }: PhotoObservationOverlayProps) {
  return (
    <figure className="photo-observation-figure">
      <div className="photo-overlay-frame">
        <img src={`/api/scans/${scanId}/image`} alt="Room submitted for observation review" />
        <svg viewBox="0 0 1000 1000" role="img" aria-label={`${observations.length} numbered observations over the room photo`} preserveAspectRatio="none">
          {observations.map((observation, index) => {
            const box = bboxToOverlay(observation.bbox);
            return (
              <g key={observation.id} aria-label={`Observation ${index + 1}`}>
                <rect x={box.x} y={box.y} width={box.width} height={box.height} className={`observation-box severity-${observation.severity}`} />
                <circle cx={box.centerX} cy={box.centerY} r="34" className="observation-number-circle" />
                <text x={box.centerX} y={box.centerY} className="observation-number-text" textAnchor="middle" dominantBaseline="central">{index + 1}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <figcaption>Numbered observations on the uploaded photo.</figcaption>
    </figure>
  );
}
