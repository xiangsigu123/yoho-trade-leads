"""Offline unit tests (standard library only): python -m unittest discover -s tests"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import comtrade, leads, map_view, outreach, scoring  # noqa: E402


class TestLeads(unittest.TestCase):
    def test_chinese_headers_and_empty_values(self):
        csv = "公司名称,国家,城市,证据等级,数据来源\n测试买家有限公司,美国,纽约,已核实,授权数据源\n"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8-sig", suffix=".csv", delete=False) as fh:
            fh.write(csv)
            path = Path(fh.name)
        try:
            rows = leads.load_leads(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["company"], "测试买家有限公司")
            self.assertEqual(rows[0]["country"], "美国")
            self.assertEqual(rows[0]["evidence"], "verified")
            self.assertIsNone(rows[0]["email"])  # unchecked stays None, never 0
        finally:
            path.unlink(missing_ok=True)

    def test_dedupe_keeps_strongest_evidence(self):
        rows = [
            {"company": "Acme Ltd", "country": "US", "evidence": "unverified", "source": "a"},
            {"company": "ACME Inc.", "country": "us", "evidence": "verified", "source": "b"},
        ]
        clean = leads.dedupe_leads(rows)
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean[0]["evidence"], "verified")


class TestScoring(unittest.TestCase):
    def test_insufficient_data_returns_none_score(self):
        result = scoring.score_lead({"company": "Sparse Co", "evidence": "unverified"})
        self.assertIsNone(result["score"])
        self.assertEqual(result["band"], "INSUFFICIENT_DATA")
        self.assertIn("market_size", result["missing"])

    def test_conflict_never_scored(self):
        result = scoring.score_lead(
            {
                "company": "Conflict Co",
                "country": "US",
                "evidence": "conflict",
                "hs_code": "7117",
                "email": "a@example.com",
                "source": "licensed",
            },
            market_tier="A",
            hs_focus="7117",
        )
        self.assertIsNone(result["score"])
        self.assertIn("conflict", result["risk_flags"])

    def test_scoring_joins_market_by_case_insensitive_country(self):
        results = scoring.score_leads(
            [
                {
                    "company": "Case Co",
                    "country": "US",
                    "evidence": "verified",
                    "hs_code": "7117",
                    "email": "buyer@example.com",
                    "import_value_usd": "1200000",
                    "source": "licensed",
                }
            ],
            market_tiers={"us": "A"},
            hs_focus="7117",
        )
        self.assertEqual(results[0]["dimensions"]["market_size"], 20)
        self.assertEqual(results[0]["score"], 100)

    def test_verified_lead_scores(self):
        result = scoring.score_lead(
            {
                "company": "Verified Co",
                "country": "US",
                "evidence": "verified",
                "hs_code": "7117",
                "email": "buyer@example.com",
                "import_value_usd": "1200000",
                "source": "licensed customs data",
            },
            market_tier="A",
            hs_focus="7117",
        )
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["band"], "HIGH")


class TestOutreach(unittest.TestCase):
    def test_bilingual_and_no_auto_send(self):
        draft = outreach.draft_outreach({"company": "Acme Ltd", "evidence": "unverified"})
        self.assertIn("Acme Ltd", draft["subject_en"])
        self.assertIn("Acme Ltd", draft["subject_zh"])
        self.assertIn("Ti-steel", draft["body_en"])
        self.assertIn("钛钢", draft["body_zh"])
        self.assertFalse(draft["auto_send"])
        self.assertTrue(any("HUMAN REVIEW" in n for n in draft["notes"]))


class TestCompliance(unittest.TestCase):
    def test_market_tiers(self):
        self.assertEqual(comtrade.tier_market(100_000_000), "A")
        self.assertEqual(comtrade.tier_market(20_000_000), "B")
        self.assertEqual(comtrade.tier_market(5_000_000), "C")
        self.assertEqual(comtrade.tier_market(100), "D")
        self.assertIsNone(comtrade.tier_market(None))

    def test_market_index_by_name(self):
        rows = [{"reporter_code": "840", "reporter_name": "United States", "trade_value_usd": 250_000_000}]
        index = comtrade.build_market_index_by_name(rows)
        self.assertEqual(index["united states"], "A")
        self.assertEqual(index["美国"], "A")

    def test_map_uses_tencent_and_placeholder_only(self):
        html = map_view.render_map_html(
            [{"company": "Sample Co", "country": "US", "lat": 40.71, "lng": -74.01}]
        )
        self.assertIn("map.qq.com/api/gljs", html)
        self.assertIn(map_view.TMAP_KEY_PLACEHOLDER, html)
        for forbidden in ("maps.googleapis", "mapbox", "openstreetmap.org", "TMapSecurityConfig"):
            self.assertNotIn(forbidden, html)


if __name__ == "__main__":
    unittest.main()
