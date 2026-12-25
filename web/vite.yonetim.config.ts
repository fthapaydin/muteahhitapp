import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// Yönetim paneli ayrı bir uygulamadır: müşteri sitesine tek satır yönetim kodu girmez.
export default defineConfig({
  root: fileURLToPath(new URL('./yonetim', import.meta.url)),
  plugins: [react()],
  server: {
    port: 5174, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8000' },
    fs: { allow: [fileURLToPath(new URL('.', import.meta.url))] },
  },
  build: { outDir: '../dist-yonetim', emptyOutDir: true },
})
