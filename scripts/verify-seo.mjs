import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  absoluteUrl,
  privateRoutes,
  publicRoutes,
  redirectRoutes,
  siteConfig,
} from "./site-registry.mjs";

const root = resolve(process.cwd());
const sitemap = readFileSync(resolve(root, "public/sitemap.xml"), "utf8");
const robots = readFileSync(resolve(root, "public/robots.txt"), "utf8");
const sitemapUrls = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(
  (match) => match[1],
);
const expectedUrls = publicRoutes.map(absoluteUrl);

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

assert(
  sitemapUrls.length === expectedUrls.length,
  `Sitemap has ${sitemapUrls.length} URLs; registry expects ${expectedUrls.length}`,
);
assert(
  JSON.stringify(sitemapUrls) === JSON.stringify(expectedUrls),
  "Sitemap URLs do not exactly match the public route registry",
);
assert(new Set(sitemapUrls).size === sitemapUrls.length, "Sitemap contains duplicate URLs");
assert(!sitemap.includes("pops.spruked.com"), "Sitemap still contains the legacy origin");
assert(
  robots.includes(`Sitemap: ${absoluteUrl("/sitemap.xml")}`),
  "robots.txt does not point at the production sitemap",
);
assert(!robots.includes("pops.spruked.com"), "robots.txt still contains the legacy origin");

for (const route of privateRoutes) {
  assert(!sitemapUrls.includes(absoluteUrl(route)), `Private route is in sitemap: ${route}`);
}

for (const route of redirectRoutes) {
  assert(!sitemapUrls.includes(absoluteUrl(route.path)), `Redirect route is in sitemap: ${route.path}`);
}

for (const requiredRoute of ["/beta-signup", "/ios", "/noted-counsel"]) {
  assert(publicRoutes.includes(requiredRoute), `Required public route is missing: ${requiredRoute}`);
}

assert(siteConfig.productionOrigin === "https://popsproof.com", "Unexpected production origin");
console.log(
  `SEO verification passed: ${publicRoutes.length} public URLs, ${privateRoutes.length} private routes, ${redirectRoutes.length} redirects.`,
);
