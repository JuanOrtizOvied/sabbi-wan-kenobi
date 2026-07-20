// packages/shared/src/index.ts
//
// Shared TypeScript types used across apps/web and any future clients.
// The types below are placeholders that demonstrate the pattern — replace
// them with your own domain types as the project grows.

// EXAMPLE — replace with your domain
export interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  createdAt: string;
}

// EXAMPLE — replace with your domain
export interface User {
  id: string;
  email: string;
  role: string;
  createdAt: string;
}

// EXAMPLE — replace with your domain
export interface ApiResponse<T> {
  data: T | null;
  error: string | null;
}
