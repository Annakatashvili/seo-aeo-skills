# SEO and AEO skills

Agent skills that audit and improve how a website shows up in **search engines** (Google, Bing) and **AI answer engines** (ChatGPT search, Perplexity, Microsoft Copilot, Google AI Overviews). They work in Claude, Claude Code and any agent that reads `SKILL.md` files.

They are built for agencies, consultants, in-house marketers and site owners. They work on any platform, need no paid tools, and they separate what is documented from what is only hoped for.

| Skill | What it does | Needs code access |
|---|---|---|
| [`seo-aeo-audit`](https://github.com/Annakatashvili/seo-aeo-skills/tree/main/skills/seo-aeo-audit/) | Crawls the live site, grades 38 checks across 8 themes, and writes a scored HTML report plus a fix list split between the developer and the site owner. Re-audit mode tracks what was fixed or regressed. | No |
| [`seo-aeo-fix`](https://github.com/Annakatashvili/seo-aeo-skills/tree/main/skills/seo-aeo-fix/) | Implements the developer-owned findings in a code repository: on a branch, in non-overlapping packages, with an approval gate before anything ships, then verifies on the live site. | Yes |
| [`aeo-page-optimizer`](https://github.com/Annakatashvili/seo-aeo-skills/tree/main/skills/aeo-page-optimizer/) | Reviews and rewrites one page so it is specific, answer-first and quotable. Marks every fact it cannot verify instead of inventing it. | No |

**[View a sample report](https://annakatashvili.github.io/seo-aeo-skills/examples/report.example.html)** for a fictional site ([source](https://github.com/Annakatashvili/seo-aeo-skills/blob/main/examples/report.example.html), [fix list](examples/handoff.example.md)).

## What makes this different

- **Evidence levels.** Every check is labelled *documented* (by Google, Bing or a standard) or *consensus* (among practitioners). Experimental tactics are reported but **never scored**: llms.txt, FAQ markup, question-style headings, Brave submission and AI-answer spot checks. A grade cannot rise or fall on a guess.
- **Coverage, not penalties.** Checks only the owner can confirm (Search Console, Bing Webmaster Tools, analytics) are marked *unconfirmed*. They are left out of the grade and shown as coverage ("78% verified"). A missing login says nothing about the site.
- **Platform-aware.** It says where each fix lives on WordPress, Shopify, Wix, Squarespace, Webflow, Framer, custom frameworks and third-party booking or checkout systems. Hosted builders are never marked down.
- **International and local.** hreflang reciprocity, `x-default`, html lang, language redirects, LocalBusiness entities and NAP consistency are all checked.
- **The right owner.** Every finding goes to the *developer*, the *site owner* (logins, vendors, content knowledge) or a *decision*: blocking training crawlers, for example, is a business choice, not an error.
- **Deterministic reports.** The agent makes the judgements; `report.py` validates them, does the scoring arithmetic and renders the report. Grades always match the formula, and the validator rejects any failed check with no finding.
- **No paid dependencies.** Uses a Google Search Console connector when one is available, and the free PageSpeed Insights API. It never invents search volumes, rankings or business facts.
- **Read-only and polite.** The crawler sends GET requests only, 4 at a time by default (configurable down to 1 with delays).

## Install

**Claude Code**

```bash
git clone https://github.com/Annakatashvili/seo-aeo-skills.git
mkdir -p ~/.claude/skills
cp -r seo-aeo-skills/skills/* ~/.claude/skills/
```

To install for one project only, copy the skills into that project's `.claude/skills/` folder instead.

**Claude apps (claude.ai, desktop):** zip a skill folder (for example `skills/seo-aeo-audit`) and upload it as a skill in Claude's settings, if your plan and organisation allow custom skills. Check Claude's help centre for the current steps.

**Other agents (Codex, Cursor and similar):** point the agent to the skill's `SKILL.md`, or copy the `skills/` folder to wherever your agent loads skills from.

Requirements: Python 3.9+ for the scripts (standard library only). The audit needs outbound web access from wherever the agent runs.

## Use

```
Run an SEO and AEO audit of https://www.example.com. It's a WordPress site in English and German.
```

```
Re-audit example.com against audits/example.com/2026-12-11/findings.json
```

```
Implement the critical developer findings from audits/example.com/2026-12-11/findings.json
```

```
Optimize this service page for AI answer engines: https://www.example.com/services/x
```

The scripts also run without an agent:

```bash
python3 skills/seo-aeo-audit/scripts/crawl.py https://www.example.com --out crawl.json
python3 skills/seo-aeo-audit/scripts/report.py findings.json --out report.html --handoff handoff.md
```

## The 38 checks

| Theme | Checks |
|---|---|
| I · Crawling and indexing | robots.txt, search and AI-search crawler access (incl. firewall), sitemap health, noindex and soft 404s, server-rendered content, Search Console and Bing, IndexNow |
| U · One URL per page | host and HTTPS, canonicals, redirects, parameter duplicates, app/login/booking hosts, og:url |
| P · Page signals | titles, descriptions, headings, internal links, thin pages, alt text, social previews, URLs |
| S · Structured data and entities | Organization/LocalBusiness entity, page-type schema matching visible content, validity, consistent business facts |
| A · Answer readiness | answer-first openings, visible authorship and dates, specific sourced claims, real questions answered, quotable chunks |
| X · Speed, mobile and security | Core Web Vitals (field data first), mobile layout, HTTPS and mixed content |
| G · International (conditional) | hreflang, html lang, crawlable language versions |
| M · Measurement | analytics with AI referrers, conversions tracked by channel |

Full tests and pass bars: [`skills/seo-aeo-audit/references/checks.md`](https://github.com/Annakatashvili/seo-aeo-skills/blob/main/skills/seo-aeo-audit/references/checks.md).

## Limits

- The crawler reads raw HTML; it does not run JavaScript. That is deliberate, since many AI crawlers don't either, but rendered-content checks need a browser view of the sample pages.
- Crawls stop at 300 URLs by default. For large sites, crawl one sitemap per template, or raise `--limit`.
- AI answer engines change often and personalise results. Spot checks of AI answers are recorded with their date and never scored.
- Grades show where the biggest gains are. They do not forecast rankings, traffic or citations.

## Contributing

Issues and pull requests are welcome, especially platform notes, new checks with a source for their evidence level, and test fixtures. See [CONTRIBUTING.md](https://github.com/Annakatashvili/seo-aeo-skills/blob/main/CONTRIBUTING.md). Run the tests with `python3 -m unittest discover tests`.

## Acknowledgements

The problem → principle → fix report format and the owner split were inspired by King's Cross Labs' [aeo-seo-skills](https://github.com/kingscrosslabs/aeo-seo-skills) (MIT). This project is a separate implementation with its own checks, scoring, crawler and report generator.

## License

MIT. See [LICENSE](https://github.com/Annakatashvili/seo-aeo-skills/blob/main/LICENSE).
