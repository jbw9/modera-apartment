import { defineConfig } from 'vite';

// built into the folder GitHub Pages already publishes, next to the 1-bedroom watch page
export default defineConfig({ base: './', build: { outDir: '../site/242', emptyOutDir: true } });
