import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ScamShield } from "./ScamShield";

const highResult = {
  id: "11111111-1111-4111-8111-111111111111",
  risk: "high",
  rule_hits: ["credential_request"],
  summary: "Strong warning signs found. Do not reply or pay.",
  warning_signs: ["It asks for a password, PIN or security code."],
  recommended_action: "Stop, share no details, and ask your family for help.",
  source: { kind: "mock", label: "Demo result", message: null, model_id: null },
};

const lowResult = {
  ...highResult,
  id: "22222222-2222-4222-8222-222222222222",
  risk: "low",
  rule_hits: [],
  summary: "No strong warning signs found. Verify through an official channel.",
  warning_signs: [],
  recommended_action: "Use contact details from an official source to verify it.",
};

async function submitMessage(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText("Message to check"), "Send your password now");
  await user.click(screen.getByRole("button", { name: "Check this message" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("Scam Shield", () => {
  it("shows deterministic evidence and creates an Action only on explicit request", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(Response.json(highResult))
      .mockResolvedValueOnce(Response.json({ id: "action-1", status: "detected", kind: "scam" }));
    vi.stubGlobal("fetch", fetchMock);
    render(<ScamShield />);

    await submitMessage(user);

    expect(await screen.findByRole("heading", { name: "High risk" })).toBeInTheDocument();
    expect(screen.getByText("Demo result")).toBeVisible();
    expect(screen.getByText("It asks for a password, PIN or security code.")).toBeVisible();
    expect(fetchMock).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Ask my family for help" }));

    expect(await screen.findByText("Added to your Care Circle Action Board.")).toBeVisible();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[1][0]).toBe("/api/actions");
    expect((fetchMock.mock.calls[1][1] as RequestInit).headers).toMatchObject({
      "Idempotency-Key": expect.any(String),
    });
  });

  it("uses bounded low copy and offers no family Action button", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(lowResult)));
    render(<ScamShield />);

    await submitMessage(user);

    expect(await screen.findByText("No strong warning signs found. Verify through an official channel.")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Ask my family for help" })).not.toBeInTheDocument();
    expect(screen.queryByText(/safe/i)).not.toBeInTheDocument();
  });

  it("shows fallback provenance prominently", async () => {
    const user = userEvent.setup();
    const fallback = {
      ...lowResult,
      source: {
        kind: "fallback",
        label: "Demo result",
        message: "AI analysis unavailable, showing demo data",
        model_id: null,
      },
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(fallback)));
    render(<ScamShield />);

    await submitMessage(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("AI analysis unavailable, showing demo data");
    expect(screen.getByText("Demo result")).toBeVisible();
  });

  it("reuses the same Action key after a failed request", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(Response.json(highResult))
      .mockRejectedValueOnce(new Error("network"))
      .mockResolvedValueOnce(Response.json({ id: "action-1", status: "detected", kind: "scam" }));
    vi.stubGlobal("fetch", fetchMock);
    render(<ScamShield />);
    await submitMessage(user);

    await user.click(await screen.findByRole("button", { name: "Ask my family for help" }));
    await user.click(await screen.findByRole("button", { name: "Try asking my family again" }));

    const firstHeaders = (fetchMock.mock.calls[1][1] as RequestInit).headers as Record<string, string>;
    const retryHeaders = (fetchMock.mock.calls[2][1] as RequestInit).headers as Record<string, string>;
    expect(retryHeaders["Idempotency-Key"]).toBe(firstHeaders["Idempotency-Key"]);
    expect(await screen.findByText("Added to your Care Circle Action Board.")).toBeVisible();
  });

  it("validates empty and oversized input without calling the API", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<ScamShield />);

    await user.click(screen.getByRole("button", { name: "Check this message" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a message to check.");

    fireEvent.change(screen.getByLabelText("Message to check"), { target: { value: "x".repeat(5001) } });
    await user.click(screen.getByRole("button", { name: "Check this message" }));
    expect(screen.getByRole("alert")).toHaveTextContent("5,000 characters or fewer");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});


describe("Scam Shield examples and copy", () => {
  it("fills the textarea from an example without calling the API", async () => {
    const user = userEvent.setup();
    const fetchOnly = vi.fn();
    vi.stubGlobal("fetch", fetchOnly);
    render(<ScamShield />);

    await user.click(screen.getByRole("button", { name: "Urgent bank request" }));

    expect(screen.getByLabelText("Message to check")).toHaveValue(
      "URGENT: Your bank account will be locked today. Reply with your one-time code now.",
    );
    expect(fetchOnly).not.toHaveBeenCalled();
  });

  it("uses correct singular rule copy", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(highResult)));
    render(<ScamShield />);

    await submitMessage(user);

    expect(await screen.findByText("Deterministic checks found 1 warning sign.")).toBeVisible();
  });
});
