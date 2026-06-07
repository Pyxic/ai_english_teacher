import { renderToString } from 'react-dom/server';

import { describe, expect, it } from 'vitest';

import { LessonReportCards } from '@/pages/lesson-report/LessonReportCards';
import { parseReportSections } from '@/pages/lesson-report/reportSections';
import type { LessonTaskDto } from '@/types/lessons';

const tasks: LessonTaskDto[] = [
  {
    id: 1,
    order: 0,
    task_type: 'speaking_warmup',
    title: 'Warm up',
    duration: 300,
    completed: true,
  },
  {
    id: 2,
    order: 1,
    task_type: 'grammar_drill',
    title: 'Past Simple drill',
    duration: 600,
    completed: false,
  },
];

const structuredReport = `Summary
You told a clear travel story.

Strengths
- Clear answers
- Useful travel vocabulary

Mistakes to practice
- Use Past Simple for finished events

Task completion
This generated text must not be used for task completion.

Recommended next step
Repeat five corrected sentences.`;

describe('parseReportSections', () => {
  it('parses all expected report headings', () => {
    expect(parseReportSections(structuredReport)).toEqual({
      summary: 'You told a clear travel story.',
      strengths: '- Clear answers\n- Useful travel vocabulary',
      mistakes: '- Use Past Simple for finished events',
      taskCompletion: 'This generated text must not be used for task completion.',
      nextStep: 'Repeat five corrected sentences.',
    });
  });

  it('returns null when the report is only partially structured', () => {
    expect(parseReportSections('Summary\nGood lesson.\n\nStrengths\nClear answers.')).toBeNull();
  });
});

describe('LessonReportCards', () => {
  it('renders the balanced report cards and derives completion from tasks', () => {
    const html = renderToString(<LessonReportCards report={structuredReport} tasks={tasks} />);

    expect(html).toContain('Summary');
    expect(html).toContain('Strengths');
    expect(html).toContain('Mistakes to practice');
    expect(html).toContain('Completed tasks');
    expect(html).toContain('1 of 2 complete');
    expect(html).toContain('Warm up');
    expect(html).toContain('Past Simple drill');
    expect(html).toContain('Next step');
    expect(html).not.toContain('This generated text must not be used');
    expect(html).not.toContain('Start focused practice');
  });

  it('renders the original report when headings are incomplete', () => {
    const report = 'Useful feedback without all expected headings.';
    const html = renderToString(<LessonReportCards report={report} tasks={tasks} />);

    expect(html).toContain(report);
    expect(html).not.toContain('Completed tasks');
  });
});
