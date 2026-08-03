import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { AuthUser } from "@/components/auth/AuthProvider";
import type { UseVoiceStateResult } from "@/hooks/useVoiceState";

const mockUseAuth = vi.fn();
vi.mock("@/components/auth/AuthProvider", () => ({
  useAuth: () => mockUseAuth(),
}));

const mockUseVoiceState = vi.fn();
vi.mock("@/hooks/useVoiceState", () => ({
  useVoiceState: (...args: unknown[]) => mockUseVoiceState(...args),
}));

const mockCreateConversation = vi.fn();
vi.mock("@/lib/voiceApi", () => ({
  createConversation: (...args: unknown[]) => mockCreateConversation(...args),
}));

import { VoiceChat } from "./voice-chat";

const freeUser: AuthUser = { id: "u1", email: "free@x.com", role: "user", tier: "free" };
const premiumUser: AuthUser = {
  id: "u2",
  email: "premium@x.com",
  role: "user",
  tier: "premium",
};

function baseVoiceState(
  overrides: Partial<UseVoiceStateResult> = {},
): UseVoiceStateResult {
  return {
    state: "idle",
    transcript: "",
    interimTranscript: "",
    error: null,
    messages: [],
    startListening: vi.fn(),
    stopListening: vi.fn(),
    cancel: vi.fn(),
    ...overrides,
  };
}

beforeEach(() => {
  mockUseAuth.mockReset();
  mockUseVoiceState.mockReset();
  mockCreateConversation.mockReset();
  mockUseVoiceState.mockReturnValue(baseVoiceState());
  mockCreateConversation.mockResolvedValue({
    id: "conv-1",
    thread_id: "thread-1",
    title: null,
    created_at: "2026-08-03T00:00:00Z",
  });
});

describe("VoiceChat", () => {
  it("shows the premium gate for a free-tier user and never starts a voice session", () => {
    mockUseAuth.mockReturnValue({
      user: freeUser,
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
    });

    render(<VoiceChat />);

    expect(
      screen.getByRole("heading", { name: /premium/i }),
    ).toBeInTheDocument();
    expect(mockCreateConversation).not.toHaveBeenCalled();
  });

  it("renders the voice orb and controls for a premium user", () => {
    mockUseAuth.mockReturnValue({
      user: premiumUser,
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
    });

    render(<VoiceChat />);

    expect(screen.getByRole("status")).toHaveTextContent(/idle/i);
    expect(
      screen.getByRole("button", { name: /start listening/i }),
    ).toBeInTheDocument();
  });

  it("creates a voice conversation on mount for a premium user and feeds it into useVoiceState", async () => {
    mockUseAuth.mockReturnValue({
      user: premiumUser,
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
    });

    render(<VoiceChat />);

    await vi.waitFor(() => expect(mockCreateConversation).toHaveBeenCalledTimes(1));
    await vi.waitFor(() =>
      expect(mockUseVoiceState).toHaveBeenLastCalledWith({
        conversationId: "conv-1",
        threadId: "thread-1",
      }),
    );
  });

  it("calls startListening when the mic button is clicked", async () => {
    const startListening = vi.fn();
    mockUseAuth.mockReturnValue({
      user: premiumUser,
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
    });
    mockUseVoiceState.mockReturnValue(baseVoiceState({ startListening }));

    const { default: userEvent } = await import("@testing-library/user-event");
    render(<VoiceChat />);

    await userEvent.setup().click(
      screen.getByRole("button", { name: /start listening/i }),
    );
    expect(startListening).toHaveBeenCalledTimes(1);
  });
});
