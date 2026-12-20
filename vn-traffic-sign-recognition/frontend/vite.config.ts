import { fileURLToPath, URL } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Backend FastAPI: API + WebSocket dưới /api, ảnh/biểu đồ tĩnh dưới /reports.
// Mặc định cổng 8000; đổi bằng VNTSR_BACKEND_URL khi chạy backend ở cổng khác (ví dụ backend tạm cho E2E).
const BACKEND = process.env.VNTSR_BACKEND_URL ?? "http://localhost:8000";
const proxy = {
  "/api": { target: BACKEND, changeOrigin: true, ws: true },
  "/reports": { target: BACKEND, changeOrigin: true },
};

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { port: 5173, strictPort: true, proxy },
  preview: { port: 5173, strictPort: true, proxy },
  build: {
    outDir: "dist",
    sourcemap: false,
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ["react", "react-dom", "react-router-dom", "@tanstack/react-query"],
          charts: ["recharts"],
        },
      },
    },
  },
});
