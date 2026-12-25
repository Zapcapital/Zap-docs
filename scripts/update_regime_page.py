#!/usr/bin/env python3
"""Build the daily DeFi vs RWA USDC regime page at https://docs.zap.capital/regime/.

Standard library only. Reads ONLY the free public endpoints
  https://zap-usdc-hurdle.fly.dev/v1/regime.json
  https://zap-usdc-hurdle.fly.dev/v1/regime.xml
which carry regime labels and flip flags, never yields, spreads, vault names or TVLs.
Writes regime/index.html, sitemap.xml and (if missing) robots.txt in the repo root.
Idempotent: output depends only on the feed contents, so re-running on the same
snapshot produces identical bytes. Does not commit or push.

Usage: python3 scripts/update_regime_page.py [--repo-root PATH]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

REGIME_JSON = "https://zap-usdc-hurdle.fly.dev/v1/regime.json"
REGIME_XML = "https://zap-usdc-hurdle.fly.dev/v1/regime.xml"
PAID = "https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle"
SITE = "https://docs.zap.capital"
PAGE = SITE + "/regime/"
CHAIN_ORDER = ["base", "ethereum", "arbitrum", "solana"]
CHAIN_NAMES = {"base": "Base", "ethereum": "Ethereum", "arbitrum": "Arbitrum", "solana": "Solana"}
REGIMES = {"defi_premium", "rwa_premium", "parity"}
MAX_LOG = 30

# Patterns that would indicate paid numeric data leaking into the page.
LEAK_PATTERNS = [
    re.compile(r"\b\d+(\.\d+)?\s?(bps|bp)\b", re.I),
    re.compile(r"\b\d+(\.\d+)?\s?%"),
    re.compile(r"\b(apy|tvl)\b\s*[:=]?\s*\$?\d", re.I),
    re.compile(r"\bspread_bps\b|\bnet_apy\b|\bsupply_apy\b", re.I),
]


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "zap-docs-regime-page/1.0", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status != 200:
            raise RuntimeError(f"{url} returned HTTP {resp.status}")
        return resp.read()


def e(x) -> str:
    return html.escape(str(x), quote=True)


def load_regime(raw: bytes) -> dict:
    data = json.loads(raw.decode("utf-8"))
    chains = data.get("chains")
    if not isinstance(chains, dict) or not chains:
        raise ValueError("regime.json: missing chains")
    for name, c in chains.items():
        if c.get("regime") not in REGIMES:
            raise ValueError(f"regime.json: unexpected regime for {name}: {c.get('regime')!r}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("snapshot_date_utc", ""))):
        raise ValueError("regime.json: bad snapshot_date_utc")
    return data


def load_log(raw: bytes) -> list[dict]:
    root = ET.fromstring(raw)
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        desc = (it.findtext("description") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        m = re.search(r"(\d{4}-\d{2}-\d{2})", title)
        if m:
            date = m.group(1)
        elif pub:
            date = parsedate_to_datetime(pub).strftime("%Y-%m-%d")
        else:
            continue
        # Keep only the per-chain regime summary; drop the paid-endpoint pointer sentence.
        summary = desc.split("Full spreads")[0].strip()
        summary = re.sub(r"^Regime \d{4}-\d{2}-\d{2}:\s*", "", title) if not summary else summary
        items.append({"date": date, "title": title, "summary": summary})
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:MAX_LOG]


def flip_text(v) -> str:
    if v is True:
        return "yes"
    if v is False:
        return "no"
    return "unknown"


def render(data: dict, log: list[dict]) -> str:
    snap = data["snapshot_date_utc"]
    updated = str(data.get("updated_utc", ""))
    chains = data["chains"]
    order = [c for c in CHAIN_ORDER if c in chains] + sorted(c for c in chains if c not in CHAIN_ORDER)
    flipped = [c for c in order if chains[c].get("flipped_today") is True]

    rows = []
    for c in order:
        info = chains[c]
        fl = info.get("flipped_today")
        cls = ' class="flipped"' if fl is True else ""
        rows.append(
            f"<tr{cls}><td>{e(CHAIN_NAMES.get(c, c))}</td><td><code>{e(info['regime'])}</code></td>"
            f"<td>{flip_text(fl)}</td><td>{e(updated)}</td></tr>"
        )

    if flipped:
        names = ", ".join(CHAIN_NAMES.get(c, c) for c in flipped)
        flip_line = f"Flipped today: <strong>{e(names)}</strong>."
    else:
        flip_line = "No chain flipped today."

    if log:
        log_rows = "\n".join(
            f"<tr><td>{e(i['date'])}</td><td>{e(i['summary'])}</td></tr>" for i in log
        )
        log_html = (
            "<table>\n<thead><tr><th>Date (UTC)</th><th>Summary</th></tr></thead>\n<tbody>\n"
            + log_rows + "\n</tbody>\n</table>"
        )
    else:
        log_html = "<p>No daily history published yet.</p>"

    desc = (
        f"Daily DeFi vs RWA (tokenized Treasury) USDC yield regime on Base, Ethereum, Arbitrum and Solana, "
        f"as of {snap}. Free regime labels and flip history from Zap Capital."
    )
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": PAGE,
                "url": PAGE,
                "name": "DeFi vs RWA USDC regime by chain",
                "description": desc,
                "dateModified": snap,
                "isPartOf": {"@type": "WebSite", "name": "Zap Capital docs", "url": SITE + "/"},
                "publisher": {"@type": "Organization", "name": "Zap Capital", "url": "https://zap.capital"},
                "mainEntity": {"@id": PAGE + "#dataset"},
            },
            {
                "@type": "Dataset",
                "@id": PAGE + "#dataset",
                "name": "Zap Capital daily DeFi vs RWA USDC regime labels",
                "description": (
                    "Free daily per-chain regime labels (defi_premium, rwa_premium, parity) for DeFi USDC lending "
                    "versus RWA / tokenized Treasury yields on Base, Ethereum, Arbitrum and Solana, and which chains "
                    "flipped. Regime labels only; spreads and yields are in the paid x402 endpoint."
                ),
                "url": PAGE,
                "dateModified": snap,
                "creator": {"@type": "Organization", "name": "Zap Capital", "url": "https://zap.capital"},
                "spatialCoverage": ["Base", "Ethereum", "Arbitrum", "Solana"],
                "keywords": ["USDC", "DeFi", "RWA", "tokenized Treasury", "yield regime", "x402"],
                "isAccessibleForFree": True,
                "distribution": [
                    {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": REGIME_JSON},
                    {"@type": "DataDownload", "encodingFormat": "application/rss+xml", "contentUrl": REGIME_XML},
                ],
                "subjectOf": {"@type": "WebAPI", "name": "USDC RWA Hurdle (paid, x402)", "url": PAID},
            },
        ],
    }
    ld_text = json.dumps(ld, indent=2, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DeFi vs RWA USDC regime today: Base, Ethereum, Arbitrum, Solana | Zap Capital</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{PAGE}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Zap Capital docs">
<meta property="og:title" content="DeFi vs RWA USDC regime today | Zap Capital">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{PAGE}">
<meta name="twitter:card" content="summary">
<link rel="alternate" type="application/rss+xml" href="{REGIME_XML}" title="Zap Capital regime flips (RSS)">
<link rel="alternate" type="application/json" href="{REGIME_JSON}" title="Zap Capital regime trigger (JSON)">
<link rel="alternate" type="text/plain" href="/llms.txt" title="llms.txt">
<script type="application/ld+json">
{ld_text}
</script>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:720px;margin:48px auto;padding:0 20px;line-height:1.6;color:#111;background:#fff}}
h1{{font-size:1.8rem;margin-bottom:.2rem}}h2{{font-size:1.15rem;margin-top:2rem}}
a{{color:#0a58ca}}code{{background:#f3f3f3;padding:1px 4px;border-radius:3px}}
footer{{margin-top:3rem;font-size:.85rem;color:#555}}
table{{border-collapse:collapse;width:100%;font-size:.95rem}}
th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid #e3e3e3;vertical-align:top}}
th{{background:#f7f7f7}}
tr.flipped td{{background:#fff6d6;font-weight:600}}
.box{{border:1px solid #e3e3e3;border-radius:6px;padding:4px 16px 12px;background:#fafafa}}
</style>
</head>
<body>
<header>
<p><a href="/">Zap Capital docs</a></p>
<h1>DeFi vs RWA USDC regime by chain</h1>
<p>The daily regime shows whether DeFi USDC lending or RWA / tokenized Treasury yields lead on Base, Ethereum, Arbitrum and Solana.</p>
</header>
<main>
<h2>Today's regime ({e(snap)})</h2>
<p>Snapshot updated {e(updated)}. {flip_line} Highlighted rows flipped today.</p>
<table>
<thead><tr><th>Chain</th><th>Regime</th><th>Flipped today</th><th>Updated at (UTC)</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
<p>Regime labels: <code>defi_premium</code> (DeFi USDC lending leads), <code>rwa_premium</code> (RWA / tokenized Treasuries lead), <code>parity</code> (close together). <code>flipped_today</code> compares this snapshot's regime with the previous daily snapshot. This page shows regime labels only; spreads and yields are in the paid endpoint.</p>

<h2>Recent daily flip log</h2>
{log_html}

<h2>For AI Agents &amp; Developers</h2>
<div class="box">
<ul>
<li>Free JSON trigger: <a href="{REGIME_JSON}">{REGIME_JSON}</a></li>
<li>Free RSS feed: <a href="{REGIME_XML}">{REGIME_XML}</a></li>
<li>Paid x402 spreads and APYs: <a href="{PAID}?chain=all">{PAID}?chain=all</a> ($0.02 USDC on Base), or one chain with <code>?chain=base|ethereum|arbitrum|solana</code> ($0.01).</li>
<li>Agent Skill: <a href="{SITE}/skill.md">{SITE}/skill.md</a></li>
<li>MCP server: <a href="https://zap-usdc-hurdle.fly.dev/mcp">https://zap-usdc-hurdle.fly.dev/mcp</a></li>
<li>OpenAPI spec: <a href="https://zap-usdc-hurdle.fly.dev/openapi.json">https://zap-usdc-hurdle.fly.dev/openapi.json</a></li>
</ul>
<p>Suggested loop: poll the free trigger daily and call the paid endpoint only when a chain flips or current spreads or APYs are needed.</p>
</div>
</main>
<footer>
<p>Informational data only, not financial or regulatory advice. DeFi and agent-driven systems involve significant risk of loss. Yields are not guaranteed. Market-wide data only.</p>
</footer>
</body>
</html>
"""


