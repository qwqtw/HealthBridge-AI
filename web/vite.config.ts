import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    strictPort: true,
    allowedHosts: ["web"],
    cors: false,
    proxy: {
      "^/(api/|health/|docs$|openapi\\.json$)": {
        target: "http://api:8000",
        changeOrigin: false,
      },
    },
  },
  test: {
    environment: "jsdom",
    coverage: {
      provider: "v8",
      include: [
        "src/Status.tsx",
        "src/Login.tsx",
        "src/Workspace.tsx",
        "src/api.ts",
      ],
      thresholds: { lines: 80 },
    },
  },
});
