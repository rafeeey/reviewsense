import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const backend = { target: "http://127.0.0.1:8000", changeOrigin: false };
const proxy = { "/api": backend, "/health": backend };
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy },
  preview: { proxy },
});
