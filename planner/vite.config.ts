import { defineConfig } from 'vite';

const allowedHosts = ['modera-apartment-7g5g.apps.jonathanbw.me']; // the private preview

// built into the folder GitHub Pages already publishes, next to the 1-bedroom watch page
export default defineConfig({ base: './', build: { outDir: '../site/242', emptyOutDir: true }, preview: { allowedHosts }, server: { allowedHosts } });
