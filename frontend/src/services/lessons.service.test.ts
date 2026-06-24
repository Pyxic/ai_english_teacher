import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from '@/services/api/client';
import {
  completeLesson,
  createLessonVoiceSession,
  getLessonDetail,
  getLessonReport,
  heartbeatLessonActiveTimer,
  pauseLessonActiveTimer,
} from '@/services/lessons.service';
import type { LessonActiveTimingDto, LessonCompletionDto, LessonDetailDto, LessonVoiceSessionDto } from '@/types/lessons';

vi.mock('@/services/api/client', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe('createLessonVoiceSession', () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it('fetches lesson-scoped LiveKit credentials through the authenticated API client', async () => {
    const session: LessonVoiceSessionDto = {
      server_url: 'wss://livekit.example.test',
      participant_token: 'token',
      room_name: 'lesson-room',
      participant_identity: 'user-1',
      participant_name: 'Voice Student',
      agent_name: 'english-teacher',
    };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: session });

    await expect(createLessonVoiceSession(42)).resolves.toEqual(session);
    expect(apiClient.post).toHaveBeenCalledWith('/lessons/42/voice-session');
  });

  it('completes a lesson through the authenticated API client', async () => {
    const completion: LessonCompletionDto = {
      lesson_id: 42,
      status: 'finished',
      report: null,
      finished_at: '2026-05-27T10:00:00',
      active_duration_seconds: 125,
      active_elapsed_seconds: 125,
      active_started_at: null,
      active_last_seen_at: '2026-05-27T10:00:00',
    };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: completion });

    await expect(completeLesson(42)).resolves.toEqual(completion);
    expect(apiClient.post).toHaveBeenCalledWith('/lessons/42/completion');
  });

  it('fetches lesson report state through the authenticated API client', async () => {
    const completion: LessonCompletionDto = {
      lesson_id: 42,
      status: 'analyzed',
      report: 'Strong speaking practice.',
      finished_at: '2026-05-27T10:00:00',
      active_duration_seconds: 125,
      active_elapsed_seconds: 125,
      active_started_at: null,
      active_last_seen_at: '2026-05-27T10:00:00',
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: completion });

    await expect(getLessonReport(42)).resolves.toEqual(completion);
    expect(apiClient.get).toHaveBeenCalledWith('/lessons/42/report');
  });

  it('fetches lesson detail through the authenticated API client', async () => {
    const detail: LessonDetailDto = {
      id: 42,
      topic: 'Travel stories',
      grammar_focus: 'present perfect',
      duration: 1800,
      status: 'analyzed',
      started_at: '2026-05-27T10:00:00',
      finished_at: '2026-05-27T10:30:00',
      active_duration_seconds: 125,
      active_elapsed_seconds: 125,
      active_started_at: null,
      active_last_seen_at: '2026-05-27T10:00:00',
      report: 'Good practice.',
      tasks: [
        {
          id: 1,
          order: 0,
          task_type: 'speaking_warmup',
          title: 'Warm up',
          description: 'Talk about travel.',
          duration: 300,
          completed: true,
        },
      ],
      vocabulary: [
        {
          id: 2,
          word: 'itinerary',
          lemma: 'itinerary',
          translation: 'маршрут',
          cefr_level: 'b1',
          topic_tags: ['travel'],
          examples: ['We planned a flexible itinerary.'],
          user_status: 'learning',
        },
      ],
      messages: [
        {
          id: 3,
          role: 'user',
          content: 'I went to Lviv.',
          sequence: 0,
          transcript_confidence: 0.9,
          source_created_at: '2026-05-27T10:01:00',
        },
      ],
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: detail });

    await expect(getLessonDetail(42)).resolves.toEqual(detail);
    expect(apiClient.get).toHaveBeenCalledWith('/lessons/42');
  });

  it('sends active timer heartbeat through the authenticated API client', async () => {
    const timing: LessonActiveTimingDto = {
      active_duration_seconds: 30,
      active_elapsed_seconds: 45,
      active_started_at: '2026-06-24T12:00:00',
      active_last_seen_at: '2026-06-24T12:00:15',
    };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: timing });

    await expect(heartbeatLessonActiveTimer(42)).resolves.toEqual(timing);
    expect(apiClient.post).toHaveBeenCalledWith('/lessons/42/active-timer/heartbeat');
  });

  it('pauses active timer through the authenticated API client', async () => {
    const timing: LessonActiveTimingDto = {
      active_duration_seconds: 155,
      active_elapsed_seconds: 155,
      active_started_at: null,
      active_last_seen_at: '2026-06-24T12:02:05',
    };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: timing });

    await expect(pauseLessonActiveTimer(42)).resolves.toEqual(timing);
    expect(apiClient.post).toHaveBeenCalledWith('/lessons/42/active-timer/pause');
  });
});
