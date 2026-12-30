import type { Filters, Plan } from "./api-types";

const GENERAL_PROBLEM = "Sorry, your plan couldn't be made. Please try again later.";

/** A problem with a message that is ready to show to the user. */
export class PlanError extends Error {}

export async function getPlan(filters: Filters, signal: AbortSignal): Promise<Plan> {
  let response: Response;
  try {
    response = await fetch("/api/plans", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(filters),
      signal,
    });
  } catch {
    throw new PlanError(GENERAL_PROBLEM);
  }
  if (response.ok) return response.json();
  if (response.status === 422) {
    throw new PlanError("Some filters weren't accepted. Please check them and try again.");
  }
  // The backend writes these messages for users.
  if (response.status === 502 || response.status === 503) {
    const problem = await response.json().catch(() => null);
    if (typeof problem?.detail === "string") throw new PlanError(problem.detail);
  }
  throw new PlanError(GENERAL_PROBLEM);
}
