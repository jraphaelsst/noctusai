/**
 * Header: the sign-out control's label is DERIVED from what `onLogout`
 * revokes (`logoutScope`), never free text — 2026-10-09, a hand-passed label
 * drifted across 5 core headers while every one of them revoked globally.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, createEvent, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { Header, LOGOUT_LABELS } from "./Header";
import type { HeaderProps } from "./Header";

afterEach(() => cleanup());

function renderHeader(props: Partial<HeaderProps> = {}) {
  render(
    <Header
      user={{ name: "Ana", email: "ana@x.com", role: "Administrador" }}
      onLogout={vi.fn()}
      theme="light"
      onThemeToggle={vi.fn()}
      {...props}
    />,
  );
  // The sign-out control lives in the avatar menu.
  fireEvent.click(menuTrigger());
}

const menuTrigger = () => screen.getByRole("button", { name: /Menu da conta/ });

/** jsdom has no PointerEvent, so `pointerType` is set by hand on the event React reads (enter = over, leave = out). */
function pointer(kind: "Enter" | "Leave", pointerType: "mouse" | "touch") {
  const el = menuTrigger();
  const event = createEvent[kind === "Enter" ? "pointerOver" : "pointerOut"](el);
  Object.defineProperty(event, "pointerType", { value: pointerType });
  fireEvent(el, event);
}

function mount(props: Partial<HeaderProps> = {}) {
  return render(
    <Header
      user={{ name: "Ana", email: "ana@x.com", role: "Administrador" }}
      onLogout={vi.fn()}
      theme="light"
      onThemeToggle={vi.fn()}
      {...props}
    />,
  );
}

describe("Header sign-out label follows logoutScope", () => {
  it("defaults to global (supabase signOut's default) and says so", async () => {
    renderHeader();
    const el = await screen.findByLabelText(LOGOUT_LABELS.global);
    expect(el.getAttribute("title")).toBe("Sair de todos os dispositivos");
  });

  it("local scope reads plain 'Sair'", async () => {
    renderHeader({ logoutScope: "local" });
    expect(await screen.findByLabelText("Sair")).toBeTruthy();
  });

  it("clicking the global control calls onLogout", async () => {
    const onLogout = vi.fn();
    renderHeader({ onLogout });
    fireEvent.click(await screen.findByLabelText(LOGOUT_LABELS.global));
    expect(onLogout).toHaveBeenCalledOnce();
  });
});

describe("Header avatar menu opens by tap, hover and keyboard", () => {
  it("a tap opens it, and the touch 'hover' that precedes a tap does not open-then-close it", async () => {
    mount();
    pointer("Enter", "touch");
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(menuTrigger());
    expect(await screen.findByRole("dialog", { name: "Menu da conta" })).toBeTruthy();
    expect(menuTrigger().getAttribute("aria-expanded")).toBe("true");
    fireEvent.click(menuTrigger());
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("a mouse hover opens it without stealing focus, and leaving closes it", async () => {
    render(<input aria-label="campo" />);
    mount();
    screen.getByLabelText("campo").focus();
    pointer("Enter", "mouse");
    await screen.findByRole("dialog");
    expect(document.activeElement).toBe(screen.getByLabelText("campo"));
    pointer("Leave", "mouse");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(screen.getByLabelText("campo"));
  });

  it("a click on the hovered menu keeps it open after the pointer leaves", async () => {
    mount();
    pointer("Enter", "mouse");
    await screen.findByRole("dialog");
    fireEvent.click(menuTrigger());
    pointer("Leave", "mouse");
    await new Promise((r) => setTimeout(r, 250));
    expect(screen.getByRole("dialog")).toBeTruthy();
  });

  it("keyboard: focus goes into the menu, its controls are tabbable, Esc closes and returns focus", async () => {
    mount({ onUpdatePassword: vi.fn() });
    menuTrigger().focus();
    fireEvent.click(menuTrigger()); // Enter / Space on a native button
    const menu = await screen.findByRole("dialog");
    await waitFor(() => expect(menu.contains(document.activeElement)).toBe(true));
    for (const b of Array.from(menu.querySelectorAll("button"))) expect(b.tabIndex).toBe(0);
    fireEvent.keyDown(document.activeElement!, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(menuTrigger());
  });
});

describe("Header photo", () => {
  const png = () => new File(["x"], "eu.png", { type: "image/png" });
  const pick = (f: File) => fireEvent.change(screen.getByTestId("header-photo-input"), { target: { files: [f] } });

  it("offers nothing about photos when the host passes no onUploadPhoto", async () => {
    renderHeader({ onUpdateProfile: vi.fn(), onRemovePhoto: vi.fn(), user: { name: "Ana", email: "a@x.com", role: "Administrador", avatar: "/a.png" } });
    const menu = await screen.findByRole("dialog");
    expect(menu.textContent).toContain("Editar Perfil");
    expect(menu.textContent).not.toMatch(/foto/i);
    expect(screen.queryByTestId("header-photo-input")).toBeNull();
  });

  it("sends the chosen file and says it worked", async () => {
    const onUploadPhoto = vi.fn(async () => {});
    renderHeader({ onUploadPhoto });
    expect(await screen.findByRole("button", { name: "Enviar foto" })).toBeTruthy();
    const f = png();
    pick(f);
    await waitFor(() => expect(onUploadPhoto).toHaveBeenCalledWith(f));
    expect((await screen.findByRole("status")).textContent).toBe("Foto atualizada.");
  });

  it("a refused upload stays on screen with the file name", async () => {
    renderHeader({ onUploadPhoto: async () => { throw new Error("Imagem inválida"); } });
    pick(png());
    expect((await screen.findByRole("alert")).textContent).toContain('"eu.png" não foi enviado: Imagem inválida');
  });

  it("refuses a wrong type and a file over 5 MB before any request", async () => {
    const onUploadPhoto = vi.fn(async () => {});
    renderHeader({ onUploadPhoto });
    pick(new File(["x"], "a.pdf", { type: "application/pdf" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Use uma foto JPG, PNG ou WebP");
    const big = png();
    Object.defineProperty(big, "size", { value: 5 * 1024 * 1024 + 1 });
    pick(big);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("5 MB"));
    expect(onUploadPhoto).not.toHaveBeenCalled();
  });

  it("removes the photo, and says so when that fails", async () => {
    const onRemovePhoto = vi.fn().mockRejectedValueOnce(new Error("x")).mockResolvedValueOnce(undefined);
    renderHeader({ onUploadPhoto: vi.fn(async () => {}), onRemovePhoto, user: { name: "Ana", email: "a@x.com", role: "Administrador", avatar: "/a.png" } });
    expect(await screen.findByRole("button", { name: "Trocar foto" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Remover foto" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Não foi possível remover a foto");
    fireEvent.click(screen.getByRole("button", { name: "Remover foto" }));
    expect((await screen.findByRole("status")).textContent).toBe("Foto removida.");
  });
});
