// Utilities
export { safeJsonLd } from './json-ld';
export { cn, formatCurrency, formatDate, getTodayAtMidnight, stripTime } from './utils';

// Phone — THE canonical format (E.164). `formatPhone` is the single display
// seam for every phone rendered anywhere on the platform; change it there and
// all products follow. Mirrors `noctusai_lib.primitives.phone` case for case.
// Canonical identifier formats (CPF/CNPJ/RG/CEP/matrícula/...): the PUNCTUATED
// form is canonical; `formatIdentificador` is the display seam. Mirrors
// `noctusai_lib.primitives.identificador` + the plpgsql twin, one case table.
export {
  CHAVE_BUSCA_MIN,
  canonicoIdentificador,
  chaveBuscaIdentificador,
  detectarTipoIdentificador,
  equivalentesIdentificador,
  extrairCns,
  formatIdentificador,
  lerIdentificador,
  tiposIdentificador,
} from './identificador';
export type { IdentificadorOpts, Leitura as LeituraIdentificador } from './identificador';
export { DEFAULT_COUNTRY_CODE, formatPhone, isValidPhone, normalizePhone, phoneDigits } from './phone';

// API client
export { createApiClient, extractErrorMessage, ApiError, TransientAuthError, isTransientHttpStatus, refreshWithBackoff } from './api';
export { mfaChallenge } from './mfaChallenge';
export { tipoArquivoAceito } from './uploadTipo';
// Upload refusal organ — every upload's refusal is state the caller renders
// (`<UploadErro>`). KB § PATTERNS/frontend/silent-refusal.md.
export {
  useUploadDocumento,
  motivoDaRecusa,
  recusaDeUpload,
  textoDaRecusa,
  UPLOAD_RECUSA_MENSAGENS,
} from './upload-refusal';
export type { UploadRecusa, UploadResultado, UploadDocumento, UploadDocumentoOptions, EnvioOpcoes } from './upload-refusal';
// Form refusal organ — a refused form submit is on screen: the sentence + the named fields marked + the first in view
// (`<RecusaDoFormulario>`). KB § PATTERNS/frontend/silent-refusal.md.
export { recusaDoFormulario, aplicarRecusaAoFormulario, focarPrimeiroInvalido, useRecusaDoFormulario } from './form-refusal';
export type { RecusaDeSubmit, RecusaAplicada, AplicarRecusaOpcoes, SetErrorDoFormulario, UseRecusaDoFormulario } from './form-refusal';
export type { MfaTransport, MfaVerifyResult, MfaChallengeRequest } from './mfaChallenge';
export { checkProductAccess, redirectToSemAcesso, isOrgSemLicencaBody, ORG_SEM_LICENCA_CODE, SEM_ACESSO_PATH, ORG_SELECTION_CHANGED_CODE, ORG_SELECTION_REQUIRED_CODE, isOrgSelectionChangedBody, isOrgSelectionRefusalBody, orgSelectionOf, isMemberOrgPicker, NO_ORG_SELECTION } from './access';
export type { MeAccess, OrgSelectionState, OrgChoice, OrgRef, EligibleOrg, ManageableOrg } from './access';
// Org picker pin store (dependency-free). The `useOrgSelection` hook lives with
// its organs in `@noctusai/lib/design-system` — it needs `@noctusai/seed/infra`.
export { ORG_PIN_HEADER, getOrgPin, setOrgPin, getOrgScopeEpoch, useOrgScopeEpoch, useOrgSwapInFlight, onOrgScopeReset } from './org-pin';
export { hasOrgVisitMarker, getOrgVisitOrg, markOrgVisit, clearOrgVisitMarker, beginOrgVisitEntry } from './org-visit';
export type { ApiClient, CreateApiClientOptions, RefreshAttempt, RefreshWithBackoffOptions } from './api';

