"""Import, normalize and deduplicate lead CSV files.

Evidence discipline / 证据纪律:
  - Missing fields stay None (not 0), so "not checked" is never confused with "zero".
  - Missing values are never invented (no guessed emails or contact details).
  - Each lead must declare where it came from (source) and its evidence level.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any

FIELDS = [
    "company",
    "country",
    "city",
    "website",
    "email",
    "hs_code",
    "import_value_usd",
    "lat",
    "lng",
    "source",
    "evidence",
    "notes",
]

ALIASES: dict[str, tuple[str, ...]] = {
    "company": ("company", "company_name", "buyer", "importer", "公司名称", "买家", "采购商", "进口商"),
    "country": ("country", "country_name", "market", "国家", "目标国家", "市场"),
    "city": ("city", "城市"),
    "website": ("website", "url", "domain", "网站", "官网"),
    "email": ("email", "e-mail", "mail", "邮箱"),
    "hs_code": ("hs_code", "hscode", "hs", "编码", "hs编码"),
    "import_value_usd": ("import_value_usd", "import_value", "trade_value_usd", "进口额", "采购额"),
    "lat": ("lat", "latitude", "纬度"),
    "lng": ("lng", "lon", "longitude", "经度"),
    "source": ("source", "data_source", "来源", "数据来源"),
    "evidence": ("evidence", "evidence_level", "证据等级", "核实状态"),
    "notes": ("notes", "note", "备注", "说明"),
}

EVIDENCE_MAP = {
    "verified": "verified",
    "已核实": "verified",
    "confirmed": "verified",
    "self_reported": "self_reported",
    "自述": "self_reported",
    "平台自填": "self_reported",
    "unverified": "unverified",
    "未核实": "unverified",
    "unknown": "unverified",
    "conflict": "conflict",
    "存在冲突": "conflict",
    "冲突": "conflict",
}

EVIDENCE_RANK = {"verified": 3, "self_reported": 2, "unverified": 1, "conflict": 0}

SUFFIX_RE = re.compile(
    r"\b(inc|llc|ltd|limited|co|corp|corporation|gmbh|sarl|s\.a\.|bv|b\.v\.|pty|plc|group)\b\.?",
    re.IGNORECASE,
)


def _blank_to_none(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_header(header: str) -> str:
    key = header.strip().lower().replace(" ", "_")
    for canonical, aliases in ALIASES.items():
        if key in aliases or header.strip() in aliases:
            return canonical
    return key


def normalize_company(name: str | None) -> str:
    if not name:
        return ""
    cleaned = SUFFIX_RE.sub("", name.lower())
    cleaned = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", cleaned)
    return cleaned


def normalize_evidence(value: Any) -> str:
    raw = _blank_to_none(value)
    if raw is None:
        return "unverified"
    return EVIDENCE_MAP.get(raw.strip().lower(), "unverified")


def load_leads(path: str | Path) -> list[dict[str, Any]]:
    """Read a lead CSV with flexible Chinese/English headers."""
    csv_path = Path(path)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            return []
        remap = {original: normalize_header(original) for original in reader.fieldnames}
        leads: list[dict[str, Any]] = []
        for raw in reader:
            row = {remap[key]: _blank_to_none(val) for key, val in raw.items() if remap[key] in FIELDS}
            company = row.get("company")
            if not company:
                continue
            lead = {field: row.get(field) for field in FIELDS}
            lead["evidence"] = normalize_evidence(lead.get("evidence"))
            lead["source"] = lead.get("source") or "unspecified"
            leads.append(lead)
    return leads


def dedupe_leads(leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate by normalized company + country, keeping the strongest evidence."""
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for lead in leads:
        key = (normalize_company(lead.get("company")), (lead.get("country") or "").strip().lower())
        existing = best.get(key)
        if existing is None or EVIDENCE_RANK[lead["evidence"]] > EVIDENCE_RANK[existing["evidence"]]:
            best[key] = lead
    return list(best.values())


def _write_csv(leads: list[dict[str, Any]], fh: Any) -> None:
    writer = csv.DictWriter(fh, fieldnames=FIELDS)
    writer.writeheader()
    for lead in leads:
        writer.writerow({field: lead.get(field) for field in FIELDS})


def save_leads(leads: list[dict[str, Any]], path: str | Path) -> None:
    """Export leads to CSV, preserving empty cells for unchecked fields."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        _write_csv(leads, fh)


def to_csv_bytes(leads: list[dict[str, Any]]) -> bytes:
    """Export leads to UTF-8 BOM CSV bytes for download."""
    buf = io.StringIO()
    _write_csv(leads, buf)
    return buf.getvalue().encode("utf-8-sig")
