"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createClient } from "@/lib/chatApi";
import { getSttToken, synthesizeSpeech, uploadAudio } from "@/lib/voiceApi";

export type VoiceState = "idle" | "listening" | "processing" | "speaking";

export interface VoiceTurn {
  role: "user" | "assistant";
  text: string;
}

export interface UseVoiceStateParams {
  /** Voice conversation id (from `createConversation()`), used for uploads. */
  conversationId: string;
  /** LangGraph thread id tied to the same voice conversation. */
  threadId: string;
}

export interface UseVoiceStateResult {
  state: VoiceState;
  transcript: string;
  interimTranscript: string;
  error: string | null;
  messages: VoiceTurn[];
  startListening: () => Promise<void>;
  stopListening: () => void;
  cancel: () => void;
}

const DEEPGRAM_WS_URL =
  "wss://api.deepgram.com/v1/listen?language=es&model=nova-2&interim_results=true&utterance_end_ms=1000";
const ASSISTANT_GRAPH_ID = "agent";
const MEDIA_RECORDER_TIMESLICE_MS = 250;

interface DeepgramTranscriptEvent {
  channel?: { alternatives?: Array<{ transcript?: string }> };
  is_final?: boolean;
  speech_final?: boolean;
}

function parseDeepgramMessage(raw: unknown): {
  text: string;
  isFinal: boolean;
  speechFinal: boolean;
} {
  try {
    const parsed = JSON.parse(String(raw)) as DeepgramTranscriptEvent;
    return {
      text: parsed.channel?.alternatives?.[0]?.transcript ?? "",
      isFinal: parsed.is_final === true,
      speechFinal: parsed.speech_final === true,
    };
  } catch {
    return { text: "", isFinal: false, speechFinal: false };
  }
}

/** Extracts the last assistant message's text content from a LangGraph run result. */
function extractAssistantText(runResult: unknown): string {
  if (
    runResult != null &&
    typeof runResult === "object" &&
    "messages" in runResult &&
    Array.isArray((runResult as { messages: unknown }).messages)
  ) {
    const messages = (
      runResult as { messages: Array<{ content?: unknown }> }
    ).messages;
    const last = messages.at(-1);
    if (last && typeof last.content === "string") {
      return last.content;
    }
  }
  return "";
}

/**
 * Drives the `/voice` state machine: `idle -> listening -> processing ->
 * speaking -> idle`. Owns the Deepgram WebSocket, the MediaRecorder capture
 * of the user's mic, the LangGraph run, and TTS playback — see design.md
 * "Frontend Component Architecture" / "State Machine".
 */
