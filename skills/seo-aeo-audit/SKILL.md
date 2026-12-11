---
name: seo-aeo-audit
description: Audits a live website for technical SEO and AEO (answer engine optimization, i.e. visibility in Google, Bing, ChatGPT search, Perplexity, Copilot and Google AI Overviews) against 38 evidence-graded checks, then delivers a scored HTML report and a fix list split between the developer and the site owner. Works on any platform (WordPress, Shopify, Wix, Webflow, custom code) and needs no paid tools. Use when asked for an SEO audit, technical SEO check, AEO or GEO audit, AI search readiness, "why isn't my site in ChatGPT/Perplexity", hreflang or schema review, or a re-audit after fixes.
---

# SEO and AEO audit

Find what stops a site from being crawled, indexed, trusted and quoted, prove it with live evidence, and hand each fix to the person who can make it. The audit is read-only: it changes nothing on the site.

## Principles

1. **The live site is the evidence.** What crawlers receive is what counts. Code, CMS settings and plugins only show *where* to fix it.
2. **Separate what is known from what is hoped.** Every check carries an evidence level (documented, consensus). Experimental tactics such as llms.txt are reported but never scored, so a grade never rises or falls on a guess.
3. **No login, no verdict.** A check only the owner can confirm is `unconfirmed`, excluded from the grade, and counted in **coverage**. Never guess search data.
4. **Every finding is problem → why → fix → proof.** The reader learns the principle, gets a fix they can act on, and knows how to tell it worked.
5. **The right owner for every fix.** Developer, site owner, or a decision only the owner can make. Platforms are facts, not faults: a hosted builder never lowers the grade.
6. **No promises.** Never promise rankings, traffic or AI citations. Grades show where the biggest gains are.

## Files in this skill

- `references/checks.md`: what each check tests, why, and the pass bar. Read it before grading.
- `references/checks.json`: IDs, severities, evidence levels, experimental items. Used by `report.py`.
- `references/platforms.md`: where each fix lives on WordPress, Shopify, Wix, Squarespace, Webflow, Framer, custom code and third-party booking or checkout systems.
- `references/data-sources.md`: which data source to use for each check, fallbacks, and data-handling rules.
- `references/findings-schema.md` and `references/findings.example.json`: the format the report is built from.
- `scripts/crawl.py`: read-only crawler (raw HTML, standard library Python 3.9+).
- `scripts/report.py`: validates findings, computes grades, renders `report.html` and `handoff.md`.

## Step 1: Scope (one message, then proceed)

Confirm, or take the defaults and say so:
- **Site and permission.** The canonical homepage URL. Only audit sites the user owns or is engaged to audit.
- **Mode.** `audit` (default) or `reaudit` (a previous `findings.json` exists).
- **Platform.** Ask, or detect from the HTML (generator meta, asset paths, response headers).
- **Access.** Which of these the session can use: a Search Console connector, the owner's answers, a browser tool, the site's code. All are optional; missing ones become `unconfirmed`.
- **Sample pages.** The homepage, the best example of each page template (product, service, location, article, category), and the top 5 landing pages from Search Console if available. 6–12 pages in total.
- **Conditional themes.** Is the site multilingual or multi-region (theme G)? Does it have app, login, staging, booking or checkout hosts (U5)?
- **Output folder.** `audits/<domain>/<YYYY-MM-DD>/` in the user's workspace, not in this skill's folder.

If the user is not there to answer, use the defaults, state them at the top of the report, and continue.

## Step 2: Collect evidence (read-only)

1. **Crawl.**
   `python3 scripts/crawl.py https://<site> --out audits/<domain>/<date>/crawl.json`
   Options: `--sitemap <url>` if robots.txt does not declare it; `--urls <file>` for a fixed list; `--limit` (default 300); `--workers 1 --delay 1` for small hosts; `--extra-host <url>` for each app, login, staging or booking URL; `--previous <old sitemap>` on a re-audit or after a migration.
   If Python cannot run or outbound requests are blocked, collect the same fields for the sample pages with `curl` or the browser, and record "partial crawl" in `limits`.
