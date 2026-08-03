import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

/**
 * Minimal Vitest config: jsdom environment (needed for hooks/components that
 * touch browser APIs like MediaRecorder/WebSocket/Audio) and the same `@/*`
 * path alias Next.js resolves via `tsconfig.json`. `@vitejs/plugin-react` is
 * required for `.tsx` test/component files: `tsconfig.json` sets
 * `"jsx": "preserve"` (Next's own SWC transform handles it at build time),
 * so Vite's SSR module loader has no JSX transform on its own and fails
 * every `.tsx` file with "Unexpected JSX expression" without this plugin.
 *
 * `test.globals: true` exposes `afterEach`/`describe`/`it` as true globals —
 * required for `@testing-library/react`'s automatic DOM cleanup between
 * tests to register itself. Without it, rendered components from one test
 * leak into the next within the same file (duplicate `role="status"` etc.).
 */
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./vitest.setup.ts"],
  },
  resolve: {
    alias: {
      "@": import.meta.dirname,
    },
  },
});
