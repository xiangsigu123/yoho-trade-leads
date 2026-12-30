"""Transparent, explainable lead scoring.

Rules / 规则:
  - Unchecked dimensions stay None (never 0); a score is only produced when
    at least 3 dimensions are backed by data.
  - 未查维度留 None，不填 0；至少有 3 个维度有依据时才给总分。
  - Evidence level and source links are always shown alongside the score.
  - This is a triage aid, not a credit check or a claim of purchase intent.
"""

from __future__ import annotations

import re
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")

TIER_POINTS = {"A": 20, "B": 15, "C": 10, "D": 5}
EVIDENCE_POINTS = {"verified": 25, "self_reported": 12, "unverified": None, "conflict": 0}


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def score_lead(
    lead: dict[str, Any],
    market_tier: str | None = None,
    hs_focus: str | None = None,
) -> dict[str, Any]:
    """Return explainable score components for a single lead."""
    dimensions: dict[str, float | None] = {}
    reasons: list[str] = []
    risk_flags: list[str] = []

    # 1. Market size from macro trade statistics
    dimensions["market_size"] = TIER_POINTS.get(market_tier)
    if market_tier:
        reasons.append(f"Market tier {market_tier} (macro import statistics, not a buyer list)")
    else:
        reasons.append("Market tier not checked")

    # 2. HS / category match
    lead_hs = str(lead.get("hs_code") or "").strip()
    if lead_hs and hs_focus:
        if lead_hs[:4] == str(hs_focus)[:4]:
            dimensions["category_match"] = 20
            reasons.append(f"HS {lead_hs} matches focus {hs_focus}")
        else:
            dimensions["category_match"] = 0
            reasons.append(f"HS {lead_hs} differs from focus {hs_focus}")
    else:
        dimensions["category_match"] = None
        reasons.append("Category match not checked")

    # 3. Evidence level
    evidence = lead.get("evidence") or "unverified"
    dimensions["evidence"] = EVIDENCE_POINTS.get(evidence)
    if evidence == "verified":
        reasons.append("Evidence verified")
    elif evidence == "self_reported":
        reasons.append("Only self-reported / platform-filled information")
        risk_flags.append("self_reported")
    elif evidence == "conflict":
        reasons.append("Conflicting evidence — do not contact before resolving")
        risk_flags.append("conflict")
    else:
        reasons.append("Evidence not verified")

    # 4. Contact availability (format check only, not deliverability)
    email = lead.get("email") or ""
    website = lead.get("website") or ""
    if EMAIL_RE.match(str(email)):
        dimensions["contact"] = 15
        reasons.append("Business email format valid (deliverability untested)")
    elif website:
        dimensions["contact"] = 8
        reasons.append("Website available, no email on file")
    else:
        dimensions["contact"] = None
        reasons.append("Contact not checked")

    # 5. Company-level import / purchase size if supplied by an authorized source
    size = _number(lead.get("import_value_usd"))
    if size is None:
        dimensions["deal_size"] = None
    elif size >= 1_000_000:
        dimensions["deal_size"] = 20
    elif size >= 250_000:
        dimensions["deal_size"] = 15
    elif size >= 50_000:
        dimensions["deal_size"] = 10
    else:
        dimensions["deal_size"] = 5

    if (lead.get("source") or "unspecified") == "unspecified":
        risk_flags.append("source_unspecified")

    available = [v for v in dimensions.values() if v is not None]
    if len(available) < 3 or evidence == "conflict":
        score = None
        band = "INSUFFICIENT_DATA"
    else:
        score = int(sum(available))
        band = "HIGH" if score >= 75 else "MEDIUM" if score >= 50 else "LOW"

    return {
        "company": lead.get("company"),
        "country": lead.get("country"),
        "evidence": evidence,
        "source": lead.get("source"),
        "score": score,
        "band": band,
        "dimensions": dimensions,
        "missing": [k for k, v in dimensions.items() if v is None],
        "reasons": reasons,
        "risk_flags": risk_flags,
    }


def score_leads(
    leads: list[dict[str, Any]],
    market_tiers: dict[str, str] | None = None,
    hs_focus: str | None = None,
) -> list[dict[str, Any]]:
    """Score a list of leads; sort scored ones first, unscored last."""
    tiers = market_tiers or {}
    results = [
        score_lead(lead, tiers.get(str(lead.get("country") or "").strip().lower()), hs_focus)
        for lead in leads
    ]
    return sorted(results, key=lambda r: (r["score"] is None, -(r["score"] or 0)))