def sitemap(root: Path, lastmod: str) -> str:
    urls = ["/"]
    for p in sorted(root.rglob("index.html")):
        rel = p.parent.relative_to(root).as_posix()
        if rel == "." or any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        urls.append("/" + rel + "/")
    if "/regime/" not in urls:
        urls.append("/regime/")
    for extra in ("/skill.md", "/llms.txt"):
        if (root / extra.lstrip("/")).exists():
            urls.append(extra)
    seen, ordered = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            ordered.append(u)
    body = "\n".join(
        f"  <url>\n    <loc>{e(SITE + u)}</loc>\n    <lastmod>{e(lastmod)}</lastmod>\n  </url>" for u in ordered
    )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n"


ROBOTS = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


def write_if_changed(path: Path, text: str) -> None:
    data = text.encode("utf-8")
    if path.exists() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def check_leaks(text: str) -> list[str]:
    text = re.sub(r"<style>.*?</style>", "", text, flags=re.S)
    return [m.group(0) for pat in LEAK_PATTERNS for m in pat.finditer(text)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = Path(args.repo_root).resolve()

    try:
        data = load_regime(fetch(REGIME_JSON))
        log = load_log(fetch(REGIME_XML))
    except Exception as exc:  # network, JSON or XML failure: leave existing files untouched
        print(f"error: {exc}", file=sys.stderr)
        return 1

    page = render(data, log)
    leaks = check_leaks(page)
    if leaks:
        print(f"error: possible paid data in page: {leaks}", file=sys.stderr)
        return 1

    write_if_changed(root / "regime" / "index.html", page)
    write_if_changed(root / "sitemap.xml", sitemap(root, data["snapshot_date_utc"]))
    robots = root / "robots.txt"
    if not robots.exists():
        robots.write_text(ROBOTS, encoding="utf-8")
    print(f"ok: regime page for {data['snapshot_date_utc']} ({len(log)} log entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
