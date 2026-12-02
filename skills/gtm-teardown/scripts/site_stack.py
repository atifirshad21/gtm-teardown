#!/usr/bin/env python3
"""Website GTM scan: stack, tracking, conversion paths, content cadence, AI readiness.

Fetches the homepage and its same-origin JavaScript, then reports:
  - analytics, ad pixels (can they retarget?), visitor ID / ABM tools,
    marketing automation, chat, booking, forms, payments, consent, framework
  - calls to action on the homepage (demo-led, trial-led, waitlist, etc.)
  - booking links, socials, communities, contact emails
  - which GTM pages exist (/pricing, /customers, /partners, /compare, ...)
  - sitemap: page counts by section, and publishing cadence by month
  - blog post dates sampled from article metadata
  - robots.txt rules for AI crawlers and whether llms.txt exists

Usage:
    python3 site_stack.py https://example.com [--json out.json] [--max-js 30] [--sample-posts 20]

Python 3.8+ stdlib only. Read-only GET requests; nothing is submitted.
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signatures import AI_CRAWLERS, CTA_PHRASES, LINK_PATTERNS, PROBE_PATHS, WEB_SIGNATURES  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"


def fetch(url, timeout=20, limit=6_000_000):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl(), r.read(limit).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception:
        return 0, url, ""


def text_of(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def parse_sitemap(base, seed_urls):
    urls, seen, queue = [], set(), list(seed_urls)
    while queue and len(seen) < 25:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        code, _, body = fetch(sm)
        if code != 200 or "<" not in body:
            continue
        if "<sitemapindex" in body:
            queue += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
            continue
        for block in re.findall(r"<url>(.*?)</url>", body, flags=re.S):
            loc = re.search(r"<loc>\s*([^<\s]+)", block)
            lm = re.search(r"<lastmod>\s*([^<\s]+)", block)
            if loc:
                urls.append((loc.group(1), lm.group(1)[:10] if lm else ""))
    return urls


def post_date(url):
    code, _, html = fetch(url, timeout=15, limit=400_000)
    if code != 200:
        return url, ""
    for pat in [r'article:published_time"\s+content="([0-9-]{10})', r'"datePublished"\s*:\s*"([0-9-]{10})',
                r'<time[^>]+datetime="([0-9-]{10})', r'"publishedAt"\s*:\s*"([0-9-]{10})']:
        m = re.search(pat, html)
        if m:
            return url, m.group(1)
    return url, ""


def robots_ai(robots):
    groups, cur = defaultdict(list), []
    for line in robots.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        k, _, v = line.partition(":")
        k, v = k.strip().lower(), v.strip()
        if k == "user-agent":
            if cur and groups.get(cur[-1]):
                cur = []
            cur.append(v.lower())
            groups.setdefault(v.lower(), [])
        elif k in ("allow", "disallow") and cur:
            for ua in cur:
                groups[ua].append((k, v))
    verdict = {}
    for bot in AI_CRAWLERS:
        rules = groups.get(bot.lower())
        src = bot
        if rules is None:
            rules, src = groups.get("*", []), "* (default)"
        blocked = any(k == "disallow" and v == "/" for k, v in rules)
        verdict[bot] = ("BLOCKED" if blocked else "allowed") + f" via {src}"
    return verdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--json")
    ap.add_argument("--max-js", type=int, default=30)
    ap.add_argument("--sample-posts", type=int, default=20)
    args = ap.parse_args()
    url = args.url if args.url.startswith("http") else "https://" + args.url
    code, final, html = fetch(url)
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final))
    res = {"url": url, "final_url": final, "status": code}
    print(f"# Website scan: {final} (HTTP {code})\n")
    if not html:
        print("Homepage did not load. Try the browser tool; the site may block scripts or need JavaScript.")
    title = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.S | re.I)
    desc = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html, flags=re.I)
    res["title"] = title.group(1).strip() if title else ""
    res["description"] = desc.group(1).strip() if desc else ""
    print(f"Title: {res['title']}\nMeta description: {res['description']}\n")

    # Same-origin scripts (JS bundles carry most third-party tool references)
    srcs = re.findall(r'<script[^>]+src="([^"]+)"', html, flags=re.I)
    ext = sorted({urllib.parse.urljoin(origin, s) for s in srcs if not urllib.parse.urljoin(origin, s).startswith(origin)})
    own = [urllib.parse.urljoin(origin, s) for s in srcs if urllib.parse.urljoin(origin, s).startswith(origin)]
    own = list(dict.fromkeys(own))[: args.max_js]
    with ThreadPoolExecutor(10) as ex:
        bundles = [b for _, _, b in ex.map(fetch, own)]
    corpus = (html + "\n".join(bundles)).lower()
    res["external_scripts"] = ext
    found = defaultdict(set)
    for needle, cat, tool in WEB_SIGNATURES:
        if needle.lower() in corpus:
            found[cat].add(tool)
    ids = {
        "GTM container": sorted(set(re.findall(r"\bGTM-[A-Z0-9]{4,9}\b", html + "\n".join(bundles)))),
        "GA4 measurement ID": sorted(set(re.findall(r"""['"](G-[A-Z0-9]{8,12})['"]""", html + "\n".join(bundles)))),
        "Google Ads ID": sorted(set(re.findall(r"\bAW-\d{6,12}\b", html + "\n".join(bundles)))),
        "Meta pixel ID": sorted(set(re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"](\d{8,20})", corpus))),
        "LinkedIn partner ID": sorted(set(re.findall(r"_linkedin_partner_id\s*=\s*['\"]?(\d{4,10})", corpus))),
    }
    res["tools"] = {k: sorted(v) for k, v in found.items()}
    res["ids"] = {k: v for k, v in ids.items() if v}
    print("## Tools detected in site code")
    for cat in sorted(found):
        print(f"- {cat}: {', '.join(sorted(found[cat]))}")
    if not found:
        print("- none detected (site may load tools after consent or via a tag manager; check in a browser)")
    for k, v in res["ids"].items():
        print(f"- {k}: {', '.join(v)}")
    print(f"- External script hosts: {', '.join(sorted({urllib.parse.urlparse(s).netloc for s in ext})) or 'none'}")
    can_retarget = any(c == "Ad pixel" for c in found)
    print(f"\nRetargeting possible from this site: {'YES' if can_retarget else 'NO ad pixels found'}")
    print(f"Visitor identification in place: {'YES' if any('Visitor ID' in c for c in found) else 'NO'}")

    # Links and CTAs
    # Bundles carry library credits (e.g. a library author's GitHub), so only
    # booking links, LinkedIn and emails are taken from bundles; socials come from HTML.
    blob = html + "\n".join(bundles)
    from_bundles = {"Booking link", "LinkedIn", "Email"}
    res["links"] = {k: sorted(set(re.findall(p, blob if k in from_bundles else html)))[:15] for k, p in LINK_PATTERNS.items()}
    print("\n## Links found")
    for k, v in res["links"].items():
        if v:
            print(f"- {k}: {', '.join(v[:8])}")
    page_text = text_of(html).lower()
    res["ctas"] = [c for c in CTA_PHRASES if c in page_text]
    print(f"\n## Homepage calls to action\n- {', '.join(res['ctas']) or 'none matched (read the page in a browser)'}")

    # GTM pages that exist
    def probe(path):
        c, f, b = fetch(origin + path, timeout=12, limit=300_000)
        return path, c, f
    with ThreadPoolExecutor(12) as ex:
        probes = list(ex.map(probe, PROBE_PATHS))
    res["pages"] = {p: {"status": c, "final": f} for p, c, f in probes}
    live = [p for p, c, f in probes if c == 200 and urllib.parse.urlparse(f).path.rstrip("/") not in ("", "/")]
    print(f"\n## GTM pages that exist\n- {', '.join(live) or 'none of the probed paths'}")

    # robots + AI crawlers + llms.txt
    _, _, robots = fetch(origin + "/robots.txt")
    res["ai_crawlers"] = robots_ai(robots) if robots else {}
    res["llms_txt"] = res["pages"].get("/llms.txt", {}).get("status") == 200
    print("\n## AI search readiness")
    print(f"- llms.txt: {'present' if res['llms_txt'] else 'missing'}")
    blocked = [b for b, v in res["ai_crawlers"].items() if v.startswith("BLOCKED")]
    print(f"- AI crawlers blocked in robots.txt: {', '.join(blocked) or 'none'}")

    # Sitemap and cadence
    seeds = re.findall(r"(?im)^sitemap:\s*(\S+)", robots) or [origin + "/sitemap.xml"]
    urls = parse_sitemap(origin, seeds)
    res["sitemap_count"] = len(urls)
    sections = Counter()
    for u, _ in urls:
        path = urllib.parse.urlparse(u).path.strip("/")
        sections[path.split("/")[0] if "/" in path else ("(root page)" if path else "(home)")] += 1
    res["sitemap_sections"] = dict(sections.most_common())
    months = Counter(lm[:7] for _, lm in urls if lm)
    res["lastmod_by_month"] = dict(sorted(months.items()))
    print(f"\n## Sitemap: {len(urls)} URLs")
    for s, n in sections.most_common(15):
        print(f"- /{s}: {n}")
    if months:
        print("- lastmod by month (bulk dates often mean a site rebuild, not new content): "
              + ", ".join(f"{m}: {n}" for m, n in sorted(months.items())[-12:]))

    content_words = ("blog", "insights", "resources", "articles", "posts", "news", "guides", "learn", "library", "feeds")
    posts = [u for u, _ in urls if any(f"/{w}/" in u for w in content_words)]
    if not posts:
        # No sitemap coverage: read the content hub pages directly and collect article links.
        for hub in ("/blog", "/insights", "/resources", "/articles", "/news"):
            if res["pages"].get(hub, {}).get("status") == 200 or hub in ("/articles",):
                c, f, body = fetch(origin + hub)
                if c == 200:
                    links = re.findall(r'href="([^"#?]+)"', body)
                    for l in links:
                        full = urllib.parse.urljoin(origin, l)
                        path = urllib.parse.urlparse(full).path.rstrip("/")
                        if path.startswith(hub + "/") and path.count("/") >= 2 and full not in posts:
                            posts.append(full)
        if posts:
            print(f"\n(No sitemap coverage; found {len(posts)} article links on content hub pages. Content may also live on a subdomain; check dns_recon subdomains.)")
    sample = posts[: args.sample_posts]
    if sample:
        with ThreadPoolExecutor(8) as ex:
            dates = [d for _, d in ex.map(post_date, sample) if d]
        res["post_dates_sample"] = sorted(dates)
        print(f"\n## Content: {len(posts)} posts in sitemap; sampled {len(sample)}, {len(dates)} with publish dates")
        if dates:
            by_m = Counter(d[:7] for d in dates)
            print(f"- first {min(dates)}, latest {max(dates)}")
            print("- published by month (sample): " + ", ".join(f"{m}: {n}" for m, n in sorted(by_m.items())))
    else:
        print("\n## Content: no blog-like sections found in the sitemap")

    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=2))
        print(f"\nSaved JSON: {args.json}")


if __name__ == "__main__":
    main()
