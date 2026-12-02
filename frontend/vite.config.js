import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Compila hacia `static/frontend/` con nombres determinísticos para que
// Django los cargue con `{% static 'frontend/parking-console.js' %}`.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: '../static/frontend',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        entryFileNames: 'parking-console.js',
        chunkFileNames: '[name]-[hash].js',
        assetFileNames: (assetInfo) =>
          assetInfo.name && assetInfo.name.endsWith('.css')
            ? 'parking-console.css'
            : '[name][extname]',
      },
    },
  },
})
