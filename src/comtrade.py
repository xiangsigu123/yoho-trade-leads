"""UN Comtrade public preview API: macro import statistics (no API key required).

Scope note / 范围说明:
  Macro statistics size a market; they are NOT a list of buyers.
  宏观统计只用于判断市场规模，不等于买家名单。企业级买家线索需来自授权海关数据
  或你自行导出并导入的 CSV。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"

# Common import markets for consumer jewelry / 常见饰品进口市场 (UN M49 numeric codes)
DEFAULT_REPORTERS = {
    "US": "840",   # United States
    "DE": "276",   # Germany
    "GB": "826",   # United Kingdom
    "FR": "250",   # France
    "IT": "380",   # Italy
    "ES": "724",   # Spain
    "NL": "528",   # Netherlands
    "CA": "124",   # Canada
    "JP": "392",   # Japan
    "AU": "36",    # Australia
}

# Country names (EN/ZH/ISO2) -> UN M49 numeric code, used to join lead country to market tier.
COUNTRY_TO_CODE = {
    "us": "840", "usa": "840", "united states": "840", "united states of america": "840", "美国": "840",
    "de": "276", "germany": "276", "德国": "276",
    "gb": "826", "uk": "826", "united kingdom": "826", "英国": "826",
    "fr": "250", "france": "250", "法国": "250",
    "it": "380", "italy": "380", "意大利": "380",
    "es": "724", "spain": "724", "西班牙": "724",
    "nl": "528", "netherlands": "528", "荷兰": "528",
    "ca": "124", "canada": "124", "加拿大": "124",
    "jp": "392", "japan": "392", "日本": "392",
    "au": "36", "australia": "36", "澳大利亚": "36", "澳洲": "36",
}


class ComtradeError(RuntimeError):
    """Raised when the public preview API cannot be queried."""


def fetch_imports(
    hs_code: str,
    reporter_codes: list[str],
    year: int,
    timeout: int = 25,
) -> list[dict]:
    """Fetch annual import values (USD) for one HS code across reporter countries.

    Args:
        hs_code: 4- or 6-digit HS code, e.g. "7117" (imitation jewelry).
        reporter_codes: UN M49 numeric codes of importing countries, e.g. ["840", "276"].
        year: 4-digit reference year.

    Returns:
        List of dicts with keys: reporter_code, year, cmd_code, trade_value_usd, quantity.
    """
    hs_code = str(hs_code).strip()
    if not (hs_code.isdigit() and 4 <= len(hs_code) <= 6):
        raise ValueError("HS code must be 4-6 digits / HS 编码须为 4-6 位数字")

    query = urllib.parse.urlencode(
        {
            "period": str(year),
            "reporterCode": ",".join(str(c).strip() for c in reporter_codes),
            "cmdCode": hs_code,
            "flowCode": "M",          # M = imports / 进口
            "partnerCode": "0",       # World
        }
    )
    url = f"{API_BASE}?{query}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise ComtradeError(
                "UN Comtrade public preview rate limit reached; retry later or select fewer markets "
                "/ 公开接口触发限流，请稍后重试或减少同时查询的国家"
            ) from exc
        raise ComtradeError(
            f"UN Comtrade preview API returned HTTP {exc.code}; check HS code and year "
            "/ 接口返回错误，请检查 HS 编码与年份"
        ) from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ComtradeError(
            f"UN Comtrade preview API unavailable / 无法访问 UN Comtrade 公开接口: {exc}"
        ) from exc

    code_to_name = {v: k for k, v in COUNTRY_TO_CODE.items()}
    rows = []
    for item in payload.get("data", []):
        code = str(item.get("reporterCode", ""))
        # New API uses primaryValue; tradeValue is the legacy field name.
        value = item.get("primaryValue")
        if value is None:
            value = item.get("tradeValue")
        rows.append(
            {
                "reporter_code": code,
                "reporter_name": item.get("reporterDesc") or code_to_name.get(code, ""),
                "year": item.get("period"),
                "cmd_code": str(item.get("cmdCode", hs_code)),
                "trade_value_usd": value,
                "quantity": item.get("qty"),
            }
        )
    return rows


def tier_market(value_usd: float | None) -> str | None:
    """Size tier for a market. None means unknown, never 0 / 未查返回 None，不填 0."""
    if value_usd is None:
        return None
    value = float(value_usd)
    if value >= 100_000_000:
        return "A"
    if value >= 20_000_000:
        return "B"
    if value >= 5_000_000:
        return "C"
    return "D"


def build_market_index(rows: list[dict]) -> dict[str, str]:
    """Map UN M49 reporter code -> market tier (A/B/C/D)."""
    return {
        str(r["reporter_code"]): tier_market(r["trade_value_usd"])
        for r in rows
        if r.get("trade_value_usd") is not None
    }


def build_market_index_by_name(rows: list[dict]) -> dict[str, str]:
    """Map normalized country name -> market tier (A/B/C/D) for joining leads."""
    by_code = build_market_index(rows)
    name_to_code = {v: k for k, v in COUNTRY_TO_CODE.items()}
    index: dict[str, str] = {}
    for row in rows:
        code = str(row.get("reporter_code", ""))
        tier = by_code.get(code)
        name = row.get("reporter_name") or name_to_code.get(code)
        if tier and name:
            index[str(name).strip().lower()] = tier
    for name, code in COUNTRY_TO_CODE.items():
        if code in by_code:
            index[name] = by_code[code]
    return index
