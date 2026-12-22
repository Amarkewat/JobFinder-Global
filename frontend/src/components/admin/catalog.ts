import {
  Activity,
  Ban,
  Bot,
  BriefcaseBusiness,
  Building2,
  ClipboardCheck,
  CopyCheck,
  Database,
  FileCheck2,
  History,
  Inbox,
  LayoutGrid,
  ListChecks,
  ScanLine,
  Settings2,
  type LucideIcon,
} from "lucide-react";

export type QualitySummary = {
  publication_eligible?: boolean;
  local_eligible?: boolean;
  visibility_scope?: string;
  local_searchable?: boolean;
  local_display_allowed?: boolean;
  manual_gates_clear?: boolean;
  blockers?: string[];
  missing_employer_evidence?: boolean;
  missing_permission?: boolean;
  unknown_location?: boolean;
  invalid_qualification?: boolean;
  source_permission_warning?: string | null;
  commercial_reuse_allowed?: boolean;
  source_evidence_quality?: string;
  source_name?: string | null;
  company_name?: string | null;
  company_website_status?: string;
  company_status?: string;
};
export type Value = string | boolean | number | null;
export type Row = Record<string, Value>;
export type Field = {
  key: string;
  name: string;
  type?: "text" | "url" | "long" | "date" | "checkbox" | "number" | "company" | "source";
  options?: string[];
  placeholder?: string;
  optional?: boolean;
  initial?: Value;
};
export type Module = {
  slug: string;
  name: string;
  icon: LucideIcon;
  description: string;
  fields?: Field[];
  add?: string;
  search?: string;
  path?: string;
  stat?: string;
  immutable?: boolean;
  customOnly?: boolean;
};

const source: Field = { key: "source_id", name: "Job source", type: "source" };
const company: Field = { key: "company_id", name: "Company", type: "company" };
const country: Field = { key: "country", name: "Country code (two letters)", initial: "IN" };
const enabled: Field = { key: "enabled", name: "Enabled", type: "checkbox" };
const notes: Field = { key: "notes", name: "Notes", type: "long" };

