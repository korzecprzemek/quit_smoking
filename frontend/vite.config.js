import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The FastAPI backend (docker compose or `uv run uvicorn`) on port 8000.
    // Going through the dev server keeps requests same-origin: no CORS needed.
    // 127.0.0.1, not localhost: Node may resolve localhost to IPv6 (::1),
    // where uvicorn doesn't listen by default.
    proxy: {
      '/api': {
        target: process.env.API_PROXY_TARGET ?? 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
