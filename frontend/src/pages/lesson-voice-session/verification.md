# Lesson Voice Session Manual Checks

- Dashboard first available lesson action opens `/app/lessons/:lessonId/live`.
- The lesson voice page requests credentials from `POST /lessons/:lessonId/voice-session`.
- The page starts through LiveKit `useSession` and `TokenSource.custom`, not manual `Room.connect`.
- Token fetch, microphone permission, and disconnect failures render bounded error states.
