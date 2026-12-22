export type Page<T> = { items: T[]; total: number; page: number; size: number };
export type Company = {
  id: number;
  name: string;
  display_name?: string | null;
  legal_name?: string | null;
  description: string;
  country: string;
  sector: string;
  website: string | null;
  state?: string | null;
  district?: string | null;
  city?: string | null;
  industry?: string;
  is_mnc?: boolean;
  company_status?: string;
  official_domain?: string | null;
  website_status?: string;
  verification_confidence?: number;
  verification_evidence?: string | null;
  last_verified_at?: string | null;
  registration_id?: string | null;
  priority_score?: number;
  priority_tier?: string;
  active_vacancies_count?: number;
  career_pages?: {
    id: number;
    url: string;
    page_type: string;
    ats_provider?: string | null;
    last_verified_at?: string | null;
  }[];
};
export type Job = {
  recruitment?: {
    advertisement: string; issuer: string; amendment_pdf?:string; state?:string; district?:string; total?: number; evidence: string; pdf: string; website: string;
    posted: string; start?: string; deadline: string; closes_ist?: string; exam?: string; fees?: string; selection?: string;
    posts: { name: string; department?: string; vacancies?: number; categories: Record<string,number>;
      criteria?: string; min_age?: number; max_age?: number; relaxation?: string; pay?: string; experience?: string }[];
  };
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
  requisition_id?: string | null;
  location_state?: string | null;
  location_city?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  salary_text?: string | null;
  qualification?: string | null;
  experience_text?: string | null;
  experience_min_years?: number | null;
  experience_max_years?: number | null;
  skills?: string | null;
  graduation_batch?: string | null;
  vacancy_count?: number | null;
  attribution_url?: string | null;
  discovered_at?: string | null;
  posted_at?: string | null;
  source_url?: string | null;
  source_name?: string | null;
  verified_at?: string | null;
  local_published_at?: string | null;
  visibility_scope?: "private_local" | "public_export" | string;
  is_local_only?: boolean;
  job_category?: string | null;
  ingestion_method?: string | null;
  generated_summary?: string | null;
  required_qualification?: string | null;
  preferred_qualification?: string | null;
  remote_scope?: string | null;
  eligibility_countries?: string | null;
};
export type ExternalSearchLink = {
  name: string;
  category_group: string;
  url: string;
  host: string;
  external_only?: boolean;
};
export type Taxonomy = {
  indian_states_and_uts: { code: string; name: string; kind: string }[];
  industries: { key: string; label: string }[];
  job_categories?: string[];
  qualifications?: string[];
  work_modes?: string[];
  employment_types?: string[];
};
export const categories = ["remote", "fresher", "government", "private", "international"] as const;
export type Category = (typeof categories)[number];
export const title = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");
export const label = (category: Category) => title(category) + " jobs";
export const categoriesPath = (category: Category) => "/" + category + "-jobs";
export const countryName = (code: string) => {
  if (!code || code === "ZZ") return "Country unspecified";
  try {
    return new Intl.DisplayNames(["en"], { type: "region" }).of(code) || code;
  } catch {
    return code;
  }
};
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
  const headers =
    init?.headers || (init?.method && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : undefined);
  const res = await fetch(origin + path, {
    cache: "no-store",
    signal: init?.signal || AbortSignal.timeout(30000),
    ...init,
    headers,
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

export async function uploadFile<T>(path: string, file: File): Promise<T> {
  const sep = path.includes("?") ? "&" : "?";
  return request<T>(`${path}${sep}filename=${encodeURIComponent(file.name)}`, {
    method: "POST",
    headers: { "Content-Type": "application/octet-stream" },
    body: file,
    signal: AbortSignal.timeout(120000),
  });
}

export async function read<T>(path: string) {
  try {
    return await request<T>("/api/v1/" + path);
  } catch {
    return null;
  }
}
