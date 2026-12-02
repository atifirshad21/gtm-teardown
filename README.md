# GTM Teardown

<p align="center">
  <img src="assets/hero.png" alt="Hand-drawn sketch: type a competitor's domain into a browser, a magnifying glass, and a teardown report listing their cold email, LinkedIn ads, demo flow and gaps" width="100%">
</p>

**Find out how any company gets its customers, starting from nothing but its domain.**

GTM Teardown is an AI agent skill (built for Claude Code) plus three small Python
scripts. Give it a competitor's website and it works through the public internet
the way a good analyst would: DNS records, the site's own code, ad libraries,
SEO data, job posts, social posts and company databases. You get back a report
that says which channels they run, how hard, since when, aimed at whom, and
where the gaps are. Every claim is tagged with how sure it is.

In testing on a real SaaS company, a free-tools run (the three scripts, the
Google, Meta and LinkedIn ad libraries, the pricing and jobs pages, a few web
searches and a short report) took under 5 minutes. Runs that pull in paid data
or write a longer report take longer.

## What it answers

<p align="center">
  <img src="assets/finds.png" alt="Mind map: acme.com in the middle, surrounded by cold email, tech stack, paid ads, conversion, SEO and content, AI search, hiring, and events and PR" width="100%">
</p>

- **Are they cold emailing?** Finds lookalike domains (getacme.com, tryacme.io,
  acmehq.com) that receive mail and redirect to the main site, groups them into
  purchase waves by registration date, and estimates inboxes and daily volume.
- **What's their tech stack?** Mail provider, every service allowed to send
  email as them, CRM, marketing automation, analytics, chat, booking, forms,
  payments, and the SaaS tools named in their DNS verification records.
- **How do they convert visitors?** Primary CTA, pricing model, demo vs trial vs
  waitlist, who the booking link belongs to, proof on the site.
- **Can they retarget you?** Ad pixels present or not, visitor identification
  tools (RB2B, Clearbit, 6sense and others).
- **Do they run ads?** Meta, LinkedIn and Google ad libraries: dates, copy,
  formats, offers, landing pages, and who paid (an agency name means they
  outsource).
- **Is content working for them?** Sitemap sections, publishing cadence, signs
  of an outsourced content vendor, comparison pages, SEO authority and real vs
  spam backlinks.
- **Are they ready for AI search?** Whether they block AI crawlers and publish
  `llms.txt`. Checking whether ChatGPT, Perplexity and Google AI actually name
  them needs an AI visibility tracker connected, or a few prompts you run
  yourself.
- **Where are they heading?** Open roles read as a roadmap: SDRs mean scaling
  outbound, a first AE means moving off founder-led sales, a content hire means
  betting on inbound.
- **Where are the gaps?** The places good-fit buyers fall through, which is
  usually where your opening is.

### The part that surprises people

Most teams send cold email from lookalike domains so their main domain stays
safe. Those domains are public, and so is when they were bought. That is enough
to tell whether a competitor runs outbound, roughly how much, and when they
scaled it.

<p align="center">
  <img src="assets/lookalike.png" alt="Sketch: getacme.com, tryacme.com and acmehq.io all receive mail and redirect to acme.com; registered the same day means one purchase wave; 3 domains times 2-3 inboxes times 25-40 emails a day is about 150-360 cold emails a day" width="100%">
</p>

## Quick start

### Option 1: Claude Code plugin (recommended)

In Claude Code, run:

```
/plugin marketplace add atifirshad21/gtm-teardown
/plugin install gtm-teardown@gtm-teardown
```

Restart Claude Code, then ask in plain words:

```
Tear down the GTM of acme.com
```

### Option 2: Copy the skill folder

```bash
git clone https://github.com/atifirshad21/gtm-teardown.git
```

```bash
cp -R gtm-teardown/skills/gtm-teardown ~/.claude/skills/
```

