/**
 * `@noctusai/lib/calendar` -- the Agenda + Tarefas organ (Google-Calendar-class UX on seed tokens).
 *
 * Consume `<AgendaApp api={createRestAgendaApi(api)} />`; tests use `createFakeAgendaApi()`. Pure modules (time /
 * drag / recurrence / items / undo / shortcuts) are exported for products that compose their own surfaces.
 */
export * from './types';
export * from './time';
export * from './drag';
export * from './recurrence';
export * from './items';
export * from './undo';
export * from './shortcuts';
export * from './api';
export * from './hooks';
export * from './draft';
export { AgendaApp, VIEW_OPTIONS, type AgendaAppProps, type AgendaAppState } from './AgendaApp';
export { TimeGrid, TaskCircle, allDayLanes, type TimeGridProps } from './TimeGrid';
export { MonthView, ScheduleView, YearView, MiniMonth, itemsOn } from './Views';
export { QuickCreate, WhenFields, VideoLink } from './QuickCreate';
export { EventEditor, NotificationsEditor, ColorPicker, EVENT_COLORS } from './EventEditor';
export { EventDetailPopover, TaskDetailPopover, notificationLabel, eventWhenLine, taskWhenLine } from './Details';
export { GuestEditor, GuestNotifyDialog, PermissionsBox, type ContactActionRender, type GuestPrompt } from './Guests';
export { RecurrenceDialog, TimezoneDialog } from './Dialogs';
export { TasksPanel, TasksFullView, TaskListCard, COLLAPSE_DELAY_MS, type TaskActions } from './Tasks';
