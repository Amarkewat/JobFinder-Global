import { NextResponse, type NextRequest } from "next/server";

// Validate the original Host before Next rewrites a request to the loopback API.
// Exclude streaming bulk file upload routes so large datasets do not buffer in Proxy RAM.
export function proxy(request: NextRequest) {
  const host = request.headers.get("host") || "";
  if (!/^(localhost|127\.0\.0\.1)(:\d{1,5})?$/i.test(host)) {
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
    "/health",
  ],
};