export const modules: Module[] = [
  {
    slug: "",
    name: "Overview",
    icon: LayoutGrid,
    description: "Live totals from this device’s database.",
  },
  {
    slug: "companies",
    name: "Companies",
    icon: Building2,
    stat: "companies",
    description:
      "Discover, bulk import (CSV/XLSX/JSON), verify official websites, and discover career pages.",
    add: "Add company",
    search: "Company name",
    fields: [
      { key: "name", name: "Company name" },
      { key: "sector", name: "Sector", options: ["private", "government"], initial: "private" },
      country,
      { key: "state", name: "State / UT", optional: true, placeholder: "Karnataka" },
      { key: "district", name: "District", optional: true },
      { key: "city", name: "City", optional: true, placeholder: "Bengaluru" },
      {
        key: "industry",
        name: "Industry",
        options: [
          "other",
          "it_software",
          "startups",
          "banking_finance",
          "bpo_support",
          "manufacturing",
          "healthcare",
          "retail",
          "engineering",
          "government",
          "mnc",
        ],
        initial: "other",
      },
      { key: "is_mnc", name: "Multinational company (MNC)", type: "checkbox" },
      { key: "website", name: "Official website", type: "url", optional: true },
      { key: "description", name: "Description", type: "long", optional: true },
    ],
  },
  {
    slug: "acquisition",
    name: "Data acquisition",
    icon: Database,
    stat: "companies",
    description:
      "Researched dataset registry, license gates, website seed importer, matching queues, 21-platform ATS matrix, onboarding checklist & permission outreach templates.",
    customOnly: true,
  },
  {
    slug: "jobs",
    name: "Job vacancies",
    icon: BriefcaseBusiness,
    stat: "jobs",
    description:
      "New and edited vacancies enter verification. Editing a live job removes it from search until republished.",
    add: "Add job",
    search: "Job title",
    fields: [
      { key: "title", name: "Job title" },
      company,
      source,
      { key: "location", name: "Location" },
      country,
      { key: "location_state", name: "State / UT", optional: true },
      { key: "location_city", name: "City", optional: true },
      { key: "work_mode", name: "Work mode", options: ["onsite", "hybrid", "remote"] },
      {
        key: "employment_type",
        name: "Employment type",
        options: ["Full-time", "Part-time", "Contract", "Internship", "Temporary"],
      },
      { key: "apply_url", name: "Official application link", type: "url" },
      { key: "source_url", name: "Original source URL", type: "url", optional: true },
      { key: "requisition_id", name: "Requisition ID", optional: true },
      { key: "posted_at", name: "Posting date (UTC)", type: "date", optional: true },
      { key: "salary_min", name: "Minimum salary", type: "number", optional: true },
      { key: "salary_max", name: "Maximum salary", type: "number", optional: true },
      { key: "salary_currency", name: "Currency code", optional: true },
      { key: "experience_min_years", name: "Minimum experience (years)", type: "number", optional: true },
      { key: "experience_max_years", name: "Maximum experience (years)", type: "number", optional: true },
      { key: "salary_text", name: "Disclosed salary", optional: true, placeholder: "e.g. ₹8–12 LPA" },
      { key: "qualification", name: "Qualification", optional: true, placeholder: "B.E. / B.Tech / Any Graduate" },
      { key: "required_qualification", name: "Required qualification", optional: true, placeholder: "B.Tech, B.E." },
      { key: "preferred_qualification", name: "Preferred qualification", optional: true, placeholder: "M.Tech / MBA" },
      {
        key: "remote_scope",
        name: "Remote scope",
        options: ["unknown", "onsite_only", "worldwide", "country_restricted", "multi_country", "regional"],
        optional: true,
      },
      { key: "eligibility_countries", name: "Eligible countries (ISO codes)", optional: true, placeholder: "IN or US, GB" },
      { key: "experience_text", name: "Experience", optional: true, placeholder: "0–2 years" },
      { key: "skills", name: "Required skills (comma-separated)", optional: true },
      { key: "graduation_batch", name: "Graduation batch", optional: true, placeholder: "2025 / 2026" },
      { key: "vacancy_count", name: "Vacancy count", type: "number", optional: true },
      { key: "deadline", name: "Closing date (UTC)", type: "date", optional: true },
      {
        key: "job_category",
        name: "Role category",
        options: ["engineering_it", "data_ai", "product_design", "sales_marketing", "operations_support", "finance_hr", "healthcare_science", "general"],
        optional: true,
      },
      { key: "visibility_scope", name: "Visibility scope", options: ["private_local", "public_export"], initial: "private_local" },
      { key: "source_evidence", name: "Source attribution / evidence", type: "long", optional: true },
      { key: "is_fresher", name: "Open to freshers", type: "checkbox" },
      { key: "description", name: "Description", type: "long" },
    ],
  },
  {
    slug: "government",
    name: "Government recruitment",
    icon: Building2,
    description: "Official recruitment notices, private imports and approved schedules.",
    customOnly: true,
  },
  {
    slug: "job-imports",
    name: "Manual job imports",
    icon: ListChecks,
    stat: "jobs",
    description:
      "Manual job entry, single/multiple job URL references, and CSV/XLSX/JSON imports with duplicate and deadline expiry checks.",
    customOnly: true,
  },
  {
    slug: "website-review",
    name: "Website review",
    icon: FileCheck2,
    description: "Review uncertain company identities and domain conflicts before scanning.",
  },
  {
    slug: "sources",
    name: "Job sources",
    icon: Database,
    stat: "sources",
    description:
      "Save new sources disabled. Enable them after reviewing the employer endpoint and documenting the required permissions.",
    add: "Add source",
    search: "Source name",
    fields: [
      { key: "name", name: "Source name" },
      { key: "kind", name: "Type", options: ["official", "third_party", "ats", "rss", "api"] },
      { key: "url", name: "Source URL", type: "url" },
      {
        key: "category_group",
        name: "Category group",
        options: ["other", "employer", "ats", "private_fresher", "government", "international", "major_platform"],
        initial: "other",
      },
      {
        key: "permitted_method",
        name: "Collection method",
        options: ["manual_only", "external_search_link", "rss", "api", "ats_api", "html_permitted", "playwright_permitted"],
        initial: "manual_only",
      },
      { key: "priority", name: "Priority (1–100)", type: "number", initial: 50 },
      { key: "scan_frequency_minutes", name: "Scan frequency (minutes)", type: "number", initial: 1440 },
      enabled,
    ],
  },
  {
    slug: "permissions",
    name: "Permissions",
    icon: FileCheck2,
    description:
      "Track collection, storage, commercial reuse, republication, robots.txt status, terms, and rate limits.",
    add: "Add permission",
    search: "Permission notes",
    fields: [
      source,
      { key: "evidence_url", name: "Evidence URL", type: "url" },
      { key: "collection_allowed", name: "Collection allowed", type: "checkbox" },
      { key: "storage_allowed", name: "Storage allowed", type: "checkbox" },
      { key: "local_display_allowed", name: "Local display allowed (localhost only)", type: "checkbox" },
      { key: "reuse_allowed", name: "Reuse allowed", type: "checkbox" },
      { key: "republication_allowed", name: "Republication allowed", type: "checkbox" },
      { key: "commercial_reuse_allowed", name: "Commercial reuse allowed", type: "checkbox" },
      { key: "api_available", name: "API available", type: "checkbox" },
      { key: "rss_available", name: "RSS available", type: "checkbox" },
      { key: "playwright_allowed", name: "Playwright allowed (when needed)", type: "checkbox" },
      {
        key: "evidence_quality",
        name: "Evidence quality",
        options: ["unverified", "robots_only", "terms_documented", "explicit_written", "official_employer"],
        initial: "unverified",
      },
      {
        key: "robots_status",
        name: "Robots.txt status",
        options: ["unchecked", "allowed", "partial", "disallowed", "unreachable"],
        initial: "unchecked",
      },
      { key: "rate_limit_rpm", name: "Rate limit (requests/min)", type: "number", initial: 10 },
      { key: "expires_on", name: "Expires on (UTC)", type: "date", optional: true },
      { key: "attribution_requirements", name: "Attribution requirements", type: "long", optional: true },
      { key: "terms_summary", name: "Applicable terms", type: "long", optional: true },
      notes,
    ],
  },
  {
    slug: "career-sites",
    name: "Website scanner",
    icon: ScanLine,
    stat: "career_sites",
    description:
      "Smart Website Scanner: paste single, multiple, or bulk URLs to detect careers, ATS, RSS, sitemaps, and JSON-LD.",
    add: "Add career site",
    search: "Career URL",
    fields: [company, source, { key: "url", name: "Career URL", type: "url" }, enabled],
  },
  {
    slug: "blocks",
    name: "Blocked websites",
    icon: Ban,
    stat: "blocked",
    description:
      "Blocking a domain hides jobs with matching source or application hosts, including subdomains.",
    add: "Block website",
    search: "Domain",
    fields: [
      { key: "host", name: "Domain", placeholder: "example.org" },
      { key: "reason", name: "Reason for blocking", type: "long" },
    ],
  },
  {
    slug: "verification",
    name: "Verification queue",
    icon: ClipboardCheck,
    stat: "pending",
    description:
      "Check each employer, application link, posting rights and closing date manually before verifying.",
    path: "jobs",
  },
  {
    slug: "publishing-queue",
    name: "Publishing queue",
    icon: ListChecks,
    stat: "queued",
    description:
      "Publish reviewed jobs manually, oldest queued first. The API rechecks eligibility before publishing.",
  },
  {
    slug: "scans",
    name: "Scan history",
    icon: History,
    stat: "scans",
    description:
      "Review scan runs, failed scans, retry candidates, and export scan reports.",
    add: "Log result",
    immutable: true,
    fields: [
      source,
      { key: "result", name: "Outcome", options: ["skipped", "success", "failed"] },
      { key: "found", name: "Jobs found", type: "number", initial: 0 },
      notes,
    ],
  },
  {
    slug: "duplicates",
    name: "Duplicate records",
    icon: CopyCheck,
    stat: "duplicates_tracked",
    description:
      "Inspect canonical job records linked to multiple source references via requisition ID, canonical URL, or similarity.",
    customOnly: true,
  },
  {
    slug: "automation",
    name: "Automation",
    icon: Bot,
    stat: "scheduled_tasks",
    description:
      "Local scheduler (off by default), 4 HTTP / 1 browser worker pools, retries, logs, resource monitor, and emergency stop.",
    customOnly: true,
  },
  {
    slug: "messages",
    name: "Contact inbox",
    icon: Inbox,
    stat: "messages",
    description: "Messages submitted on this device. No email is sent.",
    search: "Email",
  },
  {
    slug: "health",
    name: "System health",
    icon: Activity,
    description: "API readiness and local database connectivity.",
  },
  {
    slug: "settings",
    name: "Settings",
    icon: Settings2,
    description: "Pausing new publications leaves existing listings visible.",
    fields: [
      { key: "publishing_enabled", name: "Allow manual publishing", type: "checkbox" },
      { key: "auto_publish", name: "Allow scheduled publishing of jobs that pass all checks", type: "checkbox" },
      { key: "freshness_days", name: "Maximum age of a posting in days (1–90)", type: "number" },
      { key: "page_size", name: "Default results per page (1–50)", type: "number" },
    ],
  },
];

export const states = ["pending", "verified", "queued", "published", "quarantined", "rejected", "archived", "expired"];
export const actions: Record<string, string[]> = {
  pending: ["verify", "quarantine", "reject", "archive"],
  verified: ["enqueue", "quarantine", "reopen", "reject"],
  queued: ["publish", "quarantine", "reopen", "reject"],
  published: ["unpublish", "rollback", "quarantine", "archive", "reopen"],
  quarantined: ["reopen", "reject", "archive"],
  expired: ["reopen", "quarantine", "archive"],
  rejected: ["reopen", "archive"],
  archived: ["reopen"],
};
export const api = "/api/v1/admin/";
