# Design System — CloudSentinel Presentation

Inspired by the Stratum architectural Swiss-technical aesthetic (`https://impeccable.style/gallery/view/12383c9fd1f15e94/`).

## Visual World & Mode

- **Surface:** 16:9 PowerPoint presentation (`13.333" × 7.5"`), English, photo-led with zero source code blocks.
- **Mood:** Swiss-technical / architectural precision — bright paper canvas, hairline framing, generous whitespace, and surgical electric-cobalt emphasis.
- **Physical Scene:** An academic & engineering design review in a sunlit lecture hall — crisp high-contrast dark slate ink on cool alabaster paper, anchored by one full-bleed cobalt statement slide.

## Color Palette

| Token | Hex | Role |
|---|---|---|
| `PAPER` | `#F7F8FA` | Primary slide canvas |
| `WHITE` | `#FFFFFF` | Elevated content & photo framing surfaces |
| `INK` | `#18242F` | Primary headlines and body ink |
| `MUTED` | `#596573` | Captions, metadata, subtitles |
| `COBALT` | `#315EE7` | Primary accent, focal headline word, key connectors, statement slide ground |
| `COBALT_DARK` | `#2447B1` | Deep cobalt emphasis |
| `COBALT_SOFT` | `#EAF0FF` | Active region tint & soft callout surface |
| `COBALT_ICE` | `#A5B9F6` | Secondary text & connector lines on cobalt ground |
| `LINE` | `#DCE1E7` | Primary 1pt structural grid hairlines |
| `LINE_STRONG` | `#CCD5E2` | Framed container outlines |
| `REG_MARK` | `#9AACC6` | Corner `+` architectural registration ticks |
| `GREEN` | `#287450` | Passing test / healthy status indicator |
| `CRIMSON` | `#C23B4B` | Sev-1 incident / bottleneck / poison pill indicator |

## Typography

- **Display:** `Bahnschrift SemiBold` / `Bahnschrift` (DIN-inspired geometric grotesque), tight tracking, clear hierarchy (`44–54pt` hero, `26–30pt` slide titles, `14–16pt` card headings).
- **Body / UI:** `Segoe UI` (`11.5–14pt`), calm cool-slate contrast (`>= 4.5:1`).
- **Technical Metadata:** `Consolas` (`9–10.5pt`) strictly for micro-labels, units, slide index (`01 / 10`), and chart axes — never as decoration or code blocks.

## Architectural Rules

1. **Continuous Hairline Framing:** Every slide uses a consistent outer frame (`0.55"` inset) with `0.75pt` `#DCE1E7` rules and `+` registration ticks at frame intersections.
2. **Photo-First Explanation:** Every technical mechanism is explained through bespoke studio/editorial photography framed cleanly inside `1pt` `#DCE1E7` hairlines with zero heavy drop shadows, zero gradients, and zero rounded neon cards.
3. **No Category Slop:** Zero eyebrows/kickers above headings, zero side-accent stripes on boxes, zero emoji icons, zero source code blocks.
