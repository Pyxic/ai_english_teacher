import { describe, expect, it } from 'vitest';

import { lessonDetailQueryKey } from '@/hooks/useLessonGeneration';

describe('lesson detail query key', () => {
  it('builds a stable query key for one lesson', () => {
    expect(lessonDetailQueryKey(42)).toEqual(['lessons', 'detail', 42]);
  });
});
