export { ErrorBoundary, withErrorBoundary } from './ErrorBoundary';
export { SSOCallback } from './SSOCallback';
export type { SSOCallbackProps } from './SSOCallback';
export { createAuthProvider } from './AuthProvider';
export { FakeModeBadge } from './FakeModeBadge';
export { EmNegociacaoBadge, EM_NEGOCIACAO_LABEL, EM_NEGOCIACAO_HINT } from './EmNegociacaoBadge';
export type { EmNegociacaoBadgeProps } from './EmNegociacaoBadge';
export type { FakeModeBadgeProps, FakeModeBadgeVariant } from './FakeModeBadge';
export { ConfirmProvider, useConfirm } from './confirm';
export type { ConfirmOptions, ConfirmFn } from './confirm';
export { ResourceManager } from './ResourceManager';
export type {
  ResourceManagerProps,
  ResourceColumn,
  ResourceField,
  ResourceFieldType,
} from './ResourceManager';
export { SideDrawer, SIDE_DRAWER_LEAVE_MESSAGE } from './SideDrawer';
export {
  useUnsavedChanges,
  useBeforeUnloadGuard,
  UnsavedChangesNotice,
  UNSAVED_CHANGES_MESSAGE,
  changedFields,
  sameFieldValue,
} from './UnsavedChanges';
export type { UseUnsavedChangesOptions, UnsavedChanges, UnsavedChangesNoticeProps } from './UnsavedChanges';
export {
  RetryableError,
  QueryErrorState,
  toastRetryableError,
  RETRYABLE_ERROR_MESSAGES,
} from './RetryableError';
export type { RetryableErrorProps, QueryErrorStateProps, RetryableQueryLike } from './RetryableError';
export { UploadErro } from './UploadErro';
export type { UploadErroProps } from './UploadErro';
export { RecusaDoFormulario } from './RecusaDoFormulario';
export type { RecusaDoFormularioProps } from './RecusaDoFormulario';
export { InfoPopover, InfoSecoes } from './InfoPopover';
export type { InfoPopoverProps, InfoSecoesProps, InfoSecao } from './InfoPopover';
export type { SideDrawerProps, SideDrawerWidth } from './SideDrawer';
export { VoiceAnswerInput, VOICE_ANSWER_MESSAGES } from './VoiceAnswerInput';
export type { VoiceAnswerInputProps } from './VoiceAnswerInput';
export { StatusPaginaPanel, STATUS_PAGINAS_QUERY_KEY } from './StatusPaginaPanel';
export type {
  StatusPaginaPanelProps,
  StatusPaginaApi,
  StatusPaginaRow,
  StatusPaginaStatus,
} from './StatusPaginaPanel';

// Org specs — the org's own context for an agent (lifted from agents' Studio EspecificacoesOrgTab).
export { createOrgSpecsHooks, OrgSpecsForm } from './org-specs';
// Provenance — read-only source badge + "Vista: X · Nosso: Y" (mirror + owned overlay).
export { SourceBadge, MirrorOverrideValue, formatSyncedAgo } from './provenance';
export type { SourceBadgeProps, MirrorOverrideValueProps } from './provenance';
// Section tabs — a settings-style page whose sections are tabs AND sub-routes (URL-synced).
export { SectionTabsPage } from './section-tabs';
export type { SectionTab, SectionTabsPageProps } from './section-tabs';
// Work-screen kit — the standard look of every work/operation screen (KB § PATTERNS/frontend/work-screen-standard.md). Import `@noctusai/lib/components/workscreen/workscreen.css` once.
export * from './workscreen';
export type {
  CreateOrgSpecsHooksOptions,
  OrgSpecDef,
  OrgSpecValor,
  OrgSpecsData,
  OrgSpecsHooks,
  OrgSpecsView,
  OrgSpecsFormProps,
} from './org-specs';

// API keys — org-scoped, operator-settable managed credentials (lifted from
// social-wiring's Settings "Chaves de API" tab as a pure addition).
export { createApiKeysHooks, ApiKeysPanel } from './api-keys';
export type {
  ApiKeysHooks,
  CreateApiKeysHooksOptions,
  ApiKeyOption,
  ApiKeySource,
  ApiKeyStatus,
  ApiKeysStatus,
  ApiKeyTestResult,
  ApiKeySave,
  ApiKeysPanelProps,
} from './api-keys';

// API tokens — machine-to-machine `noc_` tokens (list / mint with server scope allow-list / rotate / revoke).
export { createApiTokensHooks, ApiTokensPanel, maskTokenPrefix, tokenRefusalMessage } from './api-tokens';
export type {
  ApiTokensHooks,
  CreateApiTokensHooksOptions,
  ApiTokenItem,
  MintedApiToken,
  MintTokenInput,
  TokenScopes,
  ApiTokensPanelProps,
  ApiTokenServiceAccount,
} from './api-tokens';

