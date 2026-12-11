# Contributing

Thanks for helping. A few rules keep the skills trustworthy.

## New or changed checks

- Give the evidence level and a source. **documented** needs a page from Google, Bing or a standards body. **consensus** needs a short rationale. Anything else goes under `experimental` in `checks.json`, which is reported but never scored.
- Add the check to both `references/checks.json` (ID, theme, severity, evidence) and `references/checks.md` (why, test, pass bar).
- If the crawler can collect evidence for it, add the field to `crawl.py`, plant the problem in `tests/fixtures/site/`, and add a test.

## Platform notes

Corrections and additions to `references/platforms.md` are very welcome. Name the platform version or plan where it matters.

## Code

- Python 3.9+, standard library only, so the scripts run anywhere an agent runs.
- The crawler stays read-only (GET requests only) and polite by default.
- Run `python3 -m unittest discover tests` before opening a pull request.

## Privacy

Never commit real client data, Search Console exports, or audits of sites you do not own. Fixtures must be fictional.
