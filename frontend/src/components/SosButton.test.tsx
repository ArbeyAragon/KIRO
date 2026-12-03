import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SosButton } from "./SosButton";

function setOnline(value: boolean) {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value,
  });
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  setOnline(true);
});

describe("honest SOS delivery", () => {
  it("starts safely on Cancel and sends only after confirmation", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue(
      Response.json({
        delivery: "persisted",
        alert: { id: 42, type: "sos" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<SosButton />);

    await user.click(screen.getByRole("button", { name: "SOS – Ask for help" }));
    expect(screen.getByRole("button", { name: "Cancel" })).toHaveFocus();
    expect(fetchMock).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Yes, send help" }));

    expect(await screen.findByRole("heading", { name: "Sent to your Care Circle" })).toBeInTheDocument();
    expect(screen.getByText("Alert reference: #42")).toBeInTheDocument();
    const request = fetchMock.mock.calls[0];
    expect(request[0]).toBe("/api/sos");
    expect((request[1] as RequestInit).headers).toMatchObject({
      "Idempotency-Key": expect.any(String),
    });
  });

  it("cancels without sending", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<SosButton />);

    await user.click(screen.getByRole("button", { name: "SOS – Ask for help" }));
    await user.click(screen.getByRole("button", { name: "Cancel" }));

    expect(fetchMock).not.toHaveBeenCalled();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("never shows delivered when the backend fails", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    render(<SosButton />);

    await user.click(screen.getByRole("button", { name: "SOS – Ask for help" }));
    await user.click(screen.getByRole("button", { name: "Yes, send help" }));

    expect(await screen.findByRole("heading", { name: "Not sent – call emergency services now: 000" })).toBeInTheDocument();
    expect(screen.queryByText("Sent to your Care Circle")).not.toBeInTheDocument();
    expect(screen.getByText("000")).toBeVisible();
  });

  it("does not call the backend while the device is offline", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    setOnline(false);
    render(<SosButton />);

    await user.click(screen.getByRole("button", { name: "SOS – Ask for help" }));
    await user.click(screen.getByRole("button", { name: "Yes, send help" }));

    expect(await screen.findByText("000")).toBeVisible();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
