import { useEffect } from 'react';
import { Link } from 'react-router-dom';

import { useQueryClient } from '@tanstack/react-query';
import { AlertCircle, BookOpen, CheckCircle2, Clock, Loader2, Play, RefreshCw, Sparkles } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { useAuth } from '@/hooks/useAuth';
import {
  lessonQueueQueryKey,
  useLessonGenerationJobQuery,
  useLessonQueueQuery,
  useStartLessonGenerationMutation,
} from '@/hooks/useLessonGeneration';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { routePaths } from '@/routes/paths';
import type { LessonGenerationJobDto, LessonQueueItemDto, LessonStatus } from '@/types/lessons';

function formatLessonDuration(seconds: number) {
  return `${Math.round(seconds / 60)} min`;
}

function formatStatus(status: string) {
  return status.replace(/_/g, ' ');
}

function isActiveJob(job: LessonGenerationJobDto | null | undefined) {
  return job?.status === 'pending' || job?.status === 'running';
}

function isPlayableLesson(status: LessonStatus) {
  return status === 'new' || status === 'in_progress';
}

function LessonCard({
  lesson,
  lessonNumber,
  canStart,
}: {
  lesson: LessonQueueItemDto;
  lessonNumber: number;
  canStart: boolean;
}) {
  const isCompleted = lesson.status === 'finished' || lesson.status === 'analyzed';

  return (
    <Card className="border-border bg-card shadow-none">
      <CardHeader className="gap-3">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 space-y-2">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <BookOpen className="h-4 w-4" />
              <span>Lesson {lessonNumber}</span>
            </div>
            <CardTitle className="text-xl leading-7">{lesson.topic}</CardTitle>
            <CardDescription>{lesson.grammar_focus}</CardDescription>
          </div>
          <Badge className="w-fit" variant={lesson.status === 'new' ? 'secondary' : 'default'}>
            {formatStatus(lesson.status)}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="grid gap-3 text-sm text-muted-foreground sm:grid-cols-3">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4" />
            {formatLessonDuration(lesson.duration)}
          </div>
          <div>{lesson.task_count} tasks</div>
          <div>{lesson.vocabulary_count} words</div>
        </div>
        {canStart ? (
          <Button asChild className="w-full sm:w-auto">
            <Link to={routePaths.lessonVoiceSession(lesson.id)}>
              <Play className="h-4 w-4" />
              {lesson.status === 'in_progress' ? 'Continue lesson' : 'Start lesson'}
            </Link>
          </Button>
        ) : isCompleted ? (
          <Button asChild className="w-full sm:w-auto" variant="secondary">
            <Link to={routePaths.lessonDetail(lesson.id)}>
              <CheckCircle2 className="h-4 w-4" />
              View lesson
            </Link>
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}

export function DashboardPage() {
  useDocumentTitle('Dashboard');

  const { user } = useAuth();
  const queryClient = useQueryClient();
  const queueQuery = useLessonQueueQuery();
  const startGenerationMutation = useStartLessonGenerationMutation();
  const initialJob = startGenerationMutation.data ?? queueQuery.data?.generation_job;
  const activeJobId = isActiveJob(initialJob) ? (initialJob?.id ?? null) : null;
  const generationJobQuery = useLessonGenerationJobQuery(activeJobId);
  const currentJob = generationJobQuery.data ?? initialJob;
  const generationIsActive = isActiveJob(currentJob);
  const lessons = queueQuery.data?.lessons ?? [];
  const activeLessons = lessons.filter((lesson) => isPlayableLesson(lesson.status));
  const completedLessons = lessons.filter((lesson) => !isPlayableLesson(lesson.status));
  const lessonNumbersById = new Map(lessons.map((lesson, index) => [lesson.id, index + 1]));
  const firstPlayableLessonId = activeLessons[0]?.id;
  const canStartGeneration = !generationIsActive && !startGenerationMutation.isPending;

  useEffect(() => {
    if (generationJobQuery.data?.status === 'succeeded') {
      void queryClient.invalidateQueries({ queryKey: lessonQueueQueryKey });
    }
  }, [generationJobQuery.data?.status, queryClient]);

  const handleStartGeneration = () => {
    startGenerationMutation.mutate(undefined, {
      onSuccess: (job) => {
        if (job.status === 'succeeded') {
          void queryClient.invalidateQueries({ queryKey: lessonQueueQueryKey });
        }
      },
    });
  };

  return (
    <div className="space-y-8">
      <section className="rounded-[28px] border border-border bg-[linear-gradient(180deg,rgba(30,45,68,0.95),rgba(17,28,48,0.95))] p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="space-y-4">
            <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
              Learning queue
            </Badge>
            <div className="space-y-2">
              <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Welcome back, {user?.first_name}</h1>
              <p className="max-w-2xl text-base leading-7 text-muted-foreground">
                Your next lessons are generated from your profile, completed lessons, and recent mistakes.
              </p>
            </div>
          </div>

          <Button className="h-11 px-6" disabled={!canStartGeneration} onClick={handleStartGeneration} size="lg">
            {generationIsActive || startGenerationMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            Generate lessons
          </Button>
        </div>
      </section>

      {queueQuery.isLoading ? (
        <div className="grid gap-4">
          <Skeleton className="h-36 w-full" />
          <Skeleton className="h-36 w-full" />
        </div>
      ) : null}

      {queueQuery.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Lesson queue unavailable</AlertTitle>
          <AlertDescription className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <span>{queueQuery.error.message}</span>
            <Button onClick={() => void queueQuery.refetch()} size="sm" variant="secondary">
              <RefreshCw className="h-4 w-4" />
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : null}

      {startGenerationMutation.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Generation request failed</AlertTitle>
          <AlertDescription>{startGenerationMutation.error.message}</AlertDescription>
        </Alert>
      ) : null}

      {generationIsActive ? (
        <section className="rounded-xl border border-border bg-card p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1">
              <h2 className="text-lg font-semibold">Generating your next batch</h2>
              <p className="text-sm text-muted-foreground">
                Status: {formatStatus(currentJob?.status ?? 'pending')} · {currentJob?.requested_lessons_count ?? 3} lessons
              </p>
            </div>
            <Loader2 className="h-5 w-5 animate-spin text-primary" />
          </div>
        </section>
      ) : null}

      {currentJob?.status === 'failed' ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Lesson generation failed</AlertTitle>
          <AlertDescription className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <span>{currentJob.error_message ?? 'Lesson generation failed. Please try again.'}</span>
            <Button disabled={!canStartGeneration} onClick={handleStartGeneration} size="sm" variant="secondary">
              <Sparkles className="h-4 w-4" />
              Try again
            </Button>
          </AlertDescription>
        </Alert>
      ) : null}

      {!queueQuery.isLoading && !queueQuery.isError && lessons.length === 0 && !generationIsActive ? (
        <section className="rounded-xl border border-dashed border-border bg-card p-8">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-2">
              <h2 className="text-xl font-semibold">No lessons queued</h2>
              <p className="max-w-xl text-sm leading-6 text-muted-foreground">
                Generate a three-lesson batch from your current learning profile.
              </p>
            </div>
            <Button disabled={!canStartGeneration} onClick={handleStartGeneration}>
              <Sparkles className="h-4 w-4" />
              Generate first batch
            </Button>
          </div>
        </section>
      ) : null}

      {activeLessons.length > 0 ? (
        <section className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="text-xl font-semibold">Upcoming lessons</h2>
              <p className="text-sm text-muted-foreground">{activeLessons.length} lessons available</p>
            </div>
          </div>
          <div className="grid gap-4">
            {activeLessons.map((lesson) => (
              <LessonCard
                canStart={lesson.id === firstPlayableLessonId}
                key={lesson.id}
                lesson={lesson}
                lessonNumber={lessonNumbersById.get(lesson.id) ?? 1}
              />
            ))}
          </div>
        </section>
      ) : null}

      {completedLessons.length > 0 ? (
        <section className="space-y-4">
          <div>
            <h2 className="text-xl font-semibold">Completed lessons</h2>
            <p className="text-sm text-muted-foreground">{completedLessons.length} lessons finished</p>
          </div>
          <div className="grid gap-4">
            {completedLessons.map((lesson) => (
              <LessonCard
                canStart={false}
                key={lesson.id}
                lesson={lesson}
                lessonNumber={lessonNumbersById.get(lesson.id) ?? 1}
              />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
