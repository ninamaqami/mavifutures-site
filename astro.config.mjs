import { defineConfig } from 'astro/config';
import netlify from '@astrojs/netlify';
import { SITE } from './src/site.config.mjs';

// Every page is built once at deploy.
export default defineConfig({
  site: SITE.canonicalOrigin,
  adapter: netlify(),
  redirects: {
    '/blog': '/notes',
    '/faq': '/',
  },
});
