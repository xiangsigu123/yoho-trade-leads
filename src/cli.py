"""Dependency-free CLI for offline lead import, scoring and bilingual drafts.

Usage:
  python -m src.cli --leads templates/leads_template.csv --hs 7117 --out-dir output
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import leads, map_view, outreach, scoring


def main() -> None:
    parser = argparse.ArgumentParser(description="Compliant foreign-trade lead triage")
    parser.add_argument("--leads", required=True, help="Path to lead CSV")
    parser.add_argument("--hs", default="7117", help="Target HS code (4-6 digits)")
    parser.add_argument("--out-dir", default="output", help="Directory for output files")
    args = parser.parse_args()

    raw = leads.load_leads(args.leads)
    clean = leads.dedupe_leads(raw)
    scored = scoring.score_leads(clean, hs_focus=args.hs)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    leads.save_leads(clean, out / "leads_clean.csv")
    (out / "scoring.json").write_text(
        json.dumps(scored, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "leads_map.html").write_text(map_view.render_map_html(clean), encoding="utf-8")

    print(f"Loaded {len(raw)} rows -> {len(clean)} unique leads / 导入 {len(raw)} 行，去重后 {len(clean)} 条")
    for r in scored:
        score = r["score"] if r["score"] is not None else "N/A"
        print(f"  {r['company']} | {r['country'] or '-'} | {score} ({r['band']}) | evidence={r['evidence']}")
        if r["risk_flags"]:
            print(f"    flags: {', '.join(r['risk_flags'])}")

    if scored:
        top = scored[0]
        draft = outreach.draft_outreach(
            {"company": top["company"], "evidence": top["evidence"]}
        )
        print("\n--- DRAFT SUBJECT (EN) / 英文主题 ---")
        print(draft["subject_en"])
        print("--- 主题（中文翻译） ---")
        print(draft["subject_zh"])
        print("\n--- DRAFT BODY (EN) / 英文正文 ---")
        print(draft["body_en"])
        print("--- 正文（中文对照） ---")
        print(draft["body_zh"])
        print("\nNOTE: Draft only, human review required / 仅草稿，须人工审核后发送")
    print(f"\nOutputs / 输出: {out.resolve()}")


if __name__ == "__main__":
    main()
