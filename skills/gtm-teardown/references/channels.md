# Channel playbook

Exact steps, URLs and tool inputs for each phase. Tool availability varies by
session; use what exists and record anything you could not check. Named paid
providers (Crustdata, Apify actors) are examples that worked well, not
requirements; any equivalent source, or the free route listed beside it, works.

## Contents
1. Company data (Crustdata, YC, search)
2. Ads: Meta, LinkedIn, Google, others
3. SEO and AI visibility (Apify Semrush and Ahrefs actors)
4. Jobs
5. Social and founder content
6. Events, PR, partnerships, reviews, communities
7. Website walk-through checklist

---

## 1. Company data

**Crustdata MCP**
- `crustdata_company_identify_v2` with `domains: ["example.com"]` (free) to get
  `crustdata_company_id` and the LinkedIn company ID (`professional_network_id`).
- `crustdata_company_enrich_v2` with `fields: ["basic_info","headcount","funding",
  "people","followers","web_traffic","seo","hiring","competitors"]`. About 2 credits.
  The result is often >100k characters and gets saved to a file. Parse it:
  ```python
  import json; raw=open(PATH).read(); d,_=json.JSONDecoder().raw_decode(raw.lstrip())
  if isinstance(d,dict) and 'results' in d: d=d['results']
  m=(d if isinstance(d,list) else [d])[0]['matches'][0]['company_data']
  ```
  Useful bits: `followers.timeseries` (growth bursts), `web_traffic.domain_traffic.<domain>`
  (monthly visitors and traffic-source split), `funding.milestones`, `people.founders`
  (education and past employers; names can be missing, so get names from the site,
  YC or LinkedIn).
- Some fields are plan-locked (technographics, people follower counts). Skip them.

**YC company page**: `https://www.ycombinator.com/companies/<slug>` embeds JSON in a
`data-page` attribute with founders, team size, batch, one-liner and `jobPostings`:
```python
m=re.search(r'data-page="([^"]+)"',html); d=json.loads(html_unescape(m.group(1)))['props']
```

**Search**: funding news, launch posts, founder interviews, old product
descriptions (pivots), "<company> customers", "<company> case study".

## 2. Ads

**Meta Ad Library**
- Browser: `https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&q=<name>`
  then filter to the company's Page. Better: find the Page ID on their Facebook
  page and use `view_all_page_id=<id>`.
- Apify `automation-lab/facebook-ads-library` with
  `{"searchQuery": "<name>", "country": "ALL", "activeStatus": "all", "maxAds": 50}`.
  Keyword search returns unrelated advertisers; keep only rows whose `pageName` or
  `linkUrl` matches the company. Fields: `isActive, startDate, endDate, bodyText,
  title, ctaText, linkUrl, platforms, displayFormat, collationCount` (variants,
  dynamic creative).
- Spend, reach and targeting are only disclosed for EU-served and political ads.

**LinkedIn Ad Library**
- Browser: `https://www.linkedin.com/ad-library/search?companyIds=<LinkedIn company id>`
  and also `?accountOwner=<Name>`. Read with get_page_text.
- Detail pages show "Paid for by" (an agency name means outsourced ads), format,
  copy and CTA. Dates are coarse; the library's date filter works by month, so
  binary-search months to date a campaign.
- Apify `alexmorain/linkedin-ad-library-scraper` takes `adUrls` (list of ad detail
  URLs), not search URLs.
- Impressions and targeting are EU-only.

**Google Ads Transparency Center**
- `https://adstransparency.google.com/?region=anywhere&domain=<domain>` in the
  browser. "0 ads" with "multiple advertiser accounts" still means no ads found.
- Semrush `paid_keywords` / `paid_traffic` history shows past search ad tests.

**Others** (only if the audience fits): X Ads Repository (EU only), Reddit (no
public library; look for the Reddit pixel), YouTube (via Google transparency),
TikTok Ad Library (EU), podcast and newsletter sponsorships (search
"sponsored by <company>").

## 3. SEO and AI visibility

