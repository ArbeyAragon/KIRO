import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import tokens from "./styles/tokens.css?raw";

const fetchMock = vi.fn<(input: RequestInfo | URL) => Promise<Response>>();

beforeEach(() => {
  window.history.replaceState({}, "", "/");
  fetchMock.mockImplementation(async (input) => {
    const url = String(input);
    if (url.endsWith("/health")) {
      return Response.json({ status: "ok", mode: "mock", last_source: "mock" });
    }
    if (url.endsWith("/api/senior")) {
      return Response.json({
        id: "demo-senior",
        name: "Margaret",
        created_at: "2026-12-03T08:00:00+00:00",
        demo: true,
      });
    }
    return new Response(null, { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  document.documentElement.removeAttribute("data-theme");
});

describe("Guardian Circle shell", () => {
  it("renders the connected Senior Home and status indicators", async () => {
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Good morning, Margaret" })).toBeInTheDocument();
    expect(await screen.findByText("Demo · Mock")).toBeInTheDocument();
  });

  it("offers four large labelled navigation links", () => {
    render(<App />);

    expect(screen.getByRole("link", { name: "Senior Home" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Scam Shield" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "SafeHome Scan" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Care Dashboard" })).toBeInTheDocument();
  });

  it("keeps SOS visible across every primary route", async () => {
    const user = userEvent.setup();
    render(<App />);

    for (const route of ["Scam Shield", "SafeHome Scan", "Care Dashboard", "Senior Home"]) {
      await user.click(screen.getByRole("link", { name: route }));
      expect(screen.getByRole("button", { name: "SOS" })).toBeVisible();
    }
  });

  it.each([
    ["/scam", "Scam Shield"],
    ["/scan", "SafeHome Scan"],
    ["/dashboard", "Care Dashboard"],
  ])("renders a cold direct entry at %s", async (path, heading) => {
    window.history.replaceState({}, "", path);

    render(<App />);

    expect(await screen.findByRole("heading", { name: heading })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "SOS" })).toBeVisible();
  });

  it("keeps the high-contrast toggle functional", async () => {
    const user = userEvent.setup();
    render(<App />);

    const toggle = screen.getByRole("button", { name: "Contrast" });
    await user.click(toggle);

    expect(document.documentElement).toHaveAttribute("data-theme", "high-contrast");
    expect(toggle).toHaveAttribute("aria-pressed", "true");
  });

  it("defines the required Senior-mode size tokens", () => {
    expect(tokens).toContain("--font-size-base: 1.25rem");
    expect(tokens).toContain("--touch-target-min: 4rem");
    expect(tokens).toContain("min-height: var(--touch-target-min)");
    expect(tokens).not.toContain("min-width: 20rem");
    expect(tokens).toContain("@media (min-width: 64rem)");
  });
});
