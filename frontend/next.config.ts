import type { NextConfig } from "next";

const backendBase =
  process.env.BACKEND_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";


const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api-proxy/:path*",
        destination: `${backendBase}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
