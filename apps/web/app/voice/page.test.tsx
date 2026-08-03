import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("./voice-chat", () => ({
  VoiceChat: () => <div data-testid="voice-chat-mock">voice chat mock</div>,
}));

import VoicePage from "./page";

describe("VoicePage", () => {
  it("renders the VoiceChat client component", () => {
    render(<VoicePage />);
    expect(screen.getByTestId("voice-chat-mock")).toBeInTheDocument();
  });
});
