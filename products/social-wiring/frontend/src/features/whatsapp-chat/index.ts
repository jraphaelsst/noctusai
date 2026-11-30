/** WhatsApp chat window (slice sw-whatsapp-chat-janela): the button, the app-wide dock, the per-line inbox pages. */
export { WhatsAppButton, type WhatsAppButtonProps } from "./WhatsAppButton";
export { WhatsAppChatDockProvider, useWhatsAppChatDock, MAX_JANELAS, type WhatsAppChatDockApi } from "./WhatsAppChatDock";
export { WhatsAppChatFloatingWindow } from "./WhatsAppChatFloatingWindow";
export { CaixaConversasPage, type CaixaConversasPageProps } from "./CaixaConversasPage";
export type { Caixa, Conversa, Envio, Frente, LinhaConfig, LinhaResolvida, TipoContato, WhatsAppContato } from "./api";