// Auth
export { useSupabaseAuthInit, markAuthReady, useAuthReady, useAuthReconnecting, classifyBootSession, classifyBootMeStatus, classifySupabaseRefresh, createSupabaseTokenRefresher, createSupabaseMfaVerifiedHandler, createDeadSessionHandler, IDENTITY_CHECK_THROTTLE_MS } from './auth';
export { adoptRotatedPair, endSessionLocally, leaveProduct, signOutExplicitly, type StoredSessionPair, type EndSessionLocallyOptions, type LeaveProductOptions, type SignOutExplicitlyOptions } from './session-ending';
export {
  ENTRY_MARKER_KEY, readEntryMarker, writeEntryMarker, markSessionLost, clearSessionLost, wasSessionLost, markLeaving, clearLeaving, isLeaving, sanitizeNextPath, buildCoreEntryUrl,
  decideEntry, isLoginRequiredBounce, applyLoginRequiredBounce, isLoopTripped, clearReentryTrips, clearInflight, recordSuccessfulRedeem, whenVisible, enterViaCore,
  INFLIGHT_TTL_MS, LOOP_MAX_TRIPS, LOOP_WINDOW_MS,
} from './reentry';
export type { EntryMarker, CorePrompt, EntryDecision, DecideEntryInput, CoreEntryUrlOptions, EnterCoreOutcome, EnterCoreDeps } from './reentry';
export { clearLocalIdentity, dropProductCookieSession, isAuthRejection, verifySessionWithServer } from './identity';

// SSO
export { resolveSSORoles, resolveSSOContext, isTrial, subscriptionDaysRemaining, licenseDaysRemaining, isOrgAdmin, resolveEffectiveSSOContext } from './sso';
export type { SSORoleInfo, SSOContext, SSOPlanInfo, SSOSubscriptionInfo, SSOLicenseInfo, SSOOrgInfo, EffectiveSSOContext, EffectiveOrgSource } from './sso';

// Roles
export { BASE_ORG_ROLES, MARKET_ORG_ROLES, ORG_ROLES, ADMIN_ROLES, MANAGE_TEAM_ROLES, DEV_ROLES, PRODUCT_ADMIN_ROLES, LEGAL_REVIEW_ROLES, ASSIGNABLE_ROLES, ELEVATED_GRANT_ROLES, grantableRoles, ORG_ROLE_LABELS, isDevOrOwner, canManageTeam, canManageBilling, canReviewLegal, CUSTOMER_ORG_ROLES, isCustomerRole } from './roles';
export type { OrgRole } from './roles';

// Page Status
export { usePageStatus, isPageVisible, filterNavByPageStatus, stripNavRoutes } from './page-status';
export type { StatusPagina, NavItemWithRoute, NavGroupWithRoute } from './page-status';
export { useFronts, canFront, filterNavByFronts, frontsKeys } from './fronts';
export type { FrontsMe, FrontGrant, FrontModo, FrontNivel, FetchFronts } from './fronts';

// Stores
export { createAuthStore, createFiltrosStore } from './stores';
export type { AuthState, BaseFiltrosState } from './stores';

// Hooks
export { createCrudHooks } from './hooks';
export type { CrudHookOptions } from './hooks';

// LLM hooks
export { createLLMHooks, createLLMCredentialsHooks } from './llm';
export type {
  LLMProviderInfo,
  LLMModelInfo,
  LLMPreferences,
  CredentialStatus,
  CredentialsState,
  SetCredentialsBody,
} from './llm';

// WhatsApp multi-connection-admin + intake-monitor hooks
export { createWhatsAppConnectionsHooks, createWhatsAppIntakeHooks } from './whatsapp';
export type {
  CreateWhatsAppConnectionsHooksOptions,
  WhatsAppConnectionsHooks,
  WhatsAppConnectionLine,
  CreateWhatsAppConnectionBody,
  UpdateWhatsAppConnectionBody,
  WhatsAppConnectionStatus,
  WhatsAppConnectionQr,
  WhatsAppConnectionRecoverResult,
  ConfigureWhatsAppConnectionWebhookBody,
  WhatsAppConnectionWebhookResult,
  IntakeConversation,
  IntakeMessage,
  IntakeConversationDetail,
  IntakeCancelResult,
} from './whatsapp';

