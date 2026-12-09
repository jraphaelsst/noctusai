/**
 * The work-screen kit: the look every work/operation screen is built on (KB § PATTERNS/frontend/work-screen-standard.md).
 * Import the look once in the product's CSS (`@import "@noctusai/lib/components/workscreen/workscreen.css"`), put `WorkScreen` at the root, compose the rest.
 */
export { WORK_SIZES, WORK_PILL_TEXT, WORK_CLASSES } from './tokens';
export {
  cx, WORK_PAGE, WORK_FOCUS, WORK_OUTLINE, WORK_PRIMARY_LINK, WORK_SECONDARY_TRIGGER,
  WorkHeader, WorkButton, ChoicePill, MutedText, WorkTag, ToneDot, WorkHeading, useOnOpen, useDebouncedValue,
} from './primitives';
export type { WorkTone } from './primitives';
export { WorkScreen } from './WorkScreen';
export {
  avatarColor, initialOf, firstName, shortNames, WorkAvatar, StagePill, SegmentedProgress, DeadlineText,
} from './atoms';
export type { ProgressSegment } from './atoms';
export { WorkCard, WorkSkeleton, WorkAlert, WorkEmpty, WorkReadError, QueryStates } from './states';
export type { QuerySignals } from './states';
export { WorkField, fieldProps, WORK_INPUT, WORK_TEXTAREA, WORK_TOOLBAR_FIELD } from './fields';
export { WorkListHead, WorkList, WorkRow, WorkCell, WorkGroupHeading, ViewSwitch, useStoredChoice, WorkBoard } from './list';
export type { WorkBoardColumn } from './list';
export { MoveToMenu, useBoardMove, DEFAULT_MOVE_COPY } from './board-move';
export type { BoardMovement, BoardMoveCopy, MoveVerdict } from './board-move';
export { WorkBox, BackLink, DetailTitle, StageBar, DetailColumns, NextStepCard, FactsBox } from './detail';
export type { StageBarItem } from './detail';
export { WorkDrawer, WorkDialog } from './drawer';
export { FigureGrid, FigureTile, BarsBox, BarRow, StackedBarRow, BarLegend } from './figures';
export type { BarSegment } from './figures';
