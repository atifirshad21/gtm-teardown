#!/usr/bin/env python3
"""DNS and domain recon for a company's primary domain.

Reveals the mailbox provider, every sending service in SPF, DMARC posture,
DKIM selectors, verification tokens (which name SaaS tools the company uses),
registration history, and subdomains from certificate transparency mapped to
the services they point at.

Usage:
    python3 dns_recon.py example.com [--json out.json] [--no-subdomains]

Needs: dig, whois, curl-free (uses urllib for certspotter). Python 3.8+ stdlib.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signatures import (  # noqa: E402
    CNAME_TARGETS, DKIM_SELECTORS, MX_PROVIDERS, SPF_INCLUDES, TXT_TOKENS, match_table,
)


def dig(name, rtype="A", timeout=3):
    try:
        out = subprocess.run(
            ["dig", "+short", f"+time={timeout}", "+tries=1", rtype, name],
            capture_output=True, text=True, timeout=timeout * 3,
        ).stdout
    except Exception:
        return []
    return [line.strip() for line in out.splitlines() if line.strip() and not line.startswith(";")]


def whois_info(domain):
    try:
        out = subprocess.run(["whois", domain], capture_output=True, text=True, timeout=25).stdout
    except Exception:
        return {}
    info = {}
    pats = {
        "created": r"(?:Creation Date|Created On|created|Registered on|Registration Time):\s*(\S+)",
        "expires": r"(?:Registry Expiry Date|Expiration Date|Expiry Date|paid-till):\s*(\S+)",
        "updated": r"(?:Updated Date|last-modified):\s*(\S+)",
        "registrar": r"(?:^|\n)\s*Registrar:\s*(.+)",
    }
    for key, pat in pats.items():
        hits = re.findall(pat, out, flags=re.I)
        # The registry block comes after the IANA block; prefer the last real date.
        hits = [h.strip() for h in hits if h.strip() and not h.startswith("1985")]
        if hits:
            info[key] = hits[-1] if key != "registrar" else hits[0]
    return info


def spf_includes(txts):
    spf = [t.strip('"') for t in txts if "v=spf1" in t.lower()]
    incs = []
    for record in spf:
        incs += re.findall(r"(?:include:|redirect=)([^\s\"]+)", record)
    return spf, incs


def txt_tokens(txts):
    found = []
    for t in txts:
        low = t.lower().strip('"')
        labels = match_table(low, TXT_TOKENS)
        generic = re.match(r"([a-z0-9_-]+?)[-_](?:site|domain)[-_]verification", low)
        if labels:
            found.append({"record": t[:90], "tool": ", ".join(labels)})
        elif generic:
            found.append({"record": t[:90], "tool": f"{generic.group(1)} (unlabelled verification)"})
        elif "v=spf1" not in low and "v=dmarc" not in low:
            found.append({"record": t[:90], "tool": "unknown token (look it up)"})
    return found


def certspotter_subdomains(domain):
    url = (f"https://api.certspotter.com/v1/issuances?domain={domain}"
           "&include_subdomains=true&expand=dns_names")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "gtm-research"}), timeout=30) as r:
            data = json.load(r)
    except Exception as e:  # rate limits or timeouts are common; report and move on
        return None, str(e)
    names = set()
    for issuance in data:
        for n in issuance.get("dns_names", []):
            n = n.lower().lstrip("*.")
            if n.endswith(domain):
                names.add(n)
    return sorted(names), None


def resolve_sub(name):
    cname = dig(name, "CNAME")
    a = dig(name, "A")
    target = " ".join(cname + a)
    return {"name": name, "cname": cname, "a": a[:3], "service": ", ".join(match_table(target, CNAME_TARGETS))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--json", help="write full results to this path")
    ap.add_argument("--no-subdomains", action="store_true")
    args = ap.parse_args()
    d = args.domain.lower().replace("https://", "").replace("http://", "").strip("/").removeprefix("www.")

    res = {"domain": d}
    res["a"] = dig(d, "A")
    res["ns"] = dig(d, "NS")
    res["mx"] = dig(d, "MX")
    res["txt"] = dig(d, "TXT")
    res["www"] = dig("www." + d, "CNAME") + dig("www." + d, "A")
    res["dmarc"] = dig("_dmarc." + d, "TXT")
    res["bimi"] = dig("default._bimi." + d, "TXT")
    res["mta_sts"] = dig("_mta-sts." + d, "TXT")
    res["whois"] = whois_info(d)

    spf, incs = spf_includes(res["txt"])
    res["spf"] = spf
    res["spf_includes"] = [{"include": i, "service": ", ".join(match_table(i, SPF_INCLUDES)) or "unknown (look it up)"} for i in incs]
    res["mailbox_provider"] = ", ".join(match_table(" ".join(res["mx"]), MX_PROVIDERS)) or ("none" if not res["mx"] else "unknown")
    res["verification_tokens"] = txt_tokens(res["txt"])
    res["hosting"] = ", ".join(match_table(" ".join(res["www"] + res["a"]), CNAME_TARGETS)) or "unknown"

    with ThreadPoolExecutor(16) as ex:
        sel = list(ex.map(lambda s: (s, dig(f"{s}._domainkey.{d}", "TXT") or dig(f"{s}._domainkey.{d}", "CNAME")), DKIM_SELECTORS))
    res["dkim"] = {s: (v[0][:80] if v else "") for s, v in sel if v}

    if not args.no_subdomains:
        subs, err = certspotter_subdomains(d)
        res["subdomain_error"] = err
        if subs:
            with ThreadPoolExecutor(16) as ex:
                res["subdomains"] = list(ex.map(resolve_sub, subs[:80]))
            res["subdomain_count"] = len(subs)

    # ---- human-readable report ----
    p = print
    p(f"# DNS recon: {d}\n")
    w = res["whois"]
    p(f"Registered: {w.get('created', '?')}  registrar: {w.get('registrar', '?')}  expires: {w.get('expires', '?')}")
    p(f"Nameservers: {', '.join(res['ns']) or '-'}")
    p(f"Website hosting: {res['hosting']}  (www -> {', '.join(res['www'][:2]) or '-'})")
    p(f"\nMailbox provider (MX): {res['mailbox_provider']}")
    for m in res["mx"]:
        p(f"  MX {m}")
    p("\nSPF (every service allowed to send as this domain):")
    for s in res["spf"]:
        p(f"  {s}")
    for i in res["spf_includes"]:
        p(f"  - {i['include']}: {i['service']}")
    p(f"\nDMARC: {res['dmarc'][0] if res['dmarc'] else 'NONE (deliverability gap; cold sending from this domain would be risky)'}")
    if res["bimi"]:
        p(f"BIMI: {res['bimi'][0]}")
    p(f"DKIM selectors found: {', '.join(res['dkim']) or 'none of the common ones'}")
    p("\nVerification tokens (tools they use):")
    for t in res["verification_tokens"]:
        p(f"  - {t['tool']}: {t['record']}")
    if res.get("subdomains"):
        p(f"\nSubdomains from certificate transparency ({res['subdomain_count']}):")
        for s in res["subdomains"]:
            tgt = (s["cname"][:1] or s["a"][:1] or ["(no record)"])[0]
            p(f"  {s['name']:<40} -> {tgt:<55} {s['service']}")
    elif res.get("subdomain_error"):
        p(f"\nSubdomain lookup failed: {res['subdomain_error']} (retry later or use crt.sh)")

    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=2))
        p(f"\nSaved JSON: {args.json}")


if __name__ == "__main__":
    main()
