import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SafeHomeScan } from "./SafeHomeScan";

const source = { kind: "mock", label: "Demo result", message: null, model_id: null };
const observation = (id: string, number: number) => ({
  id,
  scan_id: "scan-1",
  type: number === 1 ? "loose_rug" : "cable",
  severity: number === 1 ? 4 : 3,
  position: number === 1 ? "floor_center" : "floor_right",
  bbox: { x1: number * 100, y1: 300, x2: number * 100 + 200, y2: 700 },
  fix: number === 1 ? "Secure the rug." : "Move the cable.",
  fingerprint: `fingerprint-${number}`,
});
const initial = {
  id: "scan-1",
  room_id: "room-1",
  previous_scan_id: null,
  image_path: "mock://room_safe",
  open_observations_index: 12,
  source,
  created_at: "2026-12-03T08:00:00Z",
  observations: [observation("obs-1", 1), observation("obs-2", 2)],
};
const next = {
  ...initial,
  id: "scan-2",
  previous_scan_id: "scan-1",
  image_path: "mock://room_cluttered",
  open_observations_index: 51,
  verification_outcomes: [{ action_id: "action-resolved", outcome: "still_present" }],
  observations: [
    observation("new-1", 1),
    observation("new-2", 2),
    observation("new-3", 3),
    observation("new-4", 4),
    observation("new-5", 5),
  ],
};

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url === "/api/rooms") return Response.json([{ id: "room-1", name: "Living room", senior_id: "demo-senior", created_at: "2026-12-01T00:00:00Z", is_seed: true }]);
    if (url === "/api/scan/samples") return Response.json([{ id: "room_cluttered", name: "Cluttered", image_url: "/api/scan/samples/room_cluttered/image" }]);
    if (url === "/api/rooms/room-1/scans" && !init?.method) return Response.json([initial]);
    if (url === "/api/scans/scan-1") return Response.json(initial);
    if (url === "/api/rooms/room-1/scans" && init?.method === "POST") return Response.json(next);
    if (url === "/api/actions") return Response.json({ id: "action-1", status: "detected", kind: "hazard" });
    return new Response(null, { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

describe("SafeHome Scan", () => {
  it("shares numbered observations across photo, list and approximate layout", async () => {
    render(<SafeHomeScan />);

    expect(await screen.findByRole("heading", { name: "Room observations" })).toBeInTheDocument();
    expect(screen.getByText("Demo result")).toBeVisible();
    expect(screen.getByText("2 open observations")).toBeVisible();
    expect(screen.getByText("Lower is better. 0 means no open observations.")).toBeVisible();
    expect(screen.getByText("Open observations index: 12 / 100")).toBeVisible();
    expect(screen.getByText("Illustrative only. Not a fall-risk probability or a safety certification.")).toBeVisible();

    const firstMarker = screen.getByRole("button", { name: "Select observation 1: loose rug" });
    const secondMarker = screen.getByRole("button", { name: "Select observation 2: cable" });
    expect(firstMarker).toHaveAttribute("aria-pressed", "true");
    expect(secondMarker).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByText("loose rug")).toBeVisible();
    expect(screen.getByText("cable")).toBeVisible();
    expect(screen.getByRole("heading", { name: "Approximate room layout" })).toBeVisible();
    expect(screen.getByRole("img", { name: "Approximate room layout with 2 numbered observations" })).toBeVisible();
    expect(screen.queryByText(/reconstruction|digital twin/i)).not.toBeInTheDocument();

    await userEvent.setup().click(secondMarker);
    expect(secondMarker).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("cable").closest("li")).toHaveAttribute("aria-current", "true");
  });

  it("shows progress in words and keeps the index secondary", async () => {
    const user = userEvent.setup();
    render(<SafeHomeScan />);
    await screen.findByRole("heading", { name: "Room observations" });

    await user.click(screen.getByRole("button", { name: "Analyze Cluttered" }));

    expect(await screen.findByText("Before: 2 open observations · Now: 5 open observations")).toBeVisible();
    expect(screen.getByText("Open observations index: 51 / 100")).toBeVisible();
    expect(screen.getByText("The observation is still present. The Action remains resolved but unverified.")).toBeVisible();
  });

  it("creates an Action only after explicit click and can dismiss locally", async () => {
    const user = userEvent.setup();
    render(<SafeHomeScan />);
    await screen.findByRole("heading", { name: "Room observations" });
    const callsBefore = fetchMock.mock.calls.filter(([url]) => String(url) === "/api/actions").length;

    const createButtons = screen.getAllByRole("button", { name: "Create action" });
    await user.click(createButtons[0]);

    expect(await screen.findByText("Added to the Action Board.")).toBeVisible();
    const actionCalls = fetchMock.mock.calls.filter(([url]) => String(url) === "/api/actions");
    expect(actionCalls).toHaveLength(callsBefore + 1);
    expect((actionCalls[0][1] as RequestInit).headers).toMatchObject({ "Idempotency-Key": expect.any(String) });

    await user.click(screen.getByRole("button", { name: "Select observation 2: cable" }));
    await user.click(screen.getByRole("button", { name: "Dismiss suggestion" }));
    expect(await screen.findByText("Suggestion dismissed.")).toBeVisible();
    expect(fetchMock.mock.calls.filter(([url]) => String(url) === "/api/actions")).toHaveLength(callsBefore + 1);
  });
});