// WhatsApp inbox hooks (conversation list, thread, send, read-state, realtime)
export { createWhatsAppInboxHooks, inboxCacheOps } from './whatsapp-inbox';
export type {
  CreateWhatsAppInboxHooksOptions,
  WhatsAppInboxHooks,
  InboxChat,
  InboxMessage,
  InboxChatsPage,
  InboxMessagesPage,
} from './whatsapp-inbox';

// Query client
export { createQueryClient, OrgScopedQueryClientProvider, OrgScopeBoundary, getOrgScopedQueryClient } from './query-client';

// Automatic retry — the canonical transient-failure policy (queries default to
// it via createQueryClient; processes use useRetryableAction) + the button.
export {
  AUTO_RETRY_DELAYS_MS,
  MAX_AUTO_RETRIES,
  MAX_RETRY_AFTER_MS,
  isTransientError,
  isRetrySafeForWrite,
  retryAfterMs,
  autoRetryDelayMs,
  shouldAutoRetry,
  autoRetryMutationOptions,
  describeFailure,
} from './retry';
export { useRetryableAction, runWithRetry } from './use-retryable-action';
export type {
  RetryPolicy,
  RetryOutcome,
  RetryableAction,
  RetryableActionOptions,
  RetryableActionStatus,
} from './use-retryable-action';

// Environment
export { env, productUrl, validateEnv, generateEnvExample, ENV_VARS } from './env';
export type { ProductEnv } from './env';

// Supabase
export { createProductSupabase, assertSupabaseBuildEnv } from './supabase';

// Components
export { ErrorBoundary, withErrorBoundary, SSOCallback, createAuthProvider, FakeModeBadge } from './components/index';
export { ConfirmProvider, useConfirm } from './components/index';
export type { ConfirmOptions, ConfirmFn } from './components/index';
export { RetryableError, QueryErrorState, toastRetryableError, RETRYABLE_ERROR_MESSAGES, UploadErro, RecusaDoFormulario } from './components/index';
export type { UploadErroProps, RecusaDoFormularioProps } from './components/index';
export type { RetryableErrorProps, QueryErrorStateProps, RetryableQueryLike } from './components/index';
export type { SSOCallbackProps, FakeModeBadgeProps, FakeModeBadgeVariant } from './components/index';

// Page-visibility admin organ — the WRITE side of the status_pagina system
// (the READ side is `usePageStatus`). Product-agnostic; takes the product's
// own api client. Gate the `enabled` prop to owner/admin/dev.
export { StatusPaginaPanel, STATUS_PAGINAS_QUERY_KEY } from './components/index';
export type {
  StatusPaginaPanelProps,
  StatusPaginaApi,
  StatusPaginaRow,
  StatusPaginaStatus,
} from './components/index';

// Team organ — the canonical product Equipe page over the seed `/api/team`
// router. Role options come from `GET /api/team/policy` (the product's
// `TeamPolicy`); removal is a NoctusAI Core action (no "Remover" here).
export { TeamPage, createTeamHooks, TEAM_QUERY_KEYS } from './components/index';
// Suporte organ — support tickets (member list, open-ticket form, triage queue, help bubble escalation).
export {
  createSuporteHooks, SUPORTE_KEYS, AbrirChamadoDialog, MeusChamadosPage, TriagemChamadosPage, SuporteHelpChat, transcriptDoChat,
} from './components/index';
export type {
  Chamado, ChamadoDetalhe, ChamadoEvento, ChamadoLista, ChamadoMensagem, FiltrosEquipe, SuporteApi, SuporteHooks,
  AbrirChamadoBody, AbrirChamadoDialogProps, MeusChamadosPageProps, TriagemChamadosPageProps, SuporteHelpChatProps,
} from './components/index';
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
} from './components/index';

export { SideDrawer, SIDE_DRAWER_LEAVE_MESSAGE } from './components/index';
export { useUnsavedChanges, useBeforeUnloadGuard, UnsavedChangesNotice, UNSAVED_CHANGES_MESSAGE, changedFields, sameFieldValue } from './components/index';
export type { UseUnsavedChangesOptions, UnsavedChanges, UnsavedChangesNoticeProps } from './components/index';
export type { SideDrawerProps, SideDrawerWidth } from './components/index';

