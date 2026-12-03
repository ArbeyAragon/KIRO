import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiPost, type AlertResponse } from "../lib/api";
import { EthicsNotice } from "./EthicsNotice";

type SOSState = "idle" | "confirm" | "sending" | "delivered" | "failed";

interface SOSResponse {
  alert: AlertResponse;
  delivery: "persisted";
}

function newIdempotencyKey(): string {
  if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `sos-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function SosButton() {
  const { t } = useTranslation();
  const [state, setState] = useState<SOSState>("idle");
  const [alertId, setAlertId] = useState<number | null>(null);
  const keyRef = useRef<string | null>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const statusHeadingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (state === "confirm") cancelRef.current?.focus();
    if (state === "delivered" || state === "failed") statusHeadingRef.current?.focus();
  }, [state]);

  function openConfirmation() {
    keyRef.current = null;
    setAlertId(null);
    setState("confirm");
  }

  function closeDialog() {
    keyRef.current = null;
    setState("idle");
  }

  async function sendSOS() {
    const key = keyRef.current ?? newIdempotencyKey();
    keyRef.current = key;

    if (!navigator.onLine) {
      setState("failed");
      return;
    }

    setState("sending");
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 10_000);
    try {
      const response = await apiPost<SOSResponse>(
        "/api/sos",
        undefined,
        { "Idempotency-Key": key },
        controller.signal,
      );
      if (response.delivery !== "persisted" || !Number.isInteger(response.alert.id)) {
        throw new Error("The backend did not confirm SOS persistence.");
      }
      setAlertId(response.alert.id);
      setState("delivered");
    } catch {
      setState("failed");
    } finally {
      window.clearTimeout(timeout);
    }
  }

  return (
    <>
      <button className="sos-fixed-button" type="button" onClick={openConfirmation}>
        {t("sos.button")}
      </button>

      {state !== "idle" && (
        <div className="dialog-backdrop">
          <section
            className="sos-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="sos-dialog-title"
          >
            {state === "confirm" && (
              <>
                <h2 id="sos-dialog-title">{t("sos.confirmTitle")}</h2>
                <p>{t("sos.careCircleExplanation")}</p>
                <EthicsNotice />
                <div className="dialog-actions">
                  <button ref={cancelRef} type="button" onClick={closeDialog}>
                    {t("sos.cancel")}
                  </button>
                  <button className="danger-button" type="button" onClick={() => void sendSOS()}>
                    {t("sos.confirm")}
                  </button>
                </div>
              </>
            )}

            {state === "sending" && (
              <>
                <h2 id="sos-dialog-title">{t("sos.sending")}</h2>
                <p role="status">{t("sos.waitingForConfirmation")}</p>
              </>
            )}

            {state === "delivered" && (
              <>
                <h2 id="sos-dialog-title" ref={statusHeadingRef} tabIndex={-1}>
                  {t("sos.delivered")}
                </h2>
                <p role="status">{t("sos.alertReference", { id: alertId })}</p>
                <p>{t("sos.careCircleExplanation")}</p>
                <button type="button" onClick={closeDialog}>{t("sos.done")}</button>
              </>
            )}

            {state === "failed" && (
              <>
                <h2 id="sos-dialog-title" ref={statusHeadingRef} tabIndex={-1}>
                  {t("sos.failed")}
                </h2>
                <p className="emergency-number" role="alert">000</p>
                <div className="dialog-actions">
                  <button type="button" onClick={closeDialog}>{t("sos.close")}</button>
                  <button type="button" onClick={() => void sendSOS()}>{t("sos.retry")}</button>
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </>
  );
}
