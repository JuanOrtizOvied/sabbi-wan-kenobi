import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PremiumGate } from "./PremiumGate";

describe("PremiumGate", () => {
  const getUserMediaMock = vi.fn();

  beforeEach(() => {
    getUserMediaMock.mockReset();
    Object.defineProperty(globalThis.navigator, "mediaDevices", {
      value: { getUserMedia: getUserMediaMock },
      configurable: true,
    });
  });

  it("shows premium upgrade messaging", () => {
    render(<PremiumGate />);
    expect(
      screen.getByRole("heading", { name: /premium/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/speak with the assistant in spanish/i),
    ).toBeInTheDocument();
  });

  it("renders an upgrade call-to-action", () => {
    render(<PremiumGate />);
    expect(
      screen.getByRole("link", { name: /upgrade|premium/i }),
    ).toBeInTheDocument();
  });

  it("never requests microphone access", () => {
    render(<PremiumGate />);
    expect(getUserMediaMock).not.toHaveBeenCalled();
  });

  it("links back to text chat", () => {
    render(<PremiumGate />);
    const link = screen.getByRole("link", { name: /text chat/i });
    expect(link).toHaveAttribute("href", "/");
  });
});
