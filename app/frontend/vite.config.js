import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "path";

export default defineConfig({
  envDir: "../..",
  plugins: [react(), tailwindcss()],
  base: "/fomento/",
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    allowedHosts: ["observatoriocti.secti.ba.gov.br"],
    host: "0.0.0.0",
    port: 5173,
    hmr: {
      host: "observatoriocti.secti.ba.gov.br",
      protocol: "wss",
      clientPort: 443,
    },
    proxy: {
      "/fomento/api/v1": {
        target: "http://api:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/fomento\/api\/v1/, "/api/v1"),
      },
    },
  },
});