#!/usr/bin/env python3
"""Find lookalike domains a company bought for cold email.

Cold-email teams protect their main domain by sending from lookalikes
(getacme.com, acmehq.com, tryacme.io). These domains almost always have MX
records and an SPF record, and their website redirects to the real domain.
This script generates name variants, keeps the ones that receive mail, and
checks where each one's website redirects, who hosts its mail, when it was
registered, and its DKIM and DMARC setup. It then groups hits into "waves"
(same registration day and mail setup) and estimates inbox count and volume.

Usage:
    python3 lookalike_sweep.py acme.com [--brand acme --brand acmelabs]
        [--tlds com,co,io] [--workers 32] [--quick | --deep] [--json out.json]
        [--extra extra_candidates.txt]

default   common affixes on .com/.co/.io (~1,000 names, about 1-3 minutes)
--quick   .com only, core affixes (about 1 minute)
--deep    every affix on 6 TLDs (~8,000 names, 6-10 minutes; run in the background)
--extra   a file of extra domain names to check (one per line)

Needs: dig, whois, curl. Python 3.8+ stdlib.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signatures import MX_PROVIDERS, SPF_INCLUDES, match_table  # noqa: E402

PREFIXES = ["", "get", "try", "use", "go", "hey", "meet", "with", "join", "hello", "team",
            "the", "my", "hi", "work", "reach", "contact", "mail", "on", "by", "from", "talk"]
SUFFIXES = ["", "hq", "ai", "app", "team", "mail", "now", "labs", "inc", "co", "sales", "io",
            "hub", "info", "news", "group", "global", "data", "tech", "platform", "online",
            "email", "connect", "agency", "go", "get", "systems", "solutions", "works"]
STD_PREFIXES = ["", "get", "try", "use", "go", "join", "hey", "meet", "with", "team", "hello", "the"]
QUICK_PREFIXES = ["", "get", "try", "use", "go", "join", "hey", "meet", "with", "team"]
STD_SUFFIXES = ["", "hq", "ai", "app", "team", "mail", "now", "labs", "inc", "co", "sales", "io", "group", "hub", "data"]
QUICK_SUFFIXES = ["", "hq", "ai", "app", "team", "mail", "now", "labs", "inc", "co", "sales", "io", "group"]
STRIP = ["get", "try", "use", "go", "join", "hey", "meet", "with", "the", "my"]


def run(cmd, timeout):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


RESOLVERS = [None, "1.1.1.1", "8.8.8.8", "9.9.9.9"]


def dig_raw(name, rtype, t=2, server=None):
    """Return (records, timed_out). Under heavy parallel load a single resolver
    throttles and times out, and an empty answer would silently hide a real
    domain, so lookups are spread across resolvers and retried on timeout."""
    cmd = ["dig", "+short", f"+time={t}", "+tries=1", rtype, name]
    if server:
        cmd.insert(1, "@" + server)
    out = run(cmd, t * 4)
    recs = [line.strip() for line in out.splitlines() if line.strip() and not line.startswith(";")]
    timed_out = (not recs) and ("timed out" in out or "no servers" in out or "communications error" in out)
    return recs, timed_out


def dig(name, rtype, attempts=3):
    for i in range(attempts):
        recs, timed_out = dig_raw(name, rtype, t=2 + i, server=RESOLVERS[(hash(name) + i) % len(RESOLVERS)])
        if recs or not timed_out:
            return recs
    return []


def rdap(name):
    """Registration date and registrar from RDAP (more reliable than whois under load)."""
    try:
        req = urllib.request.Request(f"https://rdap.org/domain/{name}", headers={"User-Agent": "gtm-research"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
    except Exception:
        return "", ""
    created = next((e["eventDate"] for e in d.get("events", []) if e.get("eventAction") == "registration"), "")
    registrar = ""
    for e in d.get("entities", []):
        if "registrar" in e.get("roles", []):
            for v in (e.get("vcardArray") or [None, []])[1]:
                if v and v[0] == "fn":
                    registrar = v[3]
    return created, registrar


def brand_stems(domain):
    label = domain.split(".")[0].lower()
    stems = {label}
    for p in STRIP:
        if label.startswith(p) and len(label) - len(p) >= 3:
            stems.add(label[len(p):])
    for s in ["hq", "app", "ai", "labs", "inc"]:
        if label.endswith(s) and len(label) - len(s) >= 3:
            stems.add(label[: -len(s)])
    return sorted(stems)


def candidates(domain, brands, tlds, mode):
    pre = {"quick": QUICK_PREFIXES, "standard": STD_PREFIXES, "deep": PREFIXES}[mode]
    suf = {"quick": QUICK_SUFFIXES, "standard": STD_SUFFIXES, "deep": SUFFIXES}[mode]
    seen = set()
    for b in brands:
        for p in pre:
            for s in suf:
                for t in tlds:
                    for name in {f"{p}{b}{s}.{t}", f"{p}-{b}.{t}" if p else None, f"{b}-{s}.{t}" if s else None}:
                        if name and name != domain and name not in seen:
                            seen.add(name)
    return sorted(seen)


def check(name, attempt=0):
    mx, timed_out = dig_raw(name, "MX", t=2 + attempt, server=RESOLVERS[(hash(name) + attempt) % len(RESOLVERS)])
    if timed_out:
        return {"retry": name}
    if not mx or mx == ["0 ."]:
        return None
    txt = dig(name, "TXT")
    spf = next((t.strip('"') for t in txt if "v=spf1" in t.lower()), "")
    redirect = run(["curl", "-s", "-o", "/dev/null", "-m", "6", "-w", "%{redirect_url}", f"http://{name}"], 10).strip()
    final = run(["curl", "-sL", "-o", "/dev/null", "-m", "8", "-w", "%{url_effective}", f"http://{name}"], 12).strip()
    return {"domain": name, "mx": mx[:3], "spf": spf, "redirect": redirect, "final_url": final}


def enrich(hit):
    name = hit["domain"]
    created, registrar = rdap(name)
    if not created:
        w = run(["whois", name], 25)
        found = [c for c in re.findall(r"(?:Creation Date|created|Registered on):\s*(\S+)", w, flags=re.I) if not c.startswith("1985")]
        reg = re.findall(r"(?:^|\n)\s*Registrar:\s*(.+)", w)
        created = found[-1] if found else ""
        registrar = registrar or (reg[0].strip() if reg else "")
    hit["created"] = created
    hit["registrar"] = registrar
    hit["ns"] = (dig(name, "NS") or [""])[0]
    hit["dmarc"] = " ".join(dig("_dmarc." + name, "TXT"))[:120]
    hit["dkim_ms"] = " ".join(dig(f"selector1._domainkey.{name}", "CNAME"))
    hit["dkim_google"] = "yes" if dig(f"google._domainkey.{name}", "TXT") else ""
    hit["mail_provider"] = ", ".join(match_table(" ".join(hit["mx"]), MX_PROVIDERS)) or "private / unknown: " + hit["mx"][0]
    incs = re.findall(r"(?:include:|redirect=)(\S+)", hit["spf"])
    hit["spf_services"] = [match_table(i, SPF_INCLUDES)[0] if match_table(i, SPF_INCLUDES) else f"unknown include {i}" for i in incs]
    # Microsoft reseller tenants show up as odd tenant names inside the DKIM CNAME
    m = re.search(r"\._domainkey\.([a-z0-9-]+)\.", hit["dkim_ms"])
    hit["ms_tenant"] = m.group(1) if m else ""
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--brand", action="append", default=[], help="brand stem(s) to vary; default derived from domain")
    ap.add_argument("--tlds", help="comma list; default com,co,io (standard), com (quick), com,co,io,net,ai,us (deep)")
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--quick", action="store_true", help=".com only, core affixes (~1 min)")
    ap.add_argument("--deep", action="store_true", help="all affixes and 6 TLDs (~8k names, 6-10 min; run in background)")
    ap.add_argument("--extra", help="file with extra candidate domains, one per line")
    ap.add_argument("--json")
    args = ap.parse_args()

    target = args.domain.lower().replace("https://", "").replace("http://", "").strip("/").removeprefix("www.")
    brands = args.brand or brand_stems(target)
    mode = "deep" if args.deep else ("quick" if args.quick else "standard")
    default_tlds = {"quick": "com", "standard": "com,co,io", "deep": "com,co,io,net,ai,us"}[mode]
    tlds = [t.strip() for t in (args.tlds or default_tlds).split(",") if t.strip()]
    cands = candidates(target, brands, tlds, mode)
    if args.extra:
        cands += [l.strip().lower() for l in Path(args.extra).read_text().splitlines() if l.strip()]
        cands = sorted(set(cands) - {target})
    print(f"# Lookalike sweep for {target}")
    print(f"Mode: {mode} | brand stems: {', '.join(brands)} | TLDs: {', '.join(tlds)} | candidates: {len(cands)}", flush=True)

    with ThreadPoolExecutor(args.workers) as ex:
        first = [h for h in ex.map(check, cands) if h]
    retries = [h["retry"] for h in first if "retry" in h]
    hits = [h for h in first if "retry" not in h]
    if retries:
        print(f"Retrying {len(retries)} lookups that timed out...", flush=True)
        with ThreadPoolExecutor(8) as ex:
            again = [h for h in ex.map(lambda n: check(n, 1), retries) if h]
        hits += [h for h in again if "retry" not in h]
        still = [h["retry"] for h in again if "retry" in h]
        if still:
            print(f"Still unresolved after retry ({len(still)}): {', '.join(still[:20])}")
    linked, other = [], []
    for h in hits:
        points = target in (h["redirect"] + h["final_url"]).lower()
        h["points_to_target"] = points
        h["match"] = "redirects to target" if points else ""
        (linked if points else other).append(h)

    # Fingerprint pass: a variant whose redirect check failed but shares the exact
    # mail setup (MX host or an uncommon SPF include) with a confirmed lookalike
    # belongs to the same batch.
    common = {"_spf.google.com", "spf.protection.outlook.com"}
    fp_mx = {m.split()[-1] for h in linked for m in h["mx"]}
    fp_spf = {i for h in linked for i in re.findall(r"include:(\S+)", h["spf"]) if i not in common}
    for h in list(other):
        mx_hosts = {m.split()[-1] for m in h["mx"]}
        incs = set(re.findall(r"include:(\S+)", h["spf"]))
        private_mx = not any(k in " ".join(mx_hosts) for k in ("google", "outlook", "zoho", "registrar-servers", "cloudflare", "secureserver"))
        if (private_mx and mx_hosts & fp_mx) or (incs & fp_spf):
            h["match"] = "same mail fingerprint as confirmed lookalikes"
            other.remove(h)
            linked.append(h)
    with ThreadPoolExecutor(6) as ex:
        linked = list(ex.map(enrich, linked))

    print(f"\nMail-enabled variants: {len(hits)} | redirecting to {target}: {len(linked)}\n")
    print("## Lookalikes that redirect to the target (likely cold-email domains)")
    for h in sorted(linked, key=lambda x: x["created"]):
        print(f"- {h['domain']} | created {h['created'][:10] or '?'} | {h['registrar'][:28]} | mail: {h['mail_provider']}"
              f" | SPF: {', '.join(h['spf_services']) or 'none'} | DMARC: {'yes' if h['dmarc'] else 'NO'}"
              f"{' | MS tenant: ' + h['ms_tenant'] if h['ms_tenant'] else ''}"
              f"{' | matched by: ' + h['match'] if h.get('match') and h['match'] != 'redirects to target' else ''}")
        if h["redirect"] and target not in h["redirect"]:
            print(f"    note: first hop goes to {h['redirect'][:90]} (warning page or redirect service; check it)")

    # Waves: same registration day + same mail setup = one purchase batch
    waves = defaultdict(list)
    for h in linked:
        key = (h["created"][:10], h["mail_provider"].split(":")[0], ",".join(h["spf_services"]))
        waves[key].append(h["domain"])
    if waves:
        print("\n## Purchase waves (same day + same mail setup)")
        for (day, prov, spf), doms in sorted(waves.items()):
            print(f"- {day or 'unknown date'} | {prov} | {spf or 'no SPF'} | {len(doms)} domains: {', '.join(sorted(doms))}")

    # Inbox and volume estimate. Google/private setups usually carry 2-3 inboxes
    # per domain, each warmed to ~25-40 cold emails/day. Microsoft reseller
    # tenants often pack far more inboxes per domain, so volume is unknowable.
    g = [h for h in linked if "Microsoft" not in h["mail_provider"]]
    ms = [h for h in linked if "Microsoft" in h["mail_provider"]]
    if linked:
        print("\n## Estimate")
        if g:
            lo, hi = len(g) * 2, len(g) * 3
            print(f"- {len(g)} Google/private domains: about {lo}-{hi} inboxes, roughly {lo*25}-{hi*40} cold emails/day once warmed")
        if ms:
            print(f"- {len(ms)} Microsoft 365 domains: inbox count can't be read from DNS; resold Microsoft setups often hold many inboxes per domain")
        print("- Warm-up usually takes 2-4 weeks, so sending likely started 2-4 weeks after each wave's registration date")

    if other:
        print("\n## Mail-enabled variants that do NOT redirect to the target (often unrelated companies; check any that look branded)")
        for h in other[:40]:
            print(f"- {h['domain']} | MX {h['mx'][0][:45]} | -> {(h['final_url'] or '-')[:60]}")

    if args.json:
        Path(args.json).write_text(json.dumps({"target": target, "brands": brands, "linked": linked, "other": other}, indent=2))
        print(f"\nSaved JSON: {args.json}")


if __name__ == "__main__":
    main()
