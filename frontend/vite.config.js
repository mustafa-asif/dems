import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react()],
    server: {
      // With VITE_API_URL empty, the app calls /api on its own address and the dev server
      // forwards it to the backend, so the whole app can be shared through one tunnel URL.
      proxy: { "/api": env.API_PROXY_TARGET || "http://localhost:8000" },
      allowedHosts: [".trycloudflare.com"],
    },
  };
});
