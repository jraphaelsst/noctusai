/**
 * NoctusAI Global Header Component
 *
 * Full-featured header with:
 * - Hamburger menu toggle (mobile)
 * - Notification slot (product-specific)
 * - Avatar menu (avatar, name, role, photo, edit profile, change password): opens by tap, click, keyboard and mouse
 *   hover. A hover opens it in passing (leaving closes it, focus never moves); a click, tap or key press keeps it open.
 * - Dark/light theme toggle
 * - Logout
 *
 * Products pass user data and callbacks via props — no product-specific imports.
 */
import { Breadcrumbs } from "./Breadcrumbs";
import { useEffect, useRef, useState } from "react";
import { Camera, Menu, LogOut, Moon, Sun, Edit2, Lock, Trash2 } from "lucide-react";
import { UploadErro } from "../../components/UploadErro";
import { useUploadDocumento } from "../../upload-refusal";
import { Popover, PopoverContent, PopoverTrigger } from "../ui/popover";

/** What the photo picker accepts (the host's server stays the authority). */
const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"] as const;
const PHOTO_MAX_BYTES = 5 * 1024 * 1024;
/** Time to cross the gap between the avatar and the menu before a hover-opened menu closes. */
const HOVER_CLOSE_MS = 150;

export interface HeaderUser {
  id?: string;
  name: string;
  email: string;
  phone?: string;
  avatar?: string;
  role: string;
}

/** What a sign-out revokes (mirrors supabase-js `signOut({ scope })`). */
export type LogoutScope = "global" | "local";

/** The sign-out control's label, derived from what it revokes — never free text. */
export const LOGOUT_LABELS: Record<LogoutScope, string> = {
  global: "Sair de todos os dispositivos",
  local: "Sair",
};

export interface HeaderProps {
  user: HeaderUser;
  onMenuToggle?: () => void;
  /** Performs the actual sign-out (the header control always signs out). */
  onLogout: () => void;
  /**
   * What `onLogout` revokes — the sign-out control's label FOLLOWS it, so a
   * product can't promise one thing and do another. "global" (default — the
   * same default as `supabase.auth.signOut()`, and what core's
   * `/api/auth/logout` does) ends the user's sessions on every product and
   * device; "local" ends only this browser's. Pass the SAME value your
   * `onLogout` uses (e.g. `signOut({ scope })`). 2026-10-09: a free-text
   * `logoutLabel` drifted across 5 hand-configured core headers.
   */
  logoutScope?: LogoutScope;
  /** Current theme: 'light' or 'dark' */
  theme: "light" | "dark";
  /** Called when user toggles theme */
  onThemeToggle: () => void;
  /** Slot for product-specific actions (notification bell, etc.) */
  actions?: React.ReactNode;
  /** Whether the user can edit their email (admin-only in some products) */
  canEditEmail?: boolean;
  /** Called when user saves profile edits */
  onUpdateProfile?: (data: { name: string; email: string; phone: string }) => Promise<void>;
  /** Called when user changes password */
  onUpdatePassword?: (newPassword: string) => Promise<void>;
  /**
   * Sends the user's new photo. Passing it adds "Enviar foto" / "Trocar foto" to the avatar menu; omitted, the menu
   * says nothing about photos. MUST return the upload's promise: a rejection is shown in the menu. The host updates
   * `user.avatar` when it succeeds.
   */
  onUploadPhoto?: (file: File) => Promise<unknown>;
  /** Removes the photo. Offered next to the upload (so only with `onUploadPhoto`) while the user has an avatar. */
  onRemovePhoto?: () => Promise<unknown>;
  /** Visual variant: 'default' uses bg-card, 'dark' uses sidebar colors for the header bar */
  variant?: "default" | "dark";
}

const MENU_ITEM = "w-full flex items-center gap-2 px-3 py-3 md:py-2 text-sm rounded-md hover:bg-accent transition-colors";

