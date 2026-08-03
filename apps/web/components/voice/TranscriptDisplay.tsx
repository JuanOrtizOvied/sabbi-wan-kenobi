import { useEffect, useRef, type FC } from "react";
import type { VoiceTurn } from "@/hooks/useVoiceState";

export interface TranscriptDisplayProps {
  messages: VoiceTurn[];
  interimTranscript: string;
}

const ROLE_LABEL: Record<VoiceTurn["role"], string> = {
  user: "You",
  assistant: "Assistant",
};

/**
 * Shows the finalized conversation history plus the live interim transcript
 * while the user is still speaking. Auto-scrolls to the newest content on
 * every update, per design's Frontend Component Architecture.
 */
export const TranscriptDisplay: FC<TranscriptDisplayProps> = ({
  messages,
  interimTranscript,
}) => {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, interimTranscript]);

  const isEmpty = messages.length === 0 && !interimTranscript;

  return (
    <div className="flex w-full max-w-lg flex-1 flex-col gap-3 overflow-y-auto px-4 py-2 text-sm">
      {isEmpty && (
        <p className="m-auto text-center text-neutral-400">
          Say something to start the conversation.
        </p>
      )}

      {messages.map((turn, index) => (
        <div
          key={`${turn.role}-${index}`}
          className={`flex flex-col gap-0.5 ${
            turn.role === "user" ? "items-end text-right" : "items-start"
          }`}
        >
          <span className="text-xs font-medium uppercase tracking-wider text-neutral-400">
            {ROLE_LABEL[turn.role]}
          </span>
          <p className="max-w-[85%] text-neutral-100">{turn.text}</p>
        </div>
      ))}

      {interimTranscript && (
        <div className="flex flex-col items-end gap-0.5 text-right">
          <span className="text-xs font-medium uppercase tracking-wider text-neutral-400">
            {ROLE_LABEL.user}
          </span>
          <p className="max-w-[85%] italic text-neutral-400">
            {interimTranscript}
          </p>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
};
