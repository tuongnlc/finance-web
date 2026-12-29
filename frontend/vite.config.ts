import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  devtools: false,
  plugins: [react(), tailwindcss()],
  server: {
    host: '0.0.0.0',
    port: 3001,
    hmr: {
      host: '192.168.1.20',
    },
  },
  build: {
    // Build directly into the directory FastAPI serves static files from.
    outDir: '../backend/static',
    emptyOutDir: true,
  },
})
