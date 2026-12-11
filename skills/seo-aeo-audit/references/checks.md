# The checks

38 scored checks in eight themes, plus experimental signals that are reported but never scored. `checks.json` holds the IDs, severities and evidence levels that `report.py` uses for scoring; this file says **why** each check matters, **how to test it**, and **what counts as a pass**.

Test on the live site. The crawl and the browser show what crawlers actually get; code, CMS settings and plugins only tell you *where* to fix it.

## How results work

| Result | Meaning | Scoring |
|---|---|---|
| `pass` | Meets the pass bar | full points |
| `partial` | Mostly meets it (the bar for partial is given per check) | half |
| `fail` | Does not meet it | zero |
| `na` | Does not apply to this site (say why) | left out |
| `unconfirmed` | Applies, but only someone with a login can confirm it | left out of the grade and lowers **coverage** |

Severity: `critical` (3 points) stops pages being indexed or splits their ranking. `important` (2) costs clicks, citations or crawl efficiency. `polish` (1) helps at the margin.

Evidence level, shown on every check in the report:
- **documented**: Google, Bing or a standards body documents it.
- **consensus**: widely agreed among practitioners and consistent with how engines describe their systems, but not documented as a factor.
- **experimental**: plausible and cheap, but no confirmed effect. Never scored. Listed in the report so the client sees it was considered.

Why unconfirmed is not scored as a fail: a grade that drops because the auditor lacked a login says nothing about the site. Coverage tells the reader how much of the grade was verified.

## Theme I: Crawling and indexing

### I1. robots.txt loads and does not block important pages · critical · documented
- **Why:** robots.txt is the first file crawlers read. One wrong `Disallow` can hide a whole site.
- **Test:** `crawl.json → robots_txt`. Read the file. Test 3 important URLs against it.
- **Pass:** Returns 200 (or 404, which means "no rules"), never 5xx; no important section disallowed for `*`, Googlebot or Bingbot; CSS and JS not blocked. **Partial:** a minor section blocked by mistake.

### I2. Search and AI-search crawlers can reach the site · critical · documented
- **Why:** AI answer engines fetch pages with their own crawlers. A blocked search crawler means no citations from that engine.
- **Test:** `robots_txt.search_bots` and `bot_access_homepage` (status per user agent; a firewall or CDN can return 403 even when robots.txt allows). Note: a firewall that verifies bots by IP may still block the real crawler while letting the crawl's spoofed user agent through, or the reverse; if results differ by user agent, ask the owner to check the CDN/WAF bot settings.
- **Pass:** Googlebot, Bingbot, OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot and Applebot are allowed and get 200. **Partial:** one secondary bot blocked.
- **Not scored:** training crawlers (GPTBot, ClaudeBot, Google-Extended, CCBot, Applebot-Extended, Meta-ExternalAgent). Blocking them is a business decision; report it as a `decision` finding only if the owner seems unaware of it.

### I3. XML sitemap lists only live, indexable, canonical URLs · critical · documented
- **Why:** The sitemap is the map crawlers trust. Dead, redirected or noindexed entries teach them to trust it less. Honest `lastmod` dates bring them back to pages that changed.
- **Test:** `sitemaps`, `summary.sitemap_entries_not_200`, `sitemap_entries_noindex`, `sitemap_missing_lastmod`, `sitemap_lastmod_same_day_share` (above ~0.8 on a site older than a month suggests dates are regenerated on every build).
- **Pass:** Loads, declared in robots.txt, every entry 200 + indexable + canonical, lastmod present and plausible. **Partial:** under 5% bad entries, or lastmod missing or not credible.

### I4. No accidental noindex, error pages or soft 404s · critical · documented
- **Test:** `noindex_pages`, `status_counts`, `soft_404_hints`. Confirm each noindex is intentional (thank-you pages, internal search, filters).
- **Pass:** No important page noindexed or erroring; no "not found" page returning 200. **Partial:** one low-value page affected.

