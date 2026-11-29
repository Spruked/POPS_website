import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { publicRoutes, privateRoutes, redirectRoutes, siteConfig, sitePages } from './site-registry.mjs';

const rows = JSON.parse(readFileSync('docs/launch/after-pages.json', 'utf8'));
const clean = (value) => String(value).replaceAll('|', '\\|').replaceAll('\n', ' ');
const origin = siteConfig.productionOrigin.replace(/\/$/, '');
const publicDefinitions = sitePages.filter((page) => (page.kind || 'page') === 'page' && page.indexable);
const privateDefinitions = sitePages.filter((page) => (page.kind || 'page') === 'page' && !page.indexable);

const sitemapDoc = [
  '# Website sitemap', '',
  `Canonical base: ${origin}. Local preview uses http://localhost:5173. Production deployment is not changed by this script.`, '',
  '| Public route | Purpose |', '|---|---|',
  ...publicDefinitions.map((page) => `| ${page.path} | ${page.intent} |`),
  '| /lexicon/:slug | Educational Lexicon term pages |', '',
  `Private/noindex: ${privateDefinitions.map((page) => page.path).join(', ')}.`, '',
  `Aliases: ${redirectRoutes.map((page) => `${page.path} → ${page.redirectTo}`).join('; ')}.`, '',
  'Beta signup policy: /beta-signup is indexable because it is a public campaign landing page for the limited twenty-person Android testing offer; it accepts interest only and does not grant access automatically.', '',
  'Machine sitemap: public/sitemap.xml. Regenerate with npm run sitemap.', '',
].join('\n');

const report = [
  '# Commercial launch implementation report', '',
  `Updated November 28, 2026. Canonical production origin: ${origin}.`, '',
  'This report is generated from the current route registry and browser-validation artifacts. It distinguishes local verification from live production behavior.', '',
  '## Pages, word counts, metadata and search intent', '',
  '| Route | Before | After | Search intent | Title | Description |', '|---|---:|---:|---|---|---|',
  ...rows.map((row) => `| ${row.path} | ${row.beforeWords} | ${row.words} | ${clean(row.intent)} | ${clean(row.title)} | ${clean(row.description)} |`), '',
  '## Sitemap, indexing and structured data', '',
  `${publicRoutes.length} canonical public URLs are generated from the shared registry, including dynamic Lexicon routes. ${privateRoutes.length} private/noindex route definitions and ${redirectRoutes.length} redirect aliases remain outside the sitemap.`, '',
  'PageSeo supplies canonical, Open Graph, Twitter/X, robots, breadcrumb, and JSON-LD metadata. The production host must serve prerendered public artifacts and return a real 404 for unknown paths; client-side noindex is not a substitute for host-level 404 behavior.', '',
  '## Verification artifacts', '',
  '- `public/sitemap.xml` and `public/robots.txt` are generated from the shared route and domain authority.',
  '- `npm run build:crawl` verifies public and private route prerendering without customer records.',
  '- Browser, customer, ORB, and import checks are recorded separately and must be rerun after dependency installation.', '',
  '## Outstanding external work', '',
  '- Configure permanent legacy-domain redirects at the production host, preserving paths and query strings.',
  '- Confirm Cloudflare, Search Console, analytics, and deployment settings outside this repository.',
  '- Confirm the actual production host serves route-specific prerendered artifacts and returns 404 for unknown routes.', '',
].join('\n');

mkdirSync('docs/launch', { recursive: true });
writeFileSync('docs/launch/SITEMAP.md', `${sitemapDoc.trimEnd()}\n`);
writeFileSync('docs/launch/IMPLEMENTATION_REPORT.md', `${report.trimEnd()}\n`);
console.log(`Updated launch report and sitemap documentation for ${publicRoutes.length} public URLs.`);
