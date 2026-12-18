import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  timeout: 30000,
  use: {
    baseURL: "http://web:5173",
    viewport: { width: 1360, height: 940 },
    trace: "off",
    video: "off",
  },
  reporter: [["line"], ["junit", { outputFile: "/artifacts/browser.xml" }]],
});