### I5. Main content is in the server HTML · critical · documented
- **Why:** Google renders JavaScript, slowly. Most AI crawlers do not render at all. Text added by scripts is invisible to them.
- **Test:** `low_raw_html_text_under_50_words` and `words_main` per sample page, compared with what the browser shows. Spot-check one page per template with JavaScript disabled.
- **Pass:** Headings, body text, links and JSON-LD of every template are in the raw HTML. **Partial:** one secondary template client-rendered.

### I6. Search Console and Bing Webmaster Tools verified, sitemap submitted · important · documented
- **Why:** The only first-party data on indexing. Bing's index also powers ChatGPT search and Microsoft Copilot.
- **Test:** A Search Console connector if one is available; otherwise ask the owner. `dig +short TXT <domain>` for `google-site-verification` / `msvalidate.01` shows verification was started.
- **Pass:** Both verified for the canonical host, sitemap submitted and showing success. **Partial:** one of the two. Usually `unconfirmed` without the owner.

### I7. IndexNow notifies Bing of changes · polish · documented
- **Test:** A key file at `/<key>.txt` or an IndexNow plugin/integration; on code-owned sites, the deploy hook and its recent runs.
- **Pass:** Changed URLs are submitted automatically on publish, from production only. Google does not use IndexNow; that is why I6 still matters.

## Theme U: One URL per page

### U1. One host and HTTPS, one redirect hop · critical · documented
- **Test:** `host_variants`. Some hosts do http→https first, then apex→www; allow that if the https variants are one hop.
- **Pass:** All four variants end on the same https host with 301/308, in one hop from any https variant, and canonicals, sitemap and internal links use that host (`canonical_hosts`).

### U2. Self-referencing absolute canonical · critical · documented
- **Test:** `missing_canonical`, `canonical_not_self`, `canonical_with_query`. Fetch one page with `?utm_source=test` and confirm the canonical stays clean.
- **Pass:** Every indexable page names itself, absolute, on the canonical host, no query string. Paginated and filtered pages follow a deliberate rule. **Partial:** under 5% wrong.

### U3. Permanent redirects, no chains, old URLs do not 404 · important · documented
- **Test:** `redirected_urls`, `redirect_hops`; on a re-audit or after a migration, `--previous` with the old sitemap.
- **Pass:** Moves use 301/308, at most one hop, nothing old ends on a 4xx. `na` on a first audit with no history.

### U4. Parameters, trailing slashes and case do not create duplicates · important · documented
- **Test:** Request `/page`, `/page/`, `/Page`, `/page?sort=price` for two templates.
- **Pass:** Each variant redirects to, or canonicalises to, one URL.

### U5. App, login, staging and booking hosts kept out of the index · important · documented
- **Test:** `--extra-host` for each such URL the site links to; a `site:` search for the subdomain.
- **Pass:** All are noindex (meta or header), blocked in their own robots.txt, or password-protected. `na` if none exist. Third-party hosts (booking engines, shop checkouts) often need the vendor to act: owner `site-owner`.

### U6. og:url matches the canonical · polish · consensus
- **Pass:** `og_url_mismatch` is 0.

## Theme P: Page signals

### P1. Unique, descriptive titles · important · documented
- **Test:** `missing_title`, `duplicate_titles`, `title_too_long_over_65`, `title_too_short_under_20`.
- **Pass:** Every indexable page has a unique title that names the page's subject first. Length is guidance, not a rule: Google truncates by pixel width (roughly 50–65 characters). **Partial:** under 10% duplicates or empty.

### P2. Unique meta descriptions · important · documented
- **Why:** Not a ranking factor; it is the ad copy under the title. Google rewrites weak ones.
- **Test:** `missing_description`, `duplicate_descriptions`, `description_equals_title`, `description_outside_70_160`.
- **Pass:** Present on important pages, unique, specific, roughly 70–160 characters. **Partial:** under 20% missing or duplicated. Do not fail a site on length alone.

