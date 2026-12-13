"""Standalone local CLI for EU Anti-Greenwashing (EmpCo / ECGT) Auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .auditor import audit_html, discover_sustainability_links, normalize_url


def _fetch_sync(url: str, timeout: int = 15) -> tuple[int, str, str]:
    import requests

    resp = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "Mozilla/5.0 (compatible; EU-EmpCo-Greenwashing-Auditor/1.0)"},
        allow_redirects=True,
    )
    return resp.status_code, resp.url, resp.text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit a website or local HTML file for EU EmpCo / ECGT anti-greenwashing compliance."
    )
    parser.add_argument("target", help="Website URL (https://...) or path to a local HTML file.")
    parser.add_argument("--full", action="store_true", help="Include full detailed snippets.")
    parser.add_argument("--no-esg", action="store_true", help="Skip fetching linked sustainability pages.")
    args = parser.parse_args(argv)

    local_path = Path(args.target)
    if local_path.is_file():
        html = local_path.read_text(encoding="utf-8", errors="replace")
        report = audit_html(
            url=f"file://{local_path.resolve()}",
            html=html,
            http_status=200,
            compact_output=not args.full,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    url = normalize_url(args.target)
    status_code, final_url, html = _fetch_sync(url)
    linked: list[dict[str, str]] = []
    if not args.no_esg:
        for s_url in discover_sustainability_links(final_url, html, max_links=2):
            try:
                s_status, s_final, s_html = _fetch_sync(s_url)
                if 200 <= s_status < 400:
                    linked.append({"url": s_final, "html": s_html})
            except Exception:
                continue

    report = audit_html(
        url=final_url,
        html=html,
        http_status=status_code,
        sustainability_pages=linked,
        compact_output=not args.full,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