// WhatsApp connections — multi-line WAHA connection management (lifted from
// social-wiring's Conexoes/Conexao pages as a pure addition).
export {
  createWhatsAppConnectionsHooks,
  WhatsAppConnectionsPage,
  CreateConnectionDialog,
  ConnectionDetailDialog as WhatsAppConnectionDetailDialog,
  ConnectionPairingPanel,
} from './whatsapp-connections';
export type {
  WhatsAppConnectionsHooks,
  CreateWhatsAppConnectionsHooksOptions,
  WhatsAppConnectionLine,
  WhatsAppConnectionStatus,
  WhatsAppConnectionQr,
  WhatsAppConnectionRecoverResult,
  WhatsAppConnectionWebhookResult,
  CreateWhatsAppConnectionBody,
  UpdateWhatsAppConnectionBody,
  ConfigureWhatsAppConnectionWebhookBody,
  WhatsAppConnectionsPageProps,
  ConnectionPairingPanelProps,
} from './whatsapp-connections';

// WhatsApp inbox — "Conversas": chat list + thread + reply on the seed ChatWindow
// (backend: noctusai_seed.whatsapp_inbox_router.create_whatsapp_inbox_router).
export { createWhatsAppInboxHooks, WhatsAppInbox } from './whatsapp-inbox';
export type {
  CreateWhatsAppInboxHooksOptions,
  WhatsAppInboxHooks,
  WhatsAppInboxProps,
  InboxChat,
  InboxMessage,
  InboxChatsPage,
  InboxMessagesPage,
} from './whatsapp-inbox';

// Detail — THE one record-detail modal. Layout lives here; the field list
// is a descriptor the consumer builds once per entity, so a table row, a
// kanban card and a search result all open the SAME modal and a new field
// is one edit rather than N.
// `DetailSections` is the field grid ALONE — for a surface that must show a
// record's fields without being a dialog (social-wiring's lead card renders it
// inline). Same renderer, so the two cannot drift.
export { DetailSections, EntityDetailDialog } from './detail';
export type {
  DetailAction,
  DetailField,
  DetailSection,
  EntityDetailBadge,
  EntityDetailDialogProps,
} from './detail';

export { KanbanBoard, KanbanColumn, KanbanCard } from './kanban';
export type {
  KanbanBoardProps,
  KanbanColumnProps,
  KanbanCardProps,
  KanbanStage,
  KanbanColumnData,
  KanbanCardRenderState,
  KanbanOnMove,
} from './kanban';

// Pipeline — the data half of the kanban organ (DB-driven, editable stages).
// `KanbanBoard` renders columns you hand it; `PipelineBoard` fetches them,
// moves cards, and ships the stage editor.
export {
  PipelineBoard,
  PipelineStagesManager,
  MotivoMoveDialog,
  MoveToMenu,
  createPipelineHooks,
  STAGE_COLOR_CLASSES,
  STAGE_COLOR_OPTIONS,
  STAGE_ROLE_LABELS,
  stageColorClasses,
  stageTagClasses,
} from './pipeline';
export type {
  PipelineBoardProps,
  PipelineStagesManagerProps,
  MotivoMoveDialogProps,
  MoveToMenuProps,
  PipelineHooks,
  PipelineApi,
  PipelineColumn,
  PipelineDescriptor,
  PipelineStage,
  StageColor,
  StageColorClasses,
  StageRole,
  MoveVariables,
  MoveDecision,
  MoveIntentContext,
  StageCreateInput,
  StageUpdateInput,
} from './pipeline';

// Funnel — ONE board + card for every product, declared per product (`defineFunnel` + `createFunnelHooks`).
// Composes PipelineBoard + card-hub. KB § PATTERNS/frontend/funnel-organ.md
export * from './pipeline/funnel';

// Card hub — the entity-agnostic card organ: 3-pane detail dialog with a
// subpage registry (rail + subpage + activity), board face, kind-registry
// timeline, Geral subpage with named slots, and `createCardHubHooks` (the
// data layer, query keys derived from `rootKey`). Moved from social-wiring's
// lead card — `project-history/roadmaps/cardhub-igig-crm-2026-09.wave-a-design.md`.
export * from './card-hub';

// Markdown — canonical GFM renderer organ (tables/task-lists/strikethrough,
// slugged headings, sanitized by construction — no raw HTML execution).
// Consuming pages own the "where do docs live" question via the
// `resolveImage`/`onNavigate` seams; the organ never touches a bundler API.
export { MarkdownRenderer } from './markdown';
export type { MarkdownRendererProps } from './markdown';

