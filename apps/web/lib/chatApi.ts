import { Client } from "@langchain/langgraph-sdk";

/**
 * Creates a LangGraph SDK client for the chat runtime.
 *
 * All requests go through the Next.js `/api` proxy route
 * (`app/api/[...path]/route.ts`), which forwards them to the LangGraph dev
 * server (`LANGGRAPH_API_URL`) server-side. On the server (SSR) requests
 * fall back to a relative `/api` URL.
 */
export function createClient() {
  const apiUrl =
    typeof window !== "undefined"
      ? new URL("/api", window.location.href).href
      : "/api";

  return new Client({ apiUrl });
}
