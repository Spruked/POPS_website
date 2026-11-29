import { readFileSync } from 'node:fs';

const readJson = (path) => JSON.parse(readFileSync(path, 'utf8'));

export const siteConfig = readJson('site.config.json');
export const sitePages = readJson('src/data/sitePages.json');
export const lexicon = readJson('src/data/popslexicon.json');

const slugForTerm = (term) => term.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export const lexiconRoutes = lexicon.terms.map((term) => `/lexicon/${slugForTerm(term.term)}`);
export const pageRoutes = sitePages.filter((page) => (page.kind || 'page') === 'page').map((page) => page.path);
export const redirectRoutes = sitePages.filter((page) => page.kind === 'redirect');
export const publicRoutes = [...new Set([
  ...sitePages.filter((page) => (page.kind || 'page') === 'page' && page.indexable).map((page) => page.path),
  ...lexiconRoutes,
])];
export const privateRoutes = [...new Set(
  sitePages.filter((page) => (page.kind || 'page') === 'page' && !page.indexable).map((page) => page.path),
)];

export function absoluteUrl(path = '/') {
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${siteConfig.productionOrigin.replace(/\/$/, '')}${normalized}`;
}
