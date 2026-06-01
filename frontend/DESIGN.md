```yaml
---
name: AlexAI
colors:
  primary: "#4E45E4"
  primary-dim: "rgba(78,69,228,0.14)"
  success: "#10B981"
  success-dim: "rgba(16,185,129,0.14)"
  warning: "#F59E0B"
  warning-dim: "rgba(245,158,11,0.14)"
  error: "#EF4444"
  error-dim: "rgba(239,68,68,0.14)"
  bg: "#0C1424"
  surface: "#111C30"
  card: "#1A2640"
  card-2: "#1E2D44"
  border: "#2A3A58"
  text-primary: "#ECF0FA"
  text-secondary: "#8DA0C4"
  text-muted: "#4F6080"
typography:
  hero:
    fontFamily: Inter
    fontSize: 56px
    fontWeight: 700
  h1:
    fontFamily: Inter
    fontSize: 38px
    fontWeight: 700
  h2:
    fontFamily: Inter
    fontSize: 22px
    fontWeight: 600
  body-lg:
    fontFamily: Inter
    fontSize: 17px
    fontWeight: 400
  body:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: 400
  label:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: 500
  micro:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: 500
rounded:
  sm: 6px
  md: 10px
  lg: 14px
  xl: 20px
  full: 9999px
spacing:
  1: 4px
  2: 8px
  3: 12px
  4: 16px
  6: 24px
  8: 32px
  12: 48px
  20: 80px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.md}"
    padding: "9px 22px"
    fontSize: "{typography.body.fontSize}"
    fontWeight: "600"
  button-primary-hover:
    backgroundColor: "#3D35CC"
    textColor: "{colors.text-primary}"
  button-ghost:
    backgroundColor: "{colors.primary-dim}"
    textColor: "{colors.text-primary}"
    border: "0.5px solid rgba(78,69,228,0.3)"
    rounded: "{rounded.md}"
    padding: "9px 22px"
  card:
    backgroundColor: "{colors.card}"
    border: "0.5px solid {colors.border}"
    rounded: "{rounded.lg}"
    padding: "{spacing.6}"
  input:
    backgroundColor: "{colors.card-2}"
    border: "0.5px solid {colors.border}"
    borderFocus: "1px solid {colors.primary}"
    rounded: "{rounded.md}"
    padding: "0 16px"
    height: "50px"
    textColor: "{colors.text-primary}"
    placeholderColor: "{colors.text-muted}"
  badge-primary:
    backgroundColor: "{colors.primary-dim}"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: "3px 10px"
    fontSize: "{typography.micro.fontSize}"
    fontWeight: "600"
  badge-success:
    backgroundColor: "{colors.success-dim}"
    textColor: "{colors.success}"
    rounded: "{rounded.sm}"
    padding: "3px 10px"
  progress-bar:
    trackColor: "{colors.card-2}"
    fillColor: "{colors.primary}"
    height: "5px"
    rounded: "3px"
  bubble-agent:
    backgroundColor: "{colors.card-2}"
    rounded: "3px 10px 10px 10px"
    padding: "9px 12px"
  bubble-user:
    backgroundColor: "{colors.primary-dim}"
    border: "0.5px solid rgba(78,69,228,0.2)"
    rounded: "10px 3px 10px 10px"
    padding: "9px 12px"
  bubble-correction:
    backgroundColor: "{colors.success-dim}"
    border: "0.5px solid rgba(16,185,129,0.25)"
    rounded: "3px 10px 10px 10px"
    padding: "9px 12px"
---
```

## Overview

AlexAI is a real-time AI English tutor. The visual language is **dark, focused, and technical** — built for extended learning sessions where the learner needs to concentrate on speech, not the interface. The product should feel like a professional tool: trustworthy, calm, and precise — not gamified or playful.

Primary emotional response: *confidence*. The student should feel safe to make mistakes and focus on speaking.

The UI is dark-first only. No light mode in MVP.

## Colors

The palette uses a deep navy base with a single indigo primary and three semantic colours. Every colour serves a specific function — none are decorative.