/** "Enviar foto" / "Trocar foto" / "Remover foto", with the outcome said right there. */
function PhotoActions({ hasPhoto, onUpload, onRemove }: { hasPhoto: boolean; onUpload: (file: File) => Promise<unknown>; onRemove?: () => Promise<unknown> }) {
  const input = useRef<HTMLInputElement>(null);
  const upload = useUploadDocumento(onUpload, {
    aceitos: PHOTO_TYPES,
    maxBytes: PHOTO_MAX_BYTES,
    mensagemTipo: () => "Use uma foto JPG, PNG ou WebP.",
  });
  const [removing, setRemoving] = useState(false);
  const [removeFailed, setRemoveFailed] = useState(false);
  const [done, setDone] = useState("");
  const busy = upload.enviando || removing;

  const send = async (file: File) => {
    setDone("");
    setRemoveFailed(false);
    if ((await upload.enviar(file)).ok) setDone("Foto atualizada.");
  };
  const remove = async () => {
    if (!onRemove) return;
    setDone("");
    setRemoveFailed(false);
    upload.limpar();
    setRemoving(true);
    try {
      await onRemove();
      setDone("Foto removida.");
    } catch {
      setRemoveFailed(true);
    } finally {
      setRemoving(false);
    }
  };

  return (
    <>
      <input
        ref={input}
        type="file"
        accept={PHOTO_TYPES.join(",")}
        className="hidden"
        aria-hidden="true"
        tabIndex={-1}
        data-testid="header-photo-input"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ""; // the same file can be picked again after a refusal
          if (file) void send(file);
        }}
      />
      <button type="button" className={`${MENU_ITEM} disabled:opacity-50`} disabled={busy} onClick={() => input.current?.click()}>
        <Camera className="h-4 w-4" aria-hidden="true" />
        {upload.enviando ? "Enviando foto..." : hasPhoto ? "Trocar foto" : "Enviar foto"}
      </button>
      {hasPhoto && onRemove && (
        <button type="button" className={`${MENU_ITEM} disabled:opacity-50`} disabled={busy} onClick={() => void remove()}>
          <Trash2 className="h-4 w-4" aria-hidden="true" />
          {removing ? "Removendo foto..." : "Remover foto"}
        </button>
      )}
      <UploadErro erro={upload.erro} onDismiss={upload.limpar} className="px-3 text-sm" />
      {removeFailed && (
        <p role="alert" className="px-3 text-sm text-destructive">Não foi possível remover a foto. Tente de novo.</p>
      )}
      <p role="status" className={done ? "px-3 text-sm text-muted-foreground" : "sr-only"}>{done}</p>
    </>
  );
}