That makes it available in every Claude Code session as `/gtm-teardown`. To
keep it inside one project instead, copy it to `<project>/.claude/skills/`.
Other agents that read `SKILL.md` skill folders can load the same folder.

### Option 3: Just the scripts, no AI

The three scripts are plain Python with no dependencies. They do the
fingerprinting work on their own:

```bash
cd gtm-teardown/skills/gtm-teardown/scripts
```

```bash
python3 dns_recon.py acme.com
```

```bash
python3 lookalike_sweep.py acme.com
```

```bash
python3 site_stack.py https://acme.com
```

Add `--json out.json` to any of them to keep the raw evidence.

## Things to ask it

Anything that boils down to "how does this company grow" will trigger it:

- `What's the GTM of acme.com?`
- `Is Acme doing cold outbound? How many inboxes?`
- `Compare the GTM of acme.com, globex.com and initech.com`
- `I'm interviewing at Acme next week. How do they get customers?`
- `Do our competitors run LinkedIn ads? What offers are they using?`
- `Reverse-engineer how this company grew: https://acme.com`

Tell it why you're asking (competitive intel, a pitch, an interview, an
investment) and it will weight the report toward what matters for that.

## Requirements

- **Python 3.8+** (standard library only)
- **`dig` and `whois`** for the DNS scripts
  - macOS: already installed
  - Debian / Ubuntu: `sudo apt install dnsutils whois`
  - Windows: run it inside WSL
- **For the full teardown:** an AI agent with web search **and a browser it can
  drive**. The Meta, LinkedIn and Google ad libraries only load in a real
  browser. Claude Code in a terminal has web search and page fetching but no
  browser by default, so add one:
  - the Claude in Chrome extension, or
  - the Claude desktop app, which has a built-in browser, or
  - a browser automation MCP server such as Playwright.

  Without a browser the teardown still runs, but the paid ads section will be
  thin.

### Optional data sources

None of these are required. A teardown with only the scripts, web search and a
browser covers most channels. If you have any of these connected, the agent
will use them and go deeper:

| Source | What it adds | Free fallback |
|---|---|---|
| Company data MCP (Crustdata, Crunchbase, Apollo, Clay...) | Headcount and follower trends, funding, founders, web traffic, founders' LinkedIn posts (LinkedIn blocks logged-out reading) | Company site, YC page, news search |
| Apify (Semrush and Ahrefs scraper actors) | Authority, keyword trends, real backlinks, AI citations | Sitemap and cadence from `site_stack.py` |
| Your own Semrush / Ahrefs / Similarweb access | Same as above | Same as above |
| Any AI visibility tracker | Whether ChatGPT, Perplexity and Google AI name them | Run a few buyer-style prompts in those assistants yourself |

Paid calls usually cost cents to a few dollars per company. The skill uses free
sources first and tells you the rough cost before running paid ones.

## What a run looks like

The scripts print readable summaries. Trimmed examples for a made-up
`acme.com`:

**`dns_recon.py`**: email setup and the tools named in DNS

```
Mailbox provider (MX): Google Workspace
SPF (every service allowed to send as this domain):
  - _spf.google.com: Google Workspace
  - mail.zendesk.com: Zendesk
  - servers.mcsv.net: Mailchimp
DMARC: v=DMARC1; p=quarantine ...
Verification tokens (tools they use):
  - HubSpot, Stripe, Slack, OpenAI, Wiz ...
Subdomains from certificate transparency (44):
  app.acme.com          -> cname.vercel-dns.com.        Vercel
  help.acme.com         -> custom.intercom.help.        Intercom
```

**`lookalike_sweep.py`**: cold email infrastructure

```
## Lookalikes that redirect to the target (likely cold-email domains)
- tryacme.com | created 2025-09-08 | mail: Google Workspace | DMARC: yes
- getacme.com | created 2025-09-08 | mail: Google Workspace | DMARC: yes

## Purchase waves (same day + same mail setup)
- 2025-09-08 | Google Workspace | 2 domains

## Estimate
- 2 domains: about 4-6 inboxes, roughly 100-240 cold emails/day once warmed
```

