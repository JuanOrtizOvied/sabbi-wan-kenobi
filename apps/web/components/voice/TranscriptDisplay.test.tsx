import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { VoiceTurn } from "@/hooks/useVoiceState";
import { TranscriptDisplay } from "./TranscriptDisplay";

const scrollIntoViewMock = vi.fn();

beforeEach(() => {
  scrollIntoViewMock.mockClear();
  Element.prototype.scrollIntoView = scrollIntoViewMock;
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("TranscriptDisplay", () => {
  it("shows an empty-state hint when there is no history yet", () => {
    render(<TranscriptDisplay messages={[]} interimTranscript="" />);
    expect(screen.getByText(/say something to start/i)).toBeInTheDocument();
  });

  it("renders each message with a role label and its text", () => {
    const messages: VoiceTurn[] = [
      { role: "user", text: "Hola, como estas" },
      { role: "assistant", text: "Muy bien, gracias" },
    ];
    render(<TranscriptDisplay messages={messages} interimTranscript="" />);

    expect(screen.getByText("Hola, como estas")).toBeInTheDocument();
    expect(screen.getByText("Muy bien, gracias")).toBeInTheDocument();
    expect(screen.getByText(/you/i)).toBeInTheDocument();
    expect(screen.getByText(/assistant/i)).toBeInTheDocument();
  });

  it("shows the interim transcript while the user is still speaking", () => {
    render(
      <TranscriptDisplay messages={[]} interimTranscript="estoy hablando" />,
    );
    expect(screen.getByText("estoy hablando")).toBeInTheDocument();
  });

  it("scrolls to the newest content whenever the transcript changes", () => {
    const { rerender } = render(
      <TranscriptDisplay messages={[]} interimTranscript="" />,
    );
    expect(scrollIntoViewMock).toHaveBeenCalledTimes(1);

    rerender(
      <TranscriptDisplay
        messages={[{ role: "user", text: "hola" }]}
        interimTranscript=""
      />,
    );
    expect(scrollIntoViewMock).toHaveBeenCalledTimes(2);
  });
});
