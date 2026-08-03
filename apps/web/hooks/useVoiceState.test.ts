import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type {
  ConversationResponse,
  VoiceMessageResponse,
} from "@/lib/voiceApi";

vi.mock("@/lib/voiceApi", () => ({
  getSttToken: vi.fn(),
  createConversation: vi.fn(),
  uploadAudio: vi.fn(),
  synthesizeSpeech: vi.fn(),
  getConversations: vi.fn(),
  getMessages: vi.fn(),
}));

vi.mock("@/lib/chatApi", () => ({
  createClient: vi.fn(),
}));

import { createClient } from "@/lib/chatApi";
import { getSttToken, synthesizeSpeech, uploadAudio } from "@/lib/voiceApi";
import { useVoiceState } from "./useVoiceState";

/** Deterministic replacement for the browser's WebSocket during tests. */
class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;
  static instances: MockWebSocket[] = [];

  readyState = MockWebSocket.CONNECTING;
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onerror: (() => void) | null = null;
  onclose: (() => void) | null = null;
  sent: unknown[] = [];
  url: string;
  protocols: string | string[] | undefined;

  constructor(url: string, protocols?: string | string[]) {
    this.url = url;
    this.protocols = protocols;
    MockWebSocket.instances.push(this);
  }

  send(data: unknown) {
    this.sent.push(data);
  }

  close() {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.();
  }

  triggerOpen() {
    this.readyState = MockWebSocket.OPEN;
    this.onopen?.();
  }

  triggerMessage(payload: unknown) {
    this.onmessage?.({ data: JSON.stringify(payload) });
  }
}

/** Deterministic replacement for the browser's MediaRecorder during tests. */
class MockMediaRecorder {
  static instances: MockMediaRecorder[] = [];

  state: "inactive" | "recording" | "paused" = "inactive";
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  stream: unknown;

  constructor(stream: unknown) {
    this.stream = stream;
    MockMediaRecorder.instances.push(this);
  }

  start(_timeslice?: number) {
    this.state = "recording";
  }

  stop() {
    this.state = "inactive";
    this.onstop?.();
  }

  triggerData(blob: Blob) {
    this.ondataavailable?.({ data: blob });
  }
}

/** Deterministic replacement for `new Audio(...)` during tests. */
class MockAudio {
  static instances: MockAudio[] = [];

  onended: (() => void) | null = null;
  src: string;
  play = vi.fn().mockResolvedValue(undefined);
  pause = vi.fn();

  constructor(src: string) {
    this.src = src;
    MockAudio.instances.push(this);
  }

  triggerEnded() {
    this.onended?.();
  }
}

const mockGetUserMedia = vi.fn();

function latestWebSocket(): MockWebSocket {
  const ws = MockWebSocket.instances.at(-1);
  if (!ws) throw new Error("No WebSocket instance was created");
  return ws;
}

function latestRecorder(): MockMediaRecorder {
  const recorder = MockMediaRecorder.instances.at(-1);
  if (!recorder) throw new Error("No MediaRecorder instance was created");
  return recorder;
}

function latestAudio(): MockAudio {
  const audio = MockAudio.instances.at(-1);
  if (!audio) throw new Error("No Audio instance was created");
  return audio;
}

const fakeConversationResponse: ConversationResponse = {
  id: "conv-1",
  thread_id: "thread-1",
  title: null,
  created_at: "2026-08-03T00:00:00Z",
};

const fakeVoiceMessage: VoiceMessageResponse = {
  id: "msg-1",
  conversation_id: fakeConversationResponse.id,
  role: "user",
  transcript: "hola",
  s3_audio_key: "voice/u/c/m.webm",
  duration_ms: null,
  created_at: "2026-08-03T00:00:01Z",
};