- **Primary (`#4E45E4`):** Used exclusively for the main CTA, active states, and interactive highlights. One primary action per viewport.
- **Success (`#10B981`):** Grammar corrections, completed tasks, correct answers, progress fills. Conveys positive reinforcement.
- **Warning (`#F59E0B`):** Stars in testimonials, cautionary UI states. Never overused.
- **Error (`#EF4444`):** Wrong text in grammar corrections, form validation errors only.
- **Background (`#0C1424`):** Page-level base. Never used as a card or panel background.
- **Surface (`#111C30`):** Sidebar, navbar, persistent panels.
- **Card (`#1A2640`) / Card-2 (`#1E2D44`):** Layered depth through tonal steps — no shadows.
- **Border (`#2A3A58`):** Consistent 0.5px stroke on all cards and dividers.
- **Text:** Three stops — primary (`#ECF0FA`) for content, secondary (`#8DA0C4`) for descriptions, muted (`#4F6080`) for placeholders and footer.

WCAG compliance: primary text on card background achieves contrast ratio > 7:1 (AAA). All interactive labels on coloured backgrounds use the semantic `-dim` background with the base colour as text.

## Typography

Single typeface: **Inter** (Google Fonts). No decorative fonts.

Line height: `1.2` for headings · `1.65–1.7` for body. Letter-spacing: `0.05em` on ALL-CAPS labels only. Minimum size: `11px`.

Hierarchy is conveyed by size and weight only — never by colour alone. Descriptions use `{colors.text-secondary}`, not a lighter version of the heading colour.

## Spacing & Layout

**Base unit: 4px.** All spacing values are multiples of 4. The 8px step (`{spacing.2}`) is the default gap between related elements.

Page margins: `120px` horizontal at 1440px desktop · `80px` at 1280px · `40px` on tablet.

**Content width caps:**

- Full-width: 1440px
- Content columns: 1200px
- Centered text / CTAs: 720px
- Narrow forms: 480px

Grids use `18–24px` gaps between cards. The app shell uses a fixed left sidebar (220px) + fluid main area.

## Elevation & Depth

No drop shadows in MVP. Depth is communicated exclusively through **tonal layers** — each surface level uses a progressively lighter navy step: `bg` → `surface` → `card` → `card-2`.

Borders (`0.5px solid {colors.border}`) define card edges. Focus rings use `2px solid {colors.primary}` — the only exception to the 0.5px rule.

Active or selected elements use a `3px left border` accent in the relevant semantic colour (`primary`, `success`, or `warning`) with no border-radius on that side.

## Shapes

Architectural and intentional — not soft. Corner radius increases with component size.

- Badges, tags: `{rounded.sm}` (6px)
- Buttons, inputs, small cards: `{rounded.md}` (10px)
- Cards, panels, modals: `{rounded.lg}` (14px)
- CTA banners, large feature blocks: `{rounded.xl}` (20px)
- Pills, avatars: `{rounded.full}`

No rounded corners on single-sided border accents.

## Motion

Animations are functional — they communicate state, never decorate.

| Element | Duration | Easing |
| --- | --- | --- |
| Button hover background | 120ms | ease |
| Page transition | 200ms | ease-in-out |
| Modal open | 180ms | ease-out |
| Toast slide-in | 240ms | ease-out |
| Waveform bars (loop) | 60ms | sine |
| Mic pulse ring (loop) | 1200ms | ease-in-out |

No entrance animations on content load. No parallax.

## Components

All component tokens reference values defined in the YAML frontmatter using `{path}` syntax. Variants (hover, focus, active, disabled) are defined as sibling keys.

**States required for every interactive component:**

| State | Visual |
| --- | --- |
| Default | Per token definition |
| Hover | `+6% lightness` on background, or `{colors.card-2}` |
| Focus | `2px ring {colors.primary}`, never remove outline |
| Active | `scale(0.97)`  • `opacity: 0.85` |
| Disabled | `opacity: 0.4`, `cursor: not-allowed` |
| Loading | Spinner at `{colors.primary}` or skeleton shimmer |
| Error | `{colors.error}` border + error text below field |

**Lesson-specific component states:**

| Agent status | Dot colour | Behaviour |
| --- | --- | --- |
| Speaking | `{colors.success}` | Animated pulse 1200ms |
| Listening | `{colors.warning}` | Static |
| Thinking | `{colors.border}` | Static |

Transcript bubble alignment: agent bubbles left-aligned, user bubbles right-aligned. Grammar correction bubbles always left-aligned with `{colors.success}` label.