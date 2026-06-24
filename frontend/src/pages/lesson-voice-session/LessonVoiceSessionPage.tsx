import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';

import {
  BarVisualizer,
  ControlBar,
  RoomAudioRenderer,
  SessionEvent,
  SessionProvider,
  StartAudio,
  useAgent,
  useDataChannel,
  useSession,
  useSessionContext,
  useSessionMessages,
} from '@livekit/components-react';
import '@livekit/components-styles';
import {
  AlertCircle,
  ArrowDownToLine,
  ArrowLeft,
  BookMarked,
  CheckCircle2,
  Circle,
  ListChecks,
  Loader2,
  Mic,
  PhoneOff,
  Radio,
  RefreshCw,
} from 'lucide-react';
import { ConnectionState, TokenSource } from 'livekit-client';

import { useQueryClient } from '@tanstack/react-query';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  lessonDetailQueryKey,
  lessonQueueQueryKey,
  useCompleteLessonMutation,
  useLessonDetailQuery,
  useLessonQueueQuery,
  useLessonReportQuery,
} from '@/hooks/useLessonGeneration';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { routePaths } from '@/routes/paths';
import { createLessonVoiceSession, heartbeatLessonActiveTimer, pauseLessonActiveTimer } from '@/services/lessons.service';
import type { LessonDetailDto, LessonMessageDto, LessonTaskDto, LessonVocabularyDto } from '@/types/lessons';

import { LessonStopwatch } from './lessonStopwatch';
import { computeActiveElapsedSeconds } from './lessonStopwatchUtils';

const REPORT_POLL_LIMIT = 20;
const TRANSCRIPT_BOTTOM_THRESHOLD = 48;
const LESSON_PROGRESS_TOPIC = 'lesson-progress';
const ACTIVE_TIMER_HEARTBEAT_MS = 10_000;

interface LessonProgressEvent {
  type: 'lesson.task.completed';
  lesson_id: number;
  task_id: number;
  completed: boolean;
}

function formatConnectionState(state: ConnectionState) {
  return state.replace(/_/g, ' ');
}

function formatLessonDuration(seconds: number) {
  return `${Math.round(seconds / 60)} min`;
}

function formatTaskType(taskType: string) {
  return taskType.replace(/_/g, ' ');
}

function parseLessonProgressEvent(payload: Uint8Array): LessonProgressEvent | null {
  try {
    const parsed = JSON.parse(new TextDecoder().decode(payload)) as Partial<LessonProgressEvent>;
    if (
      parsed.type === 'lesson.task.completed' &&
      typeof parsed.lesson_id === 'number' &&
      typeof parsed.task_id === 'number' &&
      parsed.completed === true
    ) {
      return parsed as LessonProgressEvent;
    }
  } catch {
    return null;
  }
  return null;
}

function messageText(message: { message?: string }) {
  return message.message ?? '';
}

interface TranscriptItem {
  id: string;
  speaker: string;
  content: string;
}

function persistedMessageToTranscriptItem(message: LessonMessageDto): TranscriptItem {
  return {
    id: `persisted-${message.id}`,
    speaker: message.role === 'user' ? 'You' : 'Teacher',
    content: message.content,
  };
}

