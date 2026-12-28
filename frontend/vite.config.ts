import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react-swc';
import tailwindcss from '@tailwindcss/vite';
import { bundleBudgetPlugin } from '@webbpulse/bundle-budget';
import { markdownFrontmatter } from './build/markdownFrontmatter.ts';
import { prerenderedPreview } from './build/prerenderedPreview.ts';
import { themeInitScript } from './build/themeInitScript.ts';

export default defineConfig(({ mode, isSsrBuild }) => ({
  plugins: [
    react(),
    tailwindcss(),
    markdownFrontmatter(),
    themeInitScript(),
    bundleBudgetPlugin(),
    prerenderedPreview(),
  ],
  build: { manifest: !isSsrBuild },
  server: {
    port: 5173,
    host: true,
    ...(mode === 'development'
      ? {
          proxy: {
            '/api': {
              target: 'http://localhost:8000',
              changeOrigin: true,
              secure: false,
            },
          },
        }
      : {}),
  },
}));