### P3. One H1 and a logical outline · important · consensus
- **Test:** `h1_not_exactly_one`; read the H2s on sample pages.
- **Pass:** One visible H1 that matches the page's purpose; H2s describe sections. Google tolerates multiple H1s; the reason to keep one is clarity for every other parser.

### P4. Internal links · important · documented
- **Test:** `orphans` (sitemap pages nothing links to), `dead_ends`, and click depth from the homepage for key pages.
- **Pass:** No important orphans; key commercial pages within three clicks; content pages link to related pages and to the page they support. **Partial:** a few orphans or dead ends.

### P5. Thin and near-duplicate pages handled · important · documented
- **Test:** `thin_pages_under_150_main_words`, then judge each: a contact page can be short and fine; a "coming soon" page cannot. Look for templated location or tag pages with swapped names.
- **Pass:** Thin pages are filled, merged, or noindexed and removed from the sitemap.

### P6. Descriptive alt text · polish · documented
- **Pass:** `images_bad_alt` is near 0 for content images; decorative images use `alt=""`.

### P7. Page-specific social preview · polish · consensus
- **Test:** `missing_og_image`, `shared_og_image_top`.
- **Pass:** Important pages have their own og:title, og:description and og:image (about 1200×630). Utility pages may share a default.

### P8. Short, readable URLs · polish · documented
- **Pass:** Lowercase words separated by hyphens; no session IDs; no dates in evergreen URLs. Do not recommend changing existing URLs for style alone: the redirect cost usually outweighs the gain.

## Theme S: Structured data and entities

### S1. Organization, LocalBusiness or Person entity · important · documented
- **Test:** `entities` on the homepage: name, url, logo/image, sameAs to real profiles; address, phone and opening hours for local businesses.
- **Pass:** One clear entity that matches the visible site and the business's public profiles.

### S2. Page-type schema that matches visible content · important · documented
- **Test:** `jsonld_types_sitewide`; then the right type per template: Article/BlogPosting (author, dates), Product/Offer, LocalBusiness subtypes (Hotel, Restaurant, Dentist…), Event, BreadcrumbList on nested pages, SoftwareApplication, Course, JobPosting.
- **Pass:** Each main template carries the type that fits, and every value in the markup is visible on the page. Markup that claims what the page does not show is a fail, not a partial.

### S3. JSON-LD parses and validates · important · documented
- **Test:** `jsonld_parse_errors`; Rich Results Test or validator.schema.org on one page per template.
- **Pass:** No parse errors; no errors on required properties.

### S4. Entity facts consistent everywhere · important · consensus
- **Why:** Engines and AI models cross-check the business's name, address, phone, prices and hours. Conflicts lower trust and produce wrong answers.
- **Test:** Compare the site's footer, contact page and schema with the Google Business Profile and two major directories or marketplaces.
- **Pass:** Identical everywhere. Often `unconfirmed` without the owner.

## Theme A: Answer readiness

These checks are judged on the sample pages by reading them. Be specific in the note: quote the first sentence you tested.

### A1. Direct answer first · important · consensus
- **Test:** The first sentence under the H1 and under 3 H2s.
- **Pass:** It answers the heading in plain words and makes sense on its own when quoted. On a homepage or landing page: says what the business is, for whom, and where (if local).

### A2. Visible author or company, dates, About and Contact · important · documented
- **Why:** Google's quality guidelines ask who is behind a page and how current it is; answer engines prefer sources that state it.
- **Pass:** Articles show a named author with a bio and published/updated dates; the site has About and Contact pages with real details. `na` for date bylines on a site with no articles.

### A3. Specific, sourced claims and first-hand detail · important · consensus
- **Pass:** Numbers, prices or ranges, specifications, policies and examples stated in text; statistics link to their source; something only this business could write (process, data, photos, cases).

