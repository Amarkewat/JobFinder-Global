import { NextResponse, type NextRequest } from "next/server";

// Validate the original Host before Next rewrites a request to the loopback API.
// Exclude streaming bulk file upload routes so large datasets do not buffer in Proxy RAM.
export function proxy(request: NextRequest) {
  const host = request.headers.get("host") || "";
  const loopback = /^(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?$/i;
  const hosts = request.headers.get("x-forwarded-host")?.split(",") || [];
  const peers = request.headers.get("x-forwarded-for")?.split(",") || [];
  if (!loopback.test(host) || hosts.some((h) => !loopback.test(h.trim())) ||
      peers.some((ip) => !["127.0.0.1", "::1", "::ffff:127.0.0.1"].includes(ip.trim())) ||
      request.headers.has("forwarded")) {
    return NextResponse.json(
      { error: { code: "forbidden", message: "Local access only", fields: [] } },
      { status: 403 },
    );
  }
  return NextResponse.next();
}
export const config = {
  matcher: [
    "/api/((?!v1/admin/companies/imports/upload|v1/admin/acquisition/seeds/upload|v1/admin/job-imports/upload|v1/admin/scanner/bulk-upload).*)",
    "/((?!api/|_next/|favicon.ico).*)",
  ],
};
