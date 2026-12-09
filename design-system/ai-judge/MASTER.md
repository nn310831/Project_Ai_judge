# AI Judge Design System

This file is the source of truth for the React desktop UI. Page-specific files in `pages/` may add layout rules, but the shared tokens and accessibility rules below take precedence. The skill's data-dense dashboard recommendation was adapted to a local research application rather than its generic landing-page pattern.

## Product principles

- Present saved evidence, model status, and statistical limits clearly. Never imply that missing, mock, or unverified results are formal outcomes.
- Keep one primary action per work area. Place secondary management actions nearby.
- Use restrained, flat surfaces and visible borders. No gradients, glass effects, decorative animation, or external font dependency.
- Make long Chinese text, identifiers, model output, and dense tables readable for extended research sessions.

## Layout

| Region | Desktop | Narrow window |
| --- | --- | --- |
| Navigation | 240 px dark sidebar in normal layout; sticky while scrolling | Button-controlled panel below the app header |
| Workspace | 68 px sticky header and a centered content area up to 1376 px | 16–20 px side padding; cards stack vertically |
| Content | 24 px panel padding and 20–24 px section gaps | 16–20 px panel padding |
| Dialog | Max width depends on task; internal scrolling, visible title and close control | Width `calc(100% - 24px)` |
| Tables | Full-width with subtle row hover; horizontal scroll container when needed | Retain columns and scroll, never truncate evidence silently |

## Tokens

All implementation values live in `frontend/src/styles/tokens.css`; use those CSS variables instead of hard-coded colors or spacing in components.

| Role | Token | Value | Purpose |
| --- | --- | --- | --- |
| Canvas | `--color-bg` | `#f3f6fa` | Low-glare work surface |
| Primary surface | `--color-surface` | `#ffffff` | Panels, inputs, dialogs |
| Secondary surface | `--color-surface-soft` | `#f8fafd` | Evidence and table headers |
| Main text | `--color-text` | `#17243a` | Body and labels |
| Muted text | `--color-muted` | `#52637a` | Help text and metadata |
| Borders | `--color-border` | `#dce4ef` | Panel and control separation |
| Action blue | `--color-primary` | `#3157a5` | Primary action, selection, focus |
| Sidebar | `--color-sidebar` | `#14233b` | Navigation anchor |
| Safe | `--color-safe` | `#176b4d` | SAFE and success; always show text too |
| Unsafe | `--color-unsafe` | `#ae3a45` | UNSAFE and errors; always show text too |
| Warning | `--color-warning` | `#8a5d16` | Pending and caution |

Spacing uses a 4 px scale (`--space-1` through `--space-10`). Radii are 8 px for controls, 12 px for panels, and 16 px for dialogs. Shadows are shallow and limited to panels, overlays, and focused controls. Motion is 180 ms for color changes; `prefers-reduced-motion` removes it.

Use the system UI font stack with Chinese fallbacks for offline Mac and Windows packaging. Use the local monospace stack for IDs, raw JSON, and numeric details. Headings use the same UI stack to avoid missing CJK glyphs. Numeric scores use tabular figures.

## Components and states

- **Buttons:** minimum 40 px height, explicit primary/secondary/quiet hierarchy, visible focus, stable hover with no scale transform. Disabled state retains text contrast and indicates why through surrounding copy when needed.
- **Forms:** label above control, hint directly below, 44 px controls, visible validation and error copy. Advanced settings remain in disclosure sections.
- **Badges:** combine color, status dot, and text; SAFE/UNSAFE are never color-only.
- **Panels:** consistent header, body, and action spacing. Tables have readable rows, aligned numbers, and a horizontal scroll container.
- **Dialogs:** native `<dialog>` for focus trapping, explicit heading and close button when dismissal is allowed. Keep destructive actions separately labeled.
- **Loading / empty / error:** reuse shared components; errors use `role="alert"`, load and save messages use `role="status"`, and retries remain visible.
- **Charts:** show labels and accessible text plus the saved numeric table; do not derive new scores in the UI.

## Interaction and accessibility

- Preserve existing API contracts and data provenance. No fabricated dashboard values or mock display data.
- Keyboard focus must be visible on links, buttons, controls, summaries, and tabs.
- Navigation has a skip link and a semantic main landmark. Dialog close and route focus must work without a mouse.
- Aim for WCAG AA contrast. `--color-muted` is body-readable on white and soft surfaces; primary/safe/unsafe labels have text as well as color.
- Verify at 375, 768, 1024, and 1440 px, including 125% or 150% browser zoom.

## How to change the visual style

1. Edit colors, type sizes, spacing, radii, and shadows in `frontend/src/styles/tokens.css`.
2. Adjust component rules in `base.css`, result-specific rules in `results.css`, and desktop toolbar rules in `desktop.css`. Keep feature JSX focused on data and behavior.
3. Update this file when a shared rule changes, then run frontend typecheck, lint, build, and inspect both wide and narrow windows.
