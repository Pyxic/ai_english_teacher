import { useMutation, useQuery } from '@tanstack/react-query';
import type { UseQueryOptions } from '@tanstack/react-query';

import {
  completeLesson,
  getLessonDetail,
  getLessonGenerationJob,
  getLessonQueue,
  getLessonReport,
  startLessonGeneration,
} from '@/services/lessons.service';
import type { LessonCompletionDto, LessonDetailDto, LessonQueueDto } from '@/types/lessons';

export const lessonQueueQueryKey = ['lessons', 'queue'] as const;

export const lessonReportQueryKey = (lessonId: number) => ['lessons', 'report', lessonId] as const;

export const lessonDetailQueryKey = (lessonId: number) => ['lessons', 'detail', lessonId] as const;

export function useLessonQueueQuery(options?: Omit<UseQueryOptions<LessonQueueDto>, 'queryKey' | 'queryFn'>) {
  return useQuery({
    queryKey: lessonQueueQueryKey,
    queryFn: getLessonQueue,
    ...options,
  });
}

export function useStartLessonGenerationMutation() {
  return useMutation({
    mutationFn: startLessonGeneration,
  });
}

export function useCompleteLessonMutation() {
  return useMutation({
    mutationFn: completeLesson,
  });
}

export function useLessonDetailQuery(
  lessonId: number | null | undefined,
  options?: Omit<UseQueryOptions<LessonDetailDto>, 'queryKey' | 'queryFn'>,
) {
  return useQuery({
    queryKey: lessonDetailQueryKey(lessonId ?? 0),
    queryFn: () => getLessonDetail(lessonId!),
    enabled: Boolean(lessonId),
    ...options,
  });
}

export function useLessonReportQuery(
  lessonId: number | null | undefined,
  options?: Omit<UseQueryOptions<LessonCompletionDto>, 'queryKey' | 'queryFn'>,
) {
  return useQuery({
    queryKey: lessonReportQueryKey(lessonId ?? 0),
    queryFn: () => getLessonReport(lessonId!),
    enabled: Boolean(lessonId),
    ...options,
  });
}

export function useLessonGenerationJobQuery(jobId: number | null | undefined) {
  return useQuery({
    queryKey: ['lessons', 'generation', jobId],
    queryFn: () => getLessonGenerationJob(jobId!),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'pending' || status === 'running' ? 3_000 : false;
    },
  });
}
