#!/usr/bin/env python3
"""
Build an interactive JO DB elemental breakdown with one full-width panel per
periodic-table group/category from the JO DB REST endpoint:

- rest/elements/?match_records=1
  (collects elements and their matched JO records)

Output:
- jo_elements_treemap.html
  (interactive standalone HTML treemap with hover tooltips and clickable element boxes)

Usage:
  python jo_elements_treemap.py

Visualization details:
- Groups render in periodic-table order: 1, 2, 13, 14, 15, 16, 17, 18, then
  Transition metals, Lanthanides, Actinides, then unknowns.
- Each group gets its own panel.
- Element percentages are calculated against the global record total.
- Element box areas use a nonlinear count transform within each group, so small-count
  elements get enough visual room for labels while large-count elements remain larger.
- Text color is chosen once per group, so all tiles in the same group use the
  same label color.
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import List, Dict, Any

try:
    import requests  # type: ignore
except Exception:
    requests = None

URL = "https://www.loms.cz/jo-db/api/rest/elements/?match_records=1"
OUT_HTML = "jo_elements_treemap_group_panels.html"

GROUP_MAP = {
    "H":"1", "Li":"1", "Na":"1", "K":"1", "Rb":"1", "Cs":"1", "Fr":"1",
    "Be":"2", "Mg":"2", "Ca":"2", "Sr":"2", "Ba":"2", "Ra":"2",
    "B":"13", "Al":"13", "Ga":"13", "In":"13", "Tl":"13", "Nh":"13",
    "C":"14", "Si":"14", "Ge":"14", "Sn":"14", "Pb":"14", "Fl":"14",
    "N":"15", "P":"15", "As":"15", "Sb":"15", "Bi":"15", "Mc":"15",
    "O":"16", "S":"16", "Se":"16", "Te":"16", "Po":"16", "Lv":"16",
    "F":"17", "Cl":"17", "Br":"17", "I":"17", "At":"17", "Ts":"17",
    "He":"18", "Ne":"18", "Ar":"18", "Kr":"18", "Xe":"18", "Rn":"18", "Og":"18",
    "Sc":"TM", "Ti":"TM", "V":"TM", "Cr":"TM", "Mn":"TM", "Fe":"TM", "Co":"TM", "Ni":"TM", "Cu":"TM", "Zn":"TM",
    "Y":"TM", "Zr":"TM", "Nb":"TM", "Mo":"TM", "Tc":"TM", "Ru":"TM", "Rh":"TM", "Pd":"TM", "Ag":"TM", "Cd":"TM",
    "Hf":"TM", "Ta":"TM", "W":"TM", "Re":"TM", "Os":"TM", "Ir":"TM", "Pt":"TM", "Au":"TM", "Hg":"TM",
    "Rf":"TM", "Db":"TM", "Sg":"TM", "Bh":"TM", "Hs":"TM", "Mt":"TM", "Ds":"TM", "Rg":"TM", "Cn":"TM",
    "La":"Ln", "Ce":"Ln", "Pr":"Ln", "Nd":"Ln", "Pm":"Ln", "Sm":"Ln", "Eu":"Ln", "Gd":"Ln",
    "Tb":"Ln", "Dy":"Ln", "Ho":"Ln", "Er":"Ln", "Tm":"Ln", "Yb":"Ln", "Lu":"Ln",
    "Ac":"An", "Th":"An", "Pa":"An", "U":"An", "Np":"An", "Pu":"An", "Am":"An", "Cm":"An",
    "Bk":"An", "Cf":"An", "Es":"An", "Fm":"An", "Md":"An", "No":"An", "Lr":"An",
}

GROUP_ORDER = ["1", "2", "13", "14", "15", "16", "17", "18", "TM", "Ln", "An", "?"]

GROUP_COLORS = {
    "1": "#e76f51",
    "2": "#f4a261",
    "13": "#b56576",
    "14": "#6d597a",
    "15": "#9c89b8",
    "16": "#84a59d",
    "17": "#f9c74f",
    "18": "#a8dadc",
    "TM": "#5b6c7d",
    "Ln": "#2a9d8f",
    "An": "#264653",
    "?": "#9aa0a6",
}

W = 1600
HEADER_H = 58
PAD = 14
GUTTER = 0
ROW_GAP = 4
TARGET_MIN_TILE_W = 132
TARGET_MIN_ROW_H = 92
AREA_PER_RECORD = 180  # used only to avoid overly compressed group panels
AREA_EXPONENT = 0.35  # nonlinear display area: 1.0 = raw proportional, lower gives rare elements more label space


def group_of(symbol: str) -> str:
    return GROUP_MAP.get(symbol, "?")


def group_display_name(group: str) -> str:
    return {
        "TM": "Transition metals",
        "Ln": "Lanthanides",
        "An": "Actinides",
        "?": "Unknown group",
    }.get(group, f"Group {group}")


def hex_to_rgb(hex_color: str):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def blend_with_white(hex_color: str, amount=0.12) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return rgb_to_hex((r + (255 - r) * amount, g + (255 - g) * amount, b + (255 - b) * amount))


def relative_luminance(hex_color: str) -> float:
    def channel(v):
        c = v / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [channel(v) for v in hex_to_rgb(hex_color)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_color_for_group(base_fill: str) -> str:
    return "#111111" if relative_luminance(base_fill) > 0.30 else "#ffffff"


def pct_label(count: int, total: int) -> str:
    pct = 100 * count / total if total else 0
    if pct >= 10:
        return f"{pct:.0f}%"
    if pct >= 1:
        return f"{pct:.1f}%"
    return f"{pct:.2f}%"


def load_data_live() -> List[Dict[str, Any]]:
    if requests is None:
        raise RuntimeError("requests unavailable")
    r = requests.get(URL, timeout=30)
    r.raise_for_status()
    rows = []
    for item in r.json():
        symbol = item.get("element", "")
        count = len(item.get("jo_records", []) or [])
        if count > 0:
            rows.append({"element": symbol, "count": count, "group": group_of(symbol)})
    return rows

def load_data() -> List[Dict[str, Any]]:
    try:
        return load_data_live()
    except Exception:
        raise RuntimeError("Could not load data from live API.")


def display_weight(item: Dict[str, Any]) -> float:
    """Nonlinear visual weight used only for tile area.

    Percent labels and tooltips still use the raw count. The exponent below
    compresses the dynamic range: a 1000-count tile is still larger than a
    10-count tile, but not 100x larger, so labels remain legible.
    """
    return max(1.0, float(item["count"]) ** AREA_EXPONENT)


def binary_treemap(items: List[Dict[str, Any]], x: float, y: float, w: float, h: float):
    """Balanced binary treemap using nonlinear display weights."""
    if not items:
        return []
    if len(items) == 1:
        return [{"item": items[0], "x": x, "y": y, "w": w, "h": h}]

    total = sum(display_weight(item) for item in items)
    half = total / 2.0
    accum = 0.0
    split_idx = 1
    best_diff = float("inf")
    for i in range(1, len(items)):
        accum += display_weight(items[i - 1])
        diff = abs(half - accum)
        if diff < best_diff:
            best_diff = diff
            split_idx = i

    left = items[:split_idx]
    right = items[split_idx:]
    left_sum = sum(display_weight(item) for item in left)

    if w >= h:
        w_left = w * left_sum / total
        return (
            binary_treemap(left, x, y, w_left, h)
            + binary_treemap(right, x + w_left, y, w - w_left, h)
        )
    else:
        h_top = h * left_sum / total
        return (
            binary_treemap(left, x, y, w, h_top)
            + binary_treemap(right, x, y + h_top, w, h - h_top)
        )


def estimate_min_inner_h(num_items: int) -> int:
    max_per_row = max(1, (W - 2 * PAD) // TARGET_MIN_TILE_W)
    est_rows = max(1, math.ceil(num_items / max_per_row))
    return est_rows * TARGET_MIN_ROW_H + max(0, est_rows - 1) * ROW_GAP


def compute_layout(rows: List[Dict[str, Any]]):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["group"]].append(row)

    total = sum(row["count"] for row in rows)
    rank = {g: i for i, g in enumerate(GROUP_ORDER)}

    groups = []
    for group, items in grouped.items():
        groups.append({
            "group": group,
            "count": sum(item["count"] for item in items),
            "items": sorted(items, key=lambda x: x["count"], reverse=True),
        })
    groups.sort(key=lambda g: (rank.get(g["group"], 999), -g["count"]))

    inner_w = W - 2 * PAD
    y = 0
    layout = []

    for group in groups:
        items = group["items"]
        min_inner_h = estimate_min_inner_h(len(items))
        # Height still follows raw group count so larger groups remain visually larger.
        area_based_inner_h = math.ceil(group["count"] * AREA_PER_RECORD / inner_w)
        inner_h = max(min_inner_h, area_based_inner_h)
        panel_h = HEADER_H + PAD + inner_h + PAD

        base = GROUP_COLORS.get(group["group"], GROUP_COLORS["?"])
        text_color = text_color_for_group(base)
        rects = binary_treemap(items, PAD, y + HEADER_H, inner_w, inner_h)

        elements = []
        n = len(items)
        rank_map = {item["element"]: i for i, item in enumerate(items)}
        for rect in rects:
            item = rect["item"]
            idx = rank_map[item["element"]]
            fill = blend_with_white(base, 0 if n <= 1 else 0.22 * idx / max(1, n - 1))
            elements.append({
                "element": item["element"],
                "count": item["count"],
                "pct": pct_label(item["count"], total),
                "group": group["group"],
                "x": round(rect["x"], 2),
                "y": round(rect["y"], 2),
                "w": round(rect["w"], 2),
                "h": round(rect["h"], 2),
                "fill": fill,
                "text": text_color,
                "url": f"https://www.loms.cz/jo-db/?element_q={item['element']}",
            })

        layout.append({
            "group": group["group"],
            "name": group_display_name(group["group"]),
            "count": group["count"],
            "pct": pct_label(group["count"], total),
            "x": 0,
            "y": y,
            "w": W,
            "h": panel_h,
            "fill": base,
            "elements": elements,
        })
        y += panel_h + GUTTER

    height = max(0, y)
    return layout, total, height


def make_html(layout, total, height):
    payload = json.dumps(layout, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>JO DB elemental breakdown by group</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  html, body {{ margin:0; background:#fff; font-family:Arial, Helvetica, sans-serif; }}
  .title {{ position:sticky; top:0; z-index:10; padding:18px 12px 10px; background:rgba(255,255,255,0.94); text-align:center; font-size:22px; }}
  .subtitle {{ margin-top:4px; font-size:13px; color:#555; }}
  .wrap {{ width:95%; max-width:1800px; margin:0 auto 28px; box-sizing:border-box; }}
  #chart {{ width:100%; height:auto; border:1px solid #000; display:block; background:#fff; }}
  .panel-bg {{ fill:#fafafa; stroke:#000; stroke-width:1; }}
  .panel-title {{ font-weight:700; font-size:26px; fill:#111; pointer-events:none; }}
  .panel-note {{ font-size:16px; fill:#444; pointer-events:none; }}
  .tile {{ stroke:#fff; stroke-width:2; cursor:pointer; transition:filter 120ms ease, opacity 120ms ease; }}
  .tile:hover {{ filter:brightness(0.96); }}
  .label {{ pointer-events:none; text-anchor:middle; dominant-baseline:middle; font-weight:700; }}
  .tooltip {{ position:fixed; z-index:99; pointer-events:none; background:rgb(0,123,255); color:#fff; padding:8px 10px; border-radius:8px; font-size:13px; line-height:1.35; box-shadow:0 4px 20px rgba(0,0,0,0.25); display:none; white-space:nowrap; }}
  .tooltip.tip-right {{ transform:translate(12px,12px); }}
  .tooltip.tip-left {{ transform:translate(calc(-100% - 12px),12px); }}
</style>
</head>
<body>
<div class="title">JO DB elemental breakdown by group<div class="subtitle">Each group gets its own panel; element percentages are calculated from all {total:,} records; tile areas use count<sup>0.35</sup> for label readability.</div></div>
<div class="wrap">
  <svg id="chart" viewBox="0 0 {W} {height}" preserveAspectRatio="xMidYMin meet"></svg>
</div>
<div id="tooltip" class="tooltip"></div>
<script>
const data = {payload};
const svg = document.getElementById('chart');
const tip = document.getElementById('tooltip');
const NS = "http://www.w3.org/2000/svg";

function el(name, attrs = {{}}, text = null) {{
  const n = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== null) n.textContent = text;
  return n;
}}

function groupDisplayName(group) {{
  const names = {{ TM: "Transition metals", Ln: "Lanthanides", An: "Actinides", "?": "Unknown group" }};
  return names[group] || `Group ${{group}}`;
}}

function showTip(evt, d) {{
  tip.innerHTML = `<b>${{d.element}}</b><br>${{groupDisplayName(d.group)}}<br>${{d.count}} records<br>${{d.pct}} of all records`;
  tip.style.display = 'block';
  moveTip(evt);
}}

function moveTip(evt) {{
  const margin = 12;
  tip.style.left = evt.clientX + 'px';
  tip.style.top = evt.clientY + 'px';
  const rect = tip.getBoundingClientRect();
  const overflow = evt.clientX + 12 + rect.width > window.innerWidth - margin;
  tip.classList.remove('tip-left', 'tip-right');
  tip.classList.add(overflow ? 'tip-left' : 'tip-right');
}}

function hideTip() {{ tip.style.display = 'none'; }}

function fontSizeForBox(w, h) {{
  const m = Math.min(w, h);
  return Math.max(6, Math.min(28, m * 0.24));
}}

function shouldShowLabel(w, h) {{
  // Keep labels on any tile with enough room for at least symbol + percentage.
  // Tooltips still carry the exact value for very small tiles.
  return w >= 18 && h >= 28;
}}

for (const g of data) {{
  svg.appendChild(el('rect', {{ x: g.x, y: g.y, width: g.w, height: g.h, class: 'panel-bg' }}));
  svg.appendChild(el('text', {{ x: 18, y: g.y + 35, class: 'panel-title' }}, groupDisplayName(g.group)));
  svg.appendChild(el('text', {{ x: 280, y: g.y + 35, class: 'panel-note' }}, `${{g.count}} records · ${{g.pct}} of all records`));

  for (const d of g.elements) {{
    const rect = el('rect', {{ x: d.x, y: d.y, width: d.w, height: d.h, fill: d.fill, class: 'tile' }});
    rect.addEventListener('mousemove', evt => showTip(evt, d));
    rect.addEventListener('mouseleave', hideTip);
    rect.addEventListener('click', () => window.open(d.url, '_blank', 'noopener'));
    svg.appendChild(rect);

    if (shouldShowLabel(d.w, d.h)) {{
      const fs = fontSizeForBox(d.w, d.h);
      const cx = d.x + d.w / 2;
      const cy = d.y + d.h / 2;
      const text = el('text', {{ x: cx, y: cy, fill: d.text, class: 'label', 'font-size': fs }});
      text.appendChild(el('tspan', {{ x: cx, dy: '-0.55em' }}, d.element));
      text.appendChild(el('tspan', {{ x: cx, dy: '1.15em' }}, d.pct));
      svg.appendChild(text);
    }}
  }}
}}
</script>
</body>
</html>
'''


def main():
    rows = load_data()
    layout, total, height = compute_layout(rows)
    Path(OUT_HTML).write_text(make_html(layout, total, height), encoding='utf-8')
    print(f"Wrote {OUT_HTML}")


if __name__ == '__main__':
    main()
