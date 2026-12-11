#!/usr/bin/env python3
"""Crawl a site's raw HTML and collect technical SEO / AEO evidence.

Sees each page the way a crawler that does not run JavaScript sees it. Read-only:
it sends GET requests and writes one JSON file. Python 3.9+, standard library only.

Examples:
    python3 crawl.py https://example.com --out evidence/crawl.json
    python3 crawl.py https://example.com --sitemap https://example.com/sitemap_index.xml
    python3 crawl.py https://example.com --urls urls.txt --limit 50
    python3 crawl.py https://example.com --extra-host https://app.example.com/login
    python3 crawl.py https://example.com --previous previous-sitemap.xml

What it records per page: status, redirects, title, meta description, canonical,
robots meta and X-Robots-Tag, html lang, viewport, hreflang alternates, Open Graph
and Twitter tags, H1/H2 headings, JSON-LD types and parse errors, images without
alt text, main-content word count (header, nav, footer and aside excluded),
internal links, insecure (http://) resources, and soft-404 hints.

Site-level checks: robots.txt rules per crawler, sitemap health, host and protocol
redirect hops, how the homepage answers each crawler's user agent, llms.txt presence,
hreflang reciprocity, duplicate titles and descriptions, orphan and dead-end pages.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

VERSION = "1.0.0"
UA = f"Mozilla/5.0 (compatible; seo-aeo-audit/{VERSION}; +https://github.com/Annakatashvili/seo-aeo-skills)"

# Crawlers that decide whether a site can appear in search and AI answers.
SEARCH_BOTS = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User",
               "PerplexityBot", "Claude-SearchBot", "Claude-User", "DuckDuckBot", "Applebot"]
# Crawlers that collect model-training data. Blocking them is a business decision, not an error.
TRAINING_BOTS = ["GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Applebot-Extended", "Meta-ExternalAgent"]
UA_STRINGS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
}
SOFT_404_PATTERNS = re.compile(r"\b(page not found|404 error|error 404|doesn.t exist|no longer available|nothing (was )?found)\b", re.I)
DEAD_END_MAX = 2
THIN_WORDS = 150


# ---------------------------------------------------------------- fetching

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener_noredir = urllib.request.build_opener(_NoRedirect)


def fetch(url, ua=UA, timeout=20, follow=True, max_bytes=5_000_000):
    """Return dict(status, url, headers, body, hops, error). Never raises."""
    hops = []
    current = url
    for _ in range(10):
        req = urllib.request.Request(current, headers={"User-Agent": ua, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"})
        try:
            resp = _opener_noredir.open(req, timeout=timeout)
            status, headers = resp.status, resp.headers
            body = resp.read(max_bytes)
        except urllib.error.HTTPError as e:
            status, headers = e.code, e.headers
            body = e.read(max_bytes) if e.fp else b""
        except Exception as e:  # noqa: BLE001 - network failures are evidence
            return {"status": None, "url": current, "headers": {}, "body": "", "hops": hops, "error": str(e)}
        if status in (301, 302, 303, 307, 308) and headers.get("Location"):
            nxt = urljoin(current, headers["Location"])
            hops.append({"from": current, "status": status, "to": nxt})
            if not follow:
                break
            current = nxt
            continue
        charset = headers.get_content_charset() if hasattr(headers, "get_content_charset") else None
        text = body.decode(charset or "utf-8", errors="replace")
        return {"status": status, "url": current, "headers": headers, "body": text, "hops": hops, "error": None}
    return {"status": None, "url": current, "headers": {}, "body": "", "hops": hops,
            "error": "redirect not followed" if not follow else "too many redirects"}


# ---------------------------------------------------------------- url helpers

def host_key(netloc):
    h = netloc.lower().split(":")[0]
    return h[4:] if h.startswith("www.") else h


def norm(url):
    """Compare URLs ignoring scheme, www, fragment and trailing slash."""
    u = urlparse(url)
    path = re.sub(r"/+$", "", u.path) or "/"
    return host_key(u.netloc) + path + ("?" + u.query if u.query else "")


def strip_fragment(url):
    u = urlparse(url)
    return urlunparse(u._replace(fragment=""))


# ---------------------------------------------------------------- sitemap

LOC_RE = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\s\]]+)", re.I)


def parse_sitemap_xml(body):
    """Return (kind, [(loc, lastmod)]) where kind is 'index' or 'urlset'."""
    kind = "index" if re.search(r"<sitemapindex", body, re.I) else "urlset"
    entries = []
    blocks = re.findall(r"<(?:url|sitemap)>(.*?)</(?:url|sitemap)>", body, re.S | re.I)
    for block in blocks:
        loc = LOC_RE.search(block)
        if loc:
            lm = re.search(r"<lastmod>\s*([^<\s]+)", block, re.I)
            entries.append((loc.group(1).strip(), lm.group(1) if lm else ""))
    if not entries:
        entries = [(m, "") for m in LOC_RE.findall(body)]
    return kind, entries


def read_sitemaps(urls, limit):
    """Follow sitemap indexes. Returns (entries {url: lastmod}, report)."""
    out, report, seen = {}, [], set()
    queue = list(urls)
    while queue and len(out) < limit:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        r = fetch(sm)
        ctype = r["headers"].get("Content-Type", "") if r["headers"] else ""
        item = {"url": sm, "status": r["status"], "content_type": ctype, "error": r["error"], "redirect_hops": len(r["hops"])}
        if r["status"] != 200:
            report.append(item)
            continue
        kind, entries = parse_sitemap_xml(r["body"])
        item.update({"kind": kind, "entries": len(entries)})
        report.append(item)
        if kind == "index":
            queue.extend(loc for loc, _ in entries)
        else:
            for loc, lm in entries:
                if len(out) >= limit:
                    break
                out.setdefault(loc, lm)
    return out, report


# ---------------------------------------------------------------- html parsing

class PageParser(HTMLParser):
    BOILERPLATE = {"header", "nav", "footer", "aside"}
    SKIP = {"script", "style", "noscript", "template", "svg"}

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.title, self._titles = "", 0
        self.meta, self.meta_dupes = {}, Counter()
        self.links, self.hreflang = {}, []
        self.html_lang = ""
        self.h1, self.h1_text, self.h2_text, self.h3 = 0, [], [], 0
        self.jsonld, self.imgs, self.imgs_bad_alt = [], 0, 0
        self.internal, self.external = set(), set()
        self.insecure = set()
        self.words_all = self.words_main = 0
        self._capture = None
        self._buf = ""
        self._skip = 0
        self._boiler = 0
        self._in_head = True
        self._has_main = False
        self._main_depth = 0
        self.words_in_main_tag = 0

    def _abs(self, href):
        return strip_fragment(urljoin(self.base, href.strip()))

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.html_lang = a.get("lang", "")
        elif tag == "body":
            self._in_head = False
        if tag in self.SKIP:
            if tag == "script" and a.get("type", "").lower() == "application/ld+json":
                self._capture, self._buf = "jsonld", ""
            else:
                self._skip += 1
            if tag == "script" and a.get("src", "").startswith("http://"):
                self.insecure.add(a["src"])
            return
        if tag in self.BOILERPLATE:
            self._boiler += 1
        if tag == "main" or a.get("role") == "main":
            self._has_main = True
            self._main_depth += 1
        if tag == "title" and self._in_head and not self._skip:
            self._titles += 1
            if self._titles == 1:
                self._capture, self._buf = "title", ""
        elif tag == "h1":
            self.h1 += 1
            self._capture, self._buf = "h1", ""
        elif tag == "h2":
            self._capture, self._buf = "h2", ""
        elif tag == "h3":
            self.h3 += 1
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or a.get("http-equiv") or "").lower()
            if key:
                self.meta_dupes[key] += 1
                self.meta.setdefault(key, a.get("content", ""))
        elif tag == "link":
            rel = a.get("rel", "").lower()
            href = a.get("href", "")
            if rel == "alternate" and a.get("hreflang"):
                self.hreflang.append({"lang": a["hreflang"], "href": self._abs(href)})
            elif rel:
                for r in rel.split():
                    self.links.setdefault(r, self._abs(href) if href else "")
            if href.startswith("http://") and rel in ("stylesheet", "preload", "icon"):
                self.insecure.add(href)
        elif tag == "img":
            self.imgs += 1
            alt = a.get("alt")
            src = a.get("src", "")
            if src.startswith("http://"):
                self.insecure.add(src)
            if alt is None:
                self.imgs_bad_alt += 1
            else:
                alt_s = alt.strip().lower()
                stem = src.split("?")[0].rsplit("/", 1)[-1].lower()
                if alt_s and (re.search(r"\.(png|jpe?g|webp|gif|svg|avif)$", alt_s) or alt_s == stem.rsplit(".", 1)[0] and re.search(r"[-_\d]", alt_s) and " " not in alt_s):
                    self.imgs_bad_alt += 1
        elif tag == "a" and a.get("href"):
            href = a["href"].strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#")):
                return
            absu = self._abs(href)
            u = urlparse(absu)
            if u.scheme not in ("http", "https"):
                return
            if host_key(u.netloc) == host_key(urlparse(self.base).netloc):
                self.internal.add(absu)
            else:
                self.external.add(absu)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            if tag == "script" and self._capture == "jsonld":
                self.jsonld.append(self._buf)
                self._capture = None
            else:
                self._skip = max(0, self._skip - 1)
            return
        if tag == "head":
            self._in_head = False
        if tag in self.BOILERPLATE:
            self._boiler = max(0, self._boiler - 1)
        if tag == "main":
            self._main_depth = max(0, self._main_depth - 1)
        if tag == "title" and self._capture == "title":
            self.title, self._capture = " ".join(self._buf.split()), None
        elif tag == "h1" and self._capture == "h1":
            self.h1_text.append(" ".join(self._buf.split()))
            self._capture = None
        elif tag == "h2" and self._capture == "h2":
            self.h2_text.append(" ".join(self._buf.split()).rstrip("#¶§ ").strip())
            self._capture = None

    def handle_data(self, data):
        if self._capture:
            self._buf += data
        if self._skip or self._capture == "jsonld":
            return
        n = len(data.split())
        self.words_all += n
        if not self._boiler:
            self.words_main += n
        if self._main_depth:
            self.words_in_main_tag += n

    @property
    def main_words(self):
        """Words in <main> if the page has one, else everything outside header/nav/footer/aside."""
        return self.words_in_main_tag if self._has_main else self.words_main


def jsonld_summary(blocks):
    types, errors, orgs = set(), 0, []

    def walk(node):
        if isinstance(node, dict):
            t = node.get("@type")
            for x in (t if isinstance(t, list) else [t] if t else []):
                types.add(str(x))
                if str(x) in ("Organization", "LocalBusiness", "Person", "Corporation", "Hotel", "Restaurant", "Store"):
                    orgs.append({"type": str(x), "name": node.get("name"), "url": node.get("url"),
                                 "logo": bool(node.get("logo") or node.get("image")),
                                 "sameAs": node.get("sameAs") if isinstance(node.get("sameAs"), list) else ([node["sameAs"]] if node.get("sameAs") else []),
                                 "address": bool(node.get("address")), "telephone": node.get("telephone")})
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for b in blocks:
        try:
            walk(json.loads(b.strip()))
        except ValueError:
            errors += 1
    return sorted(types), errors, orgs


# ---------------------------------------------------------------- page sweep

def crawl_page(url, lastmod=None):
    r = fetch(url)
    page = {"url": url}
    if lastmod is not None:
        page["sitemap_lastmod"] = lastmod
    if r["error"] and r["status"] is None:
        page["error"] = r["error"]
        page["redirect_hops"] = r["hops"]
        return page, set()
    headers = r["headers"]
    ctype = headers.get("Content-Type", "") if headers else ""
    page.update({"status": r["status"], "final_url": r["url"], "redirect_hops": r["hops"],
                 "content_type": ctype, "x_robots_tag": headers.get("X-Robots-Tag", "") if headers else ""})
    if "html" not in ctype.lower():
        page["non_html"] = True
        return page, set()
    p = PageParser(r["url"])
    try:
        p.feed(r["body"])
    except Exception as e:  # noqa: BLE001 - malformed HTML is evidence
        page["parse_error"] = str(e)
    types, bad, orgs = jsonld_summary(p.jsonld)
    desc = p.meta.get("description", "")
    self_keys = {norm(url), norm(r["url"])}
    out_links = sorted(h for h in p.internal if norm(h) not in self_keys)
    visible = re.sub(r"<[^>]+>", " ", r["body"][:200000])
    page.update({
        "title": p.title, "title_len": len(p.title), "title_tags": p._titles,
        "description": desc, "description_len": len(desc),
        "canonical": p.links.get("canonical", ""),
        "robots_meta": p.meta.get("robots", ""), "googlebot_meta": p.meta.get("googlebot", ""),
        "html_lang": p.html_lang, "viewport": p.meta.get("viewport", ""),
        "hreflang": p.hreflang,
        "og": {k: v for k, v in p.meta.items() if k.startswith("og:")},
        "twitter_card": p.meta.get("twitter:card", ""),
        "duplicate_meta": sorted(k for k, n in p.meta_dupes.items() if n > 1 and k not in ("og:image", "og:locale:alternate", "article:tag")),
        "h1_count": p.h1, "h1": p.h1_text[:3], "h2": p.h2_text[:25], "h3_count": p.h3,
        "h2_questions": sum(1 for h in p.h2_text if h.endswith("?")),
        "jsonld_types": types, "jsonld_errors": bad, "entities": orgs,
        "images": p.imgs, "images_bad_alt": p.imgs_bad_alt,
        "words_total": p.words_all, "words_main": p.main_words,
        "internal_links_out": len(out_links), "internal_links": out_links,
        "external_links_out": len(p.external),
        "insecure_resources": sorted(p.insecure)[:20] if r["url"].startswith("https://") else [],
        "soft_404_hint": r["status"] == 200 and bool(SOFT_404_PATTERNS.search(p.title + " " + " ".join(p.h1_text) + " " + visible[:3000]) and p.main_words < 300),
    })
    return page, p.internal


# ---------------------------------------------------------------- site checks

def robots_report(origin):
    r = fetch(origin + "/robots.txt")
    rep = {"status": r["status"], "error": r["error"], "sitemaps": [], "search_bots": {}, "training_bots": {}}
    if r["status"] != 200:
        return rep, None
    body = r["body"]
    rep["sitemaps"] = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", body)
    rep["size_bytes"] = len(body.encode())
    rp = RobotFileParser()
    rp.parse(body.splitlines())
    for bot in SEARCH_BOTS:
        rep["search_bots"][bot] = "allowed" if rp.can_fetch(bot, origin + "/") else "blocked"
    for bot in TRAINING_BOTS:
        rep["training_bots"][bot] = "allowed" if rp.can_fetch(bot, origin + "/") else "blocked"
    rep["blocks_everything_for_all"] = not rp.can_fetch("*", origin + "/")
    return rep, rp


def host_variants(base):
    u = urlparse(base)
    bare = host_key(u.netloc)
    port = (":" + str(u.port)) if u.port else ""
    hosts = [bare + port] if re.fullmatch(r"[\d.]+|localhost", bare) else [bare + port, "www." + bare + port]
    out = {}
    for scheme in ("http", "https"):
        for host in hosts:
            v = f"{scheme}://{host}/"
            r = fetch(v)
            out[v] = {"final": r["url"], "final_status": r["status"], "hops": [{"status": h["status"], "to": h["to"]} for h in r["hops"]], "error": r["error"]}
    return out


def bot_access(url):
    res = {}
    for bot, ua in UA_STRINGS.items():
        r = fetch(url, ua=ua)
        res[bot] = {"status": r["status"], "words": len(re.sub(r"<[^>]+>", " ", r["body"]).split()) if r["body"] else 0, "error": r["error"]}
    return res


def simple_get(url):
    r = fetch(url)
    ctype = r["headers"].get("Content-Type", "") if r["headers"] else ""
    return {"url": url, "status": r["status"], "content_type": ctype, "bytes": len(r["body"]),
            "first_line": r["body"].strip().splitlines()[0][:200] if r["status"] == 200 and r["body"].strip() else ""}


def extra_host_check(url):
    page, _ = crawl_page(url)
    u = urlparse(page.get("final_url", url))
    rep, rp = robots_report(f"{u.scheme}://{u.netloc}")
    blocked = bool(rp and not rp.can_fetch("Googlebot", page.get("final_url", url)))
    noindex = "noindex" in (page.get("robots_meta", "") + " " + page.get("x_robots_tag", "")).lower()
    return {"url": url, "status": page.get("status"), "final_url": page.get("final_url"),
            "robots_meta": page.get("robots_meta", ""), "x_robots_tag": page.get("x_robots_tag", ""),
            "blocked_by_robots_txt": blocked, "indexable": (page.get("status") or 0) < 400 and not noindex and not blocked}


def previous_check(source, limit):
    if os.path.isfile(source):
        with open(source, encoding="utf-8") as f:
            _, entries = parse_sitemap_xml(f.read())
        urls = [loc for loc, _ in entries]
    else:
        urls = list(read_sitemaps([source], limit)[0])
    bad = []
    for u in urls[:limit]:
        r = fetch(u)
        if r["status"] is None or r["status"] >= 400:
            bad.append({"url": u, "final": r["url"], "status": r["status"], "hops": len(r["hops"])})
        elif any(h["status"] in (302, 303, 307) for h in r["hops"]):
            bad.append({"url": u, "final": r["url"], "status": r["status"], "temporary_redirect": True})
    return {"checked": min(len(urls), limit), "problems": bad}


# ---------------------------------------------------------------- summary

def summarize(pages, sitemap_urls):
    ok = [p for p in pages if "error" not in p and not p.get("non_html")]
    html200 = [p for p in ok if p.get("status") == 200]
    noindex = {p["url"] for p in html200 if "noindex" in (p["robots_meta"] + " " + p["googlebot_meta"] + " " + p["x_robots_tag"]).lower()}
    indexable = [p for p in html200 if p["url"] not in noindex]
    titles = Counter(p["title"] for p in indexable if p["title"])
    descs = Counter(p["description"] for p in indexable if p["description"])
    linked = set()
    for p in ok:
        linked.update(norm(h) for h in p.get("internal_links", []))
    by_norm = {norm(p.get("final_url", p["url"])): p for p in html200}

    # hreflang reciprocity among crawled pages
    hreflang_issues = []
    for p in html200:
        if not p["hreflang"]:
            continue
        own = norm(p["final_url"])
        if own not in {norm(h["href"]) for h in p["hreflang"]}:
            hreflang_issues.append({"url": p["url"], "issue": "no self-referencing hreflang"})
        for h in p["hreflang"]:
            if not re.fullmatch(r"(x-default|[a-zA-Z]{2,3}(-[a-zA-Z]{4})?(-([a-zA-Z]{2}|\d{3}))?)", h["lang"]):
                hreflang_issues.append({"url": p["url"], "issue": f"invalid hreflang code '{h['lang']}'"})
            target = by_norm.get(norm(h["href"]))
            if target is not None and own not in {norm(x["href"]) for x in target["hreflang"]}:
                hreflang_issues.append({"url": p["url"], "issue": f"{h['href']} does not link back"})

    clusters = [p for p in html200 if p["hreflang"]]
    if clusters and not any(h["lang"].lower() == "x-default" for p in clusters for h in p["hreflang"]):
        hreflang_issues.append({"url": "(site)", "issue": "no x-default alternate on any page"})

    canon_off = []
    for p in indexable:
        c = p["canonical"]
        if c and norm(c) != norm(p["final_url"].split("?")[0]):
            canon_off.append({"url": p["url"], "canonical": c})
    hosts = Counter(urlparse(p["canonical"]).netloc for p in indexable if p["canonical"])

    s = {
        "pages_crawled": len(pages),
        "fetch_errors": [p["url"] for p in pages if "error" in p],
        "non_html": sum(1 for p in pages if p.get("non_html")),
        "status_counts": dict(Counter(str(p.get("status")) for p in pages if "error" not in p)),
        "redirected_urls": [p["url"] for p in ok if p.get("redirect_hops")],
        "noindex_pages": sorted(noindex),
        "indexable_pages": len(indexable),
        "soft_404_hints": [p["url"] for p in html200 if p.get("soft_404_hint")],
        "missing_title": [p["url"] for p in indexable if not p["title"]],
        "duplicate_titles": {t: n for t, n in titles.items() if n > 1},
        "title_too_long_over_65": sum(1 for p in indexable if p["title_len"] > 65),
        "title_too_short_under_20": sum(1 for p in indexable if 0 < p["title_len"] < 20),
        "missing_description": sum(1 for p in indexable if not p["description"]),
        "duplicate_descriptions": sum(n for n in descs.values() if n > 1),
        "description_equals_title": sum(1 for p in indexable if p["description"] and p["description"].strip() == p["title"].strip()),
        "description_outside_70_160": sum(1 for p in indexable if p["description"] and not 70 <= p["description_len"] <= 160),
        "missing_canonical": [p["url"] for p in indexable if not p["canonical"]],
        "canonical_not_self": canon_off[:50],
        "canonical_with_query": sum(1 for p in indexable if "?" in p["canonical"]),
        "canonical_hosts": dict(hosts),
        "og_url_mismatch": sum(1 for p in indexable if p["og"].get("og:url") and p["canonical"] and norm(p["og"]["og:url"]) != norm(p["canonical"])),
        "missing_og_image": sum(1 for p in indexable if not p["og"].get("og:image")),
        "shared_og_image_top": Counter(p["og"].get("og:image") for p in indexable if p["og"].get("og:image")).most_common(1),
        "h1_not_exactly_one": [p["url"] for p in indexable if p["h1_count"] != 1],
        "missing_html_lang": sum(1 for p in indexable if not p["html_lang"]),
        "html_langs": dict(Counter(p["html_lang"].lower() for p in indexable if p["html_lang"])),
        "missing_viewport": sum(1 for p in indexable if not p["viewport"]),
        "pages_with_hreflang": sum(1 for p in indexable if p["hreflang"]),
        "hreflang_issues": hreflang_issues[:100],
        "no_jsonld": sum(1 for p in indexable if not p["jsonld_types"]),
        "jsonld_types_sitewide": dict(Counter(t for p in indexable for t in p["jsonld_types"])),
        "jsonld_parse_errors": [p["url"] for p in indexable if p["jsonld_errors"]],
        "images_total": sum(p["images"] for p in indexable),
        "images_bad_alt": sum(p["images_bad_alt"] for p in indexable),
        "thin_pages_under_150_main_words": [p["url"] for p in indexable if p["words_main"] < THIN_WORDS],
        "low_raw_html_text_under_50_words": [p["url"] for p in indexable if p["words_total"] < 50],
        "orphans": [p["url"] for p in indexable if norm(p["url"]) not in linked and norm(p["final_url"]) not in linked],
        "dead_ends": [p["url"] for p in indexable if p["internal_links_out"] <= DEAD_END_MAX],
        "insecure_resource_pages": [p["url"] for p in indexable if p["insecure_resources"]],
        "duplicate_meta_tags": {p["url"]: p["duplicate_meta"] for p in indexable if p["duplicate_meta"]},
        "h2_question_share": round(sum(p["h2_questions"] for p in indexable) / max(1, sum(len(p["h2"]) for p in indexable)), 2),
    }
    if sitemap_urls:
        s["sitemap_entries_not_200"] = [p["url"] for p in pages if "error" in p or p.get("status") != 200 or p.get("redirect_hops")][:100]
        s["sitemap_entries_noindex"] = sorted(noindex)
        s["sitemap_missing_lastmod"] = sum(1 for p in pages if p.get("sitemap_lastmod") == "")
        lm = Counter(p.get("sitemap_lastmod", "")[:10] for p in pages if p.get("sitemap_lastmod"))
        top = lm.most_common(1)
        s["sitemap_lastmod_same_day_share"] = round(top[0][1] / max(1, sum(lm.values())), 2) if top else None
        s["sitemap_crawled"] = len(pages)
    return s


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="homepage URL, e.g. https://example.com")
    ap.add_argument("--sitemap", action="append", default=[], help="sitemap URL (repeatable). Default: robots.txt Sitemap lines, then /sitemap.xml")
    ap.add_argument("--urls", help="file with one URL per line, or comma-separated list; skips the sitemap")
    ap.add_argument("--limit", type=int, default=300, help="max pages to crawl (default 300)")
    ap.add_argument("--workers", type=int, default=4, help="parallel requests (default 4; keep it low on small hosts)")
    ap.add_argument("--delay", type=float, default=0.0, help="seconds to wait between requests per worker")
    ap.add_argument("--extra-host", action="append", default=[], metavar="URL", help="app/login/staging URL to check is kept out of the index")
    ap.add_argument("--previous", metavar="FILE_OR_URL", help="older sitemap: every old URL is followed to catch 4xx and temporary redirects")
    ap.add_argument("--no-site-checks", action="store_true", help="skip robots, host, bot and llms.txt checks")
    ap.add_argument("--out", default="crawl.json")
    args = ap.parse_args()

    base = args.site if "://" in args.site else "https://" + args.site
    bu = urlparse(base)
    origin = f"{bu.scheme}://{bu.netloc}"
    result = {"tool": "seo-aeo-audit crawl.py", "version": VERSION, "site": base,
              "crawled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "method": "raw HTML, no JavaScript"}

    log = lambda m: print(m, file=sys.stderr)  # noqa: E731
    rp = None
    if not args.no_site_checks:
        log("Checking robots.txt, hosts, crawler access, llms.txt ...")
        result["robots_txt"], rp = robots_report(origin)
        result["host_variants"] = host_variants(base)
        result["bot_access_homepage"] = bot_access(origin + "/")
        result["ai_files"] = {name: simple_get(origin + name) for name in ("/llms.txt", "/llms-full.txt")}

    lastmods, source = {}, "url list"
    if args.urls:
        urls = (open(args.urls, encoding="utf-8").read().split() if os.path.isfile(args.urls) else [u.strip() for u in args.urls.split(",") if u.strip()])
        urls = [u for u in urls if not u.startswith("#")][: args.limit]
    else:
        sms = args.sitemap or (result.get("robots_txt", {}).get("sitemaps") or [origin + "/sitemap.xml"])
        lastmods, result["sitemaps"] = read_sitemaps(sms, args.limit)
        urls, source = list(lastmods), "sitemap"
        if not urls:
            source = "homepage links (no usable sitemap)"
            urls = [origin + "/"]
    result["source"] = source
    log(f"Crawling up to {args.limit} pages from {source} with {args.workers} workers ...")

    pages, done = [], set()
    queue = list(dict.fromkeys(urls))
    expand = source.startswith("homepage")

    def job(u):
        if args.delay:
            time.sleep(args.delay)
        return crawl_page(u, lastmods.get(u) if source == "sitemap" else None)

    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        while queue and len(pages) < args.limit:
            batch = []
            while queue and len(batch) + len(pages) < args.limit:
                u = queue.pop(0)
                if norm(u) in done:
                    continue
                done.add(norm(u))
                batch.append(u)
            for page, links in ex.map(job, batch):
                pages.append(page)
                log(f"  [{len(pages)}] {page.get('status', 'ERR')} {page['url']}")
                if expand:
                    queue.extend(h for h in sorted(links) if norm(h) not in done and not re.search(r"\.(pdf|jpe?g|png|gif|webp|zip|xml)$", h, re.I))

    result["summary"] = summarize(pages, source == "sitemap")
    if args.extra_host:
        result["extra_hosts"] = [extra_host_check(u) for u in args.extra_host]
    if args.previous:
        result["previous_sitemap"] = previous_check(args.previous, args.limit)
    result["pages"] = pages

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)
    print(json.dumps({"site": result["site"], "source": result["source"], "summary": result["summary"]}, indent=2, default=str))
    log(f"Saved {args.out}")


if __name__ == "__main__":
    main()
