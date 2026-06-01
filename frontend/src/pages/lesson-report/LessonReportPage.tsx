import { Link, useParams } from 'react-router-dom';

import { AlertCircle, ArrowLeft, BookMarked, CheckCircle2, Circle, ListChecks, Loader2, RefreshCw } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { useLessonDetailQuery, useLessonReportQuery } from '@/hooks/useLessonGeneration';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { routePaths } from '@/routes/paths';
import type { LessonMessageDto, LessonTaskDto, LessonVocabularyDto } from '@/types/lessons';

function formatLessonDuration(seconds: number) {
  return `${Math.round(seconds / 60)} min`;
}

function formatStatus(status: string) {
  return status.replace(/_/g, ' ');
}

function formatTaskType(taskType: string) {
  return taskType.replace(/_/g, ' ');
}

function TaskList({ tasks }: { tasks: LessonTaskDto[] }) {
  if (tasks.length === 0) {
    return <p className="text-sm text-muted-foreground">No tasks saved for this lesson.</p>;
  }

  return (
    <div className="space-y-3">
      {tasks.map((task) => (
        <div className="flex gap-3 rounded-lg border border-border bg-muted/25 p-3" key={task.id}>
          <div className="pt-0.5">
            {task.completed ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
            ) : (
              <Circle className="h-4 w-4 text-muted-foreground" />
            )}
          </div>
          <div className="min-w-0 flex-1 space-y-1">
            <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
              <p className="font-medium leading-5">{task.title}</p>
              <span className="text-xs text-muted-foreground">{formatLessonDuration(task.duration)}</span>
            </div>
            <p className="text-xs uppercase text-muted-foreground">{formatTaskType(task.task_type)}</p>
            {task.description ? <p className="text-sm leading-6 text-muted-foreground">{task.description}</p> : null}
          </div>
        </div>
      ))}
    </div>
  );
}

function VocabularyList({ vocabulary }: { vocabulary: LessonVocabularyDto[] }) {
  if (vocabulary.length === 0) {
    return <p className="text-sm text-muted-foreground">No vocabulary saved for this lesson.</p>;
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {vocabulary.map((item) => (
        <div className="rounded-lg border border-border bg-muted/25 p-3" key={item.id}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-medium leading-5">{item.word}</p>
              <p className="text-sm text-muted-foreground">{item.translation}</p>
            </div>
            {item.user_status ? (
              <Badge className="shrink-0" variant="secondary">
                {item.user_status}
              </Badge>
            ) : null}
          </div>
          {item.examples?.[0] ? <p className="mt-2 text-sm leading-6 text-muted-foreground">{item.examples[0]}</p> : null}
        </div>
      ))}
    </div>
  );
}

function TranscriptList({ messages }: { messages: LessonMessageDto[] }) {
  if (messages.length === 0) {
    return <p className="text-sm text-muted-foreground">No transcript saved for this lesson.</p>;
  }

  return (
    <div className="max-h-[520px] space-y-3 overflow-y-auto pr-1">
      {messages.map((message) => (
        <div className="rounded-lg border border-border bg-muted/30 p-3" key={message.id}>
          <div className="mb-1 text-xs font-medium uppercase text-muted-foreground">
            {message.role === 'user' ? 'You' : 'Teacher'}
          </div>
          <p className="text-sm leading-6">{message.content}</p>
        </div>
      ))}
    </div>
  );
}

export function LessonReportPage() {
  useDocumentTitle('Lesson detail');

  const { lessonId } = useParams();
  const numericLessonId = Number(lessonId);
  const isValidLessonId = Number.isInteger(numericLessonId) && numericLessonId > 0;
  const detailQuery = useLessonDetailQuery(numericLessonId, {
    enabled: isValidLessonId,
  });
  const reportQuery = useLessonReportQuery(numericLessonId, {
    enabled: isValidLessonId,
    refetchInterval: (query) => (query.state.data?.status === 'finished' ? 3_000 : false),
  });
  const detail = detailQuery.data;
  const report = reportQuery.data;
  const reportStatus = report?.status ?? detail?.status;
  const reportContent = report?.report ?? detail?.report;

  if (!isValidLessonId) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Report unavailable</AlertTitle>
        <AlertDescription>Invalid lesson id.</AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      <Button asChild className="w-fit" size="sm" variant="ghost">
        <Link to={routePaths.dashboard}>
          <ArrowLeft className="h-4 w-4" />
          Back to dashboard
        </Link>
      </Button>

      {detailQuery.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Lesson unavailable</AlertTitle>
          <AlertDescription className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <span>{detailQuery.error.message}</span>
            <Button onClick={() => void detailQuery.refetch()} size="sm" variant="secondary">
              <RefreshCw className="h-4 w-4" />
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : null}

      {detail ? (
        <section className="rounded-xl border border-border bg-card p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="space-y-2">
              <h1 className="text-2xl font-semibold tracking-tight">{detail.topic}</h1>
              <p className="text-sm leading-6 text-muted-foreground">
                {detail.grammar_focus} · {formatLessonDuration(detail.duration)}
              </p>
            </div>
            <Badge className="w-fit" variant={detail.status === 'analyzed' ? 'default' : 'secondary'}>
              {formatStatus(detail.status)}
            </Badge>
          </div>
        </section>
      ) : null}

      <Card className="border-border bg-card shadow-none">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-xl">
            {reportStatus === 'analyzed' ? <CheckCircle2 className="h-5 w-5" /> : <Loader2 className="h-5 w-5 animate-spin" />}
            Lesson report
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {reportQuery.isError ? (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Report unavailable</AlertTitle>
              <AlertDescription className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <span>{reportQuery.error.message}</span>
                <Button onClick={() => void reportQuery.refetch()} size="sm" variant="secondary">
                  <RefreshCw className="h-4 w-4" />
                  Retry
                </Button>
              </AlertDescription>
            </Alert>
          ) : reportStatus === 'analyzed' && reportContent ? (
            <div className="whitespace-pre-wrap rounded-lg border border-border bg-muted/30 p-4 text-sm leading-6">
              {reportContent}
            </div>
          ) : (
            <div className="rounded-lg border border-border bg-muted/30 p-4 text-sm leading-6 text-muted-foreground">
              Preparing your report...
            </div>
          )}
        </CardContent>
      </Card>

      {detail ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="border-border bg-card shadow-none">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <ListChecks className="h-5 w-5" />
                Tasks
              </CardTitle>
            </CardHeader>
            <CardContent>
              <TaskList tasks={detail.tasks} />
            </CardContent>
          </Card>

          <Card className="border-border bg-card shadow-none">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <BookMarked className="h-5 w-5" />
                Vocabulary
              </CardTitle>
            </CardHeader>
            <CardContent>
              <VocabularyList vocabulary={detail.vocabulary} />
            </CardContent>
          </Card>
        </div>
      ) : null}

      {detail ? (
        <Card className="border-border bg-card shadow-none">
          <CardHeader>
            <CardTitle className="text-lg">Transcript</CardTitle>
          </CardHeader>
          <CardContent>
            <TranscriptList messages={detail.messages} />
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
