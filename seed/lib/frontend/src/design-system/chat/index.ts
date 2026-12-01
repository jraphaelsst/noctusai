/**
 * Chat organ — provider-agnostic 2-pane chat window.
 *
 * Usage:
 *   import { ChatWindow } from "@noctusai/lib/design-system";
 *   import type { ChatWindowAdapter, ChatThread, ChatMessage } from "@noctusai/lib/design-system";
 */
export { ChatWindow, ChatThreadPanel } from "./ChatWindow";
export type {
  ChatWindowProps,
  ChatThreadPanelProps,
  ChatWindowAdapter,
  ChatThread,
  ChatMessage,
  ChatBlock,
  ChatSendResult,
  ChatAutoReplyResult,
  ChatReadStateResult,
  ChatLoadMoreResult,
  ChatApprovalActionResult,
  ChatRenameThreadResult,
} from "./ChatWindow";
