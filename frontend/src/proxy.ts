import { NextResponse, type NextRequest } from "next/server";

// Validate the original Host before Next rewrites a request to the loopback API.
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
export const config = { matcher: ["/api/:path*", "/health"] };
