import type { NextConfig } from "next";
const api = process.env.JOBFINDER_API || "http://127.0.0.1:8000";
const config: NextConfig = {
  // Keep both dev and build scoped to this app even with other lockfiles above it.
  turbopack: { root: __dirname },
  outputFileTracingRoot: __dirname,
  poweredByHeader: false,
  devIndicators: false,
  experimental: { cpus: 2 },
  async rewrites() {
    return [
      { source: "/api/v1/:path*", destination: api + "/api/v1/:path*" },
      { source: "/api/health", destination: api + "/health" },
      { source: "/health", destination: api + "/health" },
    ];
  },
  async headers() {
    return [{ source: "/:path*", headers: [
      {key: "X-Frame-Options", value: "DENY"},
      {key: "X-Content-Type-Options", value: "nosniff"},
      {key: "Referrer-Policy", value: "no-referrer"},
    ] }];
  }
};
export default config;
