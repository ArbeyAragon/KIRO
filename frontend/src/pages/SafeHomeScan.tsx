import { ChangeEvent, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApproximateRoomLayout } from "../components/ApproximateRoomLayout";
import { EthicsNotice } from "../components/EthicsNotice";
import { PhotoObservationOverlay } from "../components/PhotoObservationOverlay";
import { SourceBadge } from "../components/SourceBadge";
import {
  apiGet,
  apiPost,
  apiPostForm,
  type ActionResponse,
  type RoomResponse,
  type SampleImageResponse,
  type ScanDetailResponse,
  type ScanSummaryResponse,
} from "../lib/api";
import { formatObservationsIndex } from "../lib/observations";

function newKey(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `observation-action-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function SafeHomeScan() {
  const { t, i18n } = useTranslation();
  const [rooms, setRooms] = useState<RoomResponse[]>([]);
  const [roomId, setRoomId] = useState("");
  const [samples, setSamples] = useState<SampleImageResponse[]>([]);
  const [latestScans, setLatestScans] = useState<ScanSummaryResponse[]>([]);
  const [result, setResult] = useState<ScanDetailResponse | null>(null);
  const [previousCount, setPreviousCount] = useState<number | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const [createdActions, setCreatedActions] = useState<Set<string>>(new Set());
  const actionKeys = useRef(new Map<string, string>());

  useEffect(() => {
    let active = true;
    void Promise.all([
      apiGet<RoomResponse[]>("/api/rooms"),
      apiGet<SampleImageResponse[]>("/api/scan/samples"),
    ])
      .then(([roomData, sampleData]) => {
        if (!active) return;
        setRooms(roomData);
        setSamples(sampleData);
        if (roomData[0]) setRoomId(roomData[0].id);
      })
      .catch(() => active && setError(t("scan.loadFailed")));
    return () => {
      active = false;
    };
  }, [t]);

  useEffect(() => {
    if (!roomId) return;
    let active = true;
    void apiGet<ScanSummaryResponse[]>(`/api/rooms/${roomId}/scans`)
      .then(async (scans) => {
        if (!active) return;
        setLatestScans(scans);
        if (scans[0]) {
          const detail = await apiGet<ScanDetailResponse>(`/api/scans/${scans[0].id}`);
          if (active) setResult(detail);
        }
      })
      .catch(() => active && setError(t("scan.loadFailed")));
    return () => {
      active = false;
    };
  }, [roomId, t]);

  async function submitScan(sampleId?: string) {
    if (!roomId || (!sampleId && !file)) {
      setError(t("scan.chooseImage"));
      return;
    }
    setBusy(true);
    setError(null);
    const form = new FormData();
    form.set("lang", i18n.language.startsWith("es") ? "es" : "en");
    if (sampleId) form.set("sample_id", sampleId);
    else if (file) form.set("file", file);
    if (latestScans[0]) form.set("previous_scan_id", latestScans[0].id);
    try {
      const before = result?.observations.length ?? null;
      const scan = await apiPostForm<ScanDetailResponse>(
        `/api/rooms/${roomId}/scans`,
        form,
      );
      setPreviousCount(before);
      setResult(scan);
      setLatestScans((items) => [scan, ...items]);
      setDismissed(new Set());
      setCreatedActions(new Set());
    } catch {
      setError(t("scan.analysisFailed"));
    } finally {
      setBusy(false);
    }
  }

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0] ?? null;
    if (selected && !["image/jpeg", "image/png"].includes(selected.type)) {
      setFile(null);
      setError(t("scan.invalidFile"));
      return;
    }
    if (selected && selected.size > 5 * 1024 * 1024) {
      setFile(null);
      setError(t("scan.fileTooLarge"));
      return;
    }
    setError(null);
    setFile(selected);
  }

  async function createAction(observationId: string, type: string) {
    const key = actionKeys.current.get(observationId) ?? newKey();
    actionKeys.current.set(observationId, key);
    try {
      await apiPost<ActionResponse>(
        "/api/actions",
        {
          source_type: "observation",
          source_id: observationId,
          title: `Review room observation: ${type.replaceAll("_", " ")}`,
          actor_type: "caregiver",
        },
        { "Idempotency-Key": key },
      );
      setCreatedActions((items) => new Set(items).add(observationId));
    } catch {
      setError(t("scan.actionFailed"));
    }
  }

  return (
    <section className="page-card scan-page">
      <h1>{t("scan.title")}</h1>
      <p>{t("scan.intro")}</p>

      <label htmlFor="room-select">{t("scan.room")}</label>
      <select id="room-select" value={roomId} onChange={(event) => setRoomId(event.target.value)}>
        {rooms.map((room) => <option key={room.id} value={room.id}>{room.name}</option>)}
      </select>

      <section aria-labelledby="sample-heading">
        <h2 id="sample-heading">{t("scan.samples")}</h2>
        <div className="sample-grid">
          {samples.map((sample) => (
            <button key={sample.id} type="button" disabled={busy} onClick={() => void submitScan(sample.id)}>
              <img src={sample.image_url} alt="" />
              {t("scan.useSample", { name: sample.name })}
            </button>
          ))}
        </div>
      </section>

      <div className="upload-row">
        <label htmlFor="room-photo">{t("scan.upload")}</label>
        <input id="room-photo" type="file" accept="image/jpeg,image/png" onChange={chooseFile} />
        <button type="button" disabled={busy || !file} onClick={() => void submitScan()}>
          {t(busy ? "scan.analyzing" : "scan.analyze")}
        </button>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}

      {result && (
        <section className="scan-result" aria-labelledby="scan-result-heading">
          <div className="result-heading-row">
            <h2 id="scan-result-heading">{t("scan.result")}</h2>
            <SourceBadge source={result.source} />
          </div>

          <div className="observation-progress" aria-live="polite">
            <p className="progress-words">
              {previousCount === null
                ? t("scan.openCount", { count: result.observations.length })
                : t("scan.progress", { before: previousCount, after: result.observations.length })}
            </p>
            <p>{t("scan.lowerBetter")}</p>
            <p className="secondary-index">
              {t("scan.index", { value: formatObservationsIndex(result.open_observations_index) })}
            </p>
            <p className="index-disclaimer">{t("scan.indexDisclaimer")}</p>
          </div>

          {result.verification_outcomes && result.verification_outcomes.length > 0 && (
            <section className="verification-results" aria-labelledby="verification-results-heading">
              <h3 id="verification-results-heading">{t("scan.verificationResults")}</h3>
              <ul>
                {result.verification_outcomes.map((item) => (
                  <li key={item.action_id}>{t(`scan.verification.${item.outcome}`)}</li>
                ))}
              </ul>
            </section>
          )}

          <PhotoObservationOverlay scanId={result.id} observations={result.observations} />

          <section aria-labelledby="observation-list-heading">
            <h2 id="observation-list-heading">{t("scan.observations")}</h2>
            <ol className="observation-list">
              {result.observations.map((observation, index) => (
                <li key={observation.id} className={dismissed.has(observation.id) ? "dismissed-observation" : ""}>
                  <h3>#{index + 1} {observation.type.replaceAll("_", " ")}</h3>
                  <p>{t("scan.severity", { value: observation.severity })}</p>
                  <p>{observation.fix}</p>
                  {createdActions.has(observation.id) ? (
                    <p role="status">{t("scan.actionCreated")}</p>
                  ) : dismissed.has(observation.id) ? (
                    <p role="status">{t("scan.dismissed")}</p>
                  ) : (
                    <div className="observation-actions">
                      <button type="button" onClick={() => void createAction(observation.id, observation.type)}>{t("scan.createAction")}</button>
                      <button type="button" onClick={() => setDismissed((items) => new Set(items).add(observation.id))}>{t("scan.dismiss")}</button>
                    </div>
                  )}
                </li>
              ))}
            </ol>
          </section>

          <ApproximateRoomLayout observations={result.observations} />
          <EthicsNotice />
        </section>
      )}
    </section>
  );
}
