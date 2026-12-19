export type Page<T> = { items: T[]; total: number; page: number; size: number };
export type Company = {
  id: number;
  name: string;
  description: string;
  country: string;
  sector: string;
  website: string;
};
export type Job = {
  id: number;
  title: string;
  company_id: number;
  company_name: string;
  sector: string;
  work_mode: string;
  employment_type: string;
  location: string;
  country: string;
  description: string;
  apply_url: string;
  deadline: string | null;
  published_at: string;
  is_fresher: boolean;
};
export const categories = ["remote", "fresher", "government", "private", "international"] as const;
export type Category = (typeof categories)[number];
export const title = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");
export const label = (category: Category) => title(category) + " jobs";
export const categoriesPath = (category: Category) => "/" + category + "-jobs";
export const countryName = (code: string) =>
  new Intl.DisplayNames(["en"], { type: "region" }).of(code) || code;
export type Params = { [key: string]: string | string[] | undefined };
export const single = (x: Params[string]) => (Array.isArray(x) ? x[0] : x)?.trim().slice(0, 160) || "";
export function pageNumber(value: Params[string]) {
  const n = Number(single(value));
  return Number.isInteger(n) && n >= 1 && n <= 1000000 ? String(n) : "1";
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const origin =
    typeof window === "undefined" ? process.env.JOBFINDER_API || "http://127.0.0.1:8000" : "";
  const res = await fetch(origin + path, {
    cache: "no-store",
    signal: AbortSignal.timeout(6000),
    ...init,
    headers: init?.method ? { "Content-Type": "application/json" } : undefined,
  });
  if (!res.ok) {
    const problem = (await res.json().catch(() => null))?.error;
    const field = problem?.fields?.[0];
    throw new ApiError(
      res.status,
      field
        ? title(field.field) + " — " + field.message
        : problem?.message || "Unable to reach the local API.",
    );
  }
  return res.status === 204 ? (undefined as T) : res.json();
}
export async function read<T>(path: string) {
  try {
    return await request<T>("/api/v1/" + path);
  } catch {
    return null;
  }
}