### A4. Real customer questions answered · important · consensus
- **Test:** Compare the page with the questions people ask (Search Console queries, "People also ask", sales and support questions).
- **Pass:** The top questions for the page are answered visibly. FAQ markup is optional (see E3); the visible answers are what counts.

### A5. Self-contained chunks · polish · consensus
- **Pass:** Descriptive headings, short paragraphs, lists and tables for comparisons and specs, so any section can be quoted alone.

## Theme X: Speed, mobile and security

### X1. Core Web Vitals · important · documented
- **Test:** Field data (Chrome UX Report via the PageSpeed Insights API or Search Console) for the homepage and one key template, mobile. If only lab data exists (low-traffic sites), say so and score at most `partial` on lab data alone.
- **Pass:** LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 at the 75th percentile. **Partial:** one metric in "needs improvement".

### X2. Mobile-ready layout · important · documented
- **Test:** `missing_viewport`; open sample pages at 390 px width.
- **Pass:** Viewport tag present, no horizontal scroll, readable text, tap targets not crowded, no intrusive interstitials.

### X3. HTTPS, valid certificate, no mixed content · important · documented
- **Test:** `insecure_resource_pages`; certificate expiry (`openssl s_client` or a TLS checker).
- **Pass:** All pages https, certificate valid for more than 14 days, no http:// resources.

## Theme G: International (only if the site has more than one language or region)

Mark all three `na` for single-language sites.

### G1. hreflang · critical · documented
- **Test:** `hreflang_issues`; sample one cluster by hand.
- **Pass:** Every version lists all versions including itself, with valid ISO 639-1 language (and optional ISO 3166-1 region) codes, absolute canonical URLs, return links, and an `x-default`. Sitemap or HTTP-header hreflang are equally valid; check whichever is used.

### G2. html lang matches the content · important · consensus
- **Pass:** `missing_html_lang` is 0 and `html_langs` matches the versions.

### G3. Every language version crawlable · important · documented
- **Test:** Fetch each version with no cookies and an `Accept-Language` for a different language.
- **Pass:** No automatic redirect based on IP or browser language; a banner suggesting the other version is fine.

## Theme M: Measurement

### M1. Analytics on every page, AI referrers visible · important · consensus
- **Test:** The analytics tag in raw HTML or tag manager; ask whether `chatgpt.com`, `perplexity.ai`, `gemini.google.com`, `copilot.microsoft.com` and `claude.ai` appear as their own channel or segment.
- **Pass:** Tag on every template, consent mode handled where required, AI referrers grouped.

### M2. Key conversions tracked by channel · important · consensus
- **Test:** Ask; check that bookings, purchases, leads or sign-ups fire a conversion, including across domains (booking engines, checkouts, schedulers).
- **Pass:** Each primary conversion is recorded with its source. Without this, no SEO or AEO work can be shown to pay off.

## Experimental signals (reported, not scored)

See `checks.json → experimental` for the wording used in the report. Record what is present; recommend adding an item only if it is cheap and the owner wants it.

| ID | Item | What to record |
|---|---|---|
| E1 | llms.txt / llms-full.txt | Present? Plain text? Does it list the key pages? |
| E2 | Markdown mirrors | `/<page>.md` available? |
| E3 | FAQPage / HowTo markup | Present? Does it match visible text? (If it does not, that is an S2 fail.) |
| E4 | Question-phrased H2s | `h2_question_share` |
| E5 | Brave Search submission | Owner's answer |
| E6 | AI answer spot-check | For 3–5 brand and category prompts per engine: cited, mentioned, absent, or wrong facts. Note date, engine, logged in or not. Wrong facts are a real finding: fix the source pages and S4. |

## Grading

Per theme and overall: `earned ÷ possible` over pass, partial and fail checks. A ≥ 90 · B ≥ 80 · C ≥ 70 · D ≥ 60 · F below, with + or − for the top or bottom 3 points of a band. Coverage = scored points ÷ applicable points. `report.py` does the arithmetic; never hand-calculate a grade.
