"""Apify Actor entrypoint for EU Anti-Greenwashing (EmpCo / ECGT) Compliance Auditor."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

import httpx
from apify import Actor

from .auditor import audit_html, discover_sustainability_links, normalize_url

EVENT_URL_AUDITED = "url-audited"
USER_AGENT = (
    "Mozilla/5.0 (compatible; EU-EmpCo-Greenwashing-Auditor/1.0; "
    "+https://apify.com/store)"
)


def _collect_urls(actor_input: dict[str, Any]) -> list[str]:
    raw_urls: list[str] = []
    single = actor_input.get("url")
    if isinstance(single, str) and single.strip():
        raw_urls.append(single)

    bulk = actor_input.get("urls")
    if isinstance(bulk, list):
        for item in bulk:
            if isinstance(item, str) and item.strip():
                raw_urls.append(item)
            elif isinstance(item, dict) and isinstance(item.get("url"), str):
                raw_urls.append(item["url"])

    deduped: list[str] = []
    seen: set[str] = set()
    for raw in raw_urls:
        norm = normalize_url(raw)
        if norm and norm not in seen:
            seen.add(norm)
            deduped.append(norm)
    return deduped


async def _fetch_page(client: httpx.AsyncClient, url: str) -> tuple[int, str, str]:
    resp = await client.get(url, follow_redirects=True)
    return resp.status_code, str(resp.url), resp.text


async def _audit_single_url(
    client: httpx.AsyncClient,
    url: str,
    *,
    check_sustainability_pages: bool,
    compact_output: bool,
) -> dict[str, Any]:
    try:
        status_code, final_url, html = await _fetch_page(client, url)
    except httpx.HTTPError as exc:
        return {
            "url": url,
            "status": "fetch_error",
            "http_status": None,
            "audited_at": datetime.now(timezone.utc).isoformat(),
            "error": f"{type(exc).__name__}: {exc}",
            "compliance_score": None,
            "grade": None,
            "risk_level": "unknown",
            "findings_count": 0,
            "findings": [],
        }

    sustainability_pages: list[dict[str, str]] = []
    if check_sustainability_pages and html:
        for s_url in discover_sustainability_links(final_url, html, max_links=2):
            try:
                s_status, s_final, s_html = await _fetch_page(client, s_url)
                if 200 <= s_status < 400 and s_html:
                    sustainability_pages.append({"url": s_final, "html": s_html})
            except httpx.HTTPError:
                continue

    return audit_html(
        final_url,
        html,
        http_status=status_code,
        sustainability_pages=sustainability_pages,
        compact_output=compact_output,
    )


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}
        urls = _collect_urls(actor_input)

        if not urls:
            Actor.log.warning("No valid URLs provided in 'url' or 'urls' input.")
            return

        check_sustainability = bool(actor_input.get("checkSustainabilityPages", True))
        compact_output = bool(actor_input.get("compactOutput", True))
        max_concurrency = max(1, min(20, int(actor_input.get("maxConcurrency", 5))))
        timeout_seconds = max(5, min(60, int(actor_input.get("timeoutSeconds", 15))))

        Actor.log.info(
            "Starting EU EmpCo/ECGT anti-greenwashing audit for %d URL(s) (concurrency=%d)",
            len(urls),
            max_concurrency,
        )

        semaphore = asyncio.Semaphore(max_concurrency)
        stop_charging = asyncio.Event()

        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,de;q=0.8,fr;q=0.7",
        }

        async with httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(timeout_seconds),
            limits=httpx.Limits(max_connections=max_concurrency * 2),
        ) as client:

            async def _worker(target_url: str) -> None:
                if stop_charging.is_set():
                    return
                async with semaphore:
                    if stop_charging.is_set():
                        return
                    result = await _audit_single_url(
                        client,
                        target_url,
                        check_sustainability_pages=check_sustainability,
                        compact_output=compact_output,
                    )

                    if result.get("status") == "ok":
                        charge_res = await Actor.charge(event_name=EVENT_URL_AUDITED, count=1)
                        if getattr(charge_res, "event_charge_limit_reached", False):
                            Actor.log.info("User spending limit reached; stopping remaining URLs.")
                            stop_charging.set()

                    await Actor.push_data(result)

            await asyncio.gather(*(_worker(u) for u in urls))

        Actor.log.info("EU EmpCo/ECGT anti-greenwashing audit finished.")


if __name__ == "__main__":
    asyncio.run(main())
