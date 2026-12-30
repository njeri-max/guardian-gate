export type Role = "admin" | "staff" | "parent" | "guardian";
export type Status = "awaiting_check" | "confirmed" | "released" | "rejected" | "cancelled";
export type Me = { id: number; name: string; school: string; today: string; roles: Role[] };
export type Person = { id: number; name: string };
export type Adult = Person & { relationship: string };
export type Child = Person & { classroom_id: number; animal: string; scarf: string };
export type Permission = {
  id: number;
  child: Child;
  guardian: Person;
  pickup_date: string;
  status: "active" | "cancelled";
};
export type Pickup = {
  id: number;
  child: Child;
  adult: Person;
  status: Status;
  without_pass_reason: string | null;
  updated_at: string;
};
export type GateChild = {
  child: Child;
  status: Status | null;
  pickup_id: number | null;
  expected: Adult[];
};
export type Note = { id: number; child: Child; kind: string; at: string; read_at: string | null };

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public reason?: string,
  ) {
    super(message);
  }
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("No connection. Use the school's usual process until it returns.", 0);
  }
  if (response.ok) return response.status === 204 ? (undefined as T) : response.json();
  const problem = await response.json().catch(() => ({}));
  const message =
    typeof problem.detail === "string"
      ? problem.detail
      : response.status === 422
        ? "Please check what you typed."
        : "Something went wrong. Please try again.";
  throw new ApiError(message, response.status, problem.reason);
}

export const get = <T,>(path: string) => send<T>("GET", path);
export const post = <T,>(path: string, body?: unknown) => send<T>("POST", path, body);