beforeEach(() => {
  vi.stubGlobal("WebSocket", MockWebSocket);
  vi.stubGlobal("MediaRecorder", MockMediaRecorder);
  vi.stubGlobal("Audio", MockAudio);
  vi.stubGlobal("crypto", { randomUUID: () => "mock-uuid" });
  vi.stubGlobal("URL", {
    ...URL,
    createObjectURL: vi.fn(() => "blob:mock-audio-url"),
  });
  vi.stubGlobal(
    "fetch",
    vi.fn().mockRejectedValue(new Error("fetch must not be called directly")),
  );
  mockGetUserMedia.mockReset();
  Object.defineProperty(globalThis.navigator, "mediaDevices", {
    value: { getUserMedia: mockGetUserMedia },
    configurable: true,
  });

  MockWebSocket.instances = [];
  MockMediaRecorder.instances = [];
  MockAudio.instances = [];

  vi.mocked(getSttToken).mockResolvedValue({
    token: "dg-temp-token",
    url: "wss://api.deepgram.com/v1/listen",
    expires_in: 10,
  });
  vi.mocked(uploadAudio).mockResolvedValue(fakeVoiceMessage);
  vi.mocked(synthesizeSpeech).mockResolvedValue({
    ok: true,
    status: 200,
    headers: new Headers({
      "X-Voice-Message-Id": "msg-2",
      "X-S3-Audio-Key": "voice/u/c/msg-2.mp3",
    }),
    blob: vi.fn().mockResolvedValue(new Blob(["fake-mp3"])),
  } as unknown as Response);
  vi.mocked(createClient).mockReturnValue({
    runs: {
      wait: vi.fn().mockResolvedValue({
        messages: [{ content: "hola de vuelta" }],
      }),
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
  } as any);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe("useVoiceState", () => {
  it("starts idle", () => {
    const { result } = renderHook(() =>
      useVoiceState({ conversationId: "conv-1", threadId: "thread-1" }),
    );
    expect(result.current.state).toBe("idle");
    expect(result.current.error).toBeNull();
  });

  it("transitions idle -> listening -> processing -> speaking -> idle for a full voice turn", async () => {
    mockGetUserMedia.mockResolvedValue({
      getTracks: () => [{ stop: vi.fn() }],
    });

    const { result } = renderHook(() =>
      useVoiceState({ conversationId: "conv-1", threadId: "thread-1" }),
    );

    await act(async () => {
      await result.current.startListening();
    });
    expect(result.current.state).toBe("listening");

    act(() => {
      latestWebSocket().triggerOpen();
    });
    act(() => {
      latestRecorder().triggerData(new Blob(["chunk"]));
    });

    // Interim result updates interimTranscript but not the final transcript.
    act(() => {
      latestWebSocket().triggerMessage({
        channel: { alternatives: [{ transcript: "ho" }] },
        is_final: false,
        speech_final: false,
      });
    });
    expect(result.current.interimTranscript).toBe("ho");

    // Final + speech_final result ends listening and kicks off processing.
    act(() => {
      latestWebSocket().triggerMessage({
        channel: { alternatives: [{ transcript: "hola" }] },
        is_final: true,
        speech_final: true,
      });
    });

    await waitFor(() => expect(result.current.state).toBe("speaking"));
    expect(uploadAudio).toHaveBeenCalledWith(
      expect.objectContaining({ conversationId: "conv-1", transcript: "hola" }),
    );
    expect(vi.mocked(createClient).mock.results[0]?.value.runs.wait).toHaveBeenCalled();
    expect(synthesizeSpeech).toHaveBeenCalledWith(
      expect.objectContaining({
        conversationId: "conv-1",
        text: "hola de vuelta",
      }),
    );

    act(() => {
      latestAudio().triggerEnded();
    });

    await waitFor(() => expect(result.current.state).toBe("idle"));
  });

  it("stays idle with an inline error when microphone permission is denied", async () => {
    mockGetUserMedia.mockRejectedValue(
      new DOMException("Permission denied", "NotAllowedError"),
    );

    const { result } = renderHook(() =>
      useVoiceState({ conversationId: "conv-1", threadId: "thread-1" }),
    );

    await act(async () => {
      await result.current.startListening();
    });

    expect(result.current.state).toBe("idle");
    expect(result.current.error).toBeTruthy();
    expect(MockWebSocket.instances).toHaveLength(0);
  });

  it("cancel returns to idle from listening and tears down the connection", async () => {
    mockGetUserMedia.mockResolvedValue({
      getTracks: () => [{ stop: vi.fn() }],
    });

    const { result } = renderHook(() =>
      useVoiceState({ conversationId: "conv-1", threadId: "thread-1" }),
    );

    await act(async () => {
      await result.current.startListening();
    });
    expect(result.current.state).toBe("listening");

    act(() => {
      latestWebSocket().triggerOpen();
    });

    act(() => {
      result.current.cancel();
    });

    expect(result.current.state).toBe("idle");
    expect(latestWebSocket().readyState).toBe(MockWebSocket.CLOSED);
  });
});
