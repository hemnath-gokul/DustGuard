import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: "http://127.0.0.1:18763",
    viewport: { width: 1440, height: 940 },
  },
  webServer: {
    cwd: "..",
    command: "uv run --frozen python -m tests.e2e_server",
    url: "http://127.0.0.1:18763/api/v1/ready",
    reuseExistingServer: false,
    timeout: 60000,
  },
});
