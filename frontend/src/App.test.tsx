import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import App from "./App";

describe("ProofLoop App", () => {
  beforeEach(() => {
    // Mock fetch so App's useEffect health check resolves cleanly in tests
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ status: "healthy" }),
      })
    );
  });

  it("renders the ProofLoop title and health status card without errors", async () => {
    render(<App />);

    // 1. Verify the ProofLoop heading is visible
    const heading = screen.getByRole("heading", { name: /ProofLoop/i });
    expect(heading).toBeInTheDocument();

    // 2. Verify the basic UI card renders and displays the mocked status
    expect(screen.getByText(/Backend Health Status/i)).toBeInTheDocument();
    expect(await screen.findByText("healthy")).toBeInTheDocument();
  });
});