// Audio recording (voice answers)
export { useAudioRecorder, formatElapsed, pickAudioMime, AUDIO_MIME_CANDIDATES } from './hooks/useAudioRecorder';
export type { AudioRecorderState, AudioRecorderError, UseAudioRecorderOptions, UseAudioRecorderResult } from './hooks/useAudioRecorder';
export { VoiceAnswerInput, VOICE_ANSWER_MESSAGES } from './components/index';
export type { VoiceAnswerInputProps } from './components/index';

// Env-mode hook (drives FakeModeBadge; exposed for products that want to
// branch on backend-adapter mode without rendering the badge directly).
export { useEnvMode } from './hooks/useEnvMode';
export type { EnvMode, EnvModeResult, VendorMode } from './hooks/useEnvMode';

// Card hub organ — the full surface lives on `@noctusai/lib/components`;
// the entry points are re-exported here.
export {
  CardHubDialog,
  CardHubFace,
  GeralSubpage,
  GeralActions,
  createCardHubHooks,
  cardHubLoadingState,
} from './components/index';
export type {
  CardHubDialogProps,
  CardSubpage,
  CardHubRenderCtx,
  CardHubFaceProps,
  CardHubHooks,
  CardHubApi,
  CardHubDescriptor,
  CardResumoBase,
} from './components/index';

// Integration card organ — config-driven card for provider integration accounts.
// YouTube + WhatsApp configs shipped; extend PROVIDER_CARD_CONFIG for more.
// Consuming product wires mutations; the organ is purely presentational.
export {
  IntegrationCard,
  IntegrationCardModal,
  resolveStatusBadge,
  PROVIDER_CARD_CONFIG,
  getProviderConfig,
} from './design-system/integrations';
export type {
  IntegrationCardProps,
  IntegrationCardModalProps,
  IntegrationAccount,
  IntegrationAccountPatch,
  IntegrationStatus,
  SecondaryField,
  ModalSection,
  ProviderCardConfig,
  EditableField,
} from './design-system/integrations';

// ─── Realtime (SSE) ──────────────────────────────────────────────────────────
// The browser half of `noctusai_lib.realtime`. Replaces refetchInterval polling
// with a single resumable EventSource per scope that PATCHES the query cache.
// → KB § PATTERNS/common/realtime-sse-bus.md
export { useRealtimeStream, REALTIME_EVENT_NAMES } from './realtime';
export type {
  RealtimeMessage,
  RealtimeStatus,
  RealtimeEventName,
  UseRealtimeStreamOptions,
} from './realtime';
export {
  usePipelineStream,
  applyPipelineEvent,
  PIPELINE_CARD_MOVED_EVENT,
  PIPELINE_CARD_STATE_EVENT,
  PIPELINE_STREAM_FALLBACK_MS,
  PIPELINE_STREAM_POLL_MS,
} from './pipeline-stream';
export type {
  PipelineCardMoved,
  PipelineCardState,
  PipelineStreamAccessors,
  UsePipelineStreamOptions,
} from './pipeline-stream';
export { readSseStream } from './realtime/readSseStream';
export type { ReadSseStreamOptions } from './realtime/readSseStream';
export { lazyWithReload } from "./lazyWithReload";

// ─── Job-progress polling ────────────────────────────────────────────────────
// Poll an async job while it runs — and keep polling in a hidden tab, refetching
// at once on return — so a progress UI never freezes in the background.
// → KB § PATTERNS/frontend/frontend.md ("Job-progress polling")
export { markJobStreamLive, resetJobStreams } from './job-polling';
export { useJobProgress, handOffToJobProgress, mergeJobProgress, JOB_PROGRESS_EVENT, JOB_PROGRESS_FALLBACK_MS } from './job-progress';
export type { JobProgressState, JobProgressTarget, JobProgressMode, UseJobProgressOptions } from './job-progress';
export { jobPolling, handOffToPolling, resetJobHandOffs, JOB_HANDOFF_GRACE_MS, useJobPollingStalled, resumeJobPolling } from './job-polling';
export { JobPollingPausedNotice } from './components/JobPollingPausedNotice';
export type { JobPollingOptions, JobPollingQuery, HandOffToPollingOptions, HandOffUntil, HandOffQueryClient } from './job-polling';

