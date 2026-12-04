import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { CareDashboard } from "./CareDashboard";
import type { ActionResponse } from "../lib/api";

const base = {
  senior_id: "demo-senior",
  source_type: "demo" as const,
  source_id: "source",
  assignee: null,
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-03T00:00:00Z",
};
const actions: ActionResponse[] = [
  { ...base, id: "detected", title: "Loose rug", kind: "hazard", status: "detected" },
  { ...base, id: "confirmed", title: "Suspicious message", kind: "scam", status: "confirmed" },
  { ...base, id: "resolved", title: "Hallway cable", kind: "hazard", status: "resolved", assignee: "Alex" },
  { ...base, id: "verified", title: "Bank message", kind: "scam", status: "verified", assignee: "Jordan" },
];
const alerts = [
  { id: 4, type: "unsafe_home", message: "A recent room scan needs review.", status: "new", created_at: "2026-12-03T08:00:00Z" },
  { id: 3, type: "scam_high", message: "A message was marked high risk.", status: "new", created_at: "2026-12-03T07:30:00Z" },
  { id: 2, type: "sos", message: "Margaret sent an SOS alert.", status: "new", created_at: "2026-12-03T07:00:00Z" },
  { id: 1, type: "low_mood", message: "Margaret reported a low mood.", status: "acknowledged", created_at: "2026-12-02T07:00:00Z" },
];
const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url === "/api/actions" && !init?.method) return Response.json(actions);
    if (url === "/api/alerts") return Response.json(alerts);
    if (url === "/api/actions/detected") {
      return Response.json({
        ...actions[0],
        history: [
          { id: 1, action_id: "detected", event: "created", from_status: null, to_status: "detected", actor_type: "senior", note: null, evidence_scan_id: null, created_at: "2026-12-01T00:00:00Z" },
          { id: 2, action_id: "detected", event: "status_changed", from_status: "detected", to_status: "confirmed", actor_type: "caregiver", note: "Reviewed", evidence_scan_id: null, created_at: "2026-12-02T00:00:00Z" },
        ],
      });
    }
    if (url.includes("/transition")) return Response.json({ ...actions[0], status: "confirmed" });
    return new Response(null, { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

function renderDashboard() {
  return render(<MemoryRouter><CareDashboard /></MemoryRouter>);
}

describe("Care Dashboard Action Board", () => {
  it("maps exact statuses into Pending, Resolved and Verified columns", async () => {
    renderDashboard();

    const pending = await screen.findByRole("region", { name: "Pending" });
    const resolved = screen.getByRole("region", { name: "Resolved" });
    const verified = screen.getByRole("region", { name: "Verified" });
    expect(within(pending).getByText("Loose rug")).toBeVisible();
    expect(within(pending).getByText("Suspicious message")).toBeVisible();
    expect(within(resolved).getByText("Hallway cable")).toBeVisible();
    expect(within(verified).getByText("Bank message")).toBeVisible();
    expect(within(resolved).getByText(/same-room re-scan/i)).toBeVisible();
    expect(screen.getByRole("heading", { name: "Alerts feed" })).toBeVisible();
    expect(screen.getByText("Margaret sent an SOS alert.")).toBeVisible();
  });

  it("shows complete ordered history", async () => {
    const user = userEvent.setup();
    renderDashboard();
    const pending = await screen.findByRole("region", { name: "Pending" });

    await user.click(within(pending).getAllByRole("button", { name: "View history" })[0]);

    const dialog = await screen.findByRole("dialog", { name: "History: Loose rug" });
    const entries = within(dialog).getAllByRole("listitem");
    expect(entries[0]).toHaveTextContent("Detected");
    expect(entries[1]).toHaveTextContent("Confirmed");
  });

  it("asks for confirmation and posts an allowed transition", async () => {
    const user = userEvent.setup();
    renderDashboard();
    const pending = await screen.findByRole("region", { name: "Pending" });

    await user.click(within(pending).getByRole("button", { name: "Confirm" }));
    const dialog = screen.getByRole("dialog", { name: "Confirm status: Confirmed" });
    await user.click(within(dialog).getByRole("button", { name: "Confirm change" }));

    const transitionCall = fetchMock.mock.calls.find(([url]) => String(url).includes("/transition"));
    expect(transitionCall).toBeDefined();
    expect(JSON.parse((transitionCall?.[1] as RequestInit).body as string)).toMatchObject({
      to_status: "confirmed",
      actor_type: "caregiver",
    });
  });

  it("requires a confirmation dialog before dismissal", async () => {
    const user = userEvent.setup();
    renderDashboard();
    const pending = await screen.findByRole("region", { name: "Pending" });

    await user.click(within(pending).getByRole("button", { name: "Dismiss" }));

    expect(screen.getByRole("dialog", { name: "Confirm status: Dismissed" })).toBeVisible();
    expect(fetchMock.mock.calls.some(([url]) => String(url).includes("/transition"))).toBe(false);
  });
});


describe("Care Dashboard responsive summary", () => {
  it("shows summary stats, polished alert labels and day-first dates", async () => {
    renderDashboard();

    const summary = await screen.findByLabelText("Care summary");
    expect(within(summary).getByText("2")).toBeVisible();
    expect(within(summary).getAllByText("1")).toHaveLength(2);
    expect(within(summary).getByText("4")).toBeVisible();
    expect(screen.getAllByText("Home safety").length).toBeGreaterThan(0);
    expect(screen.getByText("Scam risk")).toBeVisible();
    expect(screen.getByText("Low mood")).toBeVisible();
    expect(screen.getAllByText("3 Dec 2026").length).toBeGreaterThan(0);
  });

  it("uses segmented Action Board tabs on mobile", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("matchMedia", vi.fn().mockImplementation((query: string) => ({
      matches: query.includes("max-width"),
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })));
    renderDashboard();

    const tabs = await screen.findByRole("tablist", { name: "Action Board" });
    expect(within(tabs).getByRole("tab", { name: /Pending/ })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Loose rug")).toBeVisible();
    expect(screen.queryByText("Hallway cable")).not.toBeInTheDocument();

    await user.click(within(tabs).getByRole("tab", { name: /Resolved/ }));
    expect(await screen.findByText("Hallway cable")).toBeVisible();
    expect(screen.queryByText("Loose rug")).not.toBeInTheDocument();
  });
});
