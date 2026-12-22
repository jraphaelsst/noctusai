/** Clients organ -- public surface (re-exported from the `@noctusai/lib` barrel). Backend: `noctusai_lib.domain.clients`. */
export * from './types';
export { createClientsHooks, clientsKeys, placeSession, sessionBelongs } from './hooks';
export type { ClientsApi, ClientsHooks, ClientsHooksOptions } from './hooks';
export {
  addDays as clientsAddDays,
  clientsFilterQuery,
  formatWhen as formatSessionWhen,
  addMonths as clientsAddMonths,
  CHARGE_STATUS as CLIENT_CHARGE_STATUS,
  formatMonth as clientsFormatMonth,
  paymentStatusOf,
  PAYMENT_STATUS as CLIENT_PAYMENT_STATUS,
  SCHEDULE_STATUS as CLIENT_SCHEDULE_STATUS,
  todayIn as clientsTodayIn,
  weekStartOf,
  zonedIso,
  zonedParts,
} from './format';
export { clientsErrorText, nounVars as clientsNounVars } from './parts';
export { ClientsList } from './ClientsList';
export type { ClientsListProps } from './ClientsList';
export { ClientDetailPage } from './ClientDetailPage';
export type { ClientDetailExtraTab, ClientDetailPageProps, ClientDetailTab } from './ClientDetailPage';
export { ClientsAgenda } from './ClientsAgenda';
export type { ClientsAgendaProps } from './ClientsAgenda';
export { ClientForm, ClientFormDialog } from './ClientForm';
export type { ClientFormProps, ClientFormDialogProps } from './ClientForm';
export { ClientsMonthSummary } from './ClientsMonthSummary';
export type { ClientsMonthSummaryProps } from './ClientsMonthSummary';
export { SessionDetailDialog, eventText as clientsEventText } from './SessionDetailDialog';
export type { SessionDetailDialogProps } from './SessionDetailDialog';
export { SessionFormDialog } from './SessionFormDialog';
export type { SessionFormDialogProps } from './SessionFormDialog';
