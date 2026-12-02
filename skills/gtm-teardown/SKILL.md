---
name: gtm-teardown
description: End-to-end teardown of any company's go-to-market from public data, starting from its domain. Finds cold-email lookalike domains with inbox and volume estimates, inbound and conversion setup, site stack and tracking (ad pixels, retargeting, visitor ID), Meta, LinkedIn and Google ads, SEO and content cadence, AI search visibility (AEO/GEO), founder and social content, hiring signals, events, partnerships, PR and reviews, then synthesizes the GTM motion, ICP, timeline, gaps and opportunities. Use whenever someone wants to know how a startup or competitor gets customers, e.g. "what is X's GTM", "are they doing cold outbound", "do they run ads", "reverse-engineer their growth", "competitive GTM analysis", "prep for an interview or pitch at X", even if they just paste a URL and ask what the company does to grow.
---

# GTM teardown

Reconstruct how a company acquires customers using only what the public internet
reveals: DNS, the website's own code, ad libraries, SEO tools, job posts, social
posts and company databases. The output is an evidence-backed picture of every
channel they run, how hard they run it, since when, aimed at whom, and where the
gaps are.

The value of a teardown is that every claim can be traced to evidence. A guess
presented as a fact sinks the reader's credibility the moment the company
corrects it, so label confidence on everything (see "Evidence rules").

## Inputs to settle first

- **Target.** A domain is best. If given a name, resolve the domain first
  (company databases, search). Watch for name collisions: "Poka" and "Poka Labs"
  are different companies, so confirm what the target actually sells.
- **Purpose.** Competitive intel, interview prep, investment, or a pitch to the
  company changes what to emphasize in the synthesis. Infer it from context; ask
  only if it would change the work.
- **Comparison set.** If the user names peers, run the same checks on each and
  build a side-by-side table.

Create a working folder (scratchpad if available) for raw outputs. Every script
below can write JSON with `--json` so the evidence stays inspectable.

## Cost and tool discipline

Free sources first (DNS, the site, ad library pages, YC/job boards). Paid calls
(scraping actors, data-provider credits) come after, once you know they are needed.
Before a batch of paid calls, tell the user roughly what it will cost. Never
blindly retry a paid call that errored with a dropped connection, because it may
already have been charged; check the run or usage first.

Work with whatever tools this session has. Only the bundled scripts, web search
and a browser are needed; every paid provider below is optional and speeds up or
deepens one phase. If the user names a preferred tool or provider, use theirs.
- SEO and AI visibility data: if Apify is connected, the actors
  `pro100chok/semrush-scraper` and `radeance/ahrefs-scraper` (input shapes in
  `references/channels.md`). Any Semrush, Ahrefs, Similarweb or similar access
  the user has works too. Without one, use `site.json` (sitemap, cadence, AI
  crawler rules) and web search, and mark traffic and backlink numbers as not
  verified.
- Ads: the public ad library pages via a browser tool (free). Apify actors add
  bulk detail.
- Company data: a company-data MCP such as Crustdata (`company_identify_v2` is
  free; `company_enrich_v2` with explicit `fields`), or Crunchbase, Apollo,
  Clay and the like. Large responses should be saved to a file and parsed with
  Python using `json.JSONDecoder().raw_decode`. Without one, use the company
  site, YC page, LinkedIn page and news search.
- If a tool is unavailable, say so in the report's "Not verified" section rather
  than silently skipping the channel.

## Workflow

Run phases 1–3 first; they are fast, free and shape everything after. Phases
4–10 can run in parallel (subagents work well here for a large teardown). Read
`references/channels.md` for the exact how-to of any phase, and
`references/inference.md` before estimating volumes or reading ambiguous data.

### 1. Identity and company basics
Who they are, what they sell, to whom, stage, team, funding, founders and their
backgrounds, headcount trend, follower trend, web traffic and its sources.
Sources: a company-data provider if available (e.g. Crustdata enrich with
`basic_info, headcount, funding, people, followers, web_traffic, seo, hiring,
competitors`), the YC company page if any, Crunchbase / news via search, the
site's own copy. Note pivots: old launch posts and backlink
anchors often describe a previous product.

### 2. Domain and email infrastructure
```bash
python3 <skill>/scripts/dns_recon.py example.com --json dns.json
```
Gives mailbox provider, every sending service in SPF (marketing automation,
support desk, transactional email), DMARC posture, DKIM selectors, verification
tokens (each names a SaaS tool they use), registration history, and subdomains
from certificate transparency mapped to services (app hosting, auth, docs,
status page, trust center, content vendors, landing-page builders).

### 3. Cold outbound detection
```bash
python3 <skill>/scripts/lookalike_sweep.py example.com --json lookalikes.json
```
Default mode checks ~1,000 name variants on .com/.co/.io in 1–3 minutes. Use
`--deep` (about 8,000 names on 6 TLDs, 6–10 minutes) in the background when the
first pass finds anything or the company is clearly outbound-heavy. Add
`--brand` for extra stems (product names, old company names) and `--extra` for
hand-picked guesses.

Interpret: lookalikes that redirect to the main site and receive mail are
sending domains. The script groups them into purchase waves by registration day
and mail setup, and estimates inboxes and daily volume. A new wave means they
scaled outbound on that date; sending starts 2–4 weeks later after warm-up.
Also check `dns.json` subdomains and lookalike subdomains for custom tracking
domains, which can name the sequencing tool.

