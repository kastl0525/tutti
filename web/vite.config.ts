/// <reference types="vitest/config" />
import { readFileSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

/** Bricht den Build ab, wenn ein Paket ausgeliefert wird, das nicht in der Lizenzübersicht steht. */
function licenseCheck(): Plugin {
  return {
    name: 'tutti-lizenzen',
    apply: 'build',
    generateBundle(_, bundle) {
      const file = new URL('../licenses/components.json', import.meta.url);
      const { components } = JSON.parse(readFileSync(file, 'utf8')) as { components: { npm?: string[] }[] };
      const known = new Set(components.flatMap((c) => c.npm ?? []));
      const used = new Set<string>();
      for (const chunk of Object.values(bundle)) {
        if (chunk.type !== 'chunk') continue;
        for (const id of Object.keys(chunk.modules)) {
          const name = id.replaceAll('\\', '/').match(/.*\/node_modules\/((?:@[^/]+\/)?[^/]+)/)?.[1];
          if (name) used.add(name);
        }
      }
      const missing = [...used].filter((n) => !known.has(n));
      if (missing.length) this.error(`Ohne Lizenz in licenses/components.json: ${missing.join(', ')}`);
    },
  };
}

export default defineConfig(({ mode }) => ({
  plugins: [svelte(), licenseCheck()],
  server: {
    proxy: {
      '/api': 'http://localhost:5000',
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // Keine base64-eingebetteten Assets (Schriften, Bilder) – alles als eigene Datei.
    assetsInlineLimit: 0,
  },
  // Svelte im Test als Client-Build auflösen (mount statt SSR).
  resolve: mode === 'test' ? { conditions: ['browser'] } : undefined,
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.ts'],
    restoreMocks: true,
  },
}));
