/** The logo: four letters, and the A that is the raised finger. */

import { svg } from './dom.js';
import { box, finger, letters } from '../vendor/logo.js';

export const logo = (kind = '') =>
  svg(
    'svg',
    { viewBox: box, class: `logo ${kind}`, role: 'img', 'aria-label': 'FMath' },
    svg('path', { d: finger, class: 'logo__finger', 'fill-rule': 'evenodd' }),
    svg('path', { d: letters, class: 'logo__letters', 'fill-rule': 'evenodd' }),
  );
