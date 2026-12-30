# YOHO! YOUNG · Trade Leads / 外贸获客工作台

**EN** — A compliant, explainable B2B lead discovery workbench for Ti-steel fashion jewelry exports: UN Comtrade macro market sizing → licensed/imported lead CSV → evidence-graded scoring → bilingual first-touch drafts → optional Tencent Maps distribution view. No scraping, no auto-sending, no embedded API keys.

**中文** — 面向钛钢时尚饰品出口的合规、可解释 B2B 获客工作台：UN Comtrade 宏观市场分层 → 授权/自导线索 CSV → 证据分级评分 → 中英双语开发信草稿 → 可选的腾讯地图分布视图。不爬取、不自动发送、不预置任何 API key。

---

## 合规边界 / Compliance boundaries

| Item / 项目 | Rule / 规则 |
|---|---|
| Map / 地图 | Tencent Maps GL JS only. Google Maps, Mapbox, direct overseas OSM tiles are not used. / 仅用腾讯地图，不使用 Google Maps、Mapbox、直连境外 OSM。 |
| Overseas map key / 海外地图 key | Overseas area rendering is a non-default scenario: you must apply for your own key (see below). / 海外区域渲染属非默认场景，须自行申请 key。 |
| Customs data / 海关数据 | Macro tiering uses UN Comtrade's public preview API. Company-level buyer data must come from a licensed source or your own legally obtained export; this tool never scrapes customs sites. / 宏观分层使用 UN Comtrade 公开接口；企业级买家数据须来自授权源或合法导出，本工具不爬取海关网站。 |
| Personal data / 个人信息 | Unchecked fields stay empty (`None`), never `0`. No email guessing. Only public business office coordinates are plotted; no personal location data is collected (PIPL). / 未查字段留空不填 0，不猜邮箱；仅绘制企业公开办公坐标，不采集个人位置（遵循个保法）。 |
| Outreach / 触达 | Drafts only, always EN + ZH, human review required. No automated sending (GDPR / CAN-SPAM / platform terms). / 仅草稿，中英对照，须人工审核发送；不提供自动群发。 |

---

## Quick start / 快速开始

```bash
# CLI (zero third-party dependencies / 零第三方依赖)
python -m src.cli --leads templates/leads_template.csv --hs 7117 --out-dir output

# Web workbench / 网页工作台
pip install -r requirements.txt
streamlit run app.py
```

Python 3.10+ required. / 需要 Python 3.10 及以上。

### Workflow / 使用流程

1. **Market sizing / 市场分层** — In the Web UI, pick importing countries and a reference year (default 2023), then click *Fetch import data*. UN Comtrade returns official import values (USD) for the HS code. Tiers: `A ≥ $100M`, `B ≥ $20M`, `C ≥ $5M`, `D < $5M`.
   Free preview limits: 1 year and 1 commodity code per request, up to 500 rows, with rate limiting; a country with no reported data simply returns no row.
   **注意**：宏观统计只说明市场体量，**不等于买家名单**；公开预览接口有 500 行上限与限流，单年单 HS 查询。
2. **Lead import / 导入线索** — Export prospects from your licensed customs/trade data provider (e.g. Panjiva / ImportGenius / Volza) or your own CRM into CSV. Chinese or English headers are accepted; see `templates/leads_template.csv` for the schema. The tool normalizes, deduplicates by company + country, and keeps the strongest evidence level.
3. **Scoring / 评分** — Five explainable dimensions: market size (20), HS match (20), evidence level (25), contact availability (15), company-level import value (20). Missing dimensions are reported as `missing`, never as `0`; if fewer than 3 dimensions have data, no total score is given (`INSUFFICIENT_DATA`).
4. **Drafts / 开发信** — Select a lead to get an English original + Chinese translation first-touch draft. Every draft is marked `DRAFT — HUMAN REVIEW REQUIRED`.
5. **Map / 地图** — Optional. Plots business office coordinates (`lat`, `lng`) from your CSV only.

### CSV columns / 字段说明

| Canonical / 标准字段 | Aliases / 可接受别名 |
|---|---|
| `company` | company_name, buyer, importer, 公司名称, 买家, 采购商, 进口商 |
| `country` | country_name, market, 国家, 目标国家, 市场 |
| `city` | city, 城市 |
| `website` | website, url, domain, 网站, 官网 |
| `email` | email, e-mail, mail, 邮箱 |
| `hs_code` | hs_code, hscode, hs, HS编码, 编码 |
| `import_value_usd` | import_value, trade_value_usd, 进口额, 采购额 |
| `lat`, `lng` | latitude/longitude, 纬度/经度 |
| `source` | data_source, 来源, 数据来源 |
| `evidence` | evidence_level, 证据等级, 核实状态 (`verified` / `self_reported` / `unverified` / `conflict`) |
| `notes` | note, 备注, 说明 |

---

## Tencent Maps key setup / 腾讯地图 Key 配置

Overseas rendering is a non-default scenario, so no key is bundled. / 海外区域渲染属非默认场景，代码中不预置 key。

1. Go to <https://lbs.qq.com/> → register / log in → **Console → Application Management → Create Application**.
   前往腾讯位置服务开放平台 → 注册登录 → 控制台 → 应用管理 → 创建应用。
2. **Add Key** → select **JavaScript API GL** (and WebServiceAPI if needed) → copy the key.
   添加 Key → 勾选 JavaScript API GL（如需要可加 WebServiceAPI）→ 复制 key。
3. Either set `TMAP_KEY` in your environment (do not commit it; see `.env.example`), or replace `TMAP_KEY_PLACEHOLDER` in `src/map_view.py`.
   设置环境变量 `TMAP_KEY`，或替换 `src/map_view.py` 中的 `TMAP_KEY_PLACEHOLDER`。
4. **Commercial use / 商用**：never ship a plaintext key in front-end JS. Configure a Referer domain whitelist in the console, and proxy key authentication through your own backend.
   前端明文 key 有被抓取风险：个人使用请配置 Referer 域名白名单；商用须由后端代理鉴权。
5. **Coordinates / 坐标系**：Tencent Maps uses GCJ-02; overseas coordinates in CSV are typically WGS-84. Convert if you need precise marker placement.
   腾讯地图使用 GCJ-02，海外 CSV 坐标通常是 WGS-84，如需精确定位请先转换。

---

## Tests / 测试

```bash
python -m unittest discover -s tests
```

## Disclaimer / 免责声明

UN Comtrade statistics and lead records are starting points only. Verify buyer identity, sourcing role, HS classification, tariffs, sanctions and credit before quoting or shipping. This tool does not provide customs declaration, legal, or credit conclusions. / 宏观统计与线索仅为起点；报价或出货前请自行核验买家身份、采购角色、HS 归类、关税、制裁与信用。本工具不提供报关、法律或信用结论。
