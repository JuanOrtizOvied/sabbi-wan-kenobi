import { defineConfig } from "vitest/config";

/**
 * Minimal Vitest config: jsdom environment (needed for hooks that touch
 * browser APIs like MediaRecorder/WebSocket/Audio) and the same `@/*` path
 * alias Next.js resolves via `tsconfig.json`. No config file existed yet —
 * this is the first test suite in the project (`hooks/useVoiceState.test.ts`).
 */
export default defineConfig({
  test: {
    environment: "jsdom",
  },
  resolve: {
    alias: {
      "@": import.meta.dirname,
    },
  },
});
