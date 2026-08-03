"use client";

import { useEffect, useState, type FC } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { PremiumGate } from "@/components/voice/PremiumGate";
import { TranscriptDisplay } from "@/components/voice/TranscriptDisplay";
import { VoiceControls } from "@/components/voice/VoiceControls";
import { VoiceOrb } from "@/components/voice/VoiceOrb";
import { useVoiceState } from "@/hooks/useVoiceState";
import { createConversation } from "@/lib/voiceApi";

const PREMIUM_TIER = "premium";

/**
 * `/voice` client entry point — gates on `user.tier`, then composes the
 * state-machine-driven UI. See design.md "Frontend Component Architecture".
 */
export const VoiceChat: FC = () => {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (!user || user.tier !== PREMIUM_TIER) {
    return <PremiumGate />;
  }

  return <PremiumVoiceSession />;
};

const LoadingScreen: FC = () => (
  <main className="flex h-dvh items-center justify-center bg-neutral-950 text-neutral-400">
    <p role="status">Loading...</p>
  </main>
);

interface VoiceConversationRef {
  id: string;
  threadId: string;
}

/**
 * Rendered only once `user.tier === "premium"` is confirmed. Creates the
 * backing `VoiceConversation` on mount (design: "conversation creation" via
 * `createConversation()`), then drives `useVoiceState` with the resulting
 * `conversationId`/`threadId`. `useVoiceState` is called unconditionally
 * (React hooks rule) with empty ids until the conversation resolves — no
 * user interaction is possible before then since the mic button only
 * appears once this component is mounted at all.
 */
const PremiumVoiceSession: FC = () => {
  const [conversation, setConversation] = useState<VoiceConversationRef | null>(
    null,
  );
  const [conversationError, setConversationError] = useState<string | null>(
    null,
  );

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const conv = await createConversation();
        if (!cancelled) {
          setConversation({ id: conv.id, threadId: conv.thread_id });
        }
      } catch (err) {
        if (!cancelled) {
          setConversationError(
            err instanceof Error ? err.message : "Unable to start voice session",
          );
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const voice = useVoiceState({
    conversationId: conversation?.id ?? "",
    threadId: conversation?.threadId ?? "",
  });

  return (
    <main className="flex h-dvh flex-col items-center bg-neutral-950 text-white">
      <TranscriptDisplay
        messages={voice.messages}
        interimTranscript={voice.interimTranscript}
      />
      <VoiceOrb state={voice.state} />
      <VoiceControls
        state={voice.state}
        error={voice.error ?? conversationError}
        onStartListening={() => void voice.startListening()}
        onStopListening={voice.stopListening}
        onCancel={voice.cancel}
      />
    </main>
  );
};
