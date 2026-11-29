import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import siteConfig from "./site.config.json";

const canonicalHost = new URL(siteConfig.productionOrigin).hostname;

export default defineConfig({
  plugins: [react(), {
    name: "customer-page-indexing",
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        if (/^\/(?:account(?:\/|\?|$)|cart(?:\?|$)|checkout(?:\?|$)|api\/customer(?:\/|$))/.test(request.url || "")) {
          response.setHeader("X-Robots-Tag", "noindex, nofollow");
          response.setHeader("Cache-Control", "no-store");
          response.setHeader("Referrer-Policy", "same-origin");
        }
        next();
      });
    }
  }],
  clearScreen: false,
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    allowedHosts: [canonicalHost],
    fs: {
      deny: [".env", ".env.*", "*.{crt,pem}", "**/.git/**", "**/.local/**", "**/.venv-customer/**", "**/.venv-orb/**", "**/backend/**"]
    },
    proxy: {
      "/api/customer": {
        target: "http://127.0.0.1:8787",
        changeOrigin: false
      },
      "/api/checkout": {
        target: "http://127.0.0.1:8787",
        changeOrigin: false
      },
      "/api": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true
      }
    }
  },
  preview: {
    host: "0.0.0.0",
    port: 18030,
    strictPort: true,
    allowedHosts: [
      canonicalHost,
      "popsproof.com",
      "www.popsproof.com",
      "popsmatter.com",
      "www.popsmatter.com"
    ],
    proxy: {
      "/api/customer": {
        target: "http://127.0.0.1:8787",
        changeOrigin: false
      },
      "/api/checkout": {
        target: "http://127.0.0.1:8787",
        changeOrigin: false
      },
      "/api": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true
      }
    }
  }
});
