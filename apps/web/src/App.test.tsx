import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { App } from "./App.js";

describe("App", () => {
  it("shows the fish analysis workspace entry points", () => {
    render(<App />);

    expect(screen.getByRole("heading", { name: /fish farm/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /upload video/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /analysis tasks/i })).toBeInTheDocument();
  });
});
