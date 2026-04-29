import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // During development, proxy /analyze and /rank to Flask
      '/analyze': { target: 'http://localhost:5000', changeOrigin: true },
      '/rank':    { target: 'http://localhost:5000', changeOrigin: true },
      '/health':  { target: 'http://localhost:5000', changeOrigin: true },
    },
  },
})
