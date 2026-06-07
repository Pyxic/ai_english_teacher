export interface ReportSections {
  summary: string;
  strengths: string;
  mistakes: string;
  taskCompletion: string;
  nextStep: string;
}

type ReportSectionKey = keyof ReportSections;

const headings: Record<string, ReportSectionKey> = {
  summary: 'summary',
  strengths: 'strengths',
  'mistakes to practice': 'mistakes',
  'task completion': 'taskCompletion',
  'recommended next step': 'nextStep',
};

function parseHeading(line: string) {
  const normalized = line
    .trim()
    .replace(/^#{1,6}\s*/, '')
    .replace(/^\*\*(.+)\*\*$/, '$1')
    .replace(/:$/, '')
    .trim()
    .toLowerCase();

  return headings[normalized] ?? null;
}

export function parseReportSections(report: string): ReportSections | null {
  const collected: Partial<Record<ReportSectionKey, string[]>> = {};
  let currentSection: ReportSectionKey | null = null;

  for (const line of report.split(/\r?\n/)) {
    const heading = parseHeading(line);
    if (heading) {
      currentSection = heading;
      collected[heading] = [];
      continue;
    }
    if (currentSection) {
      collected[currentSection]?.push(line);
    }
  }

  const sections = Object.fromEntries(
    Object.entries(collected).map(([key, lines]) => [key, lines.join('\n').trim()]),
  ) as Partial<ReportSections>;
  const requiredSections: ReportSectionKey[] = ['summary', 'strengths', 'mistakes', 'taskCompletion', 'nextStep'];

  if (requiredSections.some((key) => !sections[key])) {
    return null;
  }

  return sections as ReportSections;
}