function TaskList({ tasks }: { tasks: LessonTaskDto[] }) {
  const currentTaskId = tasks.find((task) => !task.completed)?.id ?? null;

  if (tasks.length === 0) {
    return <p className="text-sm text-muted-foreground">No tasks saved for this lesson yet.</p>;
  }

  return (
    <div className="space-y-3">
      {tasks.map((task) => {
        const isCurrent = task.id === currentTaskId;
        return (
          <div className="flex gap-3 rounded-lg border border-border bg-muted/25 p-3" key={task.id}>
            <div className="pt-0.5">
              {task.completed ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              ) : isCurrent ? (
                <Radio className="h-4 w-4 text-primary" />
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
        );
      })}
    </div>
  );
}

function CurrentTaskPanel({ tasks }: { tasks: LessonTaskDto[] }) {
  const completedTasks = tasks.filter((task) => task.completed).length;
  const currentTask = tasks.find((task) => !task.completed) ?? null;

  if (tasks.length === 0) {
    return null;
  }

  return (
    <section className="rounded-xl border border-border bg-card p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 space-y-2">
          <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <ListChecks className="h-4 w-4" />
            Current task
          </div>
          {currentTask ? (
            <>
              <h2 className="text-lg font-semibold leading-6">{currentTask.title}</h2>
              {currentTask.description ? (
                <p className="max-w-2xl text-sm leading-6 text-muted-foreground">{currentTask.description}</p>
              ) : null}
            </>
          ) : (
            <h2 className="text-lg font-semibold leading-6">All lesson tasks are complete</h2>
          )}
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-2">
          {currentTask ? <Badge variant="secondary">{formatTaskType(currentTask.task_type)}</Badge> : null}
          <Badge variant={currentTask ? 'outline' : 'default'}>
            {completedTasks}/{tasks.length} complete
          </Badge>
        </div>
      </div>
    </section>
  );
}

function VocabularyList({ vocabulary }: { vocabulary: LessonVocabularyDto[] }) {
  if (vocabulary.length === 0) {
    return <p className="text-sm text-muted-foreground">No vocabulary saved for this lesson yet.</p>;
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

function TranscriptPanel({ messages }: { messages: TranscriptItem[] }) {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const [autoScroll, setAutoScroll] = useState(true);
  const [hasNewMessages, setHasNewMessages] = useState(false);
  const previousTranscriptVersionRef = useRef('');
  const transcriptVersion = useMemo(
    () => messages.map((message) => `${message.id}:${message.content.length}`).join('|'),
    [messages],
  );

  const scrollToLatest = useCallback(() => {
    const element = scrollRef.current;
    if (!element) {
      return;
    }
    element.scrollTop = element.scrollHeight;
    setAutoScroll(true);
    setHasNewMessages(false);
  }, []);

  const handleScroll = () => {
    const element = scrollRef.current;
    if (!element) {
      return;
    }
    const distanceFromBottom = element.scrollHeight - element.scrollTop - element.clientHeight;
    const isNearBottom = distanceFromBottom <= TRANSCRIPT_BOTTOM_THRESHOLD;
    setAutoScroll(isNearBottom);
    if (isNearBottom) {
      setHasNewMessages(false);
    }
  };

  useEffect(() => {
    const transcriptChanged = transcriptVersion !== previousTranscriptVersionRef.current;
    previousTranscriptVersionRef.current = transcriptVersion;
    if (!transcriptChanged) {
      return;
    }
    if (autoScroll) {
      window.requestAnimationFrame(scrollToLatest);
    } else {
      setHasNewMessages(true);
    }
  }, [autoScroll, scrollToLatest, transcriptVersion]);

  return (
    <div className="relative">
      <div className="flex max-h-[480px] min-h-48 flex-col gap-3 overflow-y-auto pr-1" onScroll={handleScroll} ref={scrollRef}>
        {messages.length === 0 ? (
          <p className="text-sm text-muted-foreground">Transcript will appear after speech is committed.</p>
        ) : (
          messages.map((message) => (
            <div className="rounded-lg border border-border bg-muted/30 p-3" key={message.id}>
              <div className="mb-1 text-xs font-medium uppercase text-muted-foreground">{message.speaker}</div>
              <p className="text-sm leading-6">{message.content}</p>
            </div>
          ))
        )}
      </div>
      {!autoScroll && hasNewMessages ? (
        <Button className="absolute bottom-3 right-3 shadow-sm" onClick={scrollToLatest} size="sm" variant="secondary">
          <ArrowDownToLine className="h-4 w-4" />
          Latest
        </Button>
      ) : null}
    </div>
  );
}

function LessonSummary({ lesson }: { lesson: LessonDetailDto }) {
  return (
    <div className="space-y-2">
      <h1 className="text-2xl font-semibold tracking-tight">{lesson.topic}</h1>
      <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
        {lesson.grammar_focus} · {formatLessonDuration(lesson.duration)}
      </p>
    </div>
  );
}

function VoiceSessionContent({ lessonId }: { lessonId: number }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const session = useSessionContext();
  const agent = useAgent();
  const { messages } = useSessionMessages();
  const [startError, setStartError] = useState<string | null>(null);
  const [mediaError, setMediaError] = useState<string | null>(null);
  const [completionError, setCompletionError] = useState<string | null>(null);
  const [hasStarted, setHasStarted] = useState(false);
  const [isConfirmingEnd, setIsConfirmingEnd] = useState(false);
  const [isEnding, setIsEnding] = useState(false);
  const [, setReportPollAttempts] = useState(0);
  const [reportTimedOut, setReportTimedOut] = useState(false);
  const [clockNowMs, setClockNowMs] = useState(() => Date.now());
  const [stopwatchBase, setStopwatchBase] = useState(() => ({
    elapsedSeconds: 0,
    timestampMs: Date.now(),
  }));
  const lessonCompletionHandledRef = useRef(false);
  const wasConnectedRef = useRef(false);
  const completeLessonMutation = useCompleteLessonMutation();
  const lessonDetailQuery = useLessonDetailQuery(lessonId);
  const lessonQueueQuery = useLessonQueueQuery({
    refetchInterval: hasStarted && !isEnding ? 3_000 : false,
  });
  const lesson = lessonQueueQuery.data?.lessons.find((item) => item.id === lessonId);
  const detail = lessonDetailQuery.data;
  const lessonFinished = lesson?.status === 'finished' || lesson?.status === 'analyzed';
  const detailFinished = detail?.status === 'finished' || detail?.status === 'analyzed';
  const showEndingState = isEnding || lessonFinished || detailFinished;
  const reportQuery = useLessonReportQuery(lessonId, {
    enabled: showEndingState,
    refetchInterval: (query) => {
      if (reportTimedOut || query.state.data?.status === 'analyzed') {
        return false;
      }
      return 3_000;
    },
  });
  const isStarting = session.connectionState === ConnectionState.Connecting;
  const isConnected = session.isConnected;
  const stopwatchIsTicking = isConnected && !showEndingState;
  const stopwatchElapsedSeconds = computeActiveElapsedSeconds({
    baseElapsedSeconds: stopwatchBase.elapsedSeconds,
    baseTimestampMs: stopwatchBase.timestampMs,
    nowMs: clockNowMs,
    isTicking: stopwatchIsTicking,
  });
  const handleLessonProgressMessage = useCallback(
    (message: { payload: Uint8Array }) => {
      const event = parseLessonProgressEvent(message.payload);
      if (event?.lesson_id !== lessonId) {
        return;
      }
      void queryClient.invalidateQueries({ queryKey: lessonDetailQueryKey(lessonId) });
    },
    [lessonId, queryClient],
  );
  const transcriptMessages = useMemo<TranscriptItem[]>(() => {
    if (messages.length > 0) {
      return messages.map((message) => ({
        id: String(message.id),
        speaker: message.type === 'userTranscript' ? 'You' : 'Teacher',
        content: messageText(message),
      }));
    }
    return (detail?.messages ?? []).map(persistedMessageToTranscriptItem);
  }, [detail?.messages, messages]);

  useDataChannel(LESSON_PROGRESS_TOPIC, handleLessonProgressMessage);

  useEffect(() => {
    if (!detail) {
      return;
    }
    setStopwatchBase({
      elapsedSeconds: detail.active_elapsed_seconds,
      timestampMs: Date.now(),
    });
    setClockNowMs(Date.now());
  }, [detail?.active_elapsed_seconds, detail]);

  useEffect(() => {
    if (!stopwatchIsTicking) {
      return;
    }
    const interval = window.setInterval(() => {
      setClockNowMs(Date.now());
    }, 1_000);
    return () => window.clearInterval(interval);
  }, [stopwatchIsTicking]);

  useEffect(() => {
    if (!isConnected || showEndingState) {
      return;
    }
    const sendHeartbeat = async () => {
      try {
        const timing = await heartbeatLessonActiveTimer(lessonId);
        setStopwatchBase({
          elapsedSeconds: timing.active_elapsed_seconds,
          timestampMs: Date.now(),
        });
        setClockNowMs(Date.now());
      } catch {
        // The visible connection state and existing error handling cover session failures.
      }
    };

    const interval = window.setInterval(() => {
      void sendHeartbeat();
    }, ACTIVE_TIMER_HEARTBEAT_MS);
    void sendHeartbeat();
    return () => window.clearInterval(interval);
  }, [isConnected, lessonId, showEndingState]);

  useEffect(() => {
    const wasConnected = wasConnectedRef.current;
    wasConnectedRef.current = isConnected;
    if (!wasConnected || isConnected || showEndingState || isEnding) {
      return;
    }
    void pauseLessonActiveTimer(lessonId)
      .then((timing) => {
        setStopwatchBase({
          elapsedSeconds: timing.active_elapsed_seconds,
          timestampMs: Date.now(),
        });
        setClockNowMs(Date.now());
      })
      .catch(() => undefined);
  }, [isConnected, isEnding, lessonId, showEndingState]);

  useEffect(() => {
    const handleMediaError = (error: Error) => {
      setMediaError(error.message || 'Microphone permission failed.');
    };

    session.internal.emitter.on(SessionEvent.MediaDevicesError, handleMediaError);
    return () => {
      session.internal.emitter.off(SessionEvent.MediaDevicesError, handleMediaError);
    };
  }, [session]);

  const handleStart = async () => {
    setStartError(null);
    setMediaError(null);
    setCompletionError(null);
    setIsConfirmingEnd(false);
    setHasStarted(true);

    try {
      await session.start({
        tracks: {
          microphone: {
            enabled: true,
            publishOptions: {
              preConnectBuffer: true,
            },
          },
        },
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to start the voice session.';
      setStartError(message);
      setHasStarted(false);
    }
  };

  const handleEnd = async () => {
    if (!isConfirmingEnd) {
      setIsConfirmingEnd(true);
      return;
    }

    setCompletionError(null);

    try {
      await completeLessonMutation.mutateAsync(lessonId);
      setIsEnding(true);
      setIsConfirmingEnd(false);
      await queryClient.invalidateQueries({ queryKey: lessonQueueQueryKey });
      if (isConnected) {
        await session.end();
      }
      setHasStarted(false);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to complete the lesson.';
      setCompletionError(message);
    }
  };

  useEffect(() => {
    if (!lessonFinished || lessonCompletionHandledRef.current) {
      return;
    }

    lessonCompletionHandledRef.current = true;
    setIsEnding(true);
    void session
      .end()
      .finally(() => {
        setHasStarted(false);
      })
      .catch(() => undefined);
  }, [lessonFinished, session]);

  useEffect(() => {
    if (!showEndingState || reportQuery.data?.status === 'analyzed') {
      return;
    }

    setReportPollAttempts((attempts) => {
      const nextAttempts = attempts + 1;
      if (nextAttempts >= REPORT_POLL_LIMIT) {
        setReportTimedOut(true);
      }
      return nextAttempts;
    });
  }, [reportQuery.dataUpdatedAt, reportQuery.data?.status, showEndingState]);

  useEffect(() => {
    if (reportQuery.data?.status === 'analyzed') {
      void queryClient.invalidateQueries({ queryKey: lessonQueueQueryKey });
      navigate(routePaths.lessonReport(lessonId), { replace: true });
    }
  }, [lessonId, navigate, queryClient, reportQuery.data?.status]);

  const handleRetryReport = () => {
    setReportTimedOut(false);
    setReportPollAttempts(0);
    void reportQuery.refetch();
  };

  return (
    <div className="space-y-6" data-lk-theme="default">
      {lessonDetailQuery.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Lesson detail unavailable</AlertTitle>
          <AlertDescription>{lessonDetailQuery.error.message}</AlertDescription>
        </Alert>
      ) : null}

      <section className="rounded-xl border border-border bg-card p-6">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-3">
            <Badge className="w-fit" variant={isConnected ? 'default' : 'secondary'}>
              <Radio className="h-3.5 w-3.5" />
              {formatConnectionState(session.connectionState)}
            </Badge>
            {detail ? <LessonSummary lesson={detail} /> : <h1 className="text-2xl font-semibold tracking-tight">Live lesson</h1>}
            <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
              Agent: {agent.name ?? 'english-teacher'} · State: {agent.state}
            </p>
            {detail ? (
              <LessonStopwatch
                elapsedSeconds={stopwatchElapsedSeconds}
                isFinal={showEndingState}
                plannedSeconds={detail.duration}
              />
            ) : null}
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            {showEndingState ? (
              <Button asChild size="lg" variant="secondary">
                <Link to={routePaths.lessonReport(lessonId)}>
                  <CheckCircle2 className="h-4 w-4" />
                  View report
                </Link>
              </Button>
            ) : !isConnected ? (
              <Button disabled={isStarting || !detail} onClick={handleStart} size="lg">
                {isStarting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Mic className="h-4 w-4" />}
                Start voice session
              </Button>
            ) : (
              <>
                {isConfirmingEnd ? (
                  <Button onClick={() => setIsConfirmingEnd(false)} size="lg" variant="secondary">
                    Keep lesson
                  </Button>
                ) : null}
                <Button disabled={completeLessonMutation.isPending} onClick={handleEnd} size="lg" variant="destructive">
                  {completeLessonMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <PhoneOff className="h-4 w-4" />}
                  {isConfirmingEnd ? 'Confirm end' : 'End lesson'}
                </Button>
              </>
            )}
          </div>
        </div>
      </section>

      {startError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Voice session unavailable</AlertTitle>
          <AlertDescription>{startError}</AlertDescription>
        </Alert>
      ) : null}

      {mediaError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Microphone unavailable</AlertTitle>
          <AlertDescription>{mediaError}</AlertDescription>
        </Alert>
      ) : null}

      {completionError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Lesson completion failed</AlertTitle>
          <AlertDescription>{completionError}</AlertDescription>
        </Alert>
      ) : null}

      {hasStarted && session.connectionState === ConnectionState.Disconnected && !startError && !showEndingState ? (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Session disconnected</AlertTitle>
          <AlertDescription>The voice session is no longer connected.</AlertDescription>
        </Alert>
      ) : null}

      {showEndingState ? (
        <Alert>
          {reportTimedOut ? <AlertCircle className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4" />}
          <AlertTitle>{reportTimedOut ? 'Report is still preparing' : 'Preparing your report'}</AlertTitle>
          <AlertDescription>
            {reportTimedOut ? (
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <span>The lesson is complete, but the report is taking longer than expected.</span>
                <Button onClick={handleRetryReport} size="sm" variant="secondary">
                  <RefreshCw className="h-4 w-4" />
                  Retry
                </Button>
              </div>
            ) : (
              'Great lesson. Your feedback is being generated in the background.'
            )}
          </AlertDescription>
        </Alert>
      ) : null}

      {detail ? <CurrentTaskPanel tasks={detail.tasks} /> : null}

      <div className={showEndingState ? 'grid gap-6' : 'grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]'}>
        {showEndingState ? null : (
          <Card className="border-border bg-card shadow-none">
            <CardHeader>
              <CardTitle className="text-lg">Agent audio</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="flex min-h-48 items-center justify-center rounded-lg border border-border bg-muted/35 p-6">
                <BarVisualizer
                  barCount={7}
                  className="h-28 w-full max-w-md"
                  state={agent.state}
                  track={agent.microphoneTrack}
                />
              </div>
              <div className="rounded-lg border border-border bg-background p-3">
                <ControlBar controls={{ microphone: true, camera: false, screenShare: false }} />
              </div>
              <StartAudio
                className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground"
                label="Enable audio"
              />
              <RoomAudioRenderer />
            </CardContent>
          </Card>
        )}

        <Card className="border-border bg-card shadow-none">
          <CardHeader>
            <CardTitle className="text-lg">Transcript</CardTitle>
          </CardHeader>
          <CardContent>
            <TranscriptPanel messages={transcriptMessages} />
          </CardContent>
        </Card>
      </div>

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
    </div>
  );
}

export function LessonVoiceSessionPage() {
  useDocumentTitle('Live lesson');

  const { lessonId } = useParams();
  const numericLessonId = Number(lessonId);
  const isValidLessonId = Number.isInteger(numericLessonId) && numericLessonId > 0;
  const tokenSource = useMemo(
    () =>
      TokenSource.custom(async () => {
        if (!isValidLessonId) {
          throw new Error('Invalid lesson id.');
        }

        const details = await createLessonVoiceSession(numericLessonId);
        return {
          participantToken: details.participant_token,
          serverUrl: details.server_url,
        };
      }),
    [isValidLessonId, numericLessonId],
  );
  const session = useSession(tokenSource, { agentName: 'english-teacher' });

  if (!isValidLessonId) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Lesson unavailable</AlertTitle>
        <AlertDescription>Invalid lesson id.</AlertDescription>
      </Alert>
    );
  }

  return (
    <SessionProvider session={session}>
      <div className="space-y-6">
        <Button asChild className="w-fit" size="sm" variant="ghost">
          <Link to={routePaths.dashboard}>
            <ArrowLeft className="h-4 w-4" />
            Back to dashboard
          </Link>
        </Button>
        <VoiceSessionContent lessonId={numericLessonId} />
      </div>
    </SessionProvider>
  );
}
