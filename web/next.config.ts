import type { NextConfig } from "next";

const config: NextConfig = {
  // Keeps the Next.js dev badge off the demo screen.
  devIndicators: false,
  // The browser only talks to this server, so a phone on the same network works and the backend stays on localhost.
  rewrites: async () => [{ source: "/backend/:path*", destination: "http://127.0.0.1:8000/:path*" }],
};

export default config;