**Semrush** via Apify `pro100chok/semrush-scraper`:
```json
{"mode": "domain", "domains": ["example.com"], "database": "us",
 "include_organic_keywords": true, "include_referring_domains": true,
 "referring_domains_limit": 20}
```
Fetch with `fields` to keep output small: `authority_score, organic_keywords,
organic_traffic, paid_keywords, paid_traffic, backlinks, referring_domains,
follow_backlinks, ai_visibility, ai_mentions, ai_cited_pages, total_traffic,
organic_keywords_list, referring_domains_list`. For the keyword trend, read
`organic.trend_country_daily` (date, organic_keywords). Costs a few cents.

**Ahrefs** via Apify `radeance/ahrefs-scraper` (needs
`callOptions.maxTotalChargeUsd` of at least 0.25; use 0.3):
```json
{"urls": ["example.com"], "mode": "subdomains", "keyword": "<Brand Name>", "country": "us",
 "include_web_authority": true, "include_traffic": true, "include_backlinks": true,
 "include_ai_overview": true, "include_ai_mode": true, "include_ai_visibility": true,
 "include_serp": false, "include_keywords": false, "include_keywords_difficulty": false,
 "include_keywords_ranking": false, "include_broken_links": false, "include_competitors": false}
```
Read `domain_rating`, `total_dofollow_referring_domains` (the real number),
`top_backlinks` (real links: guest posts, investor portfolios, directories, launch
coverage), AI citations by model and cited pages.

Read SEO data skeptically: thousands of referring domains with a few dozen
dofollow ones means spam links, not authority. Rankings for off-target terms
(e.g. "smart glasses" for a factory software company) mean content isn't aimed at
buyers.

## 4. Jobs

- Greenhouse: `https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true`
- Lever: `https://api.lever.co/v0/postings/<slug>?mode=json`
- Ashby: `https://api.ashbyhq.com/posting-api/job-board/<slug>`
- Workable: `https://apply.workable.com/api/v3/accounts/<slug>/jobs` (POST) or the
  careers page.
- Find the slug from the careers page links. Also YC `jobPostings`, LinkedIn jobs,
  Crustdata `crustdata_job_search_live` with the company ID.
- Record title, location, posted/updated date, salary, and quotes on ICP, tools,
  traction and channels (e.g. "travel to trade shows", "build outbound campaigns").

## 5. Social and founder content

- Crustdata `crustdata_social_posts_v2` for the company page and each founder
  profile (live). If a call drops its connection, don't retry blindly; it may
  have charged.
- Note per account: posts in the last 90 days, formats, topics, average
  reactions and comments, offers or CTAs in posts, hiring posts, customer posts.
- Follower bursts in `followers.timeseries` often line up with launches, funding
  news or ad campaigns.
- Check X, YouTube channel, podcast appearances (search "<founder> podcast"), and
  newsletters.

## 6. Events, PR, partnerships, reviews, communities

Search queries that work:
- `"<company>" speaker OR panel OR keynote`, `"<founder>" conference`
- `"<company>" booth OR exhibitor OR sponsor <industry> show`
- `"<company>" webinar`, `"<company>" podcast`
- `"<company>" partnership OR partners OR integration`
- `"<company>" site:g2.com`, `site:capterra.com`, `site:producthunt.com`,
  `site:news.ycombinator.com`
- `"<company>" press release`, `"<company>" raises`
Also check the site for `/partners`, `/integrations`, `/affiliates`, `/events`,
`/webinars` (site_stack.py probes them) and trade-show exhibitor lists in the
target industry.

## 7. Website walk-through checklist

Open in the browser tool and note:
- Primary CTA and where it leads; who the booking link belongs to (founder =
  founder-led sales).
- Pricing: public tiers, "contact sales", free plan, trial length.
- Signup: is there a self-serve app? Stripe or a payments provider in site code?
- Proof: logos, case studies, testimonials, review badges, security pages
  (SOC 2, trust center).
- Offers: design partner programs, free pilots, discounts, lead magnets,
  calculators, templates.
- Comparison and alternatives pages (competitive SEO), integrations pages,
  industry or persona pages (who they target).
- Chat widget behavior and contact form provider.
- Content hubs on subdomains (blog.x.com, feeds.x.com, resources.x.com), which
  often reveal an outsourced content vendor.
