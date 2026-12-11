# findings.json

The agent writes this file; `scripts/report.py` validates it, scores it and renders the report. A complete example is in `findings.example.json` next to this file.

```jsonc
{
  "site": "https://www.example.com",          // required: canonical homepage
  "date": "YYYY-MM-DD",                       // required
  "mode": "audit",                            // "audit" or "reaudit"
  "platform": "WordPress",                    // see platforms.md
  "prepared_by": "Agency or person",          // optional, shown in the header
  "language": "en",                           // report language (html lang)
  "summary": "Two or three sentences: the state of the site and the few fixes that matter most.",
  "before_you_start": "Optional prerequisite, e.g. take a backup.",
  "previous": {"overall": 64, "themes": {"I": 50, "U": 80}},   // re-audit only: last run's percentages
  "checks": [                                 // one entry per check in checks.json
    {"id": "I1", "result": "pass|partial|fail|na|unconfirmed", "note": "evidence in one line"}
  ],
  "findings": [
    {
      "title": "The problem in plain words, with a number where there is one",
      "checks": ["U2", "U6"],                 // every failed/partial check must appear in some finding
      "severity": "critical|important|polish", // the highest severity among its checks
      "owner": "developer|site-owner|decision",
      "effort": "S|M|L",                      // S under an hour, M half a day, L more
      "status": "new|still-open|regressed|fixed",
      "evidence": ["live URL or crawl count", "..."],
      "why": "Two or three sentences a non-specialist understands.",
      "where": "Template, plugin, setting or vendor where the fix lives",
      "steps": ["Numbered, click-by-click for owners; required for site-owner and decision"],
      "fix_prompt": "Copy-paste prompt for a developer or AI coding agent (developer findings)",
      "verify": "How to confirm on the live site that it is fixed"
    }
  ],
  "strengths": ["What works and must not be broken"],
  "page_rules": ["Rules every new page must follow, written for the page template or editor checklist"],
  "experimental": [{"id": "E1", "status": "what was found"}],
  "limits": ["What was not tested and why: crawl size, no JavaScript rendering, API quotas, missing logins"],
  "next_audit": "YYYY-MM-DD"
}
```

## Rules the validator enforces

- Every check in `checks.json` has a result; `na` and `unconfirmed` carry a note.
- Every `fail` or `partial` check is covered by at least one finding.
- Developer findings have `fix_prompt` or `steps`; site-owner and decision findings have `steps`.
- No placeholders (`{{`, `[placeholder]`, `TODO`).

Run `python3 scripts/report.py findings.json --validate-only` until it reports nothing.

## Owners

| Owner | Use when | Write it as |
|---|---|---|
| `developer` | Code, theme, template, plugin configuration, server or CDN config the developer controls | A prompt or steps naming the file or setting and the done-state |
| `site-owner` | Needs the owner's login (Search Console, Bing, Business Profile, CDN, vendor ticket) or their content knowledge | Numbered steps: where to go, what to click, what they should see |
| `decision` | A trade-off only the owner can make (blocking training crawlers, noindexing a page type, removing a language) | The question, the trade-off each way in one line, and what happens on yes |
