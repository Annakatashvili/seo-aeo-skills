# Where fixes live, by platform

Use this to fill each finding's `where` field and to decide its owner. A platform that limits access is a fact about the project, not a fault of the site: never lower a grade because the site runs on a hosted builder. Record what the platform cannot do under "Method and limits" and pick the nearest workaround.

| Platform | Titles, descriptions, canonicals | Schema | robots.txt / sitemap | Redirects | hreflang | Server HTML | Owner usually |
|---|---|---|---|---|---|---|---|
| **WordPress** | SEO plugin (Yoast, Rank Math, SEOPress, AIOSEO) per page; templates in the theme | Plugin schema settings, or a code snippet per template | Plugin generates both; check for two plugins both writing them | Redirect plugin or server config | WPML, Polylang, TranslatePress settings | Usually yes; check page builders and headless themes | Developer for theme/plugins; site owner for per-page text |
| **Shopify** | Theme `theme.liquid` and each product/collection SEO field | Theme JSON-LD (often duplicated by apps: check) | robots.txt.liquid editable; sitemap automatic, not editable | Admin → Navigation → URL redirects | Shopify Markets adds it; verify return links | Yes | Developer for theme; owner for product text |
| **Wix** | Page SEO settings; SEO patterns per page type | SEO settings → structured data markup per page | Built-in; robots.txt editable in SEO settings | SEO → URL redirect manager | Wix Multilingual adds it | Server-rendered by default | Site owner (clicks), sometimes a Wix expert |
| **Squarespace** | Page settings → SEO | Limited automatic schema; custom via code injection (paid plans) | Automatic, not editable | Settings → URL mappings | Not native: separate sites or a translation service | Yes | Site owner |
| **Webflow** | Page settings; CMS template fields | Custom code in page settings or CMS embed | robots.txt and sitemap in SEO settings | Hosting → 301 redirects | Webflow Localization | Yes | Designer or developer |
| **Framer** | Page settings | Custom code | Automatic | Site settings → redirects | Framer locales | Yes | Designer |
| **Custom code** (Next.js, Astro, Nuxt, Rails, Django, Laravel…) | Layout/head component and metadata helpers | JSON-LD helpers or components | Generators or static files | Framework or host config (Vercel, Netlify, Cloudflare, nginx) | Head component or sitemap | Check: SPA routes may render on the client only | Developer or AI coding agent (see `seo-aeo-fix`) |
| **Third-party booking engines, checkouts, schedulers** | Vendor settings, often none | Vendor | Vendor's robots.txt | Vendor | Vendor | Varies | Site owner raises a ticket with the vendor |

## Notes that change findings

- **Two SEO tools writing the same tag** (a plugin and the theme, or two apps) produce duplicate canonicals, titles or JSON-LD. The crawl shows them in `duplicate_meta_tags` and in repeated JSON-LD types. Fix by disabling one source.
- **Hosted sitemaps that include tag, author or attachment pages** are common on WordPress. Exclude thin archive types in the SEO plugin.
- **Client-rendered routes** (React/Vue single-page apps, some page builders) are the most common I5 failure. The fix is server-side rendering or pre-rendering, not a meta tag.
- **CDN and firewall bot protection** (Cloudflare, Sucuri, hosting WAFs) can block AI crawlers that robots.txt allows. The setting is in the CDN dashboard: owner `site-owner`.
- **Booking engines and checkouts on another domain** break analytics attribution unless cross-domain tracking is set up (M2), and their pages are often indexable (U5).
