---
name: seo-aeo-fix
description: Implements the developer-owned fixes from an seo-aeo-audit findings.json in a site's code repository (Next.js, Astro, Nuxt, Gatsby, Hugo, WordPress themes, Shopify themes and similar) on a separate branch, in non-overlapping packages, with an approval gate before anything ships, then verifies each fix on the live site. Use when the user says "fix the audit findings", "implement the SEO fixes", "apply the AEO fixes", or hands over a findings.json with code access.
---

# SEO and AEO fixes

Turn approved audit findings into reviewed code changes, without breaking the site and without shipping anything the owner has not approved.

## When not to use this

- No code access (hosted builder, or a CMS where fixes are settings): give the owner the `handoff.md` from the audit instead. That is the deliverable.
- No `findings.json`: run `seo-aeo-audit` first. Do not fix from guesses.
- Content rewrites of individual pages: use `aeo-page-optimizer`.

## Rules

1. **Only approved findings.** List the developer-owned findings and ask which to implement. Recommend critical first.
2. **Never on the default branch.** Pull the default branch, then create `seo-aeo-fixes-<YYYY-MM-DD>` (or the repo's naming rule).
3. **Check the code is what is live.** Compare the production deploy's commit with local `HEAD` (host dashboard or CLI, `gh api repos/<owner>/<repo>/deployments`, or the production branch on the remote). If local is behind, pull before changing anything.
4. **No invented facts.** Schema, descriptions and answers use only facts already on the site or supplied by the owner. Anything missing becomes a clearly marked question to the owner, not a made-up value.
5. **Build it into templates.** Fix the generator (layout, metadata helper, sitemap generator, schema component) rather than individual pages, so new pages are born right. Add a check to the build or CI when the repo has one.
6. **Nothing ships without explicit approval.** No push, merge or deploy until the user says so.

## Step 1: Plan packages

Group findings into packages so that **no two packages edit the same file**. Typical split:

| Package | Checks | Typical files |
|---|---|---|
| Head and metadata | U2, U6, P1, P2, P7, X2, G2 | Root layout or head component, metadata helper |
| Structured data | S1, S2, S3 | JSON-LD helpers, page templates |
| Crawl files | I1, I3, I7, E1 | robots, sitemap and llms.txt generators, IndexNow hook |
| Hosts and redirects | U1, U3, U4, U5 | Redirect config, host config (vercel.json, netlify.toml, nginx, middleware) |
| Rendering | I5 | Route rendering mode (SSR/SSG), data fetching |
| International | G1, G3 | i18n config, alternates helper, middleware |
| Content sweep | P3, P5, P6, A-theme backfills | Content folder (split by folder if large) |
| Measurement | M1, M2 | Analytics and consent setup, cross-domain config |

If two packages need the same file (often the root layout), merge them or run them in sequence. Show the table to the user with what runs in parallel.

## Step 2: Implement

For each package, in parallel if the environment supports sub-agents (give each the brief in `references/package-brief.md`), otherwise one after another:
- Make the change in the template or generator.
- Run the repo's lint, type-check, test and build commands.
- Start the dev or preview server and confirm in the HTML output: canonical, title, description, JSON-LD parses, hreflang set, sitemap and robots render.
- Commit each package separately with its check IDs in the message, e.g. `seo: self-referencing canonicals and og:url (U2, U6)`.

## Step 3: Review gate

Show the user, per package: what changed, the files, the check IDs closed, build and test results, and anything left undone with the reason. Include the owner's remaining tasks from the audit and which fixes depend on them (a new sitemap only helps once it is submitted in Search Console and Bing).

Wait for explicit approval, then ship the way the repo ships (usually a pull request).

## Step 4: Verify live

After deploy, re-fetch the affected URLs (or rerun `crawl.py` from the audit skill) and confirm each fix is in the production HTML. Then:
- Tell the owner which URLs to request indexing for in Search Console (the 3–5 most important changed pages).
- Recommend a re-audit with `seo-aeo-audit` in `reaudit` mode in one to two weeks.
