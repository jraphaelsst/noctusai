/** The root of a work screen: carries the `ws` look (palette, 16 px text) and the page column. Every other piece of the kit sits inside it. */
import * as React from 'react';

import { WORK_PAGE, cx } from './primitives';

export const WorkScreen = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(function WorkScreen({ className, ...rest }, ref) {
  return <div ref={ref} className={cx('ws', WORK_PAGE, className)} {...rest} />;
});
