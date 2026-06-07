import { CheckCircle2, Circle, ListChecks, Sparkles, Target, TriangleAlert } from 'lucide-react';

import type { LessonTaskDto } from '@/types/lessons';

import { parseReportSections } from './reportSections';

interface LessonReportCardsProps {
  report: string;
  tasks: LessonTaskDto[];
}

function ReportCard({
  title,
  content,
  icon: Icon,
  accentClass,
}: {
  title: string;
  content: string;
  icon: typeof Sparkles;
  accentClass: string;
}) {
  return (
    <section className={`rounded-lg border border-border border-l-4 bg-muted/30 p-4 ${accentClass}`}>
      <h3 className="flex items-center gap-2 font-semibold">
        <Icon className="h-4 w-4" />
        {title}
      </h3>
      <div className="mt-3 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">{content}</div>
    </section>
  );
}

export function LessonReportCards({ report, tasks }: LessonReportCardsProps) {
  const sections = parseReportSections(report);

  if (!sections) {
    return <div className="whitespace-pre-wrap rounded-lg border border-border bg-muted/30 p-4 text-sm leading-6">{report}</div>;
  }

  const completedTasks = tasks.filter((task) => task.completed).length;

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-border bg-muted/30 p-4">
        <h3 className="font-semibold">Summary</h3>
        <div className="mt-3 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">{sections.summary}</div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        <ReportCard
          accentClass="border-l-emerald-500"
          content={sections.strengths}
          icon={Sparkles}
          title="Strengths"
        />
        <ReportCard
          accentClass="border-l-destructive"
          content={sections.mistakes}
          icon={TriangleAlert}
          title="Mistakes to practice"
        />
        <section className="rounded-lg border border-border border-l-4 border-l-primary bg-muted/30 p-4">
          <h3 className="flex items-center gap-2 font-semibold">
            <ListChecks className="h-4 w-4" />
            Completed tasks
          </h3>
          <p className="mt-3 text-sm font-medium">{`${completedTasks} of ${tasks.length} complete`}</p>
          {tasks.length > 0 ? (
            <div className="mt-3 space-y-2">
              {tasks.map((task) => (
                <div className="flex items-center gap-2 text-sm text-muted-foreground" key={task.id}>
                  {task.completed ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
                  ) : (
                    <Circle className="h-4 w-4 shrink-0" />
                  )}
                  <span>{task.title}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-2 text-sm text-muted-foreground">No tasks saved for this lesson.</p>
          )}
        </section>
        <ReportCard
          accentClass="border-l-primary"
          content={sections.nextStep}
          icon={Target}
          title="Next step"
        />
      </div>
    </div>
  );
}
