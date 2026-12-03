import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// API sunucusu (uvicorn) ayrı bir süreçte çalışır; hem geliştirme hem önizleme
// sunucusu /api isteklerini oraya devreder. Aksi hâlde `vite preview` ile
// açılan üretim derlemesi API'yi bulamaz ve ekranlar boş kalır.
const apiProxy = {
  "/api": {
    target: "http://localhost:8010",
    changeOrigin: true,
  },
};

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: apiProxy,
  },
  preview: {
    port: 4173,
    proxy: apiProxy,
  },
  build: {
    outDir: "dist",
    chunkSizeWarningLimit: 1200,
  },
});
