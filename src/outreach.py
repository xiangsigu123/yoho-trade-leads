"""Bilingual (EN + ZH) first-touch outreach drafts.

Hard rules / 硬规则:
  - Drafts only. No function here sends email or messages.
  - Facts used are limited to fields present in the lead record; nothing is invented.
  - English original always paired with Chinese translation.
"""

from __future__ import annotations

from typing import Any

SUBJECT_EN = "Ti-steel fashion jewelry supply for {company}"
SUBJECT_ZH = "致 {company}：钛钢时尚饰品供应链合作"

BODY_EN = """Dear {company} team,

I am reaching out from YOHO! YOUNG, a jewelry supply chain serving overseas brands, importers and cross-border sellers. Our focus is {product_line}, with in-house plating, engraving and stone setting, and partner capacity managed under the same QC standard.

I would like to check whether {company} sources this category and, if so, what specifications, volume and compliance requirements matter most to your team.

If useful, I can share our catalog and a sample plan for your review. Please let me know the best contact for sourcing.

Best regards,
[Your name] | YOHO! YOUNG
[Email] | [Website]"""

BODY_ZH = """{company} 团队您好：

我是 YOHO! YOUNG 饰品供应链的 [姓名]，服务海外品牌、进口商与跨境卖家，主营{product_line}。电镀、刻花、镶石为自有工序，其余环节使用合作产能并按同一品控标准管理。

想确认 {company} 是否有该品类的采购需求；如有，也希望了解贵司最看重的规格、起订量与合规要求。

如方便，我可以提供产品目录与打样方案供评估。请告知负责采购的对接人。

顺祝商祺，
[姓名] | YOHO! YOUNG
[邮箱] | [网站]"""


def draft_outreach(
    lead: dict[str, Any],
    product_line: str = "Ti-steel fashion jewelry",
    product_line_zh: str | None = None,
) -> dict[str, Any]:
    """Generate a bilingual, human-review-required first-touch draft."""
    company = (lead.get("company") or "your company").strip()
    evidence = lead.get("evidence") or "unverified"
    zh_line = product_line_zh or (
        "钛钢时尚饰品" if product_line == "Ti-steel fashion jewelry" else product_line
    )
    notes: list[str] = []
    notes.append("DRAFT — HUMAN REVIEW REQUIRED / 草稿 — 需人工审核后发送")
    notes.append(f"Evidence level: {evidence} / 证据等级：{evidence}")

    if evidence in ("unverified", "conflict"):
        notes.append(
            "Verify buyer identity and sourcing role before sending / 发送前须先核验买家身份与采购角色"
        )
    if product_line != "Ti-steel fashion jewelry":
        notes.append(f"Product line customized to: {product_line} / 品类已按指定内容调整：{product_line}")

    en_subject = SUBJECT_EN.format(company=company)
    zh_subject = SUBJECT_ZH.format(company=company)
    if product_line != "Ti-steel fashion jewelry":
        en_subject = f"{product_line} supply for {company}"
        zh_subject = f"致 {company}：{zh_line} 供应链合作"

    return {
        "company": company,
        "subject_en": en_subject,
        "subject_zh": zh_subject,
        "body_en": BODY_EN.format(company=company, product_line=product_line),
        "body_zh": BODY_ZH.format(company=company, product_line=zh_line),
        "notes": notes,
        "auto_send": False,
    }
