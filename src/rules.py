"""EU Empowering Consumers for the Green Transition (EmpCo / ECGT) Directive (EU) 2024/825 rules."""

from __future__ import annotations

import re


def _compile(*raw_patterns: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(p, re.IGNORECASE) for p in raw_patterns)


# ---------------------------------------------------------------------------
# UCPD Annex I, pt. 4a: Generic Environmental Claims (EN, DE, FR, ES, IT, NL)
# Prohibited unless recognized excellent environmental performance is demonstrated.
# ---------------------------------------------------------------------------
GENERIC_GREEN_CLAIM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    # English
    ("eco-friendly", re.compile(r"\beco[- ]?friendly\b", re.I)),
    ("environmentally friendly", re.compile(r"\benvironmentally[- ]?friendly\b", re.I)),
    ("climate friendly", re.compile(r"\bclimate[- ]?friendly\b", re.I)),
    ("earth / planet friendly", re.compile(r"\b(?:earth|planet|nature|ocean)[- ]?friendly\b", re.I)),
    ("100% sustainable / green", re.compile(r"\b100%\s+(?:sustainable|green|eco|natural|biodegradable)\b", re.I)),
    ("sustainable product/choice", re.compile(r"\b(?:sustainable|green)\s+(?:product|products|choice|fashion|packaging|shipping|delivery|brand|living|solution|alternative)\b", re.I)),
    ("biodegradable / compostable (generic)", re.compile(r"\b(?:100%\s+)?(?:biodegradable|eco[- ]?conscious|green\s+energy\s+powered)\b", re.I)),
    ("zero / low environmental impact", re.compile(r"\b(?:zero|no)\s+environmental\s+impact\b", re.I)),
    # German
    ("umweltfreundlich / klimafreundlich (DE)", re.compile(r"\b(?:umweltfreundlich\w*|klimafreundlich\w*|umweltschonend\w*|öko[- ]?freundlich\w*)\b", re.I)),
    ("nachhaltiges Produkt (DE)", re.compile(r"\bnachhaltig(?:e[rns]?)?\s+(?:produkt\w*|mode|verpackung|versand|marke|wahl|lösung)\b", re.I)),
    # French
    ("éco-responsable / respectueux de l'environnement (FR)", re.compile(r"\b(?:éco[- ]?responsable\w*|eco[- ]?responsable\w*|respectueux\s+de\s+l['’]environnement|produit\s+vert)\b", re.I)),
    # Spanish
    ("ecológico / sostenible (ES)", re.compile(r"\b(?:respetuoso\s+con\s+el\s+medio\s+ambiente|producto\s+(?:ecológico|sostenible)|moda\s+sostenible|100%\s+sostenible)\b", re.I)),
    # Italian
    ("ecosostenibile / amico dell'ambiente (IT)", re.compile(r"\b(?:ecosostenibil\w*|amico\s+dell['’]ambiente|prodotto\s+sostenibile|100%\s+green)\b", re.I)),
    # Dutch
    ("milieuvriendelijk / duurzaam product (NL)", re.compile(r"\b(?:milieuvriendelijk\w*|klimaatvriendelijk\w*|duurzame?\s+(?:product\w*|verpakking|keuze))\b", re.I)),
)

# ---------------------------------------------------------------------------
# UCPD Annex I, pt. 4c: Carbon/Climate Neutrality Claims & Offsetting Signals
# Strictly blacklisted when based on greenhouse gas emissions offsetting.
# ---------------------------------------------------------------------------
NEUTRALITY_CLAIM_PATTERNS: tuple[re.Pattern[str], ...] = _compile(
    r"\b(?:carbon|climate|co2|co₂)[- ]?(?:neutral|positive|negative|zero)\b",
    r"\bnet[- ]?zero\s+(?:product|shipping|delivery|service|packaging|flight|event)\b",
    r"\b(?:klimaneutral\w*|co2[- ]?neutral\w*|klimapositiv\w*)\b",
    r"\b(?:neutre\s+en\s+carbone|neutralité\s+carbone|climatiquement\s+neutre)\b",
    r"\b(?:neutro\s+en\s+carbono|carbono\s+neutral|emissioni\s+zero)\b",
    r"\b(?:klimaatneutraal|co2[- ]?neutraal)\b",
)

