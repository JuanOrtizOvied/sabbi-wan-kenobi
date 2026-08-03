import { type FC } from "react";
import type { VoiceState } from "@/hooks/useVoiceState";

export interface VoiceOrbProps {
  state: VoiceState;
}

const STATE_ANNOUNCEMENT: Record<VoiceState, string> = {
  idle: "Idle — tap the microphone to start speaking",
  listening: "Listening",
  processing: "Processing your request",
  speaking: "Speaking",
};

/** Per-state visual treatment for the core orb circle. No external animation
 * libraries — pure Tailwind utilities plus the `voice-orb-*` keyframes
 * defined in `app/globals.css`. */
const ORB_CLASSES: Record<VoiceState, string> = {
  idle: "animate-pulse bg-gradient-to-br from-indigo-500/40 to-purple-500/40",
  listening:
    "bg-gradient-to-br from-indigo-400 to-purple-500 [animation:voice-orb-glow_1.6s_ease-in-out_infinite]",
  processing:
    "animate-spin bg-gradient-to-tr from-indigo-400 via-purple-400 to-transparent",
  speaking:
    "bg-gradient-to-br from-emerald-400 to-teal-500 [animation:voice-orb-glow_0.9s_ease-in-out_infinite]",
};

/**
 * Central visual indicator of the `/voice` state machine. Renders a plain
 * `<div>` orb (no canvas/WebGL) whose animation reflects `idle` / `listening`
 * / `processing` / `speaking`. State changes are also announced to assistive
 * tech via a visually-hidden `role="status"` region, per design's Frontend
 * Component Architecture.
 */
export const VoiceOrb: FC<VoiceOrbProps> = ({ state }) => {
  return (
    <div className="relative flex size-48 items-center justify-center sm:size-56">
      {state === "speaking" && (
        <>
          <span
            aria-hidden
            className="absolute inset-0 rounded-full bg-emerald-400/40 [animation:voice-orb-ripple_1.8s_ease-out_infinite]"
          />
          <span
            aria-hidden
            className="absolute inset-0 rounded-full bg-emerald-400/40 [animation:voice-orb-ripple_1.8s_ease-out_infinite_0.6s]"
          />
        </>
      )}
      <div
        aria-hidden
        className={`relative size-32 rounded-full shadow-2xl transition-colors duration-500 sm:size-40 ${ORB_CLASSES[state]}`}
      />
      <span role="status" aria-live="polite" className="sr-only">
        {STATE_ANNOUNCEMENT[state]}
      </span>
    </div>
  );
};