2. **Read the summary first** (`crawl.json → summary`), then open individual pages only to confirm patterns. Read `robots_txt`, `host_variants`, `bot_access_homepage`, `sitemaps` and `ai_files`.
3. **Read the sample pages as a person would.** For each: the H1 and the first sentence under it and under 3 H2s (A1), author and dates (A2), the specifics stated (A3), the questions answered (A4). Compare the browser view with the raw HTML word count (I5); if a browser tool is available, view one page per template with JavaScript disabled.
4. **Search data.** With a Search Console connector: last 28 days by date (totals) and by page (top pages), and URL Inspection on the sample pages (index status, Google-selected canonical). Save the totals as the baseline. Without one, mark I6 `unconfirmed` and write "no baseline yet".
5. **Speed.** PageSpeed Insights API, mobile, for the homepage and one key template (see `data-sources.md`). Prefer field data; label lab-only results.
6. **Verification hints.** `dig +short TXT <domain>`: a `google-site-verification` record with no matching property in the connected account means the property belongs to another Google account.
7. **Owner questions.** Gather into one short list: Search Console and Bing status (I6), Brave submission (E5), AI referrer grouping in analytics (M1), conversion tracking (M2), whether any AI crawler block is intentional (I2), and business facts to compare (S4). Ask once. Anything unanswered stays `unconfirmed` and goes to the owner's list.
8. **Optional AI answer spot-check (E6).** 3–5 brand and category prompts per engine, logged out. Record cited, mentioned, absent, or wrong facts, with the date. Report it; never score it.

## Step 3: Grade and write findings

Write `findings.json` (format in `findings-schema.md`) in the output folder:

1. **Result for every check** in `checks.json`, with a one-line note quoting the evidence (counts, URLs, the sentence tested). Use the pass and partial bars in `checks.md`; when in doubt between two results, choose the lower and say why.
2. **One finding per root cause.** Merge checks with the same cause (one theme file can fail U2, U6 and P7). Severity is the highest among its checks. Title it as the problem with a number: "34 product pages share one meta description".
3. **Owner and fix** for each, using `platforms.md` for the `where`. Developer findings get a `fix_prompt` that names the template, plugin or file, the done-state and the live verification. Site-owner and decision findings get numbered click-by-click steps.
4. **Strengths**: what works and must not be broken by the fixes.
5. **Page rules**: the rules this site keeps breaking, written so they can go into the page template, CMS checklist or editorial brief.
6. **Experimental**: record what was found for E1–E6.
7. **Limits**: crawl size and source, JavaScript rendering coverage, quotas, missing logins.
8. **Next audit**: one to two weeks after fixes ship for technical fixes; four to six weeks to judge search results.

Then validate until clean:
`python3 scripts/report.py findings.json --validate-only`

## Step 4: Build and check the report

`python3 scripts/report.py findings.json --out report.html --handoff handoff.md`

- Open the report (browser tool, or a quick screenshot) at desktop and phone width. If you cannot view it, check that it rendered without errors and say the visual check was skipped.
- Re-read every finding against the copy rules: short sentences, plain words, real engine names, no hype (unlock, skyrocket, dominate), no promised outcomes, no client data that should not leave the client.
- Deliver `report.html` (for the client) and `handoff.md` (for the developer and the owner).

## Step 5: Summarise in chat

In this order, briefly:
1. Overall grade, coverage, and the 3–5 findings that matter most.
2. **Developer list**: one line per finding.
3. **Owner list**: one line per item with the time it takes.
4. The next audit date.

If the site's code is available and the user wants fixes made, hand over to the `seo-aeo-fix` skill with the `findings.json` path.

## Re-audit mode

1. Read the previous `findings.json` and `crawl.json`. Put the previous overall and theme percentages in `previous`.
2. Run Steps 2–3 in full. Never carry a pass forward without testing it: regressions are the point.
3. Set each finding's `status`: `fixed` (with the live evidence in `verify`), `still-open`, `regressed` or `new`.
4. Compare Search Console against the baseline if available. Say plainly that changes in the first weeks are a signal, not a verdict.
5. Keep re-auditing after each batch of fixes until critical and important findings are closed and grades hold for two runs; then quarterly, and after any redesign, migration or platform change.

## Quality bar before delivering

- Every check has a result; every `na` and `unconfirmed` has a reason.
- Every finding has live evidence, an owner, a `where`, and a fix or steps.
- Grades come from `report.py`, never from mental arithmetic.
- Developer and owner lists are kept separate in the report and the summary.
- Nothing experimental is presented as a ranking factor.
- No promise of rankings, traffic or citations anywhere.
