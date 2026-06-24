import { Clock3 } from 'lucide-react';

import { formatActiveElapsedTime, formatPlannedDuration } from './lessonStopwatchUtils';

export function LessonStopwatch({
  elapsedSeconds,
  isFinal,
  plannedSeconds,
}: {
  elapsedSeconds: number;
  isFinal: boolean;
  plannedSeconds: number;
}) {
  const plannedLabel = `Planned ${formatPlannedDuration(plannedSeconds)}`;

  return (
    <div className="flex w-fit items-center gap-3 rounded-lg border border-border bg-background px-3 py-2">
      <Clock3 className="h-4 w-4 text-primary" />
      <div className="leading-none">
        <div className="text-xs font-medium uppercase text-muted-foreground">{isFinal ? 'Final time' : 'Active time'}</div>
        <div className="mt-1 flex items-baseline gap-2">
          <span className="font-mono text-lg font-semibold tabular-nums">{formatActiveElapsedTime(elapsedSeconds)}</span>
          <span className="text-xs text-muted-foreground">{plannedLabel}</span>
        </div>
      </div>
    </div>
  );
}
