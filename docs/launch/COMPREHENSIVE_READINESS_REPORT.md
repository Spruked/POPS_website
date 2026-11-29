# POPS comprehensive production-readiness report

Reviewed November 28, 2026 for the current Git checkout of `Spruked/POPS_website`.

## Executive summary

The repository now has one canonical production origin, `https://popsproof.com`, with route metadata, sitemap generation, prerendering, ORB context generation, and structured metadata reading from the same authorities. The ZIP handoff was compared with Git before implementation; the handoff’s Pinterest verification tag and stronger ORB response filter were preserved.

This checkpoint improves the website’s product accuracy, public-route coverage, indexing behavior, legal/editorial boundaries, accessibility-oriented navigation, and ORB failure recovery. It does not perform a Cloudflare, DNS, analytics, Search Console, payment, app-store, or live-production cutover.

## Product and commercial authority

`src/data/productStatus.json` is the current product-status authority used by the deployment documentation and generated ORB context. It records:

- POPS as the Proof of Presence System for parents, with a fatherhood-centered founding purpose and a public audience that includes mothers and fathers.
- Windows as the published `$99.00` one-time offer including the Windows application license and lifetime POPS Membership, subject to final release preparation and terms review.
- Android as completing Google Play testing, with no public Play listing, price, or production entitlement promised.
- iOS as planned, with no public release date, price, or entitlement announced.
- A limited twenty-person complimentary Android testing offer that includes complimentary Windows access, requires testing and meaningful feedback, and does not guarantee acceptance.
- A separate broader beta interest program that may involve up to fifty active participants, without promising access or commercial terms.
- A first-one-hundred early-adopter program that is not open and has no unpublished benefits or timing promised.

The public demo remains clearly fictional and separate from the installed Windows application. Checkout, payment, license activation, sponsorship fulfillment, and Open Door fulfillment remain represented as unavailable where the repository does not verify an active workflow.

## Public route and content review

The reviewed surface includes:

- Home, About, Access/Pricing, Desktop, Android, iOS, Installation, FAQ, Support, Beta, Beta Signup, Early Adopters, Events, and How You Use It.
- Product demonstration, fictional demo, counsel handoff, Noted Counsel, declaration, pledge, cart, checkout, account, privacy, terms, policies/procedures, and the POPS Lexicon.
- Missouri parentage, parenting-time, enforcement, and selected-decisions educational pages.
- Lexicon index and dynamic term pages, including a noindex not-found state for unknown terms.

The public `/beta-signup` page is intentionally indexable as a campaign landing page for the twenty-person offer. `/noted-counsel` is the canonical counsel route; `/attorney-referral` remains a redirect alias. `/ios` is an indexable planned-platform page that does not invent an App Store date, price, or entitlement.

## Legal and editorial boundary

Missouri materials are educational and dated in the page copy. They link to the official Missouri Revisor statutes and state that current facts, court orders, and professional legal advice control. The pages do not promise a custody result, treat an equal-time presumption as an automatic schedule, or present POPS as a law firm. The Lexicon, declaration, pledge, and counsel-handoff language preserve factual, non-surveillance, non-guarantee boundaries.

Before publication, counsel should review the Missouri pages, legal disclaimers, declaration/pledge language, Noted Counsel offering, privacy/security statements, terms, refund/fulfillment language, and any claims about hashes, admissibility, storage, encryption, backups, or synchronization.

## Technical corrections

- Canonical URLs, Open Graph URLs, JSON-LD, sitemap, robots, prerendering, ORB context, and dev/preview host settings use `site.config.json`.
- The generated sitemap is checked against the public route registry; private and redirect routes are excluded.
- The public route inventory includes the Android offer page, the iOS status page, and the canonical Noted Counsel page.
- Unknown Lexicon terms render a noindex not-found state instead of a soft-404 copy of the full Lexicon.
- A static `public/404.html` provides a branded noindex fallback when a host does not route unknown paths to the application.
- ORB JSON and error responses are parsed defensively, and upstream HTML, Cloudflare pages, gateway errors, stack traces, and other internal response text are not surfaced to visitors.
- ORB context includes the current product-status authority and explicitly distinguishes the twenty-person offer, the broader beta interest list, and the unopened early-adopter program.
- The ZIP-only Pinterest domain verification tag and the handoff’s stronger ORB HTML/error filter are retained.

## Verification plan and evidence

Run from the Git checkout:

```bash
npm ci
npm run test:seo
npm run build
npm run build:crawl
npm run context:orb
npm run test:imports
npm run report:launch
```

The build gate verifies the route registry and generated SEO files before TypeScript and Vite compilation. `build:crawl` verifies public and private prerender behavior. ORB recovery, browser, customer, and backend checks require their documented local services or test fixtures and must not be treated as live-production verification.

Local verification completed for this checkpoint: `npm run test:seo`, `npm run build`, `npm run build:crawl`, `npm run context:orb`, and `npm run report:launch`. The browser-backed prerender completed with 36 public pages and 10 noindex private shells. The imported-component and protected-baseline checks still report pre-existing manifest/hash drift in the supplied baseline files, including `Vault-Logic-System-Template/engine/resolver.js` and `src/components/LandingSplash.css`; those original baselines were not rewritten to conceal the drift. The authorized ORB-change manifest was updated only for the two files intentionally changed in this checkpoint (`WebsiteFloatingOrb.tsx` and `orbApi.ts`). Backend-dependent browser, customer, ORB recovery, and live-model checks were not treated as passed without their services.

## External work still required

- Configure permanent legacy-origin redirects from `pops.spruked.com` to `popsproof.com`, preserving paths and query strings, only after confirming the chosen hosting behavior.
- Verify the production host serves the generated/prerendered artifacts, uses the new canonical host, returns a real 404 for unknown paths, and does not expose staging or internal error bodies.
- Complete Cloudflare, DNS, Search Console, analytics, social preview, and deployment-settings verification outside this repository.
- Confirm the final Windows installer delivery, checkout/fulfillment, refund terms, membership entitlements, Android Play rollout, and any iOS release plan before publishing stronger claims.
- Implement or document the actual twenty-person selection, invite, testing-build, feedback, acceptance, and entitlement workflow before treating the form as an enrollment mechanism.
- Obtain counsel review of legal pages and all Missouri-facing educational/editorial copy.
- Run production-domain route, metadata, canonical, robots, sitemap, structured-data, accessibility, and ORB smoke checks after deployment.

## Deployment safety

No Cloudflare, DNS, payment, analytics, app-store, or live-production configuration was changed by this repository work. The extracted ZIP remains at `/home/Spruked/projects/pops-website`; the Git checkout used for this implementation is `/home/Spruked/projects/pops-website-repo`.
