import fc from "fast-check";
import { describe, expect, it } from "vitest";

import type { ActionStatus } from "./api";
import { boardColumn, validNextTransitions } from "./actions";

const statuses: ActionStatus[] = ["detected", "confirmed", "assigned", "resolved", "verified", "dismissed"];

const expected: Record<ActionStatus, ActionStatus[]> = {
  detected: ["confirmed", "dismissed"],
  confirmed: ["assigned"],
  assigned: ["resolved"],
  resolved: [],
  verified: [],
  dismissed: [],
};

describe("Action Board state mapping", () => {
  it("offers only domain-allowed UI transitions for every status", () => {
    fc.assert(
      fc.property(fc.constantFrom(...statuses), fc.constantFrom("hazard", "scam"), (status, kind) => {
        const actual = validNextTransitions({ status, kind });
        const permitted = status === "resolved" && kind === "scam" ? ["verified"] : expected[status];
        expect(actual).toEqual(permitted);
      }),
    );
  });

  it("maps visible board columns and hides dismissed work", () => {
    expect(boardColumn("detected")).toBe("pending");
    expect(boardColumn("confirmed")).toBe("pending");
    expect(boardColumn("assigned")).toBe("pending");
    expect(boardColumn("resolved")).toBe("resolved");
    expect(boardColumn("verified")).toBe("verified");
    expect(boardColumn("dismissed")).toBeNull();
  });
});
