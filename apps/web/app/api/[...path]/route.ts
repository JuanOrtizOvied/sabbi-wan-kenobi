import { NextRequest, NextResponse } from "next/server";

const LANGGRAPH_API_URL =
  process.env["LANGGRAPH_API_URL"] || "http://localhost:2024";
const API_URL = process.env["API_URL"] || "http://localhost:3003";

const isFastApiPath = (path: string) =>
  path.startsWith("/auth/") || path.startsWith("/voice/");

/**
 * Proxies browser requests to the right backend: the LangGraph dev server
 * for assistant traffic, and the FastAPI service for `/auth/*` and
 * `/voice/*` (design decision #8 — only the Deepgram STT WebSocket
 * bypasses this proxy, since browsers connect to it directly). Forwards
 * request headers/body and preserves multiple `Set-Cookie` headers from
 * the upstream response.
 */
async function handleRequest(req: NextRequest) {
  const path = req.nextUrl.pathname.replace(/^\/api/, "");
  const upstreamBaseUrl = isFastApiPath(path) ? API_URL : LANGGRAPH_API_URL;
  const url = new URL(path, upstreamBaseUrl);
  url.search = req.nextUrl.search;

  // Request cookies (`app_access`/`app_refresh`) flow to the backend
  // automatically as part of `req.headers` — no special handling needed here.
  const headers = new Headers(req.headers);
  headers.delete("host");

  try {
    const response = await fetch(url, {
      method: req.method,
      headers,
      body: req.body,
      // @ts-expect-error — duplex is required for streaming request bodies
      duplex: "half",
    });

    // `Set-Cookie` headers must be forwarded individually. Reading a
    // standard `Headers` object via `.entries()`/`.get()` merges duplicate
    // entries with a comma, which corrupts multiple `Set-Cookie` headers —
    // `POST /auth/login` sets BOTH `app_access` and `app_refresh` in the same
    // response. `getSetCookie()` returns each cookie string separately so
    // both survive the proxy hop (critical for httpOnly cookie auth).
    const responseHeaders = new Headers(response.headers);
    responseHeaders.delete("set-cookie");
    const proxyResponse = new NextResponse(response.body, {
      status: response.status,
      headers: responseHeaders,
    });
    for (const cookie of response.headers.getSetCookie()) {
      proxyResponse.headers.append("set-cookie", cookie);
    }
    return proxyResponse;
  } catch (error) {
    // The upstream backend is unreachable. Surface a recoverable error to
    // the client instead of letting the request hang or fail silently.
    console.error("[api proxy] failed to reach upstream backend", {
      upstreamBaseUrl,
      error,
    });
    return NextResponse.json(
      {
        error: "backend_unavailable",
        message:
          "The backend is unreachable. Check that the API servers are running and proxy environment variables are configured correctly.",
      },
      { status: 502 },
    );
  }
}

export const GET = handleRequest;
export const POST = handleRequest;
export const PUT = handleRequest;
export const DELETE = handleRequest;
