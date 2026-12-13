import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
import path from "path";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["favicon-32x32.png", "apple-touch-icon.png", "logo.png", "emblema.png"],
      manifest: {
        name: "Herdix - Gestión Ganadera",
        short_name: "Herdix",
        description:
          "Aplicación de gestión ganadera para explotaciones bovinas y equinas.",
        lang: "es",
        start_url: "/",
        display: "standalone",
        background_color: "#F9F7EF",
        theme_color: "#2F5038",
        icons: [
          {
            src: "/pwa-192x192.png",
            sizes: "192x192",
            type: "image/png",
          },
          {
            src: "/pwa-512x512.png",
            sizes: "512x512",
            type: "image/png",
          },
          {
            src: "/pwa-maskable-512x512.png",
            sizes: "512x512",
            type: "image/png",
            purpose: "maskable",
          },
        ],
      },
      workbox: {
        // Notificaciones push (public/push-sw.js)
        importScripts: ["push-sw.js"],
        // Las fuentes también, para que sin conexión la app se vea igual
        globPatterns: ["**/*.{js,css,html,woff2}"],
        // Evita cachear las llamadas a la API: siempre deben ir a la red.
        runtimeCaching: [
          {
            urlPattern: ({ url }) => url.pathname.startsWith("/api"),
            handler: "NetworkOnly",
          },
        ],
      },
    }),
  ],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      // Redirige las llamadas /api/* al backend en desarrollo
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
