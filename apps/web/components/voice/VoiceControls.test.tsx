import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { VoiceControls } from "./VoiceControls";

describe("VoiceControls", () => {
  it("starts listening when the mic button is pressed while idle", async () => {
    const user = userEvent.setup();
    const onStartListening = vi.fn();
    render(
      <VoiceControls
        state="idle"
        error={null}
        onStartListening={onStartListening}
        onStopListening={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start listening/i }));
    expect(onStartListening).toHaveBeenCalledTimes(1);
  });

  it("stops listening when the mic button is pressed while listening", async () => {
    const user = userEvent.setup();
    const onStopListening = vi.fn();
    render(
      <VoiceControls
        state="listening"
        error={null}
        onStartListening={vi.fn()}
        onStopListening={onStopListening}
        onCancel={vi.fn()}
      />,
    );

    await user.click(screen.getByRole("button", { name: /stop/i }));
    expect(onStopListening).toHaveBeenCalledTimes(1);
  });

  it("shows a cancel button while processing that calls onCancel", async () => {
    const user = userEvent.setup();
    const onCancel = vi.fn();
    render(
      <VoiceControls
        state="processing"
        error={null}
        onStartListening={vi.fn()}
        onStopListening={vi.fn()}
        onCancel={onCancel}
      />,
    );

    await user.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("renders an inline error message when error is set", () => {
    render(
      <VoiceControls
        state="idle"
        error="Microphone access denied"
        onStartListening={vi.fn()}
        onStopListening={vi.fn()}
        onCancel={vi.fn()}
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Microphone access denied",
    );
  });

  it("renders no alert when error is null", () => {
    render(
      <VoiceControls
        state="idle"
        error={null}
        onStartListening={vi.fn()}
        onStopListening={vi.fn()}
        onCancel={vi.fn()}
      />,
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("always renders a link back to text chat", () => {
    render(
      <VoiceControls
        state="idle"
        error={null}
        onStartListening={vi.fn()}
        onStopListening={vi.fn()}
        onCancel={vi.fn()}
      />,
    );
    const link = screen.getByRole("link", { name: /text chat/i });
    expect(link).toHaveAttribute("href", "/");
  });
});