OFFSET_MECHANISM_PATTERNS: tuple[re.Pattern[str], ...] = _compile(
    r"\b(?:carbon\s+offset\w*|offsetting|offset\s+(?:our|your|100%|all)?\s*(?:carbon|co2|emissions)|carbon\s+credit\w*|emission\s+credit\w*|planting\s+trees|tree[- ]?planting\s+(?:offset|program)|verified\s+carbon\s+standard|gold\s+standard\s+offset)\b",
    r"\b(?:co2[- ]?kompensation|klimakompensation|ausgleichsprojekt\w*|emissionszertifikat\w*)\b",
    r"\b(?:compensation\s+carbone|crédits?\s+carbone|compensons\s+nos\s+émissions)\b",
    r"\b(?:compensación\s+de\s+carbono|créditos\s+de\s+carbono|compensazione\s+co2)\b",
)

# ---------------------------------------------------------------------------
# UCPD Article 6(2)(d): Future Environmental Performance Claims
# Requires objective, publicly available, verifiable commitments + 3rd-party monitoring.
# ---------------------------------------------------------------------------
FUTURE_PLEDGE_PATTERNS: tuple[re.Pattern[str], ...] = _compile(
    r"\b(?:net[- ]?zero|carbon[- ]?neutral|climate[- ]?neutral|100%\s+renewable|zero[- ]?emission\w*|plastic[- ]?free|circular)\s+(?:by|before|in)\s+20(?:2[7-9]|3\d|4\d|50)\b",
    r"\b(?:klimaneutral|netto[- ]?null|100%\s+erneuerbar)\s+bis\s+20(?:2[7-9]|3\d|4\d|50)\b",
    r"\b(?:neutre\s+en\s+carbone|zéro\s+émission\s+nette)\s+d['’]ici\s+20(?:2[7-9]|3\d|4\d|50)\b",
)

FUTURE_PLEDGE_SUBSTANTIATION_PATTERNS: tuple[re.Pattern[str], ...] = _compile(
    r"\b(?:science\s+based\s+targets|sbti|third[- ]?party\s+(?:verified|audited|assurance)|independent\s+(?:verification|audit|expert)|implementation\s+plan|transition\s+plan|interim\s+targets|csrd\s+report)\b",
    r"\b(?:unabhängig\s+geprüft|transformationsplan|vérifié\s+par\s+un\s+tiers|plan\s+de\s+transition)\b",
)

# ---------------------------------------------------------------------------
# UCPD Annex I, pt. 2a: Self-Created / Unverified Sustainability Badges
# ---------------------------------------------------------------------------
SUSPECT_ECO_BADGE_PATTERNS: tuple[re.Pattern[str], ...] = _compile(
    r"(?:eco|green|sustainab|earth|planet|climate|carbon)[-_ ]?(?:badge|seal|stamp|label|icon|logo|certified|verified|approved)",
)

# ---------------------------------------------------------------------------
# UCPD Annex I, pt. 10a: Legal Requirements Presented as Distinctive Green Features
# ---------------------------------------------------------------------------
LEGAL_REQUIREMENT_CLAIM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("CFC-free (banned in EU since 1995)", re.compile(r"\b(?:cfc[- ]?free|fckw[- ]?frei|sans\s+cfc)\b", re.I)),
    ("cruelty-free / not tested on animals (EU cosmetics ban since 2013)", re.compile(r"\b(?:not\s+tested\s+on\s+animals|animal[- ]?testing[- ]?free|tierversuchsfrei|non\s+testé\s+sur\s+les\s+animaux)\b", re.I)),
    ("lead-free / mercury-free (RoHS/REACH baseline)", re.compile(r"\b(?:100%\s+)?(?:lead[- ]?free|mercury[- ]?free)\s+(?:electronics|hardware|packaging|cosmetics)\b", re.I)),
)

