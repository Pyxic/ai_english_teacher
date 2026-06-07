# Learning Plan, Profile Guard, and Report Cards Design

## Goal

Improve the authenticated learning workspace without changing the backend API or learning workflow:

- rename Dashboard to Learning plan;
- move Log out into a profile menu;
- warn users before discarding unsaved profile changes;
- render structured lesson report sections as readable cards.

The lesson report remains read-only. It continues to influence future lesson generation through the existing backend behavior, but it does not gain practice actions or new calls to action.

## Scope

### Included

- Authenticated navigation label and profile-menu changes.
- Profile dirty-state detection and navigation protection.
- Structured presentation of the existing lesson report text.
- Accurate task-completion card derived from lesson detail data.
- Focused frontend tests and normal frontend verification.

### Excluded

- Backend schema, API, prompt, or report-generation changes.
- Separate practice sessions from report recommendations.
- New actions from report cards.
- Vocabulary status editing.
- Dashboard content redesign beyond the navigation label.

## Navigation

The authenticated navigation uses these primary destinations:

- `Learning plan`
- `Vocabulary`

The current user's identity becomes a profile-menu trigger on the right side of the navigation. The trigger shows the user's name or initials and exposes:

- `Profile settings`
- `Log out`

`Profile settings` navigates to the existing `/app/profile` route. `Log out` invokes the existing logout action. Profile is removed as a separate primary navigation item.

The menu should use the existing AlexAI dark visual language and accessible menu semantics. Adding a small shadcn-compatible dropdown primitive is acceptable because no matching primitive currently exists.

## Unsaved Profile Changes

The profile page keeps a snapshot of the last successfully loaded or saved profile form state.

The form is dirty when its current normalized state differs from that snapshot. A successful save replaces the snapshot and clears the dirty state.

When the form is dirty:

- internal React Router navigation is blocked with a custom confirmation dialog;
- closing, refreshing, or leaving the browser tab triggers the browser's native warning;
- choosing `Keep editing` closes the dialog and remains on the profile page;
- choosing `Leave without saving` proceeds to the requested destination;
- saving successfully removes both protections.

The dialog must not appear when the form is unchanged or after a successful save. The comparison uses normalized form values, including trimmed notes, so formatting-only whitespace does not create a false dirty state.

## Lesson Report Cards

The lesson detail page retains the existing header, tasks, vocabulary, and transcript sections.

The report area uses the approved balanced-grid layout:

1. `Summary`
2. `Strengths`
3. `Mistakes to practice`
4. `Completed tasks`
5. `Next step`

`Summary` is a short full-width introduction. The remaining four sections use a responsive 2-by-2 card grid on larger screens and a single column on smaller screens.

The frontend parses these existing report headings:

- `Summary`
- `Strengths`
- `Mistakes to practice`
- `Task completion`
- `Recommended next step`

`Completed tasks` is not taken from generated report prose. It is derived from `detail.tasks` and shows:

- completed count;
- total count;
- individual task completion states.

`Next step` displays the text from `Recommended next step` without a button or interactive action.

If the report does not contain the expected headings, the page shows the original report text in the existing readable fallback block. It must never render misleading empty cards.

## Component Boundaries

### Navigation

`NavBar` owns primary links and delegates profile actions to a focused profile-menu component.

### Profile Guard

A focused hook owns:

- normalized dirty-state comparison;
- React Router blocker state;
- `beforeunload` registration.

The page owns the confirmation dialog because its copy and actions are profile-specific.

### Report Presentation

A pure parser converts report text into optional named sections. A report presentation component renders either structured cards or the raw fallback. Keeping parsing pure makes malformed and alternate report formats easy to test.

## Error and Fallback Behavior

- A failed profile save leaves the form dirty and navigation protection active.
- A malformed or partially structured report falls back to the complete raw report.
- A lesson with no tasks shows `0 of 0 completed` and the existing bounded empty-task message.
- Log out remains available even if profile loading fails because the menu lives in the app shell.

## Testing

Add focused frontend tests for:

- Learning plan label and profile-menu contents.
- Profile dirty-state normalization.
- Blocking internal navigation with unsaved changes.
- Clearing dirty state after save.
- Report parsing with all expected headings.
- Raw report fallback for malformed or partial reports.
- Completed-task card using lesson task data rather than report prose.

Run:

```bash
cd frontend && npm run test
cd frontend && npm run lint
cd frontend && npm run build
```

## Acceptance Criteria

- The primary authenticated navigation says `Learning plan`.
- Profile and Log out are available inside the profile menu.
- A user cannot accidentally leave a changed profile form without a warning.
- A saved or unchanged profile form does not show a warning.
- Structured reports render as the approved balanced card layout.
- Report cards do not introduce new practice actions.
- Unstructured reports remain fully readable.
- No backend contract or learning behavior changes.
