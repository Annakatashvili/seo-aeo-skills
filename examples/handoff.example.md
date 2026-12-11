# Fix list: https://www.example-studio.test (2026-12-11)

Overall F (52%, 87% verified).

## Developer

### [critical] The Georgian rooms page is empty for crawlers that do not run JavaScript (I5, effort M)

Why: Many AI crawlers read only the HTML the server sends. If the text is added later by a script, they see an empty page and cannot quote it.
Where: The page template or plugin that renders /ka/ pages client-side.

```
Make /ka/rooms.html render its full text on the server. Done when `curl -s <url>` shows the room descriptions in the HTML.
```

Done when: Raw HTML word count above 150 on the live URL.

### [critical] hreflang links between language versions are one-way and use an invalid code (G1, G2, effort S)

Why: Search engines ignore hreflang pairs that do not confirm each other, so the wrong language can rank in each market.
Where: Multilingual plugin settings or the head template.

1. Give every language version a full set of alternates, including itself.
2. Use ISO codes: en, ka (add a region only if you target one).
3. Add x-default pointing to the language-selector or main version.
4. Set html lang on every page to match.

Done when: The crawl reports zero hreflang issues.

### [critical] A 'page not found' page answers 200 and sits in the sitemap (I4, I3, P5, effort S)

Why: Search engines treat error pages that claim success as low-quality content, and dead sitemap entries teach them to trust the sitemap less.

```
Return a real 404 (or 410) for /thin.html, or redirect it with a 301 to the offers page. Remove /missing.html and /thin.html from the sitemap.
```

Done when: Every sitemap URL returns 200 and is indexable.

### [important] Titles, descriptions and headings are missing or repeated on 3 of 4 pages (P1, P2, P3, U2, P7, X2, effort M)

Why: Titles and descriptions are the search result itself. When they repeat, engines cannot tell pages apart and rewrite them, usually worse.

```
In the SEO plugin, set a unique title and 70-160 character description for each page. Fix the theme so each page has exactly one H1, a self-referencing canonical without query strings, og:image and a viewport meta tag.
```

Done when: The crawl summary shows zero duplicates and zero missing fields.

### [important] Structured data is broken on the homepage and missing on room pages (S3, S2, P6, effort S)

Why: Markup that does not parse is ignored. Page-level schema tells engines what each page is, and alt text is the only way they know what an image shows.

```
Fix the invalid BreadcrumbList JSON-LD in the homepage head. Add HotelRoom or Product markup with name, description, image and occupancy to each room page, matching the visible text. Add descriptive alt text to content images.
```

Done when: Rich Results Test and validator.schema.org show no errors on the homepage and one room page.

## Site owner

### [important] Search Console, Bing Webmaster Tools and IndexNow are not confirmed (I6, I7, effort S)

Why: These are the only first-party views of what Google and Bing indexed. Bing's index also feeds ChatGPT search and Copilot.

1. Open search.google.com/search-console, confirm the Domain property exists, and submit /sitemap.xml under Sitemaps.
2. Open bing.com/webmasters, choose Import from Google Search Console, and confirm the sitemap shows.
3. Install an IndexNow plugin (or ask the developer) so changed URLs are sent to Bing on publish.

Done when: Both dashboards show the sitemap as 'Success'.

### [important] The booking engine subdomain can be indexed (U5, effort S)

Why: Booking-step pages have nothing to rank and can compete with the main site for the brand name.

1. Ask the booking engine provider to add noindex (meta or X-Robots-Tag) to all booking-step pages.
2. Keep the main site's links to the booking engine as they are.

Done when: The crawl's extra-host check reports the booking URL as not indexable.

### [important] Room pages do not answer the questions guests ask before booking (A2, A3, A4, P4, effort M)

Why: Search engines and AI tools quote pages that state facts plainly. A page that only says 'Rooms' gives them nothing to quote and no reason to send visitors.

1. List the 5 questions guests ask most often (size, beds, view, cancellation, breakfast).
2. Answer each in one or two sentences on the room page, with real numbers.
3. Add an About page naming who runs the property.
4. Link each room page to the other rooms and the booking page.

Done when: Each room page has more than 150 words of specific text and at least 3 internal links.

## Decision needed

### [critical] PerplexityBot is blocked in robots.txt (I2, effort S)

Why: Perplexity fetches pages with this crawler to build its answers. Blocking it removes the site from those answers. Blocking training crawlers such as GPTBot is a separate choice.

1. Decide: should the site appear in Perplexity answers?
2. If yes, ask the developer to remove the PerplexityBot block.
3. Keep or remove the GPTBot block as a separate decision; it affects model training, not ChatGPT search.

Done when: robots.txt allows PerplexityBot.
