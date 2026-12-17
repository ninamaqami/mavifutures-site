// Field notes are Markdown files in src/notes/. Each file is one note; its file name
// (without .md) becomes its address, e.g. src/notes/hazelnut-desk-case.md -> /notes/hazelnut-desk-case.
// Files whose name starts with an underscore are ignored, so _template.md never shows.
//
// Each file starts with a short header between two lines of three dashes:
//   ---
//   title: The note's title
//   date: 2026-12-17
//   summary: One line shown in the list of notes
//   ---
// and the note itself, in Markdown, below it.

const files = import.meta.glob('../notes/*.md', { query: '?raw', import: 'default', eager: true });

function parse(path, raw) {
  const slug = path.split('/').pop().replace(/\.md$/, '');
  const match = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  const meta = {};
  if (match) {
    for (const line of match[1].split('\n')) {
      const i = line.indexOf(':');
      if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).trim().replace(/^["']|["']$/g, '');
    }
  }
  return {
    slug,
    title: meta.title || slug,
    date: meta.date || '',
    summary: meta.summary || '',
    content: match ? match[2] : raw,
  };
}

/** All notes, newest first. */
export function getNotes() {
  return Object.entries(files)
    .filter(([path]) => !path.split('/').pop().startsWith('_'))
    .map(([path, raw]) => parse(path, raw))
    .sort((a, b) => (b.date || '').localeCompare(a.date || ''));
}

export function formatMonth(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });
}
