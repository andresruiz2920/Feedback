import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// El proxy hace que el navegador hable con el backend en el mismo origen
// (así las cookies de sesión funcionan sin problemas de CORS).
const BACKEND = process.env.VITE_BACKEND_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: BACKEND, changeOrigin: true },
      "/static": { target: BACKEND, changeOrigin: true },
    },
  },
});
