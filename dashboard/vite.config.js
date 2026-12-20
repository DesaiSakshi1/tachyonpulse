import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // In development the page comes from Vite, so send API calls to the Python server.
  server: { proxy: { '/api': { target: 'http://127.0.0.1:8000', ws: true } } }, // ws: the live view
})