// ─── Edição de Fotos (seed feature) ──────────────────────────────────────────
// Resumable chunked uploads (twin of backend `noctusai_lib.domain.resumable_uploads`).
export {
  uploadResumable, abortResumableUpload, ResumableUploadError, isRetryableUploadError, backoffDelayMs,
  defaultClientKey, RESUMABLE_UPLOAD_BASE_PATH, RESUMABLE_UPLOAD_CONCURRENCY,
} from "./resumableUpload";
export type { UploadApi, UploadSessionDto, UploadProgress, ResumableUploadOptions, ResumableUploadResult } from "./resumableUpload";
export { useResumableUpload } from "./useResumableUpload";
export type { ResumableUploadStatus } from "./useResumableUpload";

// Seed-portable AI photo-editing organs — no Social-Wiring coupling. See
// `projects/edicao-fotos/EDICAO-FOTOS-CONTRACT.md` for the API contract this
// hook factory + capability guards are typed to.
export { PhotoReviewGrid } from "./photo-editing/PhotoReviewGrid";
export type { PhotoReviewGridProps } from "./photo-editing/PhotoReviewGrid";
export { BeforeAfterCompare } from "./photo-editing/BeforeAfterCompare";
export type { BeforeAfterCompareProps } from "./photo-editing/BeforeAfterCompare";
export { ReferencePairCard } from "./photo-editing/ReferencePairCard";
export type { ReferencePairCardProps } from "./photo-editing/ReferencePairCard";
export { createEdicaoFotosHooks } from "./photo-editing/hooks";
export type {
  EdicaoFotosHooks,
  Capacidades,
  EstadoFoto,
  DecisaoTipo,
  AvaliacaoIA,
  FotoRevisao,
  DecisaoBody,
  ReferenciaPar,
  NovaReferenciaBody,
  PoolReferencias,
  ReferenciasPage,
  GuiaStatus,
  GuiaOrigem,
  GuiaEstiloVersao,
  GuiasPage,
  NovoGuiaBody,
  RegenerarGuiaResposta,
  PlataformaConfiguracoes,
} from "./photo-editing/hooks";
export {
  podeCriarLote,
  podeVerVeredito,
  podeGerirPool,
  podeAprovarRegras,
  podeAtivarGuia,
  economicoDisponivel,
  economicoBloqueadoMotivo,
  dashboardScope,
  modeloConfigurado,
  tiposEdicaoAtivos,
  limiteFotosPorLote,
  limiteBytesPorFoto,
} from "./photo-editing/permissions";

// Commerce organ (storefront + back office) — `createCommerceHooks`, staff and
// storefront components, contract §1 enums/DTOs. Contract:
// projects/commerce-seed-p3/CONTRACT.md. Product-agnostic; the host product
// supplies the api client (staff) or base URL (public storefront).
export * from './commerce';

// Items organ (SKU catalog + fiscal data) — backend `noctusai_lib.domain.items`;
// roadmap project-history/roadmaps/erp-seed-2026-10.md (E2/E5/E8). Product-agnostic;
// the host passes its authenticated api client to `createItemsHooks`.
export * from './items';

// Parties organ (PF/PJ, CPF/CNPJ, customer/supplier/employee/carrier roles) — `createPartiesHooks`,
// `<PartiesTable/>`, `<PartyEditor/>`, role chips, CSV export/import. Backend:
// noctusai_lib.domain.parties. Product-agnostic; the host supplies the authenticated api client.
export * from './parties';

