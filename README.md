# EU Anti-Greenwashing (EmpCo / ECGT) Website Compliance Auditor (MCP Ready)

> **Quick Start ($0 to try):** Apify Free accounts include **$5/month free credit** (~250 free URL audits at $0.02/URL). Click **Start** with the prefilled demo URL (`https://www.patagonia.com`) for a full JSON report in ~5 seconds, or try our instant browser checker at https://eu-compliance-suite-api-w9d7.vercel.app/eu-ai-act-checker.

Automatically audit websites, e-commerce storefronts, and product pages for compliance with the **EU Empowering Consumers for the Green Transition Directive (EmpCo / ECGT — Directive (EU) 2024/825)**, actively enforced across all EU Member States since **September 27, 2026**.

EmpCo amends the EU Unfair Commercial Practices Directive (UCPD) to **outright blacklist** vague environmental claims, offset-based "carbon neutral" marketing, and self-created eco badges—with **no grace period for existing web pages or stock** and penalties reaching **at least 4% of annual turnover**.

Engineered for **lightweight speed (no headless browser cost)**, **e-commerce & ESG legal agencies**, and **AI Agents via MCP (`mcp.apify.com`)**.

---

## What Questions Can This Actor Answer? (MCP / AI Agent Friendly)

Connect via **Apify MCP** to Claude, Cursor, ChatGPT, or n8n to run instant greenwashing risk checks:
- *"Audit `https://brand-shop.eu/products/jacket` for EU EmpCo anti-greenwashing violations."*
- *"Does this storefront use blacklisted offset-based 'carbon neutral' shipping or product claims?"*
- *"Screen 500 European Shopify/WooCommerce stores for unsubstantiated 'eco-friendly' / 'sustainable' claims without recognized certifications."*
- *"Check if this company's 'Net Zero by 2030' pledge links to a verified transition plan or SBTi assurance."*

---

## What It Checks (Directive (EU) 2024/825 Coverage)

| EmpCo / UCPD Provision | What This Auditor Detects |
| --- | --- |
| **UCPD Annex I, pt. 4c — Offset-Based Carbon Neutrality Ban** | Flags **critical** per-se violations combining neutrality terms (*carbon neutral, climate neutral, klimaneutral, neutre en carbone*) with offsetting mechanisms (*carbon credits, tree planting, compensation*). |
| **UCPD Annex I, pt. 4a — Banned Generic Green Claims** | Detects multilingual (EN/DE/FR/ES/IT/NL) generic terms (*eco-friendly, environmentally friendly, sustainable product, umweltfreundlich, éco-responsable, milieuvriendelijk*) and cross-checks page + linked `/sustainability` pages for 20+ recognized certifications (EU Ecolabel, Blue Angel, Nordic Swan, GOTS, OEKO-TEX, FSC, Cradle to Cradle, B Corp, ISO 14024, etc.). |
| **UCPD Annex I, pt. 2a — Self-Created Sustainability Badges** | Detects image/SVG badges (`eco-badge`, `green-seal`, `sustainability-stamp`) lacking a recognized independent certification scheme or public authority reference. |
| **UCPD Article 6(2)(d) — Future Net-Zero / ESG Pledges** | Flags future commitments (*Net Zero by 2030/2040/2050*) lacking visible transition plans, interim targets, or third-party verification (SBTi / CSRD assurance). |
| **UCPD Annex I, pt. 10a — Legal Baselines as Green Features** | Flags marketing claims promoting already-mandatory EU legal baselines (e.g., *CFC-free*, EU cosmetics *not tested on animals*) as unique eco advantages. |

---

## Input Example

### Single URL (Best for MCP / AI Agents)
```json
{
  "url": "https://example.com",
  "checkSustainabilityPages": true,
  "compactOutput": true
}
```

### Bulk Storefront Screening (Best for Agencies & Legal Teams)
```json
{
  "urls": [
    "https://fashion-brand.eu",
    "https://beauty-shop.de/product/serum",
    "https://outdoor-gear.fr"
  ],
  "checkSustainabilityPages": true,
  "compactOutput": false,
  "maxConcurrency": 10
}
```

---

## Output Example (Low-Token MCP JSON)

```json
{
  "url": "https://fashion-brand.eu",
  "status": "ok",
  "http_status": 200,
  "audited_at": "2026-12-13T09:15:00+00:00",
  "compliance_score": 30,
  "grade": "F",
  "risk_level": "critical",
  "generic_green_claims_found": ["eco-friendly", "sustainable product/choice"],
  "offset_neutrality_risk": true,
  "future_pledges_found": false,
  "suspect_eco_badges_count": 0,
  "recognized_certifications_found": [],
  "findings_count": 2,
  "findings": [
    {
      "code": "EMPCO_4C_OFFSET_CARBON_NEUTRAL_BAN",
      "provision": "UCPD Annex I, point 4c (Directive (EU) 2024/825)",
      "severity": "critical",
      "title": "Blacklisted offset-based 'carbon/climate neutral' claim detected",
      "description": "Detected carbon/climate neutrality claims alongside carbon offsetting references...",
      "remediation": "Immediately remove offset-based 'carbon neutral' or 'climate neutral' claims from product pages, checkout, and marketing copy."
    }
  ],
  "regulation": {
    "name": "Directive (EU) 2024/825 (EmpCo / ECGT — Empowering Consumers for the Green Transition)",
    "enforced_since": "2026-09-27",
    "max_penalty": "At least 4% of annual turnover in relevant EU Member States (or EUR 2M+ where turnover unavailable)"
  }
}
```

---

## Pricing (Pay-Per-Event)

Pay only for successfully audited URLs (`url-audited` event). Failed/unreachable domains are **not charged**.

---

## Disclaimer

Automated technical pre-screening based on publicly observable webpage copy, images, and linked sustainability pages. Does **not** constitute formal legal advice.
