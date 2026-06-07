import { useCallback, useEffect } from 'react';

import { useBeforeUnload, useBlocker } from 'react-router-dom';

export function useUnsavedProfileGuard(isDirty: boolean) {
  const blocker = useBlocker(isDirty);

  useBeforeUnload(
    useCallback(
      (event) => {
        if (!isDirty) {
          return;
        }
        event.preventDefault();
        event.returnValue = '';
      },
      [isDirty],
    ),
  );

  useEffect(() => {
    if (!isDirty && blocker.state === 'blocked') {
      blocker.reset();
    }
  }, [blocker, isDirty]);

  return blocker;
}