### 4. Website, inbound and conversion
```bash
python3 <skill>/scripts/site_stack.py https://example.com --json site.json
```
Then open the site in the browser tool and walk the buyer path: homepage CTA,
pricing page (public price = sales-assist or PLG; "contact us" = sales-led),
demo or booking flow (who you book with tells you who sells), forms, chat,
free trial or signup (an `app.` subdomain plus Stripe suggests self-serve),
waitlists, lead magnets, case studies and logos, comparison pages. Do not submit
forms or create accounts; observing is enough.

Key questions: Can they retarget visitors (ad pixels present)? Do they identify
visitors (RB2B, Clearbit, 6sense...)? Is there proof (case studies, logos,
reviews)? What is the single primary conversion action?

### 5. Paid acquisition
Meta Ad Library, LinkedIn Ad Library (search by the LinkedIn company ID, found
in the company page source or a data provider's `professional_network_id`),
Google Ads Transparency Center (by domain). Capture
for each ad: start and end date, active status, format, copy, offer, CTA,
landing URL, platforms, and the paying entity (an agency as payer reveals they
outsource ads). Spend, reach and targeting are hidden for US-only ads; say so
rather than guessing. Also check X, Reddit and YouTube if the audience fits.

### 6. SEO and content
Semrush and Ahrefs data (via Apify or your own access): authority, organic
keywords and their trend, branded vs non-branded traffic, top keywords and positions, paid keywords,
referring domains (count only dofollow and real sites; most raw backlinks are
spam), top real backlinks (guest posts, directories, investor pages, launch
coverage). From `site.json`: sitemap sections, publishing cadence, content
vendor fingerprints, programmatic or comparison pages. Judge whether content
targets the problems buyers search for or just the brand.

### 7. AI search (AEO / GEO)
`robots.txt` AI crawler rules and `llms.txt` from `site.json`; if available,
the Ahrefs actor with `keyword` = brand for AI Overview / AI Mode citations and
the Semrush `ai_visibility` fields. If an AI visibility tracker is available,
or you can query the assistants directly, run 10–20 buyer-intent prompts across
ChatGPT, Perplexity and Google AI and record whether the company or competitors
are named. Watch for brand-name
collisions inflating results (a word in another language, an unrelated company).

### 8. Social and founder-led content
Company page and founders' LinkedIn (Crustdata social posts, or the browser):
posting cadence, formats, topics, engagement, whether posts carry offers or
CTAs, follower growth bursts (often tied to launches or ad campaigns). Also X,
YouTube, podcasts, newsletters (Substack, beehiiv), and employee advocacy.

### 9. Hiring as a roadmap signal
Job boards (Greenhouse, Lever, Ashby, Workable public APIs; YC jobs; Crustdata
job search). Roles reveal the next GTM moves: SDR/BDR = scaling outbound; AE or
sales leader = moving off founder-led sales; field sales or "trade show travel"
= events; growth/performance marketer = paid; content/SEO hire = inbound;
partnerships manager = channel; customer success / forward-deployed = complex
onboarding. Read the job text for ICP language, tools used, and traction claims
("design partners", "waitlist", customer counts).

### 10. Events, community, partnerships, PR and reviews
Web search for the company and founders as speakers, sponsors or exhibitors;
webinars; podcasts; press releases and funding coverage; launches (Product
Hunt, Hacker News, YC Launch); integrations or marketplace listings; partner or
affiliate programs (PartnerStack and similar in `site.json`); review sites (G2,
Capterra); communities (Slack, Discord, Reddit, forums). Each is a channel or a
missing channel.

### 11. Synthesis
Build the report with `references/report-template.md`. The heart of it:
- **Channel map**: every channel with status (live, paused, tested, absent),
  evidence, start date, intensity, and confidence.
- **Timeline**: dated GTM moves in order (domain purchases, ad bursts, content
  sprints, hires, launches). Overlaps reveal coordinated campaigns, such as
  LinkedIn ads running the same weeks cold email started.
- **Motion and ICP**: which motion dominates (founder-led sales, outbound-led,
  inbound/content, PLG, paid, partner, community, field/ABM) and who they target,
  inferred from ad copy, site copy, job posts and case studies.
- **Gaps and opportunities**: where good-fit buyers fall through (no proof, no
  tracking, untargeted outbound, invisible in AI answers, no warm channels).
- **Not verified**: what public data can't show, so the reader knows the limits.

Offer to turn the report into a slide deck if the user is presenting it.

## Evidence rules

- Tag every claim **Confirmed** (directly observed), **Inferred** (strong
  pattern, e.g. lookalikes registered the same minute with the same mail setup
  are one batch) or **Hypothesis** (plausible story, e.g. why an ad campaign
  stopped). Never upgrade a hypothesis to a fact.
- Date everything and say how recent it is. A channel seen once in March is not
  the same as one running now.
- Estimates carry ranges and the method behind them (`references/inference.md`).
- Report absences as findings: "no ad pixels on the site" is evidence that they
  cannot retarget visitors.
- Public data only. Don't contact the company, submit forms, sign up with
  invented identities or use anyone's credentials. Keep personal data to
  business roles; don't compile private details about individuals.

## Bundled files

- `scripts/dns_recon.py`: phase 2.
- `scripts/lookalike_sweep.py`: phase 3.
- `scripts/site_stack.py`: phase 4 plus content and AI-readiness data.
- `scripts/signatures.py`: the fingerprint tables the scripts use. Add new
  tools here when you identify one by hand.
- `references/channels.md`: exact steps, URLs and Apify inputs per channel.
- `references/inference.md`: estimation heuristics and known pitfalls.
- `references/report-template.md`: the report structure.
