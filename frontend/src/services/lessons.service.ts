import { apiClient } from '@/services/api/client';
import type {
  LessonActiveTimingDto,
  LessonCompletionDto,
  LessonDetailDto,
  LessonGenerationJobDto,
  LessonQueueDto,
  LessonVoiceSessionDto,
} from '@/types/lessons';

export async function getLessonQueue() {
  const response = await apiClient.get<LessonQueueDto>('/lessons/queue');
  return response.data;
}

export async function startLessonGeneration() {
  const response = await apiClient.post<LessonGenerationJobDto>('/lessons/generation');
  return response.data;
}

export async function getLessonGenerationJob(jobId: number) {
  const response = await apiClient.get<LessonGenerationJobDto>(`/lessons/generation/${jobId}`);
  return response.data;
}

export async function getLessonDetail(lessonId: number) {
  const response = await apiClient.get<LessonDetailDto>(`/lessons/${lessonId}`);
  return response.data;
}

export async function createLessonVoiceSession(lessonId: number) {
  const response = await apiClient.post<LessonVoiceSessionDto>(`/lessons/${lessonId}/voice-session`);
  return response.data;
}

export async function heartbeatLessonActiveTimer(lessonId: number) {
  const response = await apiClient.post<LessonActiveTimingDto>(`/lessons/${lessonId}/active-timer/heartbeat`);
  return response.data;
}

export async function pauseLessonActiveTimer(lessonId: number) {
  const response = await apiClient.post<LessonActiveTimingDto>(`/lessons/${lessonId}/active-timer/pause`);
  return response.data;
}

export async function completeLesson(lessonId: number) {
  const response = await apiClient.post<LessonCompletionDto>(`/lessons/${lessonId}/completion`);
  return response.data;
}

export async function getLessonReport(lessonId: number) {
  const response = await apiClient.get<LessonCompletionDto>(`/lessons/${lessonId}/report`);
  return response.data;
}
