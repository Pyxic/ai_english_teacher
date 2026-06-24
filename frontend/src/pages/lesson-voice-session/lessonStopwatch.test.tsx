import { renderToString } from 'react-dom/server';

import { describe, expect, it } from 'vitest';

import { LessonStopwatch } from './lessonStopwatch';
import { computeActiveElapsedSeconds, formatActiveElapsedTime } from './lessonStopwatchUtils';

describe('formatActiveElapsedTime', () => {
  it('formats seconds as compact lesson time', () => {
    expect(formatActiveElapsedTime(0)).toBe('00:00');
    expect(formatActiveElapsedTime(65)).toBe('01:05');
    expect(formatActiveElapsedTime(3723)).toBe('1:02:03');
  });
});

describe('computeActiveElapsedSeconds', () => {
  it('ticks from the backend base while active', () => {
    expect(
      computeActiveElapsedSeconds({
        baseElapsedSeconds: 120,
        baseTimestampMs: 1_000,
        nowMs: 6_500,
        isTicking: true,
      }),
    ).toBe(125);
  });

  it('holds the backend value when stopped', () => {
    expect(
      computeActiveElapsedSeconds({
        baseElapsedSeconds: 120,
        baseTimestampMs: 1_000,
        nowMs: 6_500,
        isTicking: false,
      }),
    ).toBe(120);
  });
});

describe('LessonStopwatch', () => {
  it('renders backend elapsed time and planned duration', () => {
    const html = renderToString(<LessonStopwatch elapsedSeconds={125} isFinal={false} plannedSeconds={1800} />);

    expect(html).toContain('Active time');
    expect(html).toContain('02:05');
    expect(html).toContain('Planned 30 min');
  });

  it('labels final duration when stopped by completion', () => {
    const html = renderToString(<LessonStopwatch elapsedSeconds={155} isFinal plannedSeconds={1800} />);

    expect(html).toContain('Final time');
    expect(html).toContain('02:35');
  });
});
