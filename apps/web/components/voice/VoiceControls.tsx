import { type FC } from "react";
import type { VoiceState } from "@/hooks/useVoiceState";

export interface VoiceControlsProps {
  state: VoiceState;
  error: string | null;
  onStartListening: () => void;
  onStopListening: () => void;
  onCancel: () => void;
}

const MicIcon: FC = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="size-7">
    <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
    <path d="M19 10v2a7 7 0 0 1-14 0v-2" strokeLinecap="round" />
    <line x1="12" y1="19" x2="12" y2="23" strokeLinecap="round" />
    <line x1="8" y1="23" x2="16" y2="23" strokeLinecap="round" />
  </svg>
);

const StopIcon: FC = () => (
  <svg viewBox="0 0 24 24" fill="currentColor" className="size-6">
    <rect x="6" y="6" width="12" height="12" rx="2" />
  </svg>
);

/**
 * Mic button + stop/cancel + link back to text chat, wired to the handlers
 * `useVoiceState` exposes. Presentational only — no state of its own.
 */
export const VoiceControls: FC<VoiceControlsProps> = ({
  state,
  error,
  onStartListening,
  onStopListening,
  onCancel,
}) => {
  return (
    <div className="flex w-full max-w-sm flex-col items-center gap-4 px-4 py-6">
      {error && (
        <div
          role="alert"
          className="w-full rounded-lg border border-red-400/40 bg-red-950/40 px-3 py-2 text-center text-sm text-red-300"
        >
          {error}
        </div>
      )}

      <div className="flex items-center gap-4">
        {state === "idle" && (
          <button
            type="button"
            aria-label="Start listening"
            onClick={onStartListening}
            className="flex size-16 items-center justify-center rounded-full bg-indigo-500 text-white shadow-lg transition-transform hover:scale-105 active:scale-95"
          >
            <MicIcon />
          </button>
        )}

        {state === "listening" && (
          <button
            type="button"
            aria-label="Stop listening"
            onClick={onStopListening}
            className="flex size-16 items-center justify-center rounded-full bg-red-500 text-white shadow-lg transition-transform hover:scale-105 active:scale-95"
          >
            <StopIcon />
          </button>
        )}

        {(state === "processing" || state === "speaking") && (
          <button
            type="button"
            aria-label="Cancel"
            onClick={onCancel}
            className="rounded-full border border-neutral-600 px-5 py-2.5 text-sm font-medium text-neutral-200 transition-colors hover:bg-neutral-800"
          >
            Cancel
          </button>
        )}
      </div>

      <a
        href="/"
        className="text-sm text-neutral-400 underline-offset-4 transition-colors hover:text-neutral-200 hover:underline"
      >
        Back to text chat
      </a>
    </div>
  );
};
