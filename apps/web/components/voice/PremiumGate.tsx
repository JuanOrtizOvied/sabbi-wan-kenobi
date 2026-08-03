import { type FC } from "react";

/**
 * Shown instead of the voice recorder UI to non-premium users. Deliberately
 * does not import or call anything from `navigator.mediaDevices` — the
 * microphone must never be requested for a free-tier account (spec: "Voice
 * UI and Conversation States" → "Non-premium user sees upgrade prompt").
 * The CTA links to `/upgrade`, a placeholder route — no billing flow exists
 * in this boilerplate yet.
 */
export const PremiumGate: FC = () => {
  return (
    <main className="flex h-dvh flex-col items-center justify-center gap-6 bg-neutral-950 px-6 text-center text-white">
      <div className="flex size-20 items-center justify-center rounded-full bg-indigo-500/20">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          className="size-9 text-indigo-300"
        >
          <path
            d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"
            strokeLinecap="round"
          />
          <path d="M19 10v2a7 7 0 0 1-14 0v-2" strokeLinecap="round" />
        </svg>
      </div>

      <div className="flex max-w-sm flex-col gap-2">
        <h1 className="text-2xl font-semibold">Voice chat is a Premium feature</h1>
        <p className="text-sm text-neutral-400">
          Upgrade to Premium to speak with the assistant in Spanish and hear
          it reply out loud.
        </p>
      </div>

      <a
        href="/upgrade"
        className="rounded-lg bg-indigo-500 px-6 py-3 text-sm font-medium text-white transition-opacity hover:opacity-90"
      >
        Upgrade to Premium
      </a>

      <a
        href="/"
        className="text-sm text-neutral-400 underline-offset-4 transition-colors hover:text-neutral-200 hover:underline"
      >
        Back to text chat
      </a>
    </main>
  );
};
