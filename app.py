"""Streamlit workbench for compliant foreign-trade B2B lead discovery.

Run:  streamlit run app.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from src import comtrade, leads, map_view, outreach, scoring  # noqa: E402

st.set_page_config(page_title="YOHO! YOUNG Trade Leads", layout="wide")
st.title("YOHO! YOUNG · Trade Leads / 外贸获客工作台")
st.caption(
    "UN Comtrade macro data + licensed/imported lead CSV + explainable AI triage + "
    "bilingual draft outreach. No automated scraping, no auto-sending."
    " / 宏观统计 + 授权或自导线索 + 可解释评分 + 中英双语草稿，不爬取、不自动发送。"
)

with st.sidebar:
    st.subheader("Settings / 设置")
    hs_code = st.text_input("Target HS code / 目标 HS 编码", value="7117")
    ref_year = st.number_input("Reference year / 统计年份", min_value=2000, max_value=2030, value=2023)
    st.divider()
    st.subheader("Compliance / 合规边界")
    st.markdown(
        "- Map: Tencent Maps only; overseas rendering needs your own key.\n"
        "  地图仅用腾讯地图，海外区域需自配 key。\n"
        "- Macro statistics are not a buyer list.\n"
        "  宏观统计不等于买家名单。\n"
        "- Unchecked fields stay empty, never 0.\n"
        "  未查字段留空，不填 0。\n"
        "- Outreach is a draft; a human reviews and sends.\n"
        "  开发信仅为草稿，由人工审核发送。"
    )

tab_market, tab_leads, tab_draft, tab_map = st.tabs(
    ["1. 市场分层 / Market", "2. 线索评分 / Leads", "3. 开发信 / Drafts", "4. 地图 / Map"]
)

# --- Tab 1: macro market sizing ---
with tab_market:
    st.markdown("### UN Comtrade 进口规模分层 / Import market sizing")
    st.info(
        "Public preview API, no key required. Tiers: A ≥ $100M, B ≥ $20M, C ≥ $5M, D < $5M. "
        "Macro size only indicates market potential, never identifies buyers. "
        "/ 公开接口无需 key；仅表示市场体量，不代表买家名单。"
    )
    options = list(comtrade.DEFAULT_REPORTERS.keys())
    selected = st.multiselect("Import markets / 进口市场", options=options, default=["US", "DE", "GB", "FR", "IT"])
    if st.button("Fetch import data / 拉取数据"):
        codes = [comtrade.DEFAULT_REPORTERS[k] for k in selected]
        try:
            rows = comtrade.fetch_imports(hs_code, codes, int(ref_year))
            st.session_state["market_rows"] = rows
            st.session_state["market_index"] = comtrade.build_market_index_by_name(rows)
        except (comtrade.ComtradeError, ValueError) as exc:
            st.error(str(exc))

    market_rows = st.session_state.get("market_rows", [])
    if market_rows:
        display = [
            {
                "Reporter / 进口国": r["reporter_name"] or r["reporter_code"],
                "Code": r["reporter_code"],
                "HS": r["cmd_code"],
                "Year": r["year"],
                "Import USD / 进口额": r["trade_value_usd"],
                "Tier / 层级": comtrade.tier_market(r["trade_value_usd"]),
            }
            for r in market_rows
        ]
        st.dataframe(display, use_container_width=True)
    else:
        st.caption("Click Fetch to load macro statistics / 点击拉取以加载宏观统计")

# --- Tab 2: lead import & scoring ---
with tab_leads:
    st.markdown("### 线索导入与可解释评分 / Lead import & scoring")
    st.info(
        "Import a CSV exported from your licensed customs/trade data source. "
        "Columns accept Chinese or English headers; see templates/leads_template.csv. "
        "No email addresses are invented or guessed. / 请导入授权数据源导出的 CSV，字段支持中英文，"
        "绝不编造或猜测邮箱。"
    )
    uploaded = st.file_uploader("Lead CSV / 线索表", type=["csv"])
    use_template = st.checkbox("Use sample template / 使用示例模板", value=False)
    if st.button("Import & score / 导入并评分"):
        try:
            if uploaded is not None:
                import tempfile

                with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
                    tmp.write(uploaded.getvalue())
                    tmp_path = tmp.name
                raw = leads.load_leads(tmp_path)
                Path(tmp_path).unlink(missing_ok=True)
            elif use_template:
                raw = leads.load_leads(Path(__file__).parent / "templates" / "leads_template.csv")
            else:
                raw = []
                st.warning("Upload a CSV or enable the sample template / 请上传 CSV 或勾选示例模板")
            clean = leads.dedupe_leads(raw)
            scored = scoring.score_leads(
                clean,
                market_tiers=st.session_state.get("market_index", {}),
                hs_focus=hs_code,
            )
            st.session_state["leads"] = clean
            st.session_state["scored"] = scored
        except Exception as exc:  # noqa: BLE001 - surface parse errors to the UI
            st.error(f"Import failed / 导入失败: {exc}")

    scored = st.session_state.get("scored", [])
    if scored:
        view = [
            {
                "Company / 公司": r["company"],
                "Country / 国家": r["country"],
                "Score / 评分": r["score"] if r["score"] is not None else "N/A",
                "Band / 分级": r["band"],
                "Evidence / 证据": r["evidence"],
                "Source / 来源": r["source"],
                "Missing / 未查": ", ".join(r["missing"]),
                "Flags / 风险": ", ".join(r["risk_flags"]),
            }
            for r in scored
        ]
        st.dataframe(view, use_container_width=True)
        with st.expander("Scoring rationale / 评分依据"):
            for r in scored:
                st.markdown(f"**{r['company']}** — {'; '.join(r['reasons'])}")
        st.download_button(
            "Download normalized CSV / 下载清洗后 CSV",
            leads.to_csv_bytes(st.session_state["leads"]),
            "leads_clean.csv",
            "text/csv",
        )
    else:
        st.caption("No leads loaded / 尚未导入线索")

# --- Tab 3: bilingual drafts ---
with tab_draft:
    st.markdown("### 中英双语开发信草稿 / Bilingual first-touch drafts")
    scored = st.session_state.get("scored", [])
    if scored:
        names = [f"{r['company']} ({r['country'] or 'N/A'})" for r in scored]
        idx = st.selectbox("Select lead / 选择线索", range(len(scored)), format_func=lambda i: names[i])
        draft = outreach.draft_outreach(
            {
                "company": scored[idx]["company"],
                "evidence": scored[idx]["evidence"],
            }
        )
        st.warning("DRAFT ONLY — no automated sending. / 仅草稿，不自动发送，须人工核验后发出。")
        for note in draft["notes"]:
            st.caption(note)
        st.markdown("**Subject (EN)**")
        st.code(draft["subject_en"], language="text")
        st.markdown("**主题（中文翻译）**")
        st.code(draft["subject_zh"], language="text")
        st.markdown("**Body (EN)**")
        st.text_area("English", draft["body_en"], height=230, key="en_body")
        st.markdown("**正文（中文对照）**")
        st.text_area("中文", draft["body_zh"], height=230, key="zh_body")
    else:
        st.caption("Import leads first / 请先导入线索")

# --- Tab 4: compliant map ---
with tab_map:
    st.markdown("### 客户分布图 / Lead distribution map")
    st.info(
        "Tencent Maps GL JS only. Overseas rendering is a non-default scenario: "
        "set TMAP_KEY in your environment or replace TMAP_KEY_PLACEHOLDER in src/map_view.py. "
        "Only public business office coordinates from your CSV are plotted. "
        "/ 仅使用腾讯地图；海外区域需自行申请并配置 key；仅绘制 CSV 中的企业公开坐标。"
    )
    key = os.environ.get("TMAP_KEY", map_view.TMAP_KEY_PLACEHOLDER)
    html = map_view.render_map_html(st.session_state.get("leads", []), key=key)
    st.components.v1.html(html, height=520)
    st.download_button("Download map HTML / 下载地图页", html, "leads_map.html", "text/html")
