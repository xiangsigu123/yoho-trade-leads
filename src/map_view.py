"""Compliant map visualization via Tencent Maps GL JS.

Compliance / 合规说明:
  - Google Maps, Mapbox, Apple/Bing overseas and direct OpenStreetMap tiles are
    NOT used. Only the qualified domestic provider Tencent Maps is supported.
  - 不使用 Google Maps / Mapbox / 直连境外 OSM；仅使用具备资质的腾讯地图。
  - Overseas area rendering is a non-default scenario: no key is embedded.
    Apply for your own key at the Tencent Location Service Open Platform and
    replace TMAP_KEY_PLACEHOLDER.
  - 海外区域渲染属非默认场景：不预置任何 key，须自行申请并替换占位符。
  - Only public business office coordinates supplied in the lead CSV are plotted.
    No personal location data is collected or stored (PIPL).
  - 仅绘制 CSV 中提供的企业公开办公坐标，不采集个人位置数据。
"""

from __future__ import annotations

import html
import json
from typing import Any

TMAP_KEY_PLACEHOLDER = "Please apply for your own key at the 腾讯位置服务开放平台 and replace this placeholder"

MARKER_SVG = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='32' viewBox='0 0 24 32'%3E"
    "%3Cpath d='M12 0C5.4 0 0 5.4 0 12c0 8.4 12 20 12 20s12-11.6 12-20C24 5.4 18.6 0 12 0z' "
    "fill='%231a73e8'/%3E%3Ccircle cx='12' cy='12' r='4.5' fill='white'/%3E%3C/svg%3E"
)


def render_map_html(leads: list[dict[str, Any]], key: str = TMAP_KEY_PLACEHOLDER) -> str:
    """Build a standalone HTML map for leads that carry lat/lng coordinates."""
    points = []
    for lead in leads:
        try:
            lat = float(lead.get("lat"))
            lng = float(lead.get("lng"))
        except (TypeError, ValueError):
            continue
        points.append(
            {
                "id": str(len(points) + 1),
                "company": lead.get("company") or "",
                "country": lead.get("country") or "",
                "city": lead.get("city") or "",
                "lat": lat,
                "lng": lng,
            }
        )

    key_configured = TMAP_KEY_PLACEHOLDER not in key and bool(key.strip())
    safe_key = html.escape(key, quote=True)
    data_json = json.dumps(points, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>Lead Map / 客户分布图</title>
  <style>
    html, body {{ margin: 0; padding: 0; height: 100%; font-family: system-ui, sans-serif; }}
    #map {{ width: 100%; height: 100vh; }}
    #notice {{ position: absolute; top: 16px; left: 16px; z-index: 10; max-width: 460px;
      background: #fff; border: 1px solid #d0d7de; border-radius: 8px; padding: 14px 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,.08); font-size: 13px; line-height: 1.6; display: none; }}
    #notice h3 {{ margin: 0 0 6px; font-size: 14px; }}
  </style>
</head>
<body>
  <div id="map"></div>
  <div id="notice">
    <h3>需要配置腾讯地图 Key / Tencent Maps key required</h3>
    <div>海外区域渲染需自行申请 key：前往
      <a href="https://lbs.qq.com/" target="_blank" rel="noopener">腾讯位置服务开放平台</a>
      注册 → 创建应用 → 添加 Key（勾选 WebServiceAPI / JavaScript GL）→ 替换
      <code>map_view.py</code> 中的 <code>TMAP_KEY_PLACEHOLDER</code>。
      商用请在后端代理 key 并配置 Referer 白名单。
    </div>
    <div style="margin-top:6px;color:#57606a">Apply at Tencent Location Service Open Platform, create a JS GL key,
      and replace the placeholder. Use a backend proxy plus Referer whitelist for commercial use.</div>
  </div>
  <script>
    const TMAP_KEY = "{safe_key}";
    const POINTS = {data_json};
    const KEY_READY = {str(key_configured).lower()};

    if (!KEY_READY) {{
      document.getElementById('notice').style.display = 'block';
    }} else {{
      const s = document.createElement('script');
      s.src = 'https://map.qq.com/api/gljs?v=1.exp&key=' + encodeURIComponent(TMAP_KEY);
      s.onload = function () {{
        // Note: overseas coordinates are usually WGS-84; Tencent Maps uses GCJ-02.
        // Convert coordinates if you need precise placement overseas.
        const center = POINTS.length
          ? new TMap.LatLng(POINTS[0].lat, POINTS[0].lng)
          : new TMap.LatLng(39.984104, 116.307503);
        const map = new TMap.Map('map', {{ zoom: 4, center }});
        if (POINTS.length) {{
          new TMap.MultiMarker({{
            map,
            styles: {{
              lead: new TMap.MarkerStyle({{
                width: 24, height: 32, anchor: {{ x: 12, y: 32 }},
                src: "{MARKER_SVG}"
              }})
            }},
            geometries: POINTS.map(p => ({{
              id: p.id, styleId: 'lead',
              position: new TMap.LatLng(p.lat, p.lng),
              properties: {{ title: p.company, country: p.country, city: p.city }}
            }}))
          }});
        }}
      }};
      document.head.appendChild(s);
    }}
  </script>
</body>
</html>
"""
