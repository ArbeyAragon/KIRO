import type { ActionResponse, ActionStatus } from "./api";

export type BoardColumn = "pending" | "resolved" | "verified";

export function boardColumn(status: ActionStatus): BoardColumn | null {
  if (["detected", "confirmed", "assigned"].includes(status)) return "pending";
  if (status === "resolved") return "resolved";
  if (status === "verified") return "verified";
  return null;
}

export function validNextTransitions(action: Pick<ActionResponse, "status" | "kind">): ActionStatus[] {
  if (action.status === "detected") return ["confirmed", "dismissed"];
  if (action.status === "confirmed") return ["assigned"];
  if (action.status === "assigned") return ["resolved"];
  if (action.status === "resolved" && action.kind === "scam") return ["verified"];
  return [];
}
