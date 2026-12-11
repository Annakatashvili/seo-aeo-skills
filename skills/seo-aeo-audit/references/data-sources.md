# Data sources

The audit needs no paid tool. Use whatever the session has, in this order, and record in "Method and limits" which sources were used. Never invent or estimate a search metric: if no source is available, the check is `unconfirmed`.

| Need | Preferred | Fallback | If nothing is available |
|---|---|---|---|
| Page and site evidence | `scripts/crawl.py` | `curl -sIL` and `curl -s` on sample pages | Browser inspection of sample pages, noted as partial |
| Rendered vs raw content (I5) | Browser tool, view with JavaScript off | Compare `curl` output with the page in a browser | Mark I5 from raw HTML only and say so |
| Indexing status, Google's chosen canonical | A Google Search Console connector or MCP (URL Inspection) | Owner screenshots of the Page indexing report | `unconfirmed` |
| Clicks, impressions, top pages and queries | Search Console connector (Search Analytics) | Owner export | Skip baseline; say "no baseline yet" |
| Bing indexing | Bing Webmaster Tools (owner) | — | `unconfirmed` |
| Core Web Vitals (X1) | PageSpeed Insights API, field data: `https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<URL>&strategy=mobile` | pagespeed.web.dev link for the owner | `unconfirmed`, with the link |
| Structured data validity (S3) | Rich Results Test / validator.schema.org | Crawl `jsonld_errors` | Parse check only, noted |
| DNS verification hints (I6) | `dig +short TXT <domain>` | — | Skip the hint |
| AI answer spot-check (E6) | The engines themselves, logged out, noting date and location | — | Skip; it is unscored |
| Keyword volumes (only if the client asks for content work) | Their own paid tool or connector | Search Console queries | Do not quote volumes |

## Data handling

- Keep each site's evidence in its own folder (`audits/<domain>/<date>/`), never inside this skills repository.
- Search Console and analytics exports can contain business-sensitive numbers. Do not paste them into public issues, shared prompts or the open-source repo.
- The crawl is polite by default (4 parallel requests). On small or shared hosts use `--workers 1 --delay 1`. Crawl only sites you have permission to audit.
