import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Sidebar } from "@/components/layout/sidebar";

vi.mock("next/navigation", () => ({ usePathname: () => "/time-off/calendar" }));

describe("Sidebar", () => {
  it("marks the section containing the current page as active", () => {
    render(<Sidebar />);
    expect(screen.getByRole("link", { name: "Time off" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Dashboard" })).not.toHaveAttribute("aria-current");
  });
});