export function Header({
  user,
  onMenuToggle,
  onLogout,
  logoutScope = "global",
  theme,
  onThemeToggle,
  actions,
  canEditEmail = false,
  onUpdateProfile,
  onUpdatePassword,
  onUploadPhoto,
  onRemovePhoto,
  variant = "default",
}: HeaderProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  /** Opened (or adopted) on purpose: only then does the menu take focus and ignore the pointer leaving. */
  const pinned = useRef(false);
  const closedByLeaving = useRef(false);
  const leaveTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const menuRef = useRef<HTMLDivElement>(null);
  useEffect(() => () => clearTimeout(leaveTimer.current), []);

  const pinMenu = () => {
    clearTimeout(leaveTimer.current);
    pinned.current = true;
  };
  const onMenuOpenChange = (open: boolean) => {
    clearTimeout(leaveTimer.current);
    pinned.current = open;
    closedByLeaving.current = false;
    setMenuOpen(open);
  };
  // Mouse only: a finger "enters" too, right before its tap, and would open the menu the tap then closes.
  const hoverProps = {
    onPointerEnter: (e: React.PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      clearTimeout(leaveTimer.current);
      setMenuOpen(true);
    },
    onPointerLeave: (e: React.PointerEvent) => {
      if (e.pointerType !== "mouse" || pinned.current) return;
      clearTimeout(leaveTimer.current);
      leaveTimer.current = setTimeout(() => {
        closedByLeaving.current = true;
        setMenuOpen(false);
      }, HOVER_CLOSE_MS);
    },
  };

  const [editMode, setEditMode] = useState<"profile" | "password" | null>(null);
  const [formData, setFormData] = useState({
    name: user.name,
    email: user.email,
    phone: user.phone || "",
  });
  const [passwordData, setPasswordData] = useState({
    newPassword: "",
    confirmPassword: "",
  });
  const [saving, setSaving] = useState(false);

  const getInitials = (name: string) => {
    const parts = name.split(" ");
    if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
    return name.substring(0, 2).toUpperCase();
  };

  const formatName = (name: string) =>
    name
      .toLowerCase()
      .split(" ")
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(" ");

  const handleSaveProfile = async () => {
    if (!onUpdateProfile) return;
    setSaving(true);
    try {
      await onUpdateProfile({
        name: formData.name,
        email: formData.email,
        phone: formData.phone,
      });
      setEditMode(null);
    } finally {
      setSaving(false);
    }
  };

  const handleSavePassword = async () => {
    if (!onUpdatePassword) return;
    if (passwordData.newPassword !== passwordData.confirmPassword) return;
    if (passwordData.newPassword.length < 8) return;
    setSaving(true);
    try {
      await onUpdatePassword(passwordData.newPassword);
      setPasswordData({ newPassword: "", confirmPassword: "" });
      setEditMode(null);
    } finally {
      setSaving(false);
    }
  };

  return (
    <header className={`h-14 sm:h-16 border-b px-4 sm:px-6 flex items-center justify-between ${
      variant === "dark"
        ? "bg-sidebar border-sidebar-border"
        : "bg-card border-border"
    }`}>
      <div className="flex min-w-0 items-center gap-2">
        {onMenuToggle && (
          <button
            type="button"
            className={`md:hidden h-9 w-9 inline-flex items-center justify-center rounded-md transition-colors ${
              variant === "dark"
                ? "text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-accent"
                : "text-muted-foreground hover:text-foreground hover:bg-accent"
            }`}
            onClick={onMenuToggle}
            aria-label="Abrir menu"
          >
            <Menu className="h-5 w-5" />
          </button>
        )}
        {/* Route-mapping header: renders nothing outside an AppShell nav registry. */}
        <Breadcrumbs />
      </div>

      <div className="flex items-center gap-2 sm:gap-4">
        {actions}

        <Popover open={menuOpen} onOpenChange={onMenuOpenChange}>
          <PopoverTrigger asChild>
            <button
              type="button"
              aria-label={`Menu da conta: ${formatName(user.name)}, ${user.role}`}
              className="relative flex items-center gap-3 rounded-md cursor-pointer hover:opacity-80 transition-opacity focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 before:absolute before:-inset-1.5 before:content-['']"
              {...hoverProps}
              onClick={(e) => {
                if (!menuOpen || pinned.current) return; // the trigger's own toggle
                e.preventDefault(); // the hover already opened it: the click keeps it open instead of closing it
                pinMenu();
                menuRef.current?.focus();
              }}
            >
              <span className="text-right hidden sm:block">
                <span className={`block text-base font-medium ${variant === "dark" ? "text-sidebar-foreground" : "text-foreground"}`}>{formatName(user.name)}</span>
                <span className={`block text-sm ${variant === "dark" ? "text-sidebar-foreground/60" : "text-muted-foreground"}`}>{user.role}</span>
              </span>
              <span className="h-8 w-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium overflow-hidden">
                {user.avatar ? (
                  <img src={user.avatar} alt="" className="h-full w-full object-cover" />
                ) : (
                  getInitials(user.name)
                )}
              </span>
            </button>
          </PopoverTrigger>

          <PopoverContent
            ref={menuRef}
            aria-label="Menu da conta"
            className="w-[calc(100vw-2rem)] sm:w-80 md:w-96"
            align="end"
            collisionPadding={16}
            {...hoverProps}
            onPointerDown={pinMenu}
            onFocusCapture={pinMenu}
            onOpenAutoFocus={(e) => { if (!pinned.current) e.preventDefault(); }}
            onCloseAutoFocus={(e) => { if (closedByLeaving.current) e.preventDefault(); }}
          >
            <div className="space-y-3 md:space-y-4">
              {/* User info + actions */}
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 sm:gap-3 min-w-0">
                  <div className="h-10 w-10 md:h-12 md:w-12 shrink-0 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs md:text-sm font-medium overflow-hidden">
                    {user.avatar ? (
                      <img src={user.avatar} alt={user.name} className="h-full w-full object-cover" />
                    ) : (
                      getInitials(user.name)
                    )}
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm md:text-base font-semibold truncate">{formatName(user.name)}</p>
                    <p className="text-[11px] sm:text-xs text-muted-foreground truncate">{user.role}</p>
                  </div>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    onClick={onLogout}
                    title={LOGOUT_LABELS[logoutScope]}
                    aria-label={LOGOUT_LABELS[logoutScope]}
                    className="h-8 w-8 inline-flex items-center justify-center rounded-md text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                  >
                    <LogOut className="h-4 w-4" />
                  </button>
                  <button
                    onClick={onThemeToggle}
                    aria-label={theme === "light" ? "Usar tema escuro" : "Usar tema claro"}
                    className="h-8 w-8 inline-flex items-center justify-center rounded-md text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                  >
                    {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {/* Separator */}
              <div className="h-px bg-border" />

              {/* Edit profile form */}
              {editMode === "profile" && onUpdateProfile ? (
                <div className="space-y-3">
                  <div>
                    <label htmlFor="header-nome" className="text-sm font-medium">Nome</label>
                    <input
                      id="header-nome"
                      value={formData.name}
                      onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                      className="mt-1 w-full h-10 md:h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:ring-offset-1"
                    />
                  </div>
                  <div>
                    <label htmlFor="header-email" className="text-sm font-medium">Email</label>
                    <input
                      type="email"
                      id="header-email"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      disabled={!canEditEmail}
                      className="mt-1 w-full h-9 rounded-md border border-input bg-background px-3 text-sm disabled:opacity-50 focus:outline-hidden focus:ring-2 focus:ring-ring focus:ring-offset-1"
                    />
                    {!canEditEmail && (
                      <p className="text-xs text-muted-foreground mt-1">
                        Apenas administradores podem alterar o email
                      </p>
                    )}
                  </div>
                  <div>
                    <label htmlFor="header-telefone" className="text-sm font-medium">Telefone</label>
                    <input
                      id="header-telefone"
                      value={formData.phone}
                      onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                      className="mt-1 w-full h-10 md:h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:ring-offset-1"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => {
                        setEditMode(null);
                        setFormData({ name: user.name, email: user.email, phone: user.phone || "" });
                      }}
                      className="flex-1 h-10 md:h-8 rounded-md border border-input bg-background text-sm hover:bg-accent transition-colors"
                    >
                      Cancelar
                    </button>
                    <button
                      onClick={handleSaveProfile}
                      disabled={saving}
                      className="flex-1 h-10 md:h-8 rounded-md bg-primary text-primary-foreground text-sm hover:bg-primary/90 transition-colors disabled:opacity-50"
                    >
                      {saving ? "Salvando..." : "Salvar"}
                    </button>
                  </div>
                </div>
              ) : editMode === "password" && onUpdatePassword ? (
                <div className="space-y-3">
                  <div>
                    <label htmlFor="header-nova-senha" className="text-sm font-medium">Nova Senha</label>
                    <input
                      type="password"
                      id="header-nova-senha"
                      value={passwordData.newPassword}
                      onChange={(e) => setPasswordData({ ...passwordData, newPassword: e.target.value })}
                      className="mt-1 w-full h-10 md:h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:ring-offset-1"
                    />
                  </div>
                  <div>
                    <label htmlFor="header-confirmar-senha" className="text-sm font-medium">Confirmar Senha</label>
                    <input
                      type="password"
                      id="header-confirmar-senha"
                      value={passwordData.confirmPassword}
                      onChange={(e) => setPasswordData({ ...passwordData, confirmPassword: e.target.value })}
                      className="mt-1 w-full h-10 md:h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:ring-offset-1"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => {
                        setEditMode(null);
                        setPasswordData({ newPassword: "", confirmPassword: "" });
                      }}
                      className="flex-1 h-10 md:h-8 rounded-md border border-input bg-background text-sm hover:bg-accent transition-colors"
                    >
                      Cancelar
                    </button>
                    <button
                      onClick={handleSavePassword}
                      disabled={saving}
                      className="flex-1 h-10 md:h-8 rounded-md bg-primary text-primary-foreground text-sm hover:bg-primary/90 transition-colors disabled:opacity-50"
                    >
                      Atualizar Senha
                    </button>
                  </div>
                </div>
              ) : (
                <div className="space-y-1">
                  {onUploadPhoto && <PhotoActions hasPhoto={!!user.avatar} onUpload={onUploadPhoto} onRemove={onRemovePhoto} />}
                  {onUpdateProfile && (
                    <button
                      onClick={() => {
                        setFormData({ name: user.name, email: user.email, phone: user.phone || "" });
                        setEditMode("profile");
                      }}
                      className={MENU_ITEM}
                    >
                      <Edit2 className="h-4 w-4" />
                      Editar Perfil
                    </button>
                  )}
                  {onUpdatePassword && (
                    <button
                      onClick={() => setEditMode("password")}
                      className={MENU_ITEM}
                    >
                      <Lock className="h-4 w-4" />
                      Trocar Senha
                    </button>
                  )}
                </div>
              )}
            </div>
          </PopoverContent>
        </Popover>
      </div>
    </header>
  );
}
