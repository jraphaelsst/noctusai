/**
 * Readability (live test 2026-12-07, ONE Consultoria): nav rows were 14 px text on 32 px rows and group headers 12 px. The nav row is
 * now 16 px text on a >= 40 px row, the group header 14 px, the brand subtitle 12 px. jsdom has no layout, so the contract is the class.
 */
/// <reference types="@testing-library/jest-dom" />
import { describe, it, expect, afterEach, beforeEach } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Home } from "lucide-react";

import { Sidebar } from "./Sidebar";

afterEach(cleanup);
beforeEach(() => window.localStorage.clear());

describe("Sidebar readability", () => {
  it("nav rows 16 px / 40 px+, group headers 14 px, brand subtitle 12 px; the label still truncates (narrow rail safe)", () => {
    render(
      <MemoryRouter initialEntries={["/leads"]}>
        <Sidebar brandIcon={Home} brandTitle="T" brandSubtitle="Subtítulo" storageKey="readability-test"
          navGroups={[{ key: "crm", label: "CRM", icon: Home, items: [{ name: "Leads", href: "/leads", icon: Home }] }]} />
      </MemoryRouter>,
    );
    const linha = screen.getByRole("link", { name: "Leads" });
    expect(linha.className).toMatch(/\btext-base\b/);
    expect(linha.className).toMatch(/\bpy-2\.5\b/); // 24 px line + 20 px = 44 px
    expect(screen.getByText("Leads").className).toMatch(/\btruncate\b/);
    expect(screen.getByRole("button", { name: "CRM" }).className).toMatch(/\btext-sm\b/);
    expect(screen.getByText("Subtítulo").className).not.toMatch(/text-\[10px\]/);
    expect(screen.getByText("Subtítulo").className).toMatch(/\btext-xs\b/);
  });
});
