import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    strictPort: true,
    proxy: { "^/(health/|docs$|openapi\\.json$)": "http://api:8000" },
  },
  test: {
    environment: "jsdom",
    coverage: {
      provider: "v8",
      include: ["src/Status.tsx"],
      thresholds: { lines: 80 },
    },
  },
});