// Help chat — the floating "AI specialist" bubble organ. Pairs with the
// backend factory `noctusai_lib.domain.help_chat.create_help_chat_router`.
// A product enables both with a config line + a knowledge markdown file;
// see `seed/lib/backend/noctusai_lib/domain/help_chat/README.md`.
export {
  AGENT_ERROR_MESSAGES,
  ChatComposer,
  ChatTranscript,
  ConfirmCard,
  HelpChatBubble,
  HelpChatTransportError,
  createAgentFrameTransport,
  createDefaultTransport,
  linkPermitido,
  sanitizarSaida,
} from './help-chat';
export type {
  AgentCard,
  CardDecisao,
  CardResultado,
  ChatComposerProps,
  ChatTranscriptProps,
  ConfirmCardProps,
  EgressPolicy,
  HelpChatBubbleProps,
  HelpChatEvent,
  HelpChatMessage,
  HelpChatSendRequest,
  HelpChatThreads,
  HelpChatTransport,
  ToolStatus,
  TranscriptItem,
} from './help-chat';

// Screen context — which screen the person is on, as a typed `{tipo, id}`
// (Bia v0 S2). Mounted by `createProductLayout`; pages declare with
// `useDeclareScreenContext`. Server half: `help_chat/contexto_tela.py`.
export {
  FRAME_TIPOS,
  FRAMES_SO_AGENTS,
  ScreenContextAutoProvider,
  ScreenContextProvider,
  TELA_TIPOS,
  formatarFrame,
  telaParaCorpo,
  telaValida,
  useDeclareScreenContext,
  useScreenContext,
  validarGramatica,
} from './screen-context';
export type {
  CorpoContextoTela,
  FrameTipo,
  ScreenContextNavItem,
  ScreenContextProviderProps,
  ScreenContextValue,
  TelaRef,
  TelaTipo,
} from './screen-context';

// Suporte — support tickets ("chamados"): member list/detail, open-ticket form, platform triage queue, and the help bubble
// with the "Abrir chamado" escalation. Pairs with `noctusai_lib.domain.suporte` (backend). Contract: project-history/plans/suporte/.
export {
  createSuporteHooks, SUPORTE_KEYS, AbrirChamadoDialog, MeusChamadosPage, TriagemChamadosPage, SuporteHelpChat, transcriptDoChat,
} from './suporte';
export type {
  Chamado, ChamadoDetalhe, ChamadoEvento, ChamadoLista, ChamadoMensagem, FiltrosEquipe, SuporteApi, SuporteHooks,
  AbrirChamadoBody, AbrirChamadoDialogProps, MeusChamadosPageProps, TriagemChamadosPageProps, SuporteHelpChatProps,
} from './suporte';

// Team — the canonical product Equipe page over the seed `/api/team` router
// (roster + policy-driven invite + pending invitations; removal is Core-only).
export { TeamPage, createTeamHooks, TEAM_QUERY_KEYS } from './team';
export type {
  TeamPageProps,
  TeamPageUser,
  TeamApi,
  TeamHooks,
  TeamMember,
  TeamInvitation,
  TeamPolicyContract,
  TeamInviteResponse,
  TeamInviteBody,
} from './team';

// Admin MFA organs — device enrolment + step-up challenge dialog (platform-admin-mfa M4).
export { MfaEnrollPanel, MfaChallengeDialog, MfaChallengeHost, MFA_BASE } from './mfa';
export type {
  MfaEnrollPanelProps,
  MfaChallengeDialogProps,
  MfaFactor,
  MfaStatus,
  MfaEnrollResult,
} from './mfa';

// Editorial workflow organs — review queue, audit timeline, version diff
// (backend: noctusai_lib/domain/editorial). See ./editorial/README.md.
export {
  ReviewQueue,
  EditorialTimeline,
  VersionDiff,
  diffContent,
  flattenContent,
  hasChanges,
  createEditorialHttpSource,
  FakeEditorialDataSource,
  EDITORIAL_STATES,
} from './editorial';
export type {
  ReviewQueueProps,
  EditorialTimelineProps,
  VersionDiffProps,
  FieldChange,
  FieldChangeKind,
  EditorialApi,
  EditorialState,
  EditorialAction,
  EditorialItem,
  EditorialVersion,
  EditorialEvent,
  EditorialQueueParams,
  EditorialQueuePage,
  EditorialItemDetail,
  EditorialDataSource,
} from './editorial';
export { JobPollingPausedNotice } from './JobPollingPausedNotice';
