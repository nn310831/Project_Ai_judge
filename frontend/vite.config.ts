import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Development proxy only. No credential or API origin is embedded in the browser bundle.
const target = process.env.AI_JUDGE_DEV_API_ORIGIN || "http://127.0.0.1:8000";
const url = new URL(target);
if (
  url.protocol !== "http:" ||
  !["127.0.0.1", "localhost", "[::1]"].includes(url.hostname) ||
  url.username ||
  url.password ||
  url.search ||
  url.hash ||
  url.pathname !== "/"
) {
  throw new Error(
    "AI_JUDGE_DEV_API_ORIGIN must be a plain loopback HTTP origin",
  );
}
const proxy = Object.fromEntries(
  ["/api", "/health", "/openapi.json"].map((path) => [
    path,
    { target, changeOrigin: false },
  ]),
);
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    cors: false,
    proxy,
  },
  preview: {
    host: "127.0.0.1",
    port: 4173,
    strictPort: true,
    cors: false,
    proxy,
  },
});
