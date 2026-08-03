import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { VoiceOrb } from "./VoiceOrb";

describe("VoiceOrb", () => {
  it("announces the idle state", () => {
    render(<VoiceOrb state="idle" />);
    expect(screen.getByRole("status")).toHaveTextContent(
      /tap.*microphone|idle/i,
    );
  });

  it("announces the listening state", () => {
    render(<VoiceOrb state="listening" />);
    expect(screen.getByRole("status")).toHaveTextContent(/listening/i);
  });

  it("announces the processing state", () => {
    render(<VoiceOrb state="processing" />);
    expect(screen.getByRole("status")).toHaveTextContent(/processing/i);
  });

  it("announces the speaking state", () => {
    render(<VoiceOrb state="speaking" />);
    expect(screen.getByRole("status")).toHaveTextContent(/speaking/i);
  });
});