# ---------------------------------------------------------------------------
# Recognized Official / Third-Party Environmental Certification Schemes
# ---------------------------------------------------------------------------
RECOGNIZED_CERTIFICATIONS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EU Ecolabel", re.compile(r"\beu\s+ecolabel\b", re.I)),
    ("Blue Angel (Blauer Engel)", re.compile(r"\b(?:blue\s+angel|blauer\s+engel)\b", re.I)),
    ("Nordic Swan Ecolabel", re.compile(r"\b(?:nordic\s+swan|svanenmärkt)\b", re.I)),
    ("Austrian Ecolabel (Umweltzeichen)", re.compile(r"\b(?:austrian\s+ecolabel|österreichisches\s+umweltzeichen)\b", re.I)),
    ("NF Environnement", re.compile(r"\bnf\s+environnement\b", re.I)),
    ("EU Organic (Euro-leaf)", re.compile(r"\b(?:eu\s+organic|bio[- ]?siegel|agriculture\s+biologique)\b", re.I)),
    ("GOTS (Global Organic Textile Standard)", re.compile(r"\b(?:gots\s+certified|global\s+organic\s+textile\s+standard|\bgots\b)", re.I)),
    ("OEKO-TEX", re.compile(r"\boeko[- ]?tex\b", re.I)),
    ("FSC (Forest Stewardship Council)", re.compile(r"\b(?:fsc\s+certified|forest\s+stewardship\s+council|\bfsc\b)", re.I)),
    ("PEFC", re.compile(r"\bpefc\b", re.I)),
    ("Cradle to Cradle Certified", re.compile(r"\bcradle\s+to\s+cradle\b", re.I)),
    ("Fairtrade Certified", re.compile(r"\bfairtrade\b", re.I)),
    ("Rainforest Alliance", re.compile(r"\brainforest\s+alliance\b", re.I)),
    ("Certified B Corporation", re.compile(r"\b(?:certified\s+b\s+corp\w*|b\s+corporation)\b", re.I)),
    ("EMAS (EU Eco-Management)", re.compile(r"\bemas\s+(?:registered|certified|verified)\b", re.I)),
    ("ISO 14001 / ISO 14024", re.compile(r"\biso\s*140(?:01|24|40|44|64|67)\b", re.I)),
    ("SBTi (Science Based Targets)", re.compile(r"\b(?:sbti|science\s+based\s+targets\s+initiative)\b", re.I)),
    ("TCO Certified", re.compile(r"\btco\s+certified\b", re.I)),
    ("MSC / ASC Certified", re.compile(r"\b(?:msc\s+certified|marine\s+stewardship\s+council|asc\s+certified)\b", re.I)),
    ("Bluesign", re.compile(r"\bbluesign\b", re.I)),
    ("GRS (Global Recycled Standard)", re.compile(r"\b(?:global\s+recycled\s+standard|grs\s+certified)\b", re.I)),
)

# Sustainability / ESG link discovery keywords
SUSTAINABILITY_LINK_KEYWORDS: tuple[str, ...] = (
    "sustainability",
    "esg",
    "impact",
    "environment",
    "climate",
    "certifications",
    "nachhaltigkeit",
    "umwelt",
    "durabilite",
    "rse",
    "sostenibilidad",
    "sostenibilita",
    "duurzaamheid",
)

REGULATION_METADATA = {
    "regulation": "Directive (EU) 2024/825 (EmpCo / ECGT — Empowering Consumers for the Green Transition)",
    "amends": "Unfair Commercial Practices Directive (2005/29/EC) & Consumer Rights Directive (2011/83/EU)",
    "enforced_since": "2026-09-27",
    "max_penalty": "At least 4% of annual turnover in relevant EU Member States (or EUR 2M+ where turnover unavailable)",
    "disclaimer": (
        "Automated technical pre-screening based on publicly observable webpage copy, images, and linked "
        "sustainability pages. This report accelerates compliance screening and does not constitute formal legal advice."
    ),
}
