---
name: aeo-page-optimizer
description: Reviews and rewrites a single web page (or a draft) so search engines and AI answer engines can find, trust and quote it, without inventing facts. Produces a scored review, a revised version with answer-first sections, real questions answered, specific facts, matching schema, and a list of facts the owner must supply. Use when asked to optimize a page for AEO, GEO or AI search, make a page quotable by ChatGPT or Perplexity, improve a service, product, location or blog page for SEO, or review a draft before publishing.
---

# AEO page optimizer

Make one page the clearest, most specific and most quotable answer to the questions it targets. A page earns citations by being specific and verifiable, not by formatting tricks.

## Inputs

- The page: a live URL, pasted text, or a draft file. For a live URL, read both the raw HTML (what non-JavaScript crawlers see) and the visible page.
- The page's job: who it is for and the action it should lead to. Ask if unclear.
- Target questions: from Search Console queries for this URL if a connector is available, the owner's sales and support questions, and "People also ask" style questions. Do not quote search volumes unless a real data source provides them.
- Fact sources: the site itself, documents the owner provides, and the owner's answers. Nothing else becomes a fact on the page.

## Step 1: Review against the checklist

Score the page with `references/page-checklist.md` (pass, partial, fail per item, with the sentence or element that proves it). Keep the evidence level visible: items marked *experimental* are suggestions, never requirements.

## Step 2: Map questions to sections

List the 5–10 questions the page should answer. For each: does the page answer it now (quote the line), partially, or not at all? Group them into sections; each section gets a descriptive heading (a question where it reads naturally).

## Step 3: Rewrite

Write the revised page (or the changed sections only, if the user asked for a light edit):
- **Opening:** one or two sentences that say what this is, for whom, and the main answer. It must make sense if quoted alone.
- **Each section:** the direct answer first, then the detail, evidence and examples.
- **Specifics over adjectives:** numbers, ranges, dimensions, timings, policies, names, steps. Replace "fast delivery" with the actual delivery time if the owner has given it; otherwise insert a visible `[FACT NEEDED: delivery time]` marker and list it.
- **Proof:** link statistics to their source; add first-hand detail (process, cases, photos, data) the owner can supply.
- **Structure:** short paragraphs; lists for steps and options; tables for comparisons and specifications.
- **Trust:** who wrote or stands behind the page, and when it was updated, where the page type calls for it.
- **Internal links:** to 2–4 related pages and to the page this one supports, with descriptive anchor text.
- **Voice:** the brand's existing voice. No hype words, no claims of being "the best" without evidence, no promises of outcomes.

## Step 4: Metadata and markup

- Title (unique; subject first) and meta description (specific, roughly 70–160 characters).
- JSON-LD matching the visible content only: the page type (Article, Product, Service, LocalBusiness subtype, Event, Course…), BreadcrumbList if nested, and FAQPage only if the Q&A is visible (note that Google shows FAQ rich results only for a narrow set of sites; the visible answers are what matter).
- Alt text for each content image.

## Step 5: Deliver

1. The review table with scores and evidence.
2. The revised page, ready to paste (Markdown or HTML, matching how the site is edited).
3. Title, description and JSON-LD.
4. **Facts needed from the owner**: every `[FACT NEEDED]` marker, as a numbered list. The page is not final while any remain; say so.
5. One line on how to measure it: the Search Console queries and page to watch, and when (four to six weeks).

## Rules

- Never invent facts, figures, reviews, quotes, credentials or customer names.
- Never make content visible only to crawlers, or markup that says something the page does not.
- Do not remove content that ranks today without saying so; check Search Console for the page's current queries first if available.
- Never promise rankings or AI citations.
