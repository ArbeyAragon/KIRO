import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SeniorHome } from "./SeniorHome";

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockImplementation(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url === "/api/senior") return Response.json({ id: "demo-senior", name: "Margaret", created_at: "2026-12-03T08:00:00Z", demo: true });
    if (url === "/api/actions") return Response.json([
      { id: "1", status: "detected", kind: "hazard", title: "Rug", source_type: "demo", source_id: "rug", senior_id: "demo-senior", assignee: null, created_at: "2026-12-01T00:00:00Z", updated_at: "2026-12-03T00:00:00Z" },
      { id: "2", status: "resolved", kind: "hazard", title: "Cable", source_type: "demo", source_id: "cable", senior_id: "demo-senior", assignee: "Alex", created_at: "2026-12-01T00:00:00Z", updated_at: "2026-12-03T00:00:00Z" },
      { id: "3", status: "verified", kind: "scam", title: "Message", source_type: "demo", source_id: "message", senior_id: "demo-senior", assignee: "Alex", created_at: "2026-12-01T00:00:00Z", updated_at: "2026-12-03T00:00:00Z" },
    ]);
    if (url === "/api/alerts") return Response.json([{ id: 1, type: "sos", message: "Margaret sent an SOS alert.", status: "new", created_at: "2026-12-03T07:00:00Z" }]);
    if (url === "/api/rooms") return Response.json([{ id: "room-1", name: "Living room", senior_id: "demo-senior", created_at: "2026-12-01T00:00:00Z", is_seed: true }]);
    if (url === "/api/rooms/room-1/scans") return Response.json([{ id: "scan-1", room_id: "room-1", previous_scan_id: null, image_path: "mock://room_safe", open_observations_index: 2, source: { kind: "mock", label: "Demo result", message: null, model_id: null }, created_at: "2026-12-03T08:00:00Z" }]);
    return new Response(null, { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

describe("Senior Home", () => {
  it("provides clear next steps and a populated Care Circle summary", async () => {
    render(<MemoryRouter><SeniorHome /></MemoryRouter>);

    expect(await screen.findByRole("heading", { name: "Good morning, Margaret" })).toBeVisible();
    expect(screen.getByRole("button", { name: "SOS – Ask for help" })).toBeVisible();
    expect(screen.getByRole("link", { name: /Check a message/ })).toHaveAttribute("href", "/scam");
    expect(screen.getByRole("link", { name: /Review a room/ })).toHaveAttribute("href", "/scan");
    expect(screen.getByRole("link", { name: /Open family dashboard/ })).toHaveAttribute("href", "/dashboard");
    expect(screen.getByText("2")).toBeVisible();
    expect(screen.getByText("open Actions")).toBeVisible();
    expect(screen.getByText("Margaret sent an SOS alert.")).toBeVisible();
    expect(screen.getByText("Index 2 / 100")).toBeVisible();
    expect(screen.getByRole("note")).toBeVisible();
  });
});
