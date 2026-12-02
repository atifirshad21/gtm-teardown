# Inference heuristics and pitfalls

How to turn raw signals into estimates without overclaiming. State the method
whenever you give a number.

## Cold email volume

- **Google Workspace or private SMTP lookalikes**: teams usually put 2–3 inboxes
  on each sending domain and send about 25–40 cold emails per inbox per day once
  warmed. So domains × 2–3 = inboxes; inboxes × 25–40 = daily volume. Example: 4
  domains gives 8–12 inboxes and roughly 200–480 emails a day.
- **Microsoft 365 lookalikes**, especially on resold tenants (DKIM CNAMEs pointing
  to unrelated tenant names like a charity or church), often hold far more
  inboxes per domain. DNS can't show the count; say volume is unknown but the
  infrastructure is built for scale.
- **Private provider fingerprint**: an unknown SPF include plus an MX host that
  looks generated (e.g. `mail.<random-words>.com`) shared by all lookalikes means
  a done-for-you cold email infrastructure vendor. All domains sharing it are one
  purchase.
- **Timing**: registration timestamps seconds apart = one bulk order. Warm-up
  takes 2–4 weeks, so sending begins 2–4 weeks after registration. Multiple waves
  months apart = outbound worked well enough to scale.
- **DMARC on lookalikes**: strict DMARC and DKIM mean a professional setup; no
  DMARC means DIY and higher spam risk.
- **Redirect through a warning page** (e.g. a "safe browsing" interstitial) can
  mean the domain was flagged; mention it as a deliverability risk, not a fact.
- **Main domain**: if the main domain's SPF only lists Google/Microsoft and a
  support tool, they are protecting it and sending cold from lookalikes. If the
  main domain itself includes a sequencing tool, they cold-email from it.

## Ads

- Ad libraries show existence, dates, copy and format. Spend, reach and targeting
  are disclosed only for EU-served or political ads. Don't estimate spend unless
  there is real data; describe intensity instead (number of ads, variants, how
  long they ran, how many are active).
- Many variants of one ad, or a dynamic creative flag, means active testing.
- Google Ads Transparency's domain search counts every advertiser whose ads
  point at the domain. For booking, link-in-bio, storefront or form tools, most
  of those are customers linking to pages hosted on the product's domain.
  Search the advertiser's legal name and count only that verified advertiser.
- An agency as "paid for by" means the ads are outsourced.
- Ads with no tracking pixel on the site means conversions are tracked in-platform
  only (lead forms) or not at all, and visitors can't be retargeted.
- Bursts that line up with domain purchases or launches suggest coordinated air
  cover. Label it a hypothesis.

## Traffic, SEO and content

- Third-party traffic numbers are noisy at low volumes. Report as "about" and
  compare trends, not absolutes. Note the traffic-source split.
- Backlink totals are inflated by spam networks. Use dofollow referring domains
  and look at the top real backlinks.
- Organic keyword counts growing fast while traffic stays flat means content is
  ranking on low-value or off-target terms.
- Sitemap `lastmod` dates that are all identical reflect a site rebuild, not
  publishing. Use article `published_time` for cadence.
- Dozens of posts published within a few weeks on a content subdomain usually
  means an outsourced content vendor (look for the vendor in DNS or the sitemap
  host).

## AI search

- Brand names that are common words in another language, or shared with
  another company, pollute AI-visibility tools. Check the cited pages before
  trusting the counts.
- Citations from "top tools" listicles and roundups are the usual way small
  companies appear in AI answers; note which roundups cite them.

## Followers and social

- Follower jumps of hundreds in a week usually line up with funding news, a
  launch, a viral post or an ad campaign. Check the dates.
- Founder posting is the most common under-used channel at early startups; report
  cadence over the last 90 days.

## Hiring

- Jobs open for months may mean a hard hire or a low priority. Note posted and
  updated dates.
- Job text is the best public source for ICP language and traction claims, but
  it's marketing; mark traction claims as "company claims".

## Common technical pitfalls

- Running many DNS lookups in parallel makes resolvers throttle and time out;
  an empty answer then hides real domains. `lookalike_sweep.py` spreads lookups
  across resolvers and retries timeouts; run a second pass with `--extra` for
  any names listed as unresolved that look important.
- `whois` output varies by registrar and rate-limits; RDAP (`https://rdap.org/domain/<d>`)
  gives clean registration dates.
- crt.sh often times out; the scripts use certspotter.
- In zsh, unquoted word lists don't split and `export -f` doesn't exist; run shell
  loops with bash or use the Python scripts.
- Ad library keyword searches return unrelated advertisers; filter by page name
  and landing domain.
- Large MCP responses get written to files; parse them in Python instead of
  reading them into context.