export function useVoiceState({
  conversationId,
  threadId,
}: UseVoiceStateParams): UseVoiceStateResult {
  const [state, setState] = useState<VoiceState>("idle");
  const [transcript, setTranscript] = useState("");
  const [interimTranscript, setInterimTranscript] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [messages, setMessages] = useState<VoiceTurn[]>([]);

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<BlobPart[]>([]);
  const finalTranscriptRef = useRef("");
  const audioElRef = useRef<HTMLAudioElement | null>(null);
  const userMessageIdRef = useRef("");
  // Lazily created once per hook instance — chatApi.ts only exports the
  // `createClient()` factory, there is no shared module-level singleton.
  const clientRef = useRef(createClient());

  const cleanupListening = useCallback(() => {
    if (wsRef.current) {
      try {
        wsRef.current.close();
      } catch {
        // already closed
      }
      wsRef.current = null;
    }
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") {
      try {
        recorder.stop();
      } catch {
        // already stopped
      }
    }
    mediaRecorderRef.current = null;
    if (streamRef.current) {
      for (const track of streamRef.current.getTracks()) track.stop();
      streamRef.current = null;
    }
  }, []);

  const cleanupAudio = useCallback(() => {
    if (audioElRef.current) {
      audioElRef.current.onended = null;
      audioElRef.current.pause();
      audioElRef.current = null;
    }
  }, []);

  const cancel = useCallback(() => {
    cleanupListening();
    cleanupAudio();
    audioChunksRef.current = [];
    finalTranscriptRef.current = "";
    setInterimTranscript("");
    setState("idle");
  }, [cleanupListening, cleanupAudio]);

  const runAssistantTurn = useCallback(
    async (finalText: string, audioBlob: Blob) => {
      setState("processing");
      try {
        await uploadAudio({
          audio: audioBlob,
          conversationId,
          messageId: userMessageIdRef.current,
          transcript: finalText,
        });
        setMessages((prev) => [...prev, { role: "user", text: finalText }]);

        const runResult = await clientRef.current.runs.wait(
          threadId,
          ASSISTANT_GRAPH_ID,
          { input: { messages: [{ type: "human", content: finalText }] } },
        );
        const assistantText = extractAssistantText(runResult);

        setState("speaking");
        const assistantMessageId = crypto.randomUUID();
        const ttsRes = await synthesizeSpeech({
          text: assistantText,
          conversationId,
          messageId: assistantMessageId,
        });
        if (!ttsRes.ok) {
          throw new Error(`Speech synthesis failed (status ${ttsRes.status})`);
        }
        setMessages((prev) => [
          ...prev,
          { role: "assistant", text: assistantText },
        ]);

        const audioBlobOut = await ttsRes.blob();
        const audioUrl = URL.createObjectURL(audioBlobOut);
        const audioEl = new Audio(audioUrl);
        audioElRef.current = audioEl;
        audioEl.onended = () => {
          cleanupAudio();
          setState("idle");
        };
        await audioEl.play();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Voice turn failed");
        cleanupAudio();
        setState("idle");
      }
    },
    [cleanupAudio, conversationId, threadId],
  );

  const finishListening = useCallback(() => {
    const finalText = finalTranscriptRef.current.trim();
    const chunks = audioChunksRef.current;
    audioChunksRef.current = [];
    cleanupListening();
    setInterimTranscript("");

    if (!finalText) {
      setState("idle");
      return;
    }

    const audioBlob = new Blob(chunks, { type: "audio/webm" });
    void runAssistantTurn(finalText, audioBlob);
  }, [cleanupListening, runAssistantTurn]);

  const stopListening = useCallback(() => {
    if (state !== "listening") return;
    finishListening();
  }, [state, finishListening]);

  const startListening = useCallback(async () => {
    setError(null);
    setTranscript("");
    setInterimTranscript("");
    finalTranscriptRef.current = "";
    audioChunksRef.current = [];
    userMessageIdRef.current = crypto.randomUUID();

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError("Microphone access denied");
      return;
    }
    streamRef.current = stream;

    let token: string;
    try {
      const sttToken = await getSttToken();
      token = sttToken.token;
    } catch {
      setError("Unable to start voice session");
      cleanupListening();
      return;
    }

    const ws = new WebSocket(DEEPGRAM_WS_URL, ["token", token]);
    wsRef.current = ws;

    const recorder = new MediaRecorder(stream);
    mediaRecorderRef.current = recorder;

    recorder.ondataavailable = (event: BlobEvent) => {
      if (event.data.size === 0) return;
      audioChunksRef.current.push(event.data);
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(event.data);
      }
    };

    ws.onopen = () => {
      recorder.start(MEDIA_RECORDER_TIMESLICE_MS);
    };

    ws.onmessage = (event: MessageEvent) => {
      const { text, isFinal, speechFinal } = parseDeepgramMessage(event.data);
      if (!text) return;
      if (isFinal) {
        finalTranscriptRef.current =
          `${finalTranscriptRef.current} ${text}`.trim();
        setTranscript(finalTranscriptRef.current);
        setInterimTranscript("");
        if (speechFinal) {
          finishListening();
        }
      } else {
        setInterimTranscript(text);
      }
    };

    ws.onerror = () => {
      setError("Voice connection error");
    };

    setState("listening");
  }, [cleanupListening, finishListening]);

  useEffect(() => {
    return () => {
      cleanupListening();
      cleanupAudio();
    };
  }, [cleanupListening, cleanupAudio]);

  return {
    state,
    transcript,
    interimTranscript,
    error,
    messages,
    startListening,
    stopListening,
    cancel,
  };
}