**`site_stack.py`**: tracking, conversion paths, content and AI readiness

```
Tools detected in site code
- Analytics: Mixpanel, PostHog   - Visitor ID: RB2B   - Forms: Typeform
Retargeting possible from this site: NO ad pixels found
Visitor identification in place: YES
GTM pages that exist: /pricing, /demo, /customers, /compare, /partners ...
AI search readiness: llms.txt present, no AI crawlers blocked
Sitemap: 5311 URLs (/docs 3024, /blog 486, /compare 90 ...)
```

The full teardown turns that evidence, plus ads, SEO, social, hiring and events,
into a Markdown report: summary, company snapshot, channel map, outbound
infrastructure, inbound and conversion, paid, content and AI search, social,
hiring signals, tech stack, a dated timeline, the inferred strategy, gaps and
opportunities, and what couldn't be verified.

## How it works

<p align="center">
  <img src="assets/flow.png" alt="Three steps: free recon with the three scripts, a deep dive into ad libraries, SEO, AI search, LinkedIn and job posts, then a shareable report with a channel map, timeline, ICP and gaps" width="100%">
</p>

The skill runs eleven phases. The first three are free and fast and shape
everything after; the rest can run in parallel.

1. **Identity**: what they sell, to whom, stage, team, funding, pivots
2. **Domain and email infrastructure**: `dns_recon.py`
3. **Cold outbound detection**: `lookalike_sweep.py` (about 1,000 name
   variants by default, `--deep` for about 8,000)
4. **Website and conversion**: `site_stack.py`, then a walk through the buyer path
5. **Paid acquisition**: Meta, LinkedIn and Google ad libraries
6. **SEO and content**
7. **AI search** (AEO / GEO)
8. **Social and founder-led content**
9. **Hiring as a roadmap signal**
10. **Events, community, partnerships, PR and reviews**
11. **Synthesis**: channel map, timeline, motion and ICP, gaps, limits

### Evidence rules

A teardown is only useful if every claim holds up. The skill tags each one:

<p align="center">
  <img src="assets/evidence.png" alt="Three stamps: Confirmed, Inferred and Hypothesis" width="100%">
</p>


- **Confirmed**: seen directly (a DNS record, a live ad, a job post)
- **Inferred**: a strong pattern (five lookalikes registered the same day
  with the same mail setup are one purchase)
- **Hypothesis**: a plausible story (why an ad campaign stopped)

Estimates come with ranges and the method behind them. Absences count as
findings: "no ad pixels on the site" tells you they can't retarget visitors.

## Responsible use

This tool reads public information only. It never submits forms, signs up for
accounts, contacts the company or uses anyone's credentials, and it keeps
personal data to people's business roles. DNS lookups, certificate transparency
logs, public ad libraries and job boards are all published so anyone can read
them. Use the output for research, not to harass or impersonate anyone.

## Repo layout

```
.claude-plugin/              plugin and marketplace manifests
assets/                      README drawings (src/ has the rough.js sources)
skills/gtm-teardown/
  SKILL.md                   the workflow the agent follows
  scripts/
    dns_recon.py             DNS, email and subdomain recon
    lookalike_sweep.py       cold-email lookalike domain finder
    site_stack.py            website stack, CTAs, sitemap, AI readiness
    signatures.py            fingerprint tables shared by the scripts
  references/
    channels.md              exact steps, URLs and tool inputs per channel
    inference.md             estimation heuristics and known pitfalls
    report-template.md       the report structure
```

## Contributing

The easiest way to help is to teach it new tools. When you spot an SPF include,
verification token, CNAME target or script tag the scripts report as unknown,
add it to the matching table in `skills/gtm-teardown/scripts/signatures.py` and
open a pull request. Bug reports with the domain you ran it on are welcome too.

## License

MIT. Built by [Atif Irshad](https://github.com/atifirshad21).
