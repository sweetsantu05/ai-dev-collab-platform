import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  build: { assetsInlineLimit: 0 },
  server: {
    proxy: {
      "/api": {
        target: process.env.API_PROXY_TARGET ?? "http://127.0.0.1:8000",
        ws: true,
      },
    },
  },
  test: { environment: "jsdom", include: ["tests/**/*.test.tsx", "tests/pagesProxy.test.js"] },
});
