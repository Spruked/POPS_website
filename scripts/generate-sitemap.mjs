import { writeFileSync } from 'node:fs';
import { absoluteUrl, publicRoutes, siteConfig } from './site-registry.mjs';

const urls = publicRoutes.map(absoluteUrl);
const sitemap = [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
  ...urls.map((url) => `  <url><loc>${url}</loc></url>`),
  '</urlset>',
  '',
].join('\n');
writeFileSync('public/sitemap.xml', sitemap);
writeFileSync('public/robots.txt', [
  'User-agent: *',
  'Allow: /',
  'Disallow: /api/',
  '',
  '# Private pages use noindex metadata and are excluded from the sitemap.',
  '# They remain crawlable so crawlers can see noindex; robots.txt is not access control.',
  `Sitemap: ${siteConfig.productionOrigin.replace(/\/$/, '')}/sitemap.xml`,
  '',
].join('\n'));
console.log(`Sitemap generated: ${urls.length} public URLs; customer, transactional, and redirect routes excluded.`);
