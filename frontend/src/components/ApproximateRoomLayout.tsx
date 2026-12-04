import { Component, lazy, Suspense, useEffect, useState, type ErrorInfo, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import type { ObservationResponse } from "../lib/api";

const RoomLayoutScene = lazy(() => import("./RoomLayoutScene"));

interface ApproximateRoomLayoutProps {
  observations: ObservationResponse[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

class SceneErrorBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(_error: Error, _info: ErrorInfo) { /* Accessible fallback is rendered. */ }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

function canUseWebGL(): boolean {
  if (typeof document === "undefined" || typeof WebGLRenderingContext === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    if (!window.matchMedia) return;
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(query.matches);
    update();
    query.addEventListener?.("change", update);
    return () => query.removeEventListener?.("change", update);
  }, []);
  return reduced;
}

export function ApproximateRoomLayout({ observations, selectedId, onSelect }: ApproximateRoomLayoutProps) {
  const { t } = useTranslation();
  const [webgl, setWebgl] = useState(false);
  const [compact, setCompact] = useState(false);
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    setWebgl(canUseWebGL());
    const query = window.matchMedia?.("(max-width: 47.99rem)");
    const update = () => setCompact(Boolean(query?.matches));
    update();
    query?.addEventListener?.("change", update);
    return () => query?.removeEventListener?.("change", update);
  }, []);

  const textFallback = (
    <div className="layout-text-fallback" role="img" aria-label={t("scan.layoutAria", { count: observations.length })}>
      {observations.map((observation, index) => (
        <button
          type="button"
          key={observation.id}
          aria-pressed={selectedId === observation.id}
          onClick={() => onSelect(observation.id)}
        >
          <strong>#{index + 1}</strong> {observation.position.replaceAll("_", " ")}
        </button>
      ))}
    </div>
  );

  return (
    <section className="approximate-layout" aria-labelledby="approximate-layout-heading">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{t("scan.layoutEyebrow")}</p>
          <h2 id="approximate-layout-heading">{t("scan.layoutTitle")}</h2>
        </div>
      </div>
      <p>{t("scan.layoutCaption")}</p>
      {webgl ? (
        <SceneErrorBoundary fallback={textFallback}>
          <div className="room-layout-canvas" role="img" aria-label={t("scan.layoutAria", { count: observations.length })}>
            <Suspense fallback={<p className="layout-loading" role="status">{t("scan.layoutLoading")}</p>}>
              <RoomLayoutScene
                observations={observations}
                selectedId={selectedId}
                onSelect={onSelect}
                reducedMotion={reducedMotion}
                compact={compact}
              />
            </Suspense>
          </div>
        </SceneErrorBoundary>
      ) : textFallback}
    </section>
  );
}
