import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig(async ({ command, mode }) => {
  if (command === "serve" && mode === "mock") {
    const { mockApi } = await import("./mock/api.mjs");
    return { plugins: [vue(), mockApi()] };
  }
  return {
    plugins: [vue()],
    server: {
      proxy: {
        "/api": "http://localhost:18081",
        "/review": "http://localhost:18082",
      },
    },
  };
});
