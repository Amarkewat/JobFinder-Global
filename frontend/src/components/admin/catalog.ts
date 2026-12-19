import {
  Activity,
  Ban,
  BriefcaseBusiness,
  Building2,
  ClipboardCheck,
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
    description: "Profiles are visible in the public directory as soon as you save them.",
    add: "Add company",
    search: "Company name",
    fields: [
      { key: "name", name: "Company name" },
      { key: "sector", name: "Sector", options: ["private", "government"] },
      country,
      { key: "website", name: "Official website", type: "url" },
      { key: "description", name: "Description", type: "long", optional: true },
    ],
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
      { key: "work_mode", name: "Work mode", options: ["onsite", "hybrid", "remote"] },
      {
        key: "employment_type",
        name: "Employment type",
        options: ["Full-time", "Part-time", "Contract", "Internship", "Temporary"],
      },
      { key: "apply_url", name: "Official application link", type: "url" },
      { key: "deadline", name: "Closing date (UTC)", type: "date", optional: true },
      { key: "is_fresher", name: "Open to freshers", type: "checkbox" },
      { key: "description", name: "Description", type: "long" },
    ],
  },
  {
    slug: "sources",
    name: "Job sources",
    icon: Database,
    stat: "sources",
    description: "Use official only for an employer’s own career site. Enable a source after review.",
    add: "Add source",
    search: "Source name",
    fields: [
      { key: "name", name: "Source name" },
      { key: "kind", name: "Type", options: ["official", "third_party", "ats", "rss", "api"] },
      { key: "url", name: "Source URL", type: "url" },
      enabled,
    ],
  },
  {
    slug: "permissions",
    name: "Permissions",
    icon: FileCheck2,
    description:
      "Record the grant, scope and reuse terms for each source. One permission record per source.",
    add: "Add permission",
    search: "Permission notes",
    fields: [
      source,
      { key: "evidence_url", name: "Evidence URL", type: "url" },
      { key: "collection_allowed", name: "Collection allowed", type: "checkbox" },
      { key: "reuse_allowed", name: "Reuse allowed", type: "checkbox" },
      { key: "expires_on", name: "Expires on (UTC)", type: "date", optional: true },
      notes,
    ],
  },
  {
    slug: "career-sites",
    name: "Website scanner",
    icon: ScanLine,
    stat: "career_sites",
    description:
      "Configure career URLs on the exact source host. Automation is off. Enabling a site saves a preference only.",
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
      "Record prior authorized checks for reference. Logging a result never requests a website.",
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
      { key: "page_size", name: "Default results per page (1–50)", type: "number" },
    ],
  },
];
export const states = ["pending", "verified", "queued", "published", "rejected", "archived"];
export const actions: Record<string, string[]> = {
  pending: ["verify", "reject", "archive"],
  verified: ["enqueue", "reopen", "reject"],
  queued: ["publish", "reopen", "reject"],
  published: ["archive", "reopen"],
  rejected: ["reopen", "archive"],
  archived: ["reopen"],
};
export const api = "/api/v1/admin/";
