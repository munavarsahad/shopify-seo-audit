#!/usr/bin/env python3
"""shopify-seo-audit: check Shopify (and other) store pages for common technical SEO issues.

Checks per page:
  - HTTP status and redirects
  - title and meta description presence and length
  - canonical tag (missing, multiple, points elsewhere)
  - robots meta / X-Robots-Tag noindex
  - hreflang codes, self-reference, x-default, duplicates
  - JSON-LD blocks: valid JSON, Product offers price / priceCurrency / availability
  - html lang attribute, image alt text
  - response time and HTML size

Standard library only. Python 3.8+.

Usage:
  python3 shopify_seo_audit.py https://example.ae/products/oud-perfume
  python3 shopify_seo_audit.py --file urls.txt --csv report.csv
  python3 shopify_seo_audit.py --html saved-page.html --url https://example.ae/products/oud-perfume

By Munavar Sahad, Dubai, UAE. MIT License.
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (compatible; shopify-seo-audit/1.0)"
VALID_LANG = None  # validated with a simple pattern below


def norm(url):
    if not url:
        return ""
    p = urlparse(url.strip())
    path = p.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    q = ("?" + p.query) if p.query else ""
    return f"{p.scheme.lower()}://{p.netloc.lower()}{path}{q}"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_lang = None
        self.title = ""
        self._in_title = False
        self.meta_description = None
        self.meta_robots = []
        self.canonicals = []
        self.hreflang = []  # (code, href)
        self.jsonld = []
        self._in_jsonld = False
        self._buf = []
        self.images = 0
        self.images_missing_alt = 0
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "title" and not self.title:
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name == "description" and self.meta_description is None:
                self.meta_description = a.get("content", "")
            elif name in ("robots", "googlebot"):
                self.meta_robots.append(a.get("content", "").lower())
        elif tag == "link":
            rels = a.get("rel", "").lower().split()
            if "canonical" in rels:
                self.canonicals.append(a.get("href", ""))
            if "alternate" in rels and "hreflang" in a:
                self.hreflang.append((a.get("hreflang", ""), a.get("href", "")))
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._buf = []
        elif tag == "img":
            self.images += 1
            if "alt" not in a or not a.get("alt", "").strip():
                self.images_missing_alt += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._in_jsonld:
            self._in_jsonld = False
            self.jsonld.append("".join(self._buf))

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_jsonld:
            self._buf.append(data)


def valid_hreflang(code):
    c = code.strip()
    if c.lower() == "x-default":
        return True
    parts = c.split("-")
    if not (2 <= len(parts[0]) <= 3 and parts[0].isalpha()):
        return False
    for p in parts[1:]:
        if len(p) == 2 and p.isalpha():
            continue
        if len(p) == 3 and p.isdigit():
            continue
        if len(p) == 4 and p.isalpha():  # script, e.g. zh-Hant
            continue
        return False
    return True


def walk_jsonld(obj, found):
    if isinstance(obj, list):
        for o in obj:
            walk_jsonld(o, found)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        types = t if isinstance(t, list) else [t]
        if any(x in ("Product", "ProductGroup") for x in types):
            found.append(obj)
        for k in ("@graph", "mainEntity", "itemListElement"):
            if k in obj:
                walk_jsonld(obj[k], found)
        if "ProductGroup" in types and "hasVariant" in obj:
            walk_jsonld(obj["hasVariant"], found)


def product_issues(prod):
    issues = []
    offers = prod.get("offers")
    if offers is None and "hasVariant" not in prod:
        issues.append("Product JSON-LD has no offers")
        return issues
    if isinstance(offers, dict):
        offers = [offers]
    for off in offers or []:
        if not isinstance(off, dict):
            continue
        if off.get("@type") == "AggregateOffer":
            price = off.get("lowPrice")
            if price in (None, ""):
                issues.append("AggregateOffer missing lowPrice")
        else:
            if off.get("price") in (None, ""):
                issues.append("Offer missing price")
        if not off.get("priceCurrency"):
            issues.append("Offer missing priceCurrency")
        if not off.get("availability"):
            issues.append("Offer missing availability")
    if not prod.get("name"):
        issues.append("Product missing name")
    if not prod.get("image"):
        issues.append("Product missing image")
    return issues


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    start = time.time()
    chain = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            final = r.geturl()
            status = r.status
            headers = r.headers
    except urllib.error.HTTPError as e:
        body = e.read() or b""
        final = url
        status = e.code
        headers = e.headers
    elapsed = time.time() - start
    if norm(final) != norm(url):
        chain.append(final)
    charset = "utf-8"
    ct = headers.get("Content-Type", "") if headers else ""
    if "charset=" in ct:
        charset = ct.split("charset=")[-1].split(";")[0].strip() or "utf-8"
    xrobots = (headers.get("X-Robots-Tag", "") if headers else "").lower()
    return status, final, body.decode(charset, errors="replace"), len(body), elapsed, xrobots, chain


def audit_html(html, page_url, status=200, size=None, elapsed=None, xrobots="", redirected=False):
    p = PageParser()
    p.feed(html)
    issues, notes = [], []
    base = page_url

    if status != 200:
        return {
            "url": page_url, "status": status, "title": "", "title_length": 0, "canonical": "",
            "hreflang_codes": "", "jsonld_types": "", "product_blocks": 0,
            "html_kb": round((size if size is not None else len(html.encode())) / 1024, 1),
            "seconds": round(elapsed, 2) if elapsed is not None else "",
            "issues": [f"HTTP status {status}" + (" (rate limited, try again later with a longer --delay)" if status == 429 else "")],
            "notes": ["Page content not checked because the status is not 200"],
        }
    if redirected:
        notes.append("URL redirects to " + base)

    title = " ".join(p.title.split())
    if not title:
        issues.append("Missing title")
    elif len(title) > 65:
        notes.append(f"Title is long ({len(title)} chars)")
    elif len(title) < 15:
        notes.append(f"Title is short ({len(title)} chars)")

    if p.meta_description is None:
        issues.append("Missing meta description")
    elif len(p.meta_description) > 165:
        notes.append(f"Meta description is long ({len(p.meta_description)} chars)")

    robots = " ".join(p.meta_robots) + " " + (xrobots or "")
    if "noindex" in robots:
        issues.append("Page is noindex")

    canon_targets = []
    if not p.canonicals:
        issues.append("Missing canonical tag")
    else:
        if len(p.canonicals) > 1:
            issues.append(f"{len(p.canonicals)} canonical tags")
        canon_targets = [norm(urljoin(base, c)) for c in p.canonicals]
        if canon_targets[0] != norm(base):
            notes.append("Canonical points to " + canon_targets[0])

    if p.hreflang:
        codes = [c for c, _ in p.hreflang]
        for c in codes:
            if not valid_hreflang(c):
                issues.append(f"Invalid hreflang code '{c}'")
        lower = [c.lower() for c in codes]
        dups = sorted({c for c in lower if lower.count(c) > 1})
        if dups:
            issues.append("Duplicate hreflang codes: " + ", ".join(dups))
        if "x-default" not in lower:
            notes.append("hreflang set has no x-default")
        targets = {norm(urljoin(base, h)) for _, h in p.hreflang}
        self_refs = {norm(base)} | set(canon_targets)
        if not (targets & self_refs):
            issues.append("hreflang set does not reference this page")
    if not p.html_lang:
        notes.append("html tag has no lang attribute")
    if p.h1 == 0:
        notes.append("No h1 found")
    elif p.h1 > 1:
        notes.append(f"{p.h1} h1 tags")
    if p.images_missing_alt:
        notes.append(f"{p.images_missing_alt} of {p.images} images missing alt text")

    products = []
    bad_json = 0
    types = []
    for block in p.jsonld:
        try:
            data = json.loads(block)
        except Exception:
            bad_json += 1
            continue
        items = data if isinstance(data, list) else [data]
        for it in items:
            if isinstance(it, dict):
                if "@graph" in it and isinstance(it["@graph"], list):
                    types += [str(g.get("@type")) for g in it["@graph"] if isinstance(g, dict)]
                else:
                    types.append(str(it.get("@type")))
        walk_jsonld(data, products)
    if bad_json:
        issues.append(f"{bad_json} JSON-LD block(s) with invalid JSON")
    if len(products) > 1:
        notes.append(f"{len(products)} Product blocks on the page (check for duplicates)")
    for prod in products:
        issues += product_issues(prod)

    return {
        "url": page_url,
        "status": status,
        "title": title,
        "title_length": len(title),
        "canonical": canon_targets[0] if canon_targets else "",
        "hreflang_codes": " ".join(c for c, _ in p.hreflang),
        "jsonld_types": " ".join(types),
        "product_blocks": len(products),
        "html_kb": round((size if size is not None else len(html.encode())) / 1024, 1),
        "seconds": round(elapsed, 2) if elapsed is not None else "",
        "issues": issues,
        "notes": notes,
    }


def audit_url(url, timeout=20):
    try:
        status, final, html, size, elapsed, xrobots, chain = fetch(url, timeout)
    except Exception as e:
        return {"url": url, "status": "error", "issues": [f"Fetch failed: {e}"], "notes": [],
                "title": "", "title_length": 0, "canonical": "", "hreflang_codes": "",
                "jsonld_types": "", "product_blocks": 0, "html_kb": "", "seconds": ""}
    return audit_html(html, final, status, size, elapsed, xrobots, redirected=bool(chain))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit store pages for common technical SEO issues.")
    ap.add_argument("urls", nargs="*", help="Page URLs to check")
    ap.add_argument("--file", help="Text file with one URL per line")
    ap.add_argument("--html", help="Audit a saved HTML file instead of fetching")
    ap.add_argument("--url", help="Page URL of the saved HTML file (for canonical/hreflang checks)")
    ap.add_argument("--csv", help="Write results to this CSV file")
    ap.add_argument("--json", action="store_true", help="Print results as JSON")
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds between requests (default 1)")
    ap.add_argument("--timeout", type=float, default=20)
    args = ap.parse_args(argv)

    results = []
    if args.html:
        with open(args.html, encoding="utf-8", errors="replace") as f:
            results.append(audit_html(f.read(), args.url or "file://" + args.html))
    else:
        urls = list(args.urls)
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                urls += [l.strip() for l in f if l.strip() and not l.startswith("#")]
        if not urls:
            ap.error("give at least one URL, --file or --html")
        for i, u in enumerate(urls):
            if i:
                time.sleep(args.delay)
            results.append(audit_url(u, args.timeout))

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for r in results:
            print(f"\n{r['url']}  [status {r['status']}]")
            print(f"  title: {r['title'][:80]} ({r['title_length']} chars)")
            print(f"  canonical: {r['canonical'] or '-'}")
            print(f"  hreflang: {r['hreflang_codes'] or '-'}")
            print(f"  JSON-LD: {r['jsonld_types'] or '-'}")
            for i in r["issues"]:
                print(f"  ISSUE: {i}")
            for n in r["notes"]:
                print(f"  note:  {n}")
            if not r["issues"]:
                print("  No issues found.")
        total = sum(len(r["issues"]) for r in results)
        print(f"\nChecked {len(results)} page(s), {total} issue(s).")

    if args.csv:
        cols = ["url", "status", "title", "title_length", "canonical", "hreflang_codes",
                "jsonld_types", "product_blocks", "html_kb", "seconds", "issues", "notes"]
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in results:
                row = dict(r)
                row["issues"] = " | ".join(r["issues"])
                row["notes"] = " | ".join(r["notes"])
                w.writerow({c: row.get(c, "") for c in cols})
    return 1 if any(r["issues"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
