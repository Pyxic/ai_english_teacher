export type LessonGenerationJobStatus = 'pending' | 'running' | 'succeeded' | 'failed';

export type LessonGenerationJobTrigger = 'manual' | 'onboarding' | 'auto_buffer';

export type LessonStatus = 'new' | 'in_progress' | 'finished' | 'analyzed' | 'archived';

export type LessonTaskType = 'speaking_warmup' | 'grammar_drill' | 'vocabulary' | 'free_talk';

export type UserVocabularyStatus = 'new' | 'learning' | 'known' | 'forgotten';

export interface LessonGenerationJobDto {
  id: number;
  status: LessonGenerationJobStatus;
  trigger: LessonGenerationJobTrigger;
  requested_lessons_count: number;
  saved_lesson_ids?: number[] | null;
  error_code?: string | null;
  error_message?: string | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface LessonQueueItemDto {
  id: number;
  topic: string;
  grammar_focus: string;
  duration: number;
  status: LessonStatus;
  task_count: number;
  vocabulary_count: number;
  created_at: string;
}

export interface LessonQueueDto {
  lessons: LessonQueueItemDto[];
  generation_job?: LessonGenerationJobDto | null;
}

export interface LessonVoiceSessionDto {
  server_url: string;
  participant_token: string;
  room_name: string;
  participant_identity: string;
  participant_name: string;
  agent_name: string;
}

export interface LessonActiveTimingDto {
  active_duration_seconds: number;
  active_elapsed_seconds: number;
  active_started_at?: string | null;
  active_last_seen_at?: string | null;
}

export interface LessonCompletionDto {
  lesson_id: number;
  status: LessonStatus;
  report?: string | null;
  finished_at?: string | null;
  active_duration_seconds: number;
  active_elapsed_seconds: number;
  active_started_at?: string | null;
  active_last_seen_at?: string | null;
}

export interface LessonTaskDto {
  id: number;
  order: number;
  task_type: LessonTaskType;
  title: string;
  description?: string | null;
  duration: number;
  completed: boolean;
}

export interface LessonVocabularyDto {
  id: number;
  word: string;
  lemma?: string | null;
  translation: string;
  cefr_level?: string | null;
  topic_tags?: string[] | null;
  examples?: string[] | null;
  user_status?: UserVocabularyStatus | null;
}

export interface LessonMessageDto {
  id: number;
  role: string;
  content: string;
  sequence: number;
  transcript_confidence?: number | null;
  source_created_at?: string | null;
}

export interface LessonDetailDto {
  id: number;
  topic: string;
  grammar_focus: string;
  duration: number;
  status: LessonStatus;
  started_at?: string | null;
  finished_at?: string | null;
  active_duration_seconds: number;
  active_elapsed_seconds: number;
  active_started_at?: string | null;
  active_last_seen_at?: string | null;
  report?: string | null;
  tasks: LessonTaskDto[];
  vocabulary: LessonVocabularyDto[];
  messages: LessonMessageDto[];
}
