import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import dts from 'vite-plugin-dts'
import path from 'path'

export default defineConfig({
  plugins: [react(), dts({ include: ['src/index.tsx'] })],
  build: {
    lib: {
      entry: path.resolve(__dirname, 'src/index.tsx'),
      name: 'ChatbotForEveryone',
      formats: ['iife', 'es'],
      fileName: (format) => `widget.${format}.js`,
    },
    rollupOptions: {
      external: ['react', 'react-dom'],
      output: {
        globals: { React: 'React', 'react-dom': 'ReactDOM' },
        assetFileNames: 'widget.[ext]',
      },
    },
    minify: 'terser',
    sourcemap: true,
  },
})