// Markdown to HTML for field notes. Raw HTML is dropped and a link may only go to a web address, an email address or a page on this site.

import { Marked } from 'marked';

const SAFE_LINK = /^(https?:|mailto:|\/|#)/i;

const marked = new Marked({
  renderer: {
    html: () => '',
  },
  walkTokens(token) {
    if ((token.type === 'link' || token.type === 'image') && !SAFE_LINK.test(token.href ?? '')) token.href = '#';
  },
});

export const renderMarkdown = (text) => marked.parse(text ?? '');
