import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': `${import.meta.dirname}/src` },
  },
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    // En desarrollo la app llama a /api y /uploads en su mismo puerto y Vite se lo pasa al backend.
    // Asi el celular (por la IP de la PC) solo necesita llegar al 5173. En produccion se usa VITE_API_URL.
    proxy: {
      '/api': process.env.VITE_PROXY_API ?? 'http://localhost:8000',
      '/uploads': process.env.VITE_PROXY_API ?? 'http://localhost:8000',
    },
    // En Docker sobre Windows los cambios de archivos solo se ven sondeando.
    watch: process.env.VITE_POLLING === 'true' ? { usePolling: true, interval: 300 } : undefined,
  },
})