// Leads organ (WhatsApp-fed funnel: stages + origins are product data, kanban + list, detail modal, fractional card order) —
// `createLeadsHooks`, `<LeadsBoard/>`, `<LeadsList/>`, `<LeadDetailModal/>`, `<LeadFormDialog/>`. Backend:
// noctusai_lib.domain.leads. Product-agnostic; the host passes its authenticated api client.
export * from './leads';

// Clients organ (recurring-session clients -- patients, students, trainees: sessions, weekly slots, tags, receivables via
// the finance organ) -- `createClientsHooks`, `<ClientsList/>`, `<ClientDetailPage/>`, `<ClientsAgenda/>`. Backend:
// noctusai_lib.domain.clients. The noun ("Paciente") is product config. The host passes its authenticated api client.
export * from './clients';

// Contracts organ (billing models one_time/installments/recurring/retainer, versions/aditivos, reajuste, rescisão, assinatura) —
// `createContractsHooks`, `<ContractsTable/>`, `<ContractEditor/>`, `<ContractTimeline/>`, `<ContractBillingPreview/>`. Backend:
// noctusai_lib.domain.contracts. Product-agnostic; the host passes its authenticated api client.
export * from './contracts';

// Modules (defineModule / extendModule / composeModules / useEnabledModules): the FE half of noctusai_seed.modules.ModuleSpec;
// per-org enablement (all ON by default, a disabled module does not render); page-key manifest shared with the BE.
export * from './modules';

// Finance organ (contas a pagar/receber, fluxo de caixa, DRE, conciliação, exportações) —
// `createFinanceHooks` + pages. Contract: projects/commerce-seed-p4/CONTRACT.md §3 + §10.
// Product-agnostic; the host mounts the pages under its own route and passes the api client.
export * from './finance';

// Inventory organ (warehouses, kardex, balances, moving-average valuation, low stock). Backend:
// noctusai_lib.domain.inventory. Product-agnostic; the host passes its authenticated api client.
export * from './inventory';

// Activities organ (tasks / calls / meetings / visits on any entity: the card-hub ActivitiesPanel tab + the MyTasksPage page).
// Backend: noctusai_lib.domain.activities. Product-agnostic; the host passes its authenticated api client.
export * from './activities';

// Assignment organ (who owns a lead: teams, members, strategies, capacity, out-of-office; writes the funnel's `responsavel_field`).
// Backend: noctusai_lib.domain.assignment. Product-agnostic; the host passes its authenticated api client.
export * from './assignment';

// Purchasing organ (purchase orders -> approval -> partial receipts -> stock in + payables). Backend:
// noctusai_lib.domain.purchasing. Product-agnostic; the host passes its authenticated api client (+ the parties / items /
// inventory hooks for the pickers). Names are Purchase* / Purchasing* to avoid barrel collisions.
export * from './purchasing';

// Quotes organ (orçamentos: versions, signed public accept link, convert-on-accept seam, PDF/DOCX). Backend:
// noctusai_lib.domain.quotes. Product-agnostic; the host passes its authenticated api client (staff) / base URL (public page).
// Barrel names are `Quote*`-prefixed: commerce already exports `Quote` / `QuoteLine` (the cart quote).
export * from './quotes';

// ERP dashboard (composition over the finance / inventory / purchasing / contracts / quotes hooks; organ-optional tiles,
// no backend of its own). Roadmap project-history/roadmaps/erp-seed-2026-10.md (W5). Names are Erp*-prefixed.
export * from './erp-dashboard';

// ─── Journey wizard organ ────────────────────────────────────────────────────
// Categorized multi-step journey (steps, subtabs, progress, skip, a11y).
export { JourneyWizard } from './journey';
export type { JourneyWizardProps, JourneyStep, JourneySubtab, JourneyContext } from './journey';

export { toastOperacional, OPERATIONAL_TOAST_MS } from './operational-toast';
export type { ToastOperacionalOptions } from './operational-toast';
export { useLiveNotifications, createOpenInProduct, selectFreshNotifications, MAX_LIVE_TOASTS } from './live-notifications';
export type { LiveNotificationsOptions } from './live-notifications';
