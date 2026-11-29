---
name: md-to-presentation-html
description: Convert a Markdown document into a self-contained, full-screen executive-purple presentation HTML deck with Space, arrow-key, and click navigation, aligning with the reference template. Use when the user provides a .md file or asks to generate a presentation HTML from Markdown.
---

# Markdown to Presentation HTML Skill

Convert any user-provided Markdown (`.md`) document into a single-file, 100% offline, full-screen HTML slide deck styled after the **Consulting Purple × Minimalist Keynote** design system aligned in `references/Sharing_Session_Slides.html`.

## Reference Template

Before generating a new presentation HTML, read:
- `references/Sharing_Session_Slides.html` (inside this skill directory)

Reuse its CSS design tokens, typography scale, SVG styling conventions, and navigation script so every generated deck is visually and interactively consistent.

## Design & Layout Rules (Mandatory)

### 1. Color System (Monochromatic Executive Purple)
- **Primary Palette**:
  - Electric Purple: `#A100FF` (`--acn-purple`)
  - Dark Purple: `#7500C0` (`--acn-purple-dark`)
  - Deep Plum: `#460073` (`--acn-purple-deep`)
  - Purple Ink: `#2B0047` (`--acn-purple-ink`)
  - Soft Lavender Tint: `#F6F0FF` (`--acn-purple-bg`)
- **Neutrals**:
  - Surface: `#FFFFFF`, Card Canvas: `#F7F7F9`, Hairline Border: `#E4E1EB`
  - Primary Ink: `#1A1A1F`, Secondary Ink: `#5A5A66`
- **Strict Restraint**: Never mix rainbow colors (red/yellow/green/blue) across sibling cards, badges, or kickers. Keep all accents within the purple + neutral hierarchy.

### 2. Full-Screen Stage & Locked Header
- **Full-Screen Edge-to-Edge**: `.slide` is `100vw × 100vh` with zero outer gray margins, rounded outer borders, or shadows.
- **Top Accent Bar**: `4px` purple gradient (`linear-gradient(90deg, #460073 0%, #A100FF 65%, #C06BFF 100%)`).
- **Locked Header Position**: `.slide` MUST use `justify-content: flex-start` with consistent `padding` so the `▸` purple chevron kicker and bold `.slide-title` (with `1px solid #E4E1EB` bottom hairline) stay locked at the exact same Y coordinate across all content slides. Never vertically center `.slide` on content pages.

### 3. Box & Bento Proportions
- **Boxes Hug Content**: Never stretch cards with `flex: 1` into tall empty rectangles. Keep card padding crisp (`22px–28px`) so borders sit cleanly around text.
- **No Webpage Lists**: Prefer PPT/Bento compositions (`.grid-2`, `.grid-3`, `.grid-split`) with Keynote-scale typography (`20px–22px` card headings, `16.5px–17px` body text) over thin full-width horizontal strips.
- **Consistent Sibling Styling**: All cards/labels in the same group (e.g. pain points, case study labels `场景痛点` / `协作模式` / `核心收益`, takeaway pillars) must share identical badge colors and border styles.
- **Structural Accents**:
  - Cards: `8px` radius, `1px solid #E4E1EB` border, `3px` top purple accent (`#460073` or `#A100FF`).
  - Case blocks: `8px` radius, `4px` left `#A100FF` accent.
  - Executive Callout Bars: `#2B0047` dark plum background with `5px` `#A100FF` left border and `#FFFFFF` text (`#E2B8FF` bold highlights).
  - Tables: `#460073` deep plum header with `#FFFFFF` text; inline `<code>` in `#F6F0FF` / `#7500C0`.

### 4. Cover, Diagrams & Closing Slide
- **Cover Slide (`.slide.cover`)**:
  - Include ONLY the actual document title (and optional eyebrow derived from the title). Do NOT invent extra subtitles, category pills, or summary chips.
  - Use clean intentional line breaks so no single character/word wraps onto an orphan line.
  - Pair with subtle purple radial glow and minimalist geometric/terminal SVG art on the right (hidden on narrow screens `< 720px`).
- **Diagrams**: Convert any Mermaid diagrams in the Markdown into self-contained inline `<svg>` diagrams using the same purple + neutral palette (highlight the key architectural component in `#F3E8FF` with `#7C3AED` / `#A100FF` stroke). Never rely on external CDNs.
- **Closing Slide (`.slide.closing`)**:
  - Keep it minimal and centered: 3 purple dots, large heading (e.g., `课程结束` / `Thank You`), short subtitle (`感谢各位`), and a short purple gradient rule.

### 5. Navigation & Output
- **Single Self-Contained HTML**: Output `<DocumentName>_Slides.html` (or user-specified path) in the workspace with all CSS, inline SVGs, and JS embedded.
- **Keyboard Controls**:
  - Next: `Space`, `ArrowRight`, `ArrowDown`, `PageDown`
  - Previous: `ArrowLeft`, `ArrowUp`, `PageUp`, `Shift + Space`
  - Jump: `Home` (slide 1), `End` (last slide)
- **Mouse / Click Controls**:
  - Left half of viewport (`event.clientX < window.innerWidth / 2`): Previous slide
  - Right half of viewport (`event.clientX >= window.innerWidth / 2`): Next slide
  - Ignore non-primary mouse buttons (`event.button !== 0`), clicks inside interactive elements (`a, button, input, textarea, select, summary, [role="button"]`), and active text selections (`window.getSelection().toString().length > 0`).
- **Minimal Chrome**: Include only the `4px` bottom purple progress bar and URL hash sync (`#1`..`#N`). Do NOT render a floating prev/next navigation bar.

## Workflow

1. Read the user's input `.md` file completely.
2. Read `references/Sharing_Session_Slides.html` to align with the exact CSS variables, classes, and JS navigation logic.
3. Map Markdown sections into balanced slides (splitting dense sections/experiments across slides so no slide overflows `100vh`).
4. Generate the self-contained `.html` file in the workspace.
5. Verify in a browser (if browser tools are available): check that titles align across slides, no content overflows or overlaps, and `Space`/arrow-key and left/right-half click navigation work.
