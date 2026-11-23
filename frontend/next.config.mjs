const backend = process.env.BACKEND_URL || "http://127.0.0.1:5000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
      { source: "/admin-api/:path*", destination: `${backend}/admin/api/:path*` },
      { source: "/webhooks/:path*", destination: `${backend}/webhooks/:path*` },
      { source: "/health", destination: `${backend}/health` },
    ];
  },
};

export default nextConfig;
