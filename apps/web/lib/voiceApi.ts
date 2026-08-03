import { fetchWithAuth } from "@/lib/fetchWithAuth";

/**
 * Voice API client — talks to the FastAPI `/voice/*` endpoints through the
 * Next.js proxy (`/api/voice/*`, see `app/api/[...path]/route.ts`). All
 * requests go through `fetchWithAuth` for automatic 401 -> refresh -> retry,
 * matching the pattern established by `AuthProvider`'s `fetchMe`.
 */

export interface ConversationResponse {
  id: string;
  thread_id: string;
  title: string | null;
  created_at: string;
}

export interface VoiceMessageResponse {
  id: string;
  conversation_id: string;
  role: string;
  transcript: string;
  s3_audio_key: string;
  duration_ms: number | null;
  created_at: string;
}

export interface SttTokenResponse {
  token: string;
  url: string;
  expires_in: number;
}

async function parseJsonOrThrow<T>(res: Response, action: string): Promise<T> {
  if (!res.ok) {
    throw new Error(`${action} failed (status ${res.status})`);
  }
  return (await res.json()) as T;
}

/** POST /voice/stt-token — mints a short-TTL Deepgram temp key. */
export async function getSttToken(): Promise<SttTokenResponse> {
  const res = await fetchWithAuth("/api/voice/stt-token", { method: "POST" });
  return parseJsonOrThrow<SttTokenResponse>(res, "Fetching STT token");
}

/** POST /voice/conversations — creates a new voice conversation. */
export async function createConversation(
  title?: string,
): Promise<ConversationResponse> {
  const res = await fetchWithAuth("/api/voice/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: title ?? null }),
  });
  return parseJsonOrThrow<ConversationResponse>(res, "Creating conversation");
}

/**
 * POST /voice/upload-audio — stores the user's recorded audio in S3 and
 * creates the corresponding `VoiceMessage`. `messageId` is generated
 * client-side so the same id can be reused for the S3 key.
 */
export async function uploadAudio(params: {
  audio: Blob;
  conversationId: string;
  messageId: string;
  transcript: string;
}): Promise<VoiceMessageResponse> {
  const formData = new FormData();
  formData.append("audio", params.audio, `${params.messageId}.webm`);
  formData.append("conversation_id", params.conversationId);
  formData.append("message_id", params.messageId);
  formData.append("transcript", params.transcript);

  const res = await fetchWithAuth("/api/voice/upload-audio", {
    method: "POST",
    body: formData,
  });
  return parseJsonOrThrow<VoiceMessageResponse>(res, "Uploading audio");
}

/**
 * POST /voice/tts — proxies text to ElevenLabs and streams audio back.
 * Returns the raw `Response` (not parsed) so the caller can read
 * `X-Voice-Message-Id` / `X-S3-Audio-Key` headers and stream/blob the body.
 */
export async function synthesizeSpeech(params: {
  text: string;
  conversationId: string;
  messageId: string;
}): Promise<Response> {
  return fetchWithAuth("/api/voice/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text: params.text,
      conversation_id: params.conversationId,
      message_id: params.messageId,
    }),
  });
}

/** GET /voice/conversations — lists the caller's voice conversations. */
export async function getConversations(): Promise<ConversationResponse[]> {
  const res = await fetchWithAuth("/api/voice/conversations");
  return parseJsonOrThrow<ConversationResponse[]>(
    res,
    "Listing conversations",
  );
}

/** GET /voice/conversations/{id}/messages — lists messages, chronological. */
export async function getMessages(
  conversationId: string,
): Promise<VoiceMessageResponse[]> {
  const res = await fetchWithAuth(
    `/api/voice/conversations/${conversationId}/messages`,
  );
  return parseJsonOrThrow<VoiceMessageResponse[]>(res, "Listing messages");
}
