import { useEffect } from 'react';

const appName = 'AI English Teacher';

export function useDocumentTitle(title: string) {
  useEffect(() => {
    const previousTitle = document.title;
    document.title = `${title} | ${appName}`;

    return () => {
      document.title = previousTitle;
    };
  }, [title]);
}
