"""Core EU Anti-Greenwashing (EmpCo / ECGT) HTML & sustainability compliance engine.

Zero dependency on Apify SDK so it runs cleanly in unit tests, standalone CLI,
or inside the Apify Actor runtime.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from .rules import (
    FUTURE_PLEDGE_PATTERNS,
    FUTURE_PLEDGE_SUBSTANTIATION_PATTERNS,
    GENERIC_GREEN_CLAIM_PATTERNS,
    LEGAL_REQUIREMENT_CLAIM_PATTERNS,
    NEUTRALITY_CLAIM_PATTERNS,
    OFFSET_MECHANISM_PATTERNS,
    RECOGNIZED_CERTIFICATIONS,
    REGULATION_METADATA,
    SUSPECT_ECO_BADGE_PATTERNS,
    SUSTAINABILITY_LINK_KEYWORDS,
)


@dataclass
class AuditFinding:
    """Single actionable EU EmpCo / ECGT anti-greenwashing compliance finding."""

    code: str
    provision: str
    severity: str  # "critical" | "high" | "medium" | "low" | "info"
    title: str
    description: str
    remediation: str
    evidence: list[str] = field(default_factory=list)


def normalize_url(raw_url: str) -> str:
    """Normalize a user-supplied URL with an explicit https scheme."""
    cleaned = raw_url.strip()
    if not cleaned:
        return ""
    if not re.match(r"^https?://", cleaned, re.IGNORECASE):
        cleaned = f"https://{cleaned}"
    return cleaned


def _extract_snippet(text: str, match: re.Match[str], radius: int = 55) -> str:
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    snippet = re.sub(r"\s+", " ", text[start:end]).strip()
    return snippet[:170]


def _extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for noisy in soup(["script", "style", "noscript", "svg"]):
        noisy.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def discover_sustainability_links(base_url: str, html: str, max_links: int = 2) -> list[str]:
    """Discover same-domain Sustainability, ESG, Impact, or Certification pages."""
    soup = BeautifulSoup(html, "lxml")
    base_host = urlparse(base_url).netloc.lower()
    candidates: list[tuple[int, str]] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = str(a["href"]).strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.scheme not in ("http", "https") or parsed.netloc.lower() != base_host:
            continue

        canonical = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if canonical in seen or canonical.rstrip("/") == base_url.rstrip("/"):
            continue

        link_text = (a.get_text(" ", strip=True) or "").lower()
        combined = f"{parsed.path.lower()} {link_text}"

        score = 0
        if any(k in combined for k in ("sustainability", "nachhaltigkeit", "durabilite", "sostenibilidad", "certifications")):
            score = 100
        elif any(k in combined for k in SUSTAINABILITY_LINK_KEYWORDS):
            score = 70

        if score > 0:
            seen.add(canonical)
            candidates.append((score, full_url))

    candidates.sort(key=lambda x: x[0], reverse=True)
    return [u for _, u in candidates[:max_links]]


def _detect_certifications(text: str) -> list[str]:
    found: list[str] = []
    for cert_name, pat in RECOGNIZED_CERTIFICATIONS:
        if pat.search(text):
            found.append(cert_name)
    return found


def _detect_suspect_badges(soup: BeautifulSoup) -> list[str]:
    """Detect images/badges whose filename, alt, or class looks like a self-created eco label."""
    suspects: list[str] = []
    known_cert_patterns = [pat for _, pat in RECOGNIZED_CERTIFICATIONS]

    for img in soup.find_all(["img", "svg"]):
        attrs_blob = " ".join(
            [
                str(img.get("alt", "")),
                str(img.get("title", "")),
                str(img.get("src", "")),
                " ".join(img.get("class", [])) if isinstance(img.get("class"), list) else str(img.get("class", "")),
                str(img.get("aria-label", "")),
            ]
        )
        if not attrs_blob.strip():
            continue
        if any(p.search(attrs_blob) for p in SUSPECT_ECO_BADGE_PATTERNS) and not any(
            kp.search(attrs_blob) for kp in known_cert_patterns
        ):
            snippet = re.sub(r"\s+", " ", attrs_blob).strip()[:120]
            if snippet not in suspects:
                suspects.append(snippet)
            if len(suspects) >= 4:
                break
    return suspects


def _score_to_grade(score: int) -> tuple[str, str]:
    if score >= 90:
        return "A", "low"
    if score >= 75:
        return "B", "low"
    if score >= 60:
        return "C", "medium"
    if score >= 40:
        return "D", "high"
    return "F", "critical"


def audit_html(
    url: str,
    html: str,
    *,
    http_status: int = 200,
    sustainability_pages: list[dict[str, str]] | None = None,
    compact_output: bool = True,
) -> dict[str, Any]:
    """Run a full EU EmpCo / ECGT Directive (EU) 2024/825 anti-greenwashing audit."""
    soup = BeautifulSoup(html, "lxml")
    visible_text = _extract_visible_text(html)
    word_count = len(visible_text.split())

    is_spa_shell = word_count < 40 and bool(
        re.search(r"id=[\"'](?:root|app|__next|__nuxt)[\"']", html, re.I)
    )

    # Combine main + linked sustainability page text for certification & substantiation lookup
    linked_texts = [_extract_visible_text(p.get("html", "")) for p in (sustainability_pages or [])]
    combined_corpus = "\n".join([visible_text, *linked_texts])

    certifications_main = _detect_certifications(visible_text)
    certifications_all = _detect_certifications(combined_corpus)
    substantiation_found = any(pat.search(combined_corpus) for pat in FUTURE_PLEDGE_SUBSTANTIATION_PATTERNS)

    # 1. Generic Environmental Claims (UCPD Annex I, pt. 4a)
    generic_claims: list[str] = []
    generic_evidence: list[str] = []
    for label, pat in GENERIC_GREEN_CLAIM_PATTERNS:
        m = pat.search(visible_text)
        if m:
            generic_claims.append(label)
            generic_evidence.append(_extract_snippet(visible_text, m))

    # 2. Neutrality Claims + Offset Signals (UCPD Annex I, pt. 4c)
    neutrality_matches = [
        _extract_snippet(visible_text, m)
        for pat in NEUTRALITY_CLAIM_PATTERNS
        if (m := pat.search(visible_text))
    ]
    offset_matches = [
        _extract_snippet(combined_corpus, m)
        for pat in OFFSET_MECHANISM_PATTERNS
        if (m := pat.search(combined_corpus))
    ]

    # 3. Self-Certified / Unverified Sustainability Badges (UCPD Annex I, pt. 2a)
    suspect_badges = _detect_suspect_badges(soup)

    # 4. Future Environmental Performance Pledges (UCPD Art. 6(2)(d))
    future_pledges = [
        _extract_snippet(visible_text, m)
        for pat in FUTURE_PLEDGE_PATTERNS
        if (m := pat.search(visible_text))
    ]

    # 5. Legal Requirements Presented as Distinctive Features (UCPD Annex I, pt. 10a)
    legal_req_claims: list[str] = []
    legal_req_evidence: list[str] = []
    for label, pat in LEGAL_REQUIREMENT_CLAIM_PATTERNS:
        m = pat.search(visible_text)
        if m:
            legal_req_claims.append(label)
            legal_req_evidence.append(_extract_snippet(visible_text, m))

    findings: list[AuditFinding] = []
    score = 100
    offset_neutrality_risk = False

    # Rule 1: Offset-Based Carbon/Climate Neutrality (CRITICAL BLACKLIST)
    if neutrality_matches and offset_matches:
        offset_neutrality_risk = True
        score -= 40
        findings.append(
            AuditFinding(
                code="EMPCO_4C_OFFSET_CARBON_NEUTRAL_BAN",
                provision="UCPD Annex I, point 4c (Directive (EU) 2024/825)",
                severity="critical",
                title="Blacklisted offset-based 'carbon/climate neutral' claim detected",
                description=(
                    "Detected carbon/climate neutrality claims alongside carbon offsetting references "
                    "(carbon credits / tree planting / compensation). Since September 27, 2026, claiming "
                    "a product or service has a neutral, reduced, or positive climate impact based on "
                    "emissions offsetting is strictly prohibited across the EU."
                ),
                remediation=(
                    "Immediately remove offset-based 'carbon neutral' or 'climate neutral' claims from "
                    "product pages, checkout, and marketing copy. Separate actual value-chain emission "
                    "reductions from voluntary climate contribution investments."
                ),
                evidence=(neutrality_matches[:2] + offset_matches[:1]),
            )
        )
    elif neutrality_matches:
        score -= 20
        findings.append(
            AuditFinding(
                code="EMPCO_4C_UNVERIFIED_NEUTRALITY_CLAIM",
                provision="UCPD Annex I, point 4c (Directive (EU) 2024/825)",
                severity="high",
                title="Carbon/climate neutrality claim requires lifecycle proof (zero offset reliance)",
                description=(
                    "Detected 'carbon neutral' / 'climate neutral' / 'net-zero product' language. "
                    "Under EmpCo, such claims are unlawful if reliant on offsets and require rigorous "
                    "lifecycle value-chain substantiation."
                ),
                remediation=(
                    "Verify the claim relies 0% on greenhouse gas offsets and replace broad neutrality "
                    "labels with specific, measurable lifecycle emission reduction metrics."
                ),
                evidence=neutrality_matches[:2],
            )
        )

    # Rule 2: Generic Environmental Claims (BLACKLIST without recognized excellence)
    if generic_claims:
        if not certifications_all:
            score -= 30
            findings.append(
                AuditFinding(
                    code="EMPCO_4A_GENERIC_GREEN_CLAIM_UNSUBSTANTIATED",
                    provision="UCPD Annex I, point 4a (Directive (EU) 2024/825)",
                    severity="high",
                    title=f"Generic environmental claim(s) detected without recognized certification ({len(generic_claims)} matched)",
                    description=(
                        f"Found generic green terms ({', '.join(generic_claims[:4])}) with no recognized "
                        "official certification (e.g., EU Ecolabel, Blue Angel, Nordic Swan, GOTS, FSC) "
                        "detected on the page or linked sustainability pages."
                    ),
                    remediation=(
                        "Replace vague labels ('eco-friendly', 'green', 'sustainable') with concrete, "
                        "verifiable product specifications (e.g., 'made with 80% GRS-certified recycled polyester') "
                        "or cite a qualifying official Type I ecolabel (ISO 14024 / EU Ecolabel)."
                    ),
                    evidence=generic_evidence[:3],
                )
            )
        else:
            score -= 10
            findings.append(
                AuditFinding(
                    code="EMPCO_4A_GENERIC_CLAIM_VERIFY_SCOPE",
                    provision="UCPD Annex I, point 4a & 4b (Directive (EU) 2024/825)",
                    severity="medium",
                    title="Generic green claim paired with certification — verify whole-product scope",
                    description=(
                        f"Found generic green terms ({', '.join(generic_claims[:3])}) alongside "
                        f"certification mentions ({', '.join(certifications_all[:3])}). Under EmpCo, "
                        "generic claims are only lawful if the recognized certification applies to the "
                        "entire product/business claimed and is clearly specified on the same medium."
                    ),
                    remediation=(
                        "Ensure the exact certification ID/scope is displayed right next to each generic claim "
                        "and does not overstate partial attributes (e.g., packaging only) as whole-product sustainability."
                    ),
                    evidence=generic_evidence[:2],
                )
            )

    # Rule 3: Self-Certified / Unverified Eco Badges (BLACKLIST)
    if suspect_badges and not certifications_main:
        score -= 20
        findings.append(
            AuditFinding(
                code="EMPCO_2A_UNVERIFIED_SUSTAINABILITY_LABEL",
                provision="UCPD Annex I, point 2a (Directive (EU) 2024/825)",
                severity="high",
                title="Potential self-created / unverified sustainability badge image detected",
                description=(
                    "Detected eco/green badge or seal graphics in HTML/image attributes that do not "
                    "reference a recognized third-party certification scheme or public authority. "
                    "Self-certified sustainability labels are blacklisted under EmpCo."
                ),
                remediation=(
                    "Remove proprietary in-house 'eco-friendly' stamps/seals unless backed by an "
                    "independent, publicly transparent third-party certification scheme or official EU/national label."
                ),
                evidence=suspect_badges[:2],
            )
        )

    # Rule 4: Future Environmental Performance Pledges (UCPD Art. 6(2)(d))
    if future_pledges and not substantiation_found:
        score -= 15
        findings.append(
            AuditFinding(
                code="EMPCO_6_2D_UNVERIFIED_FUTURE_PLEDGE",
                provision="UCPD Article 6(2)(d) (Directive (EU) 2024/825)",
                severity="medium",
                title="Future net-zero / sustainability pledge lacks visible transition plan or third-party verification",
                description=(
                    "Detected a future environmental performance target (e.g., 'Net Zero by 2030/2050') "
                    "without clear references to a publicly available implementation plan, interim targets, "
                    "or regular independent third-party verification (such as SBTi or CSRD assurance)."
                ),
                remediation=(
                    "Link directly to a realistic, time-bound transition plan with measurable interim "
                    "targets, allocated resources, and published independent third-party verification findings."
                ),
                evidence=future_pledges[:2],
            )
        )

    # Rule 5: Legal Requirement Misrepresentation (UCPD Annex I, pt. 10a)
    if legal_req_claims:
        score -= 10
        findings.append(
            AuditFinding(
                code="EMPCO_10A_LEGAL_BASELINE_AS_FEATURE",
                provision="UCPD Annex I, point 10a (Directive (EU) 2024/825)",
                severity="medium",
                title="Potential legal baseline presented as a distinctive green feature",
                description=(
                    f"Detected claim(s) ({', '.join(legal_req_claims)}) that may present requirements "
                    "already imposed by EU law on all products in the category as a unique brand advantage."
                ),
                remediation=(
                    "Verify whether the claimed absence (e.g., CFC-free, animal-testing-free in EU cosmetics) "
                    "is already mandatory across the EU market; if so, remove it as a promotional green selling point."
                ),
                evidence=legal_req_evidence[:2],
            )
        )

    if is_spa_shell:
        findings.append(
            AuditFinding(
                code="TECH_JS_SPA_DETECTED",
                provision="Technical Note",
                severity="info",
                title="Client-side rendered SPA shell detected (limited static HTML copy)",
                description=(
                    f"Only {word_count} server-rendered words were detected. Product copy rendered "
                    "exclusively via client-side JavaScript after hydration may not appear in static HTTP inspection."
                ),
                remediation="Verify CSR/SPA storefronts via SSR HTML or product feed exports for full coverage.",
                evidence=[f"server_rendered_words={word_count}"],
            )
        )

    score = max(0, min(100, score))
    grade, risk_level = _score_to_grade(score)

    serialized_findings = []
    for f in findings:
        item = asdict(f)
        if compact_output:
            item["evidence"] = item["evidence"][:2]
        serialized_findings.append(item)

    report: dict[str, Any] = {
        "url": url,
        "status": "ok",
        "http_status": http_status,
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "compliance_score": score,
        "grade": grade,
        "risk_level": risk_level,
        "generic_green_claims_found": generic_claims,
        "offset_neutrality_risk": offset_neutrality_risk,
        "future_pledges_found": bool(future_pledges),
        "suspect_eco_badges_count": len(suspect_badges),
        "recognized_certifications_found": certifications_all,
        "findings_count": len([f for f in findings if f.severity in ("critical", "high", "medium")]),
        "findings": serialized_findings,
        "regulation": {
            "name": REGULATION_METADATA["regulation"],
            "enforced_since": REGULATION_METADATA["enforced_since"],
            "max_penalty": REGULATION_METADATA["max_penalty"],
        },
    }

    if not compact_output:
        report["details"] = {
            "server_rendered_words": word_count,
            "is_spa_shell": is_spa_shell,
            "generic_claim_snippets": generic_evidence,
            "neutrality_claim_snippets": neutrality_matches,
            "offset_mechanism_snippets": offset_matches,
            "future_pledge_snippets": future_pledges,
            "substantiation_detected": substantiation_found,
            "suspect_badges": suspect_badges,
            "legal_requirement_claims": legal_req_claims,
            "sustainability_pages_checked": [p.get("url", "") for p in (sustainability_pages or [])],
            "disclaimer": REGULATION_METADATA["disclaimer"],
        }

    return report
