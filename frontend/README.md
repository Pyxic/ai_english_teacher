# Frontend UI Conventions

This frontend uses `shadcn/ui` as the default component system.

## Rules

- Use `shadcn/ui` components and patterns for all new UI work.
- Prefer extending existing primitives in `src/components/ui` over introducing new handcrafted base components.
- Keep Tailwind utility styling aligned with the `components.json` shadcn configuration.
- If a component is missing, add the corresponding `shadcn/ui` primitive first and then build feature UI on top of it.

## Current setup

- Vite + React + TypeScript
- Tailwind CSS
- `shadcn/ui` configuration in `components.json`
- Shared shadcn-compatible utility: `src/lib/utils.ts`

## Available base primitives

- Existing: `Button`, `Card`, `Input`, `Label`, `Badge`, `Alert`, `Separator`, `Skeleton`
- Future-ready: `Textarea`, `Table`, `Tabs`, `Dialog`

These primitives live in `src/components/ui` and should be preferred as the base layer for new screens and features.

## MCP workflow

When working with component additions or refactors, use the shadcn MCP server first to:

1. inspect registry items
2. get usage examples
3. derive the add command or canonical implementation pattern

This project is intentionally `shadcn/ui`-first.
