import {
  CheckCircle2,
  Image as ImageIcon,
  PlusCircle,
  ScanLine,
  Upload,
  X,
} from "lucide-react";
import { ChangeEvent, DragEvent, useEffect, useRef, useState } from "react";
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
  const [roomLoading, setRoomLoading] = useState(false);
  const [samples, setSamples] = useState<SampleImageResponse[]>([]);
  const [latestScans, setLatestScans] = useState<ScanSummaryResponse[]>([]);
  const [result, setResult] = useState<ScanDetailResponse | null>(null);
  const [selectedObservationId, setSelectedObservationId] = useState<string | null>(null);
  const [previousCount, setPreviousCount] = useState<number | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const [createdActions, setCreatedActions] = useState<Set<string>>(new Set());
  const actionKeys = useRef(new Map<string, string>());
  const fileInputRef = useRef<HTMLInputElement>(null);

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
    setRoomLoading(true);
    setResult(null);
    setLatestScans([]);
    setPreviousCount(null);
    setSelectedObservationId(null);
    setDismissed(new Set());
    setCreatedActions(new Set());
    setFile(null);
    void apiGet<ScanSummaryResponse[]>(`/api/rooms/${roomId}/scans`)
      .then(async (scans) => {
        if (!active) return;
        setLatestScans(scans);
        if (scans[0]) {
          const detail = await apiGet<ScanDetailResponse>(`/api/scans/${scans[0].id}`);
          if (active) {
            setResult(detail);
            setSelectedObservationId(detail.observations[0]?.id ?? null);
          }
        }
      })
      .catch(() => active && setError(t("scan.loadFailed")))
      .finally(() => active && setRoomLoading(false));
    return () => {
      active = false;
    };
  }, [roomId, t]);

  async function submitScan(sampleId?: string) {
    if (!roomId || roomLoading || (!sampleId && !file)) {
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
      setSelectedObservationId(scan.observations[0]?.id ?? null);
      setLatestScans((items) => [scan, ...items]);
      setDismissed(new Set());
      setCreatedActions(new Set());
    } catch {
      setError(t("scan.analysisFailed"));
    } finally {
      setBusy(false);
    }
  }

  function acceptFile(selected: File | null) {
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

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    acceptFile(event.target.files?.[0] ?? null);
  }

  function dropFile(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragActive(false);
    acceptFile(event.dataTransfer.files?.[0] ?? null);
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
          title: t("scan.actionTitle", { type: type.replaceAll("_", " ") }),
          actor_type: "caregiver",
        },
        { "Idempotency-Key": key },
      );
      setCreatedActions((items) => new Set(items).add(observationId));
    } catch {
      setError(t("scan.actionFailed"));
    }
  }

  const openLabel = (count: number) => t("scan.openObservation", { count });

  return (
    <section className="feature-page scan-page">
      <header className="page-heading">
        <span className="page-heading-icon" aria-hidden="true"><ScanLine size={30} /></span>
        <div>
          <p className="eyebrow">{t("scan.eyebrow")}</p>
          <h1>{t("scan.title")}</h1>
          <p>{t("scan.intro")}</p>
        </div>
      </header>

      <section className="scan-controls" aria-labelledby="scan-controls-heading">
        <div className="scan-control-heading">
          <div>
            <h2 id="scan-controls-heading">{t("scan.chooseRoomPhoto")}</h2>
            <p>{t("scan.chooseRoomPhotoDescription")}</p>
          </div>
          <label className="room-select-label" htmlFor="room-select">
            {t("scan.room")}
            <select id="room-select" value={roomId} onChange={(event) => setRoomId(event.target.value)}>
              {rooms.map((room) => <option key={room.id} value={room.id}>{room.name}</option>)}
            </select>
          </label>
        </div>

        <div className="scan-input-grid">
          <section className="sample-picker" aria-labelledby="sample-heading">
            <h3 id="sample-heading">{t("scan.samples")}</h3>
            <div className="sample-grid">
              {samples.map((sample) => (
                <button key={sample.id} type="button" disabled={busy || roomLoading} onClick={() => void submitScan(sample.id)}>
                  <img src={sample.image_url} alt="" />
                  <span><ImageIcon size={20} aria-hidden="true" /> {t("scan.useSample", { name: sample.name })}</span>
                </button>
              ))}
            </div>
          </section>

          <div
            className={`upload-dropzone ${dragActive ? "is-dragging" : ""}`}
            onDragEnter={(event) => { event.preventDefault(); setDragActive(true); }}
            onDragOver={(event) => event.preventDefault()}
            onDragLeave={() => setDragActive(false)}
            onDrop={dropFile}
          >
            <Upload size={30} aria-hidden="true" />
            <strong>{t("scan.uploadTitle")}</strong>
            <span>{t("scan.uploadHint")}</span>
            <input
              ref={fileInputRef}
              id="room-photo"
              className="visually-hidden-file"
              type="file"
              accept="image/jpeg,image/png"
              onChange={chooseFile}
            />
            <button type="button" className="secondary-button" onClick={() => fileInputRef.current?.click()}>
              {t("scan.chooseFile")}
            </button>
            {file && <span className="selected-file"><CheckCircle2 size={18} aria-hidden="true" /> {file.name}</span>}
            <button type="button" className="primary-button" disabled={busy || !file || roomLoading} onClick={() => void submitScan()}>
              <ScanLine size={20} aria-hidden="true" /> {t(busy ? "scan.analyzing" : "scan.analyze")}
            </button>
          </div>
        </div>
      </section>

      {error && <p className="form-error" role="alert">{error}</p>}
      {roomLoading && <p className="inline-notice" role="status">{t("scan.loadingRoom")}</p>}

      {result && (
        <section className="scan-result" aria-labelledby="scan-result-heading">
          <div className="result-heading-row">
            <div>
              <p className="eyebrow">{t("scan.resultEyebrow")}</p>
              <h2 id="scan-result-heading">{t("scan.result")}</h2>
            </div>
            <SourceBadge source={result.source} />
          </div>

          <div className="observation-progress" aria-live="polite">
            <p className="progress-words">
              {previousCount === null
                ? openLabel(result.observations.length)
                : t("scan.progressSummary", {
                    before: openLabel(previousCount),
                    now: openLabel(result.observations.length),
                  })}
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

          <div className="scan-review-grid">
            <PhotoObservationOverlay
              scanId={result.id}
              observations={result.observations}
              selectedId={selectedObservationId}
              onSelect={setSelectedObservationId}
            />

            <section className="observation-details" aria-labelledby="observation-list-heading">
              <h3 id="observation-list-heading">{t("scan.observations")}</h3>
              <ol className="observation-list">
                {result.observations.map((observation, index) => {
                  const selected = selectedObservationId === observation.id;
                  return (
                    <li
                      key={observation.id}
                      className={`${selected ? "is-selected" : ""} ${dismissed.has(observation.id) ? "dismissed-observation" : ""}`}
                      aria-current={selected ? "true" : undefined}
                      onMouseEnter={() => setSelectedObservationId(observation.id)}
                    >
                      <button
                        type="button"
                        className="observation-select"
                        onClick={() => setSelectedObservationId(observation.id)}
                      >
                        <span className={`observation-list-number severity-${observation.severity}`}>{index + 1}</span>
                        <span>
                          <strong>{observation.type.replaceAll("_", " ")}</strong>
                          <small>{t("scan.severity", { value: observation.severity })}</small>
                        </span>
                      </button>
                      <p>{observation.fix}</p>
                      {createdActions.has(observation.id) ? (
                        <p className="action-confirmation" role="status"><CheckCircle2 size={18} aria-hidden="true" /> {t("scan.actionCreated")}</p>
                      ) : dismissed.has(observation.id) ? (
                        <p role="status"><X size={18} aria-hidden="true" /> {t("scan.dismissed")}</p>
                      ) : selected ? (
                        <div className="observation-actions">
                          <button type="button" onClick={() => void createAction(observation.id, observation.type)}><PlusCircle size={18} aria-hidden="true" /> {t("scan.createAction")}</button>
                          <button type="button" onClick={() => setDismissed((items) => new Set(items).add(observation.id))}><X size={18} aria-hidden="true" /> {t("scan.dismiss")}</button>
                        </div>
                      ) : null}
                    </li>
                  );
                })}
              </ol>
            </section>
          </div>

          <ApproximateRoomLayout
            observations={result.observations}
            selectedId={selectedObservationId}
            onSelect={setSelectedObservationId}
          />
          <EthicsNotice />
        </section>
      )}
    </section>
  );
}
