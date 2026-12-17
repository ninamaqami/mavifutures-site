# Mavi Futures website

The website for Mavi Futures, the practice of Nina Qaiem Maqami. Astro, hosted on Netlify. Every page is built once at deploy; a push to GitHub rebuilds the site.

## Where the content lives

| On the site | File |
|---|---|
| The advisory list on the home page | `src/data/services.mjs` |
| Work and tools | `src/data/work.mjs`, `src/data/tools.mjs` |
| Field notes (`/notes`) | One Markdown file per note in `src/notes/` |
| Name, contact and booking links | `src/site.config.mjs` |
| Page copy | `src/pages/` |

## Field notes

To publish a note, copy `src/notes/_template.md`, rename the copy (the file name becomes the address: `my-note.md` shows at `/notes/my-note`), fill in the title, date and summary at the top, write the note in Markdown below, and push. Files starting with `_` are ignored. Raw HTML in a note is dropped (`src/lib/markdown.mjs`). `/blog` redirects to `/notes`.

## Run it

```bash
npm install
```

```bash
npm run dev
```

No keys or environment variables are needed.

## Design

The site follows the Mavi Futures design system: the Pearl theme, Inter Tight, one accent and three containers (pill, circle, soft answer area). `src/styles/tokens.css` carries its token names and values, and the `mf-` classes in `src/styles/global.css` match its components.

The delta appears in five forms and no others:

| Form | In this repo |
|---|---|
| Field | `src/components/Field.astro`, drawn by `src/scripts/delta.js` from `public/delta/points.bin` |
| Lens | `src/components/Lens.astro` with the images in `public/lens/`. Each place and tool keeps one lens, set in `src/data/`, drawn from real rivers in its country (`art/lenses.json`) |
| Strand | `src/components/Strand.astro` with the path in `src/data/strand.mjs` |
| Pulse | The moving light on a strand and the underline on `.mf-link` |
| Node | `.mf-node`, used for the current page and a tool's status |

`art/` holds the source drawing, the scripts that turned it into the point data and the strand, and the script that draws the lenses from OpenStreetMap river data. It also holds `og.html`, the source of the sharing image every page uses (`public/og.jpg`).

## Not built yet

- A privacy policy page.
- A menu for phones. The nav pill hides its links below 640px; they stay in the footer.
