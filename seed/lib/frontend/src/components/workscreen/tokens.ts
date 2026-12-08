/**
 * The work-screen standard's size limits (KB § PATTERNS/frontend/work-screen-standard.md). ONE place for the numbers: the kit's
 * components and `workscreen.css` use exactly these, and `workscreen.test.tsx` fails if either side is enlarged. A screen that needs a
 * bigger thing than this is not a work screen (marketing, chat and media surfaces are outside the standard).
 */
export const WORK_SIZES = {
  /** Body text, px. */
  text: 16,
  /** Secondary text (hints, column headings, deadlines), px. Never below this: older readers. */
  textSecondary: 14,
  /** Page title (h1) on a desktop screen, px. */
  title: 30,
  /** Page title on a phone, px. */
  titlePhone: 26,
  /** Height of a button, a field and a select, px. */
  control: 46,
  /** Touch target of a choice pill / switch segment, px (44 = h-11). */
  touch: 44,
  /** The person's avatar everywhere (list, board, detail), px. */
  avatar: 30,
  /** The thin segmented progress of a row, px high. */
  progress: 8,
  /** The stage bar of a detail page, px high. */
  stageBar: 12,
  /** The right side drawer, max px wide. */
  drawer: 440,
  /** A figure tile's number, max px (fluid between 22 and this). */
  figure: 30,
  /** The page column, max px wide. */
  page: 1320,
} as const;

/** The widest a stage pill's text may be: it is a label, not a banner. */
export const WORK_PILL_TEXT = { normal: 14, large: 16 } as const;

/** Class names (Tailwind) the kit uses for the sizes above; the test asserts them against `WORK_SIZES`. */
export const WORK_CLASSES = {
  control: "min-h-[46px]",
  touch: "min-h-11",
  titleDesktop: "sm:text-[30px]",
  titlePhone: "text-[26px]",
  page: "max-w-[1320px]",
  drawer: "max-w-[440px]",
  figure: "text-[clamp(22px,2.6vw,30px)]",
} as const;
