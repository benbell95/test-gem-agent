"""Step 4: Build 100% self-contained static HTML dashboard (dashboard/index.html).

Pure Vanilla CSS + inline JavaScript + custom interactive SVG charts and
Natural Earth England coastline map. Zero external CDN dependencies so it works
completely offline via file:// or any static HTTP server.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT_DIR / "data" / "processed"
OUT_HTML = ROOT_DIR / "dashboard" / "index.html"


def build_html(data_json_str: str, coast_json_str: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>England River Water Quality — NCEA RSN Analysis (2021–2024)</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230F6E6E'/%3E%3Cpath d='M6 19c4-5 6 5 10 0s6 5 10 0' stroke='%23fff' stroke-width='2.8' fill='none' stroke-linecap='round'/%3E%3C/svg%3E" />
<meta name="description" content="Comprehensive interactive analysis of England's river water quality using the Defra/Environment Agency NCEA River Surveillance Network Analysis Ready Data (2021–2024)." />
<style>
  :root {{
    --bg: #F6F7F5;
    --surface: #FFFFFF;
    --surface-subtle: #F0F3F1;
    --border: #DCE2DE;
    --border-strong: #C5CEC9;
    --ink: #14212B;
    --ink-muted: #50616E;
    --ink-soft: #6C7D89;
    --primary: #0F6E6E;
    --primary-light: #E6F2F2;
    --primary-dark: #0A4F4F;
    --good: #1F7A5C;
    --good-bg: #E7F4EF;
    --mod: #B87114;
    --mod-bg: #FBF2E3;
    --bad: #B83B3B;
    --bad-bg: #FBEAEA;
    --info: #2B6CB0;
    --info-bg: #E8F1FA;
    --accent-slate: #4A6074;
    --shadow-sm: 0 1px 2px rgba(20, 33, 43, 0.05);
    --shadow-md: 0 6px 20px rgba(20, 33, 43, 0.08);
    --radius: 10px;
    --radius-sm: 6px;
    --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }}

  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--ink); font-family: var(--font); font-size: 14px; line-height: 1.55; -webkit-font-smoothing: antialiased; }}
  a {{ color: var(--primary); text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}

  /* Header */
  .site-header {{
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 20px 28px 0;
  }}
  .header-inner {{
    max-width: 1380px;
    margin: 0 auto;
  }}
  .header-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 20px;
    flex-wrap: wrap;
    padding-bottom: 14px;
  }}
  .brand-kicker {{
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--primary);
    margin-bottom: 4px;
  }}
  h1 {{
    margin: 0;
    font-size: 24px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--ink);
    line-height: 1.2;
  }}
  .subtitle {{
    margin: 5px 0 0;
    color: var(--ink-muted);
    font-size: 13.5px;
    max-width: 780px;
  }}
  .caveat-tag {{
    background: var(--mod-bg);
    color: #844E07;
    border: 1px solid #EBD3AB;
    border-radius: var(--radius-sm);
    padding: 8px 12px;
    font-size: 12px;
    max-width: 340px;
    line-height: 1.4;
  }}
  .caveat-tag strong {{ font-weight: 650; }}

  /* Tabs */
  .tab-bar {{
    display: flex;
    gap: 4px;
    overflow-x: auto;
    padding-bottom: 0;
    scrollbar-width: thin;
  }}
  .tab-btn {{
    appearance: none;
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-family: inherit;
    font-size: 13.5px;
    font-weight: 500;
    padding: 11px 16px 12px;
    cursor: pointer;
    border-bottom: 2px solid transparent;
    white-space: nowrap;
    transition: color 0.15s, border-color 0.15s, background 0.15s;
  }}
  .tab-btn:hover {{ color: var(--ink); background: var(--surface-subtle); border-radius: 6px 6px 0 0; }}
  .tab-btn.active {{ color: var(--primary-dark); font-weight: 650; border-bottom-color: var(--primary); }}

  /* Layout */
  .main-wrap {{
    max-width: 1380px;
    margin: 0 auto;
    padding: 22px 28px 48px;
  }}
  .tab-panel {{ display: none; }}
  .tab-panel.active {{ display: block; animation: fadeIn 0.2s ease; }}
  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(3px); }} to {{ opacity: 1; transform: translateY(0); }} }}

  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 12px;
    margin-bottom: 20px;
  }}
  .kpi-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 14px 16px;
    box-shadow: var(--shadow-sm);
  }}
  .kpi-label {{ font-size: 11.5px; font-weight: 600; color: var(--ink-soft); letter-spacing: 0.01em; }}
  .kpi-val {{ font-size: 26px; font-weight: 700; letter-spacing: -0.02em; margin: 4px 0 2px; font-variant-numeric: tabular-nums; color: var(--ink); }}
  .kpi-val.good {{ color: var(--good); }}
  .kpi-val.mod {{ color: var(--mod); }}
  .kpi-val.bad {{ color: var(--bad); }}
  .kpi-val.primary {{ color: var(--primary); }}
  .kpi-sub {{ font-size: 11.5px; color: var(--ink-muted); line-height: 1.35; }}

  .grid-2 {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .grid-2-eq {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 16px; }}
  .grid-map {{ display: grid; grid-template-columns: 1.05fr 1.15fr; gap: 16px; margin-bottom: 16px; }}

  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px 20px;
    box-shadow: var(--shadow-sm);
    min-width: 0;
  }}
  .card-mb {{ margin-bottom: 16px; }}
  .card-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 14px;
  }}
  .card-title {{ margin: 0; font-size: 15.5px; font-weight: 650; color: var(--ink); letter-spacing: -0.01em; }}
  .card-desc {{ margin: 2px 0 0; font-size: 12.5px; color: var(--ink-muted); }}

  /* Controls */
  .seg-group {{
    display: inline-flex;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 2px;
    gap: 2px;
  }}
  .seg-btn {{
    appearance: none;
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-family: inherit;
    font-size: 12px;
    font-weight: 500;
    padding: 5px 10px;
    border-radius: 4px;
    cursor: pointer;
    white-space: nowrap;
  }}
  .seg-btn:hover {{ color: var(--ink); }}
  .seg-btn.active {{ background: var(--surface); color: var(--primary-dark); font-weight: 650; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }}

  select, input[type="text"] {{
    font-family: inherit;
    font-size: 12.5px;
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-sm);
    padding: 6px 10px;
    outline: none;
  }}
  select:focus, input[type="text"]:focus {{ border-color: var(--primary); }}

  .ctrl-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }}
  .ctrl-label {{ font-size: 12px; color: var(--ink-muted); font-weight: 500; display: flex; align-items: center; gap: 6px; }}

  /* Insight Strip */
  .insight-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 15px 17px;
    box-shadow: var(--shadow-sm);
  }}
  .insight-card h3 {{ margin: 0 0 6px; font-size: 13.5px; font-weight: 650; color: var(--primary-dark); }}
  .insight-card p {{ margin: 0; font-size: 12.8px; color: var(--ink-muted); line-height: 1.5; }}

  /* Tables */
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }}
  th {{
    text-align: left;
    padding: 9px 8px;
    background: var(--surface-subtle);
    color: var(--ink-muted);
    font-weight: 650;
    font-size: 11.5px;
    letter-spacing: 0.01em;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
    cursor: pointer;
    user-select: none;
  }}
  th:hover {{ color: var(--ink); }}
  th.num, td.num {{ text-align: right; }}
  td {{ padding: 8px 8px; border-bottom: 1px solid var(--border); color: var(--ink); vertical-align: middle; }}
  tr:hover td {{ background: #F9FBFA; }}

  .badge {{
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    line-height: 1.3;
    white-space: nowrap;
  }}
  .badge-good {{ background: var(--good-bg); color: var(--good); }}
  .badge-mod {{ background: var(--mod-bg); color: #8A530B; }}
  .badge-bad {{ background: var(--bad-bg); color: var(--bad); }}
  .badge-info {{ background: var(--info-bg); color: var(--info); }}
  .badge-neutral {{ background: var(--surface-subtle); color: var(--ink-muted); }}

  /* Map & Detail Drawer */
  .map-stage {{ position: relative; background: #F2F6F6; border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: hidden; }}
  .map-legend {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; font-size: 11.5px; color: var(--ink-muted); margin-top: 10px; }}
  .leg-item {{ display: inline-flex; align-items: center; gap: 5px; }}
  .leg-dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
  .site-drawer {{
    margin-top: 12px;
    padding: 13px 15px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    font-size: 12.5px;
  }}
  .site-drawer-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px 14px; margin-top: 8px; }}
  .sd-k {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-soft); font-weight: 600; }}
  .sd-v {{ font-size: 13px; font-weight: 650; color: var(--ink); font-variant-numeric: tabular-nums; }}

  /* Archetype cards */
  .arch-card {{
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 12px 14px;
  }}
  .arch-head {{ display: flex; align-items: center; gap: 8px; font-weight: 650; font-size: 13px; margin-bottom: 6px; }}
  .arch-swatch {{ width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0; }}
  .arch-metrics {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px 10px; font-size: 11.8px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }}
  .arch-metrics strong {{ color: var(--ink); }}

  /* Prose */
  .prose h3 {{ margin: 16px 0 6px; font-size: 14.5px; font-weight: 650; color: var(--ink); }}
  .prose h3:first-child {{ margin-top: 0; }}
  .prose p {{ margin: 0 0 10px; color: var(--ink-muted); font-size: 13px; line-height: 1.6; }}
  .prose ul {{ margin: 4px 0 12px 18px; padding: 0; color: var(--ink-muted); font-size: 13px; line-height: 1.55; }}
  .prose li {{ margin-bottom: 5px; }}
  .prose strong {{ color: var(--ink); }}

  /* Tooltip */
  #tooltip {{
    position: fixed;
    pointer-events: none;
    background: rgba(20, 33, 43, 0.94);
    color: #F4F7F6;
    font-size: 12px;
    line-height: 1.45;
    padding: 8px 11px;
    border-radius: 6px;
    box-shadow: var(--shadow-md);
    z-index: 9999;
    max-width: 280px;
    display: none;
  }}
  #tooltip .tt-title {{ font-weight: 650; margin-bottom: 2px; color: #FFFFFF; }}
  #tooltip .tt-muted {{ color: #C1CFD8; font-size: 11.5px; }}
  #tooltip.tt-wide {{ max-width: 370px; padding: 11px 13px; line-height: 1.5; }}
  #tooltip .tt-section {{ margin-top: 6px; font-size: 11.6px; color: #D7E1E7; }}
  #tooltip .tt-section:first-of-type {{ margin-top: 5px; }}
  #tooltip .tt-k {{ color: #8FD3D3; font-weight: 650; font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.04em; margin-right: 4px; }}
  #tooltip .tt-caveat {{ margin-top: 6px; padding-top: 6px; border-top: 1px solid rgba(255,255,255,0.14); font-size: 11.2px; color: #F5D59B; }}

  .pair-row {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 7px 0; border-bottom: 1px solid var(--border); font-size: 12.5px; }}
  .pair-row:last-child {{ border-bottom: none; }}
  .pair-bar-bg {{ width: 90px; height: 7px; background: var(--surface-subtle); border-radius: 4px; overflow: hidden; flex-shrink: 0; }}
  .pair-bar-fill {{ height: 100%; background: var(--bad); border-radius: 4px; }}

  .site-footer {{
    max-width: 1380px;
    margin: 0 auto;
    padding: 16px 28px 32px;
    border-top: 1px solid var(--border);
    font-size: 12px;
    color: var(--ink-soft);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }}

  svg {{ display: block; width: 100%; height: auto; }}
  .mono {{ font-family: var(--mono); font-size: 12px; }}

  @media (max-width: 1180px) {{
    .kpi-grid {{ grid-template-columns: repeat(3, 1fr); }}
    .grid-4 {{ grid-template-columns: repeat(2, 1fr); }}
    .grid-map, .grid-2, .grid-2-eq, .grid-3 {{ grid-template-columns: 1fr; }}
  }}
  @media (max-width: 680px) {{
    .site-header {{ padding: 14px 16px 0; }}
    .main-wrap {{ padding: 16px 16px 36px; }}
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .site-drawer-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .grid-4 {{ grid-template-columns: 1fr; }}
    h1 {{ font-size: 20px; }}
  }}
</style>
</head>
<body>

<header class="site-header">
  <div class="header-inner">
    <div class="header-top">
      <div>
        <div class="brand-kicker">Natural Capital &amp; Ecosystem Assessment (NCEA) · Open Government Licence v3.0</div>
        <h1>England River Water Quality: RSN Analysis (2021–2024)</h1>
        <p class="subtitle">Integrated analysis of 738,878 quality-checked chemical measurements, 44,288 organic screening detections, ecological surveys, and River Habitat Surveys across England’s statistically balanced River Surveillance Network.</p>
      </div>
      <div class="caveat-tag">
        <strong>Experimental Baseline Caveat:</strong> Covers 2021–2024 of a 5-year rotating panel cycle (1,384 of 1,600 sites with water quality data). Benchmarks are <em>indicative screening thresholds</em>, not statutory WFD classifications.
      </div>
    </div>
    <nav class="tab-bar" role="tablist" aria-label="Dashboard sections">
      <button class="tab-btn active" data-tab="overview" role="tab">Overview &amp; Benchmarks</button>
      <button class="tab-btn" data-tab="spatial" role="tab">Spatial Map &amp; Regions</button>
      <button class="tab-btn" data-tab="temporal" role="tab">Seasonality &amp; Trends</button>
      <button class="tab-btn" data-tab="contaminants" role="tab">Metals &amp; Emerging Chemicals</button>
      <button class="tab-btn" data-tab="ecology" role="tab">Archetypes &amp; Ecology</button>
      <button class="tab-btn" data-tab="synthesis" role="tab">Synthesis, Implications &amp; QA</button>
    </nav>
  </div>
</header>

<main class="main-wrap">
  <!-- ================= TAB 1: OVERVIEW ================= -->
  <section id="tab-overview" class="tab-panel active">
    <div class="kpi-grid" id="kpi-grid"></div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">National Indicative Benchmark Exceedance Rates</h2>
              <button type="button" class="method-pill" data-method="benchmarks"><span class="mp-icon" aria-hidden="true">ⓘ</span> Site-level · &lt;LOD bounds</button>
            </div>
            <p class="card-desc">Percentage of monitored sites failing indicative screening thresholds (not statutory WFD status).</p>
          </div>
          <div class="seg-group" id="sens-toggle" role="group" aria-label="Censoring sensitivity">
            <button class="seg-btn" data-sens="low">Lower (0)</button>
            <button class="seg-btn active" data-sens="mid">Mid (0.5×LOD)</button>
            <button class="seg-btn" data-sens="high">Upper (LOD)</button>
          </div>
        </div>
        <div id="chart-benchmarks"></div>
        <p style="font-size:11.5px;color:var(--ink-soft);margin:8px 0 0;">Toggle censoring bounds to verify sensitivity to &lt;LOD measurements. Note: AMPA/Glyphosate upper bounds exceed confirmed detections because some samples have raised matrix-interference LODs (&gt;0.1 µg/L).</p>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Multi-Stressor Co-Exceedance per Site</h2>
              <button type="button" class="method-pill" data-method="stressors"><span class="mp-icon" aria-hidden="true">ⓘ</span> 5-Criterion Co-Exceedance</button>
            </div>
            <p class="card-desc">Simultaneous failures across 5 core criteria (PO₄ alk-strat., NO₃ &gt;5 mg/L, NH₄ P90, DO P10 &lt;60%, pH 6–9).</p>
          </div>
        </div>
        <div id="chart-stressors"></div>
        <h3 style="font-size:12.5px;font-weight:650;margin:14px 0 4px;color:var(--ink);">Most Common Co-Occurring Stressor Pairs</h3>
        <div id="stressor-pairs"></div>
      </div>
    </div>

    <div class="grid-3">
      <div class="insight-card">
        <h3>Nutrient Pressures Dominate</h3>
        <p><strong>40.6%</strong> of sites exceed alkalinity-stratified indicative Orthophosphate boundaries and <strong>35.8%</strong> exceed 5 mg/L Nitrate-N. Crucially, <strong>21.3%</strong> of England’s rivers fail <em>both</em> phosphorus and nitrogen benchmarks simultaneously — signalling compounded eutrophication risk.</p>
      </div>
      <div class="insight-card">
        <h3>Sharp East–West &amp; Land-Use Divide</h3>
        <p>Rivers in the <strong>Severn, Thames, and Anglian</strong> RBDs exhibit 8–10× higher median Orthophosphate and up to 17× higher median Nitrate than <strong>Northumbria and Solway Tweed</strong>. Macroinvertebrate quality (WHPT ASPT) drops from <strong>7.04</strong> in moorland reaches to <strong>4.51</strong> in arable catchments.</p>
      </div>
      <div class="insight-card">
        <h3>Ubiquitous Chemical Cocktails</h3>
        <p>Among 281 GC-MS screened sites, <strong>98.6%</strong> had at least one detected organic compound (median <strong>34</strong> unique compounds per site, max <strong>152</strong>), led by PAHs, caffeine, DEET, and organophosphate flame retardants. Cocktail richness strongly tracks sewage tracers and lower biological scores.</p>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Network Survey Coverage Across Monitoring Disciplines (2021–2024)</h2>
            <button type="button" class="method-pill" data-method="coverage"><span class="mp-icon" aria-hidden="true">ⓘ</span> GRTS 5-Year Panel</button>
          </div>
          <p class="card-desc">Current release captures water chemistry, biological communities, physical habitat surveys, and targeted organic screening across the 1,600-site GRTS frame.</p>
        </div>
      </div>
      <div id="chart-coverage"></div>
    </div>
  </section>

  <!-- ================= TAB 2: SPATIAL MAP & REGIONS ================= -->
  <section id="tab-spatial" class="tab-panel">
    <div class="grid-map">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Interactive England RSN Site Map</h2>
              <button type="button" class="method-pill" data-method="map"><span class="mp-icon" aria-hidden="true">ⓘ</span> WGS84 Cosine Projection</button>
            </div>
            <p class="card-desc">Click any site marker to inspect chemistry, ecology, habitat &amp; archetype profile.</p>
          </div>
        </div>
        <div class="ctrl-row">
          <label class="ctrl-label">Colour by:
            <select id="map-metric">
              <option value="po4">Orthophosphate (mg/L P)</option>
              <option value="no3">Nitrate (mg/L N)</option>
              <option value="nh4">Ammoniacal N (mg/L N)</option>
              <option value="do">Dissolved Oxygen (% sat)</option>
              <option value="sc">Multi-Stressor Count (0–5)</option>
              <option value="whpt">WHPT ASPT (Macroinvertebrates)</option>
              <option value="rmni">RMNI (Macrophytes)</option>
              <option value="hms">RHS Habitat Modification</option>
              <option value="rich">Chemical Cocktail Richness</option>
              <option value="arch">Hydrochemical Archetype</option>
            </select>
          </label>
          <label class="ctrl-label">RBD:
            <select id="map-rbd">
              <option value="ALL">All RBDs (1,382 sites)</option>
            </select>
          </label>
        </div>
        <div class="map-stage" id="map-container"></div>
        <div class="map-legend" id="map-legend"></div>
        <div class="site-drawer" id="site-drawer">
          <div style="color:var(--ink-soft);font-size:12px;">Click a site circle on the map to inspect its full 2021–2024 median profile.</div>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">River Basin District (RBD) Comparison</h2>
              <button type="button" class="method-pill" data-method="rbd"><span class="mp-icon" aria-hidden="true">ⓘ</span> Kruskal-Wallis H &amp; ε²</button>
            </div>
            <p class="card-desc">Site-level medians with interquartile range (Q25–Q75). Dee (n=3) shown with low-n caveat; excluded from Kruskal-Wallis tests.</p>
          </div>
          <select id="rbd-metric">
            <option value="po4_median">Orthophosphate (mg/L P)</option>
            <option value="no3_median">Nitrate (mg/L N)</option>
            <option value="po4_exceed_pct">PO₄ Exceedance (%)</option>
            <option value="no3_exceed_pct">NO₃ Exceedance (%)</option>
            <option value="whpt_aspt_median">WHPT ASPT</option>
            <option value="hms_median">HMS Habitat Mod.</option>
            <option value="balsam_pct">Himalayan Balsam (%)</option>
          </select>
        </div>
        <div id="chart-rbd"></div>
        <div id="kw-stats" style="margin-top:10px;padding-top:10px;border-top:1px solid var(--border);font-size:12px;color:var(--ink-muted);"></div>
        <h3 style="font-size:13px;font-weight:650;margin:14px 0 6px;">National Geographic Gradients (Spearman ρ)</h3>
        <div class="table-wrap" id="grad-table"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Management Catchment Explorer (n ≥ 5 monitored sites)</h2>
            <button type="button" class="method-pill" data-method="mancat"><span class="mp-icon" aria-hidden="true">ⓘ</span> Catchment Medians n≥5</button>
          </div>
          <p class="card-desc">Click any column header to sort. Highlights local hotspots (e.g. Mole, London, Colne) vs pristine upland catchments (e.g. Lune, Wear, South West Lakes).</p>
        </div>
        <input type="text" id="mc-search" placeholder="Search catchment or RBD…" style="min-width:220px;" />
      </div>
      <div class="table-wrap">
        <table id="mc-table">
          <thead>
            <tr>
              <th data-sort="mancat">Management Catchment</th>
              <th data-sort="rbd">RBD</th>
              <th class="num" data-sort="n_sites">Sites</th>
              <th class="num" data-sort="po4_median">PO₄ (mg/L)</th>
              <th class="num" data-sort="no3_median">NO₃ (mg/L)</th>
              <th class="num" data-sort="nh4_median">NH₄ (mg/L)</th>
              <th class="num" data-sort="do_median">DO (%)</th>
              <th class="num" data-sort="whpt_aspt">WHPT ASPT</th>
              <th class="num" data-sort="hms_median">HMS</th>
              <th class="num" data-sort="stressor_mean">Avg Stressors</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ================= TAB 3: SEASONALITY & TRENDS ================= -->
  <section id="tab-temporal" class="tab-panel">
    <div class="card card-mb">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Seasonal Pollution Regimes (Monthly Median &amp; IQR, 2021–2024)</h2>
            <button type="button" class="method-pill" data-method="seasonal"><span class="mp-icon" aria-hidden="true">ⓘ</span> Monthly Median &amp; IQR</button>
          </div>
          <p class="card-desc">Contrasts summer low-flow point-source Orthophosphate peaks against winter high-flow diffuse Nitrate and autumn DOC flushing.</p>
        </div>
        <select id="seas-det"></select>
      </div>
      <div id="chart-seasonal"></div>
      <div class="grid-4" style="margin-top:14px;margin-bottom:0;" id="season-cards"></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Panel_00 Paired Longitudinal Check (2021–2024)</h2>
              <button type="button" class="method-pill" data-method="panel00"><span class="mp-icon" aria-hidden="true">ⓘ</span> Paired Friedman &amp; Theil-Sen</button>
            </div>
            <p class="card-desc">Holds site composition strictly constant (n=92 sentinel sites sampled in all 4 years) to isolate inter-annual shifts from panel rotation.</p>
          </div>
          <select id="p00-det"></select>
        </div>
        <div id="chart-panel00"></div>
        <div id="p00-stats" style="margin-top:10px;padding-top:10px;border-top:1px solid var(--border);font-size:12.5px;color:var(--ink-muted);"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">All Panel_00 Friedman &amp; Theil-Sen Tests</h2>
              <button type="button" class="method-pill" data-method="panel00"><span class="mp-icon" aria-hidden="true">ⓘ</span> Paired Friedman &amp; Theil-Sen</button>
            </div>
            <p class="card-desc">4 years is too short for structural trend claims; significant shifts primarily capture the 2022 summer drought vs wet 2023–2024.</p>
          </div>
        </div>
        <div class="table-wrap" id="p00-table"></div>
        <div class="insight-card" style="margin-top:14px;background:var(--surface-subtle);">
          <h3>2022 Drought &amp; Dilution Signal</h3>
          <p>In <strong>Panel_00</strong> summer (JJA) samples, median Orthophosphate peaked at <strong>0.100 mg/L P</strong> in drought-year 2022 — <strong>67% higher</strong> than in wet summer 2024 (<strong>0.060 mg/L P</strong>) — alongside the warmest summer river median (<strong>15.8°C</strong>) and highest conductivity (<strong>583 µS/cm</strong> annual). When flows fall, treated sewage effluent becomes less diluted.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- ================= TAB 4: METALS & EMERGING CHEMICALS ================= -->
  <section id="tab-contaminants" class="tab-panel">
    <div class="grid-2-eq">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">BLM Bioavailable Metals vs UK WFD AA EQS</h2>
              <button type="button" class="method-pill" data-method="blm"><span class="mp-icon" aria-hidden="true">ⓘ</span> BLM Bioavailable AA EQS</button>
            </div>
            <p class="card-desc">Site mean bioavailable concentrations (~281–283 monitored sites). Much lower exceedance than dissolved totals due to natural DOC binding.</p>
          </div>
        </div>
        <div id="chart-blm"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Metal Bioavailability Moderation by DOC</h2>
              <button type="button" class="method-pill" data-method="bioavail"><span class="mp-icon" aria-hidden="true">ⓘ</span> BLM/Diss. Ratio &amp; Spearman ρ</button>
            </div>
            <p class="card-desc">Ratio of BLM Bioavailable to Dissolved metal concentration (median) and Spearman ρ with site DOC.</p>
          </div>
        </div>
        <div class="table-wrap" id="bioavail-table"></div>
        <p style="font-size:12px;color:var(--ink-muted);margin:10px 0 0;">Strong negative correlations (ρ = −0.86 to −0.92 for Cu, Zn, Ni, Pb) confirm that organic carbon strongly complexes metals, making bioavailability-adjusted standards far more ecologically realistic than raw dissolved limits.</p>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Top Detected Organic Contaminants (LC-MS &amp; GC-MS)</h2>
              <button type="button" class="method-pill" data-method="screening"><span class="mp-icon" aria-hidden="true">ⓘ</span> Screened Denominators</button>
            </div>
            <p class="card-desc">Detection frequency relative to total screened sites (281 GC-MS; 13 LC-MS). Semi-quantitative screen.</p>
          </div>
          <select id="chem-cat-filter">
            <option value="ALL">All classes</option>
          </select>
        </div>
        <div id="chart-top-compounds"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Organic Detections by Chemical Use Class</h2>
              <button type="button" class="method-pill" data-method="screening"><span class="mp-icon" aria-hidden="true">ⓘ</span> Target DB Join (91.7%)</button>
            </div>
            <p class="card-desc">44,288 detections matched to the Target Database (91.7% match rate; remaining 8.3% are library/non-target hits).</p>
          </div>
        </div>
        <div id="chart-chem-cats"></div>
        <h3 style="font-size:13px;font-weight:650;margin:14px 0 6px;">GC-MS Chemical Cocktail Richness per Site (n=281)</h3>
        <div id="chart-cocktail-hist"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Chemical Cocktail Richness vs Orthophosphate (Sewage Pressure Proxy)</h2>
            <button type="button" class="method-pill" data-method="cocktail"><span class="mp-icon" aria-hidden="true">ⓘ</span> Mixture Richness &amp; ρ</button>
          </div>
          <p class="card-desc">Each point is a GC-MS screened site (n=281). Colour indicates macroinvertebrate WHPT ASPT health score.</p>
        </div>
        <div id="cocktail-corr-badges" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
      </div>
      <div id="chart-cocktail-scatter"></div>
    </div>
  </section>

  <!-- ================= TAB 5: ARCHETYPES & ECOLOGY ================= -->
  <section id="tab-ecology" class="tab-panel">
    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">PCA Hydrochemical Biplot &amp; K-Means Archetypes</h2>
              <button type="button" class="method-pill" data-method="pca"><span class="mp-icon" aria-hidden="true">ⓘ</span> PCA + K-Means k=4</button>
            </div>
            <p class="card-desc">1,327 sites with complete 10-variable chemistry. PC1 (40.0%) tracks ionic/nutrient enrichment; PC2 (20.1%) tracks DOC/low-O₂ vs pH.</p>
          </div>
        </div>
        <div id="chart-pca"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Four English River Archetypes</h2>
              <button type="button" class="method-pill" data-method="pca"><span class="mp-icon" aria-hidden="true">ⓘ</span> Silhouette Selection</button>
            </div>
            <p class="card-desc">Distinct chemical regimes mapped directly to ecological condition (WHPT ASPT) and physical modification (HMS).</p>
          </div>
        </div>
        <div class="grid-2-eq" id="arch-cards" style="margin-bottom:10px;"></div>
        <div style="font-size:12px;color:var(--ink-muted);">Silhouette scores across k=3–6: <span id="sil-summary" class="mono"></span></div>
      </div>
    </div>

    <div class="card card-mb">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Chemistry, Metals &amp; Physical Habitat × Biological Health (Spearman ρ)</h2>
            <button type="button" class="method-pill" data-method="heatmap"><span class="mp-icon" aria-hidden="true">ⓘ</span> Spearman ρ + BH-FDR</button>
          </div>
          <p class="card-desc">Site-level correlations across macroinvertebrates, macrophytes, and diatoms. Dots mark BH-FDR adjusted q &lt; 0.05 (•) and q &lt; 0.001 (••).</p>
        </div>
      </div>
      <div id="chart-heatmap" style="overflow-x:auto;"></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Drivers of River Ecology: Chemistry vs Physical Habitat</h2>
              <button type="button" class="method-pill" data-method="models"><span class="mp-icon" aria-hidden="true">ⓘ</span> 5-Fold CV RF &amp; Ridge</button>
            </div>
            <p class="card-desc">5-fold cross-validated Random Forest &amp; Ridge R² comparing feature blocks, plus permutation importance for the combined model.</p>
          </div>
          <div class="seg-group" id="model-toggle">
            <button class="seg-btn active" data-model="whpt_aspt">WHPT ASPT (n=959)</button>
            <button class="seg-btn" data-model="rmni">RMNI (n=921)</button>
          </div>
        </div>
        <div id="chart-model-r2"></div>
        <h3 style="font-size:12.5px;font-weight:650;margin:12px 0 4px;">Top Permutation Feature Importances (Combined RF)</h3>
        <div id="chart-model-imp"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="title-row">
              <h2 class="card-title">Riparian Land Use &amp; Invasive Non-Native Plants</h2>
              <button type="button" class="method-pill" data-method="landuse"><span class="mp-icon" aria-hidden="true">ⓘ</span> Modal Land Use &amp; RHS</button>
            </div>
            <p class="card-desc">Bankside land use strongly stratifies nutrient load, bed siltation, and habitat modification.</p>
          </div>
        </div>
        <div class="table-wrap" id="landuse-table"></div>
        <h3 style="font-size:13px;font-weight:650;margin:16px 0 6px;">Riparian Invasive Species Prevalence (RHS, n=1,057 sites)</h3>
        <div id="chart-invasives"></div>
      </div>
    </div>
  </section>

  <!-- ================= TAB 6: SYNTHESIS, IMPLICATIONS & QA ================= -->
  <section id="tab-synthesis" class="tab-panel">
    <div class="grid-2-eq">
      <div class="card prose">
        <h3>Executive Synthesis: What Does the RSN Tell Us?</h3>
        <p>The NCEA <strong>River Surveillance Network (RSN)</strong> is a step-change for UK environmental evidence. Unlike legacy regulatory monitoring — which often targets known problem reaches or discharges — the RSN uses a statistically unbiased, spatially balanced <strong>GRTS rotating panel design</strong> across 1,600 English river sites. Even from the partial 2021–2024 release (1,384 water quality sites), a stark national portrait emerges:</p>
        <ul>
          <li><strong>Widespread nutrient stress:</strong> 40.6% of sites exceed indicative alkalinity-stratified Orthophosphate thresholds and 35.8% exceed 5 mg/L Nitrate-N; 61.3% fail at least one of five core water-quality benchmarks.</li>
          <li><strong>Stark regional inequality:</strong> Rivers across eastern, southern, and central England (Anglian, Thames, Severn) carry 8–17× higher median nutrient loads and far heavier channel modification (HMS 873–2,832) than northern and south-western uplands (Northumbria, Solway Tweed, South West; HMS 190–545).</li>
          <li><strong>Two distinct pollution pathways:</strong> Winter peaks in Nitrate (3.62 mg/L) and autumn peaks in DOC (5.30 mg/L) point to rainfall-driven diffuse runoff. Summer peaks in Orthophosphate (0.064 mg/L overall; <strong>0.100 mg/L</strong> in drought-year 2022) expose low-flow sewage effluent concentration.</li>
          <li><strong>Ubiquitous chemical mixtures &amp; herbicides:</strong> 98.6% of GC-MS screened sites contained detectable organic chemicals (median 34 per site), while <strong>52.9%</strong> of tested sites had confirmed Glyphosate &gt; 0.1 µg/L (peak 83 µg/L) and <strong>52.2%</strong> had AMPA &gt; 0.1 µg/L (peak 28 µg/L).</li>
          <li><strong>Chemistry and habitat act together:</strong> Combining water chemistry with physical habitat &amp; siltation raises cross-validated ecological prediction accuracy for macroinvertebrates from R² = 0.75 (chemistry only) or 0.61 (habitat only) to <strong>R² = 0.81</strong>.</li>
        </ul>
      </div>

      <div class="card prose">
        <h3>Strategic Policy &amp; Management Implications</h3>
        <ul>
          <li><strong>Water-company investment (AMP8):</strong> Phosphorus stripping at wastewater treatment works must prioritise catchments where summer low-flow dilution fails — especially in the Thames, Severn, and Anglian RBDs, and during drought summers like 2022 when Orthophosphate surged +67% over wet 2024.</li>
          <li><strong>Agricultural diffuse control &amp; Landscape Recovery:</strong> High Nitrate across arable catchments (6.03 mg/L median vs 0.11 mg/L on moorland) and ubiquitous Glyphosate/AMPA detections demand targeted winter cover cropping, riparian buffers, and fertiliser/slurry stewardship.</li>
          <li><strong>Manage chemical cocktails, not single chemicals:</strong> High site richness of PAHs, flame retardants (TCPP), pharmaceuticals (carbamazepine), and personal-care markers (DEET, caffeine) correlates with lower WHPT ASPT (ρ = −0.48), underscoring the limits of single-substance EQS monitoring.</li>
          <li><strong>Pair chemical clean-up with physical habitat restoration:</strong> Because HQA habitat diversity, HMS modification, and bed siltation explain substantial independent variance in macroinvertebrates (ρ = −0.69 for silt vs WHPT ASPT), nutrient reduction alone will not restore heavily dredged/silted lowland rivers.</li>
          <li><strong>Tackle riparian biosecurity:</strong> Himalayan balsam occurs at <strong>33.3%</strong> of surveyed RHS reaches (up to <strong>52.9%</strong> in the North West), destabilising banks and increasing fine sediment runoff unless managed at catchment scale.</li>
          <li><strong>Protect the RSN’s statistical integrity:</strong> Maintaining consistent analytical LODs (11 determinands showed ≥1.5× LOD shifts) and completing the full 5-year cycle to 2029 will unlock robust national trend detection.</li>
        </ul>
      </div>
    </div>

    <div class="card card-mb prose">
      <h3>Analytical Methods Overview</h3>
      <p style="margin-bottom:8px;">Every chart and table in this dashboard carries an interactive <strong>ⓘ</strong> method badge — hover, focus, or tap any badge for test-specific parameters, denominators, and caveats. Summary of the core workflow:</p>
      <div class="grid-2-eq" style="margin-bottom:0;">
        <div>
          <ul>
            <li><strong>Site-Level Aggregation &amp; GRTS Control:</strong> National and regional summaries aggregate to site-level medians or means first so annually sampled <code>Panel_00</code> sentinel sites do not overweight spatial estimates.</li>
            <li><strong>Left-Censored &lt;LOD Sensitivity:</strong> Values below limit of detection (39.55% of numeric records) are never dropped. Primary estimates use 0.5×LOD alongside explicit Lower (0) and Upper (LOD) bounds.</li>
            <li><strong>Non-Parametric Spatial &amp; Longitudinal Tests:</strong> Regional differences across the 9 major RBDs (excluding Dee, n=3) use Kruskal-Wallis <em>H</em> and ε². Inter-annual shifts use paired Friedman χ² and Theil-Sen slopes across the 92 <code>Panel_00</code> sites sampled in all 4 years.</li>
          </ul>
        </div>
        <div>
          <ul>
            <li><strong>True Screening Denominators:</strong> Organic contamination frequencies use total screened denominators from WIMS text flags (<code>det 4994</code>: 281 GC-MS sites; <code>det 7299</code>: 13 LC-MS sites), joined to the Target Database (91.7% match rate).</li>
            <li><strong>Multivariate PCA &amp; K-Means Typology:</strong> Complete 10-variable site chemistry (n=1,327) is <code>log1p</code>-transformed on skewed positive determinands, z-standardised, reduced via PCA, and clustered with K-Means (k=4 selected via silhouette score and interpretability).</li>
            <li><strong>Cross-Validated Ecological Variance Decomposition:</strong> Spearman rank correlations use Benjamini-Hochberg FDR adjustment (q<sub>FDR</sub>). Drivers of <code>WHPT ASPT</code> and <code>RMNI</code> are quantified via 5-fold CV Random Forest and Ridge regression across chemistry, habitat, and combined blocks, plus holdout permutation importances.</li>
          </ul>
        </div>
      </div>
    </div>

    <div class="card card-mb">
      <div class="card-head">
        <div>
          <div class="title-row">
            <h2 class="card-title">Complete Target Determinand Reference Table (Site-Level, 2021–2024)</h2>
            <button type="button" class="method-pill" data-method="dettable"><span class="mp-icon" aria-hidden="true">ⓘ</span> 1,000× Bootstrap 95% CI</button>
          </div>
          <p class="card-desc">Site medians with 1,000-iteration bootstrap 95% CI, IQR (Q25–Q75), P90, and % left-censored (&lt;LOD).</p>
        </div>
        <div class="ctrl-row" style="margin:0;">
          <select id="det-group-filter">
            <option value="ALL">All groups</option>
            <option value="Core Physicochemical & Nutrients">Core &amp; Nutrients</option>
            <option value="Metals (BLM & Dissolved)">Metals (BLM &amp; Dissolved)</option>
            <option value="Herbicides">Herbicides</option>
          </select>
          <input type="text" id="det-search" placeholder="Filter determinand…" />
        </div>
      </div>
      <div class="table-wrap">
        <table id="det-table">
          <thead>
            <tr>
              <th data-sort="det_code">Code</th>
              <th data-sort="label">Determinand</th>
              <th data-sort="unit">Unit</th>
              <th class="num" data-sort="n_sites">Sites</th>
              <th class="num" data-sort="n_samples">Samples</th>
              <th class="num" data-sort="pct_censored">% &lt;LOD</th>
              <th class="num" data-sort="site_median">Site Median</th>
              <th class="num">95% Boot CI</th>
              <th class="num" data-sort="site_p25">P25</th>
              <th class="num" data-sort="site_p75">P75</th>
              <th class="num" data-sort="site_p90">P90</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="card prose">
      <h3>NCEA ARD Data Quality Audit &amp; Methodological Caveats</h3>
      <div class="grid-2-eq" id="qa-summary-grid" style="margin-top:10px;margin-bottom:0;"></div>
    </div>
  </section>
</main>

<footer class="site-footer">
  <div>Source: <a href="https://environment.data.gov.uk/dataset/21763290-f395-4ca1-bcf6-884c2e7548d4" target="_blank" rel="noopener">River Surveillance Network Analysis Ready Data (NCEA)</a> · Defra / Environment Agency · Coastline: Natural Earth (public domain).</div>
  <div>© Environment Agency copyright and/or database right 2025. Published under Open Government Licence v3.0.</div>
</footer>

<div id="tooltip" role="tooltip"></div>

<script>
const DATA = {data_json_str};
const COAST = {coast_json_str};

// ---------- Utilities ----------
const $ = (s, r=document) => r.querySelector(s);
const $$ = (s, r=document) => Array.from(r.querySelectorAll(s));
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
const fmt = (v, d=2) => (v === null || v === undefined || Number.isNaN(v)) ? '—' : Number(v).toLocaleString('en-GB', {{minimumFractionDigits:d, maximumFractionDigits:d}});
const fmtSmart = v => {{
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  const a = Math.abs(v);
  if (a === 0) return '0';
  if (a < 0.01) return v.toFixed(4);
  if (a < 1) return v.toFixed(3);
  if (a < 10) return v.toFixed(2);
  if (a < 100) return v.toFixed(1);
  return Math.round(v).toLocaleString('en-GB');
}};
const fmtP = p => p < 0.001 ? '< 0.001' : p.toFixed(3);
const fmtPEq = p => p < 0.001 ? '< 0.001' : '= ' + p.toFixed(3);

const ARCH_COLORS = {{
  'Soft-Water Peaty Upland': '#1F7A5C',
  'Calcareous Lowland': '#2B6CB0',
  'DOC-Rich / Lowland Fen & Slow': '#C97A16',
  'Nutrient & Urban-Stressed': '#B83B3B',
}};
const CAT_COLORS = {{
  'Pesticides & Herbicides': '#0F6E6E',
  'PAHs': '#B83B3B',
  'Industrial, Solvents & Surfactants': '#4A6074',
  'Pharmaceuticals & Veterinary': '#2B6CB0',
  'Sewage, Lifestyle & Personal Care': '#C97A16',
  'Flame Retardants & Plasticisers': '#7A4E9E',
  'Other / Unclassified': '#8899A2',
  'Other (Non-target match)': '#B0BCC2',
}};

const tt = $('#tooltip');
let pinnedMethodPill = null;
function positionTT(ev, anchorEl) {{
  const pad = 12;
  const w = tt.offsetWidth || 280;
  const h = tt.offsetHeight || 110;
  let ax, ay;
  if (ev && typeof ev.clientX === 'number' && (ev.clientX !== 0 || ev.clientY !== 0)) {{
    ax = ev.clientX; ay = ev.clientY;
    let x = ax + 14, y = ay + 14;
    if (x + w > window.innerWidth - pad) x = Math.max(pad, ax - w - 14);
    if (y + h > window.innerHeight - pad) y = Math.max(pad, ay - h - 14);
    tt.style.left = x + 'px';
    tt.style.top = y + 'px';
  }} else if (anchorEl) {{
    const r = anchorEl.getBoundingClientRect();
    let x = r.left;
    let y = r.bottom + 8;
    if (x + w > window.innerWidth - pad) x = Math.max(pad, window.innerWidth - w - pad);
    if (y + h > window.innerHeight - pad) y = Math.max(pad, r.top - h - 8);
    tt.style.left = x + 'px';
    tt.style.top = y + 'px';
  }}
}}
function showTT(ev, title, lines) {{
  if (pinnedMethodPill) return;
  tt.classList.remove('tt-wide');
  tt.innerHTML = `<div class="tt-title">${{esc(title)}}</div>` + lines.map(l => `<div class="tt-muted">${{l}}</div>`).join('');
  tt.style.display = 'block';
  positionTT(ev, null);
}}
function hideTT() {{
  if (pinnedMethodPill) return;
  tt.style.display = 'none';
  tt.classList.remove('tt-wide');
}}

const METHODS = {{
  benchmarks: {{
    title: 'Indicative Screening Benchmarks & <LOD Bounds',
    what: 'Site-level mean/percentile exceedance rates across 1,381–1,382 water quality sites (272–283 for herbicides/BLM metals).',
    how: 'Left-censored (<LOD) values are retained via three substitution bounds: Lower = 0, Mid = 0.5×LOD (primary), Upper = 1.0×LOD. PO₄ uses site-mean alkalinity stratification (<50: 0.05; 50–200: 0.07; >200 mg/L CaCO₃: 0.10 mg/L P); NH₄ uses site P90 (>0.30 or 0.60 mg/L N); DO uses site P10 (<60% / <70%); pH uses P5 <6.0 or P95 >9.0.',
    caveat: 'Indicative screening thresholds only — not statutory WFD classifications (Data Dictionary Caveat #8). Elevated matrix LODs (>0.1 µg/L) inflate mid/upper AMPA & Glyphosate bounds.',
  }},
  stressors: {{
    title: 'Multi-Stressor Co-Exceedance Index',
    what: 'Counts how many of 5 core water-quality benchmarks each site fails simultaneously (0 to 5).',
    how: 'Computed on the 1,381 sites with complete site-level records across: PO₄ (alk-stratified mean), NO₃ (mean >5.0 mg/L N), NH₄ (alk-stratified P90), DO (P10 <60%), and pH (P5 <6.0 or P95 >9.0), using Mid (0.5×LOD) substitution.',
    caveat: 'Unweighted count; highlights co-occurring nutrient/oxygen pressures rather than composite toxicological risk.',
  }},
  coverage: {{
    title: 'GRTS Rotating 5-Year Panel Design',
    what: 'Shows realised 2021–2024 site coverage across the 1,600-site England RSN monitoring frame.',
    how: 'The network uses a Generalised Random Tessellation Stratified (GRTS) equal-probability design across Panels 00–10. Panel_00 (100 sites) is sampled annually; rotating panels build full spatial coverage over 5 years.',
    caveat: 'Partial 4-year release (1,384 WQ sites; 1,057 RHS sites). Excludes watercourses outside the sampling domain (e.g., canals).',
  }},
  map: {{
    title: 'WGS84 Cosine-Latitude Map Projection',
    what: 'Plots 1,382 monitored RSN sites (valid WGS84 coords + PO₄) over Natural Earth simplified coastlines.',
    how: 'Equirectangular projection corrected by cos(52.8°) to preserve England’s true east–west aspect ratio with zero external tile/CDN dependencies. Marker values show 2021–2024 site-level medians (stressor count uses 5-benchmark sum).',
    caveat: 'When filtered to a single RBD, dimmed non-selected sites ignore clicks so only active sites open the detail drawer.',
  }},
  rbd: {{
    title: 'Regional Comparison: Kruskal-Wallis H & ε²',
    what: 'Compares site-level distributions (median & Q25–Q75 IQR) across England’s 10 River Basin Districts.',
    how: 'Non-parametric Kruskal-Wallis H-test evaluates differences across the 9 major RBDs (excluding Dee, n=3). Effect size ε² = (H − k + 1) / (N − k). Lat/lon gradients use Spearman rank correlation (ρ).',
    caveat: 'Per Data Dictionary Caveat #7, sub-national disaggregation carries lower power. Dee (n=3) is displayed for transparency only.',
  }},
  mancat: {{
    title: 'Management Catchment Aggregation (n ≥ 5)',
    what: 'Ranks Environment Agency Management Catchments by site-level chemistry, ecology, and habitat medians.',
    how: 'Each site is aggregated to its 2021–2024 median first (preventing annual Panel_00 sites from skewing catchment means), then summarised across catchments with at least 5 monitored WQ sites.',
    caveat: 'Small catchments (n = 5–10) have wider uncertainty than large RBDs; treat extreme rankings as screening leads.',
  }},
  seasonal: {{
    title: 'Monthly & Seasonal Hydrochemical Regimes',
    what: 'Characterises intra-annual cycling using pooled monthly medians and interquartile ranges (Q25–Q75).',
    how: 'Samples (2021–2024, Mid 0.5×LOD) are grouped by calendar month (1–12) and meteorological season: Winter (DJF), Spring (MAM), Summer (JJA), Autumn (SON).',
    caveat: 'Pooled across all sampled sites, so seasonal panel composition can vary slightly; use Panel_00 for strict year-on-year comparisons.',
  }},
  panel00: {{
    title: 'Paired Longitudinal Analysis (Panel_00)',
    what: 'Isolates 2021–2024 inter-annual changes while holding site composition strictly constant (n=92 sentinel sites).',
    how: 'Restricted to Panel_00 sites sampled in all 4 years. Applies the non-parametric paired Friedman χ² test across annual site medians and computes per-site Theil-Sen slopes (% increasing/decreasing). Also plots Summer (JJA) medians separately to highlight 2022 drought dilution.',
    caveat: 'Four years captures climate variability (2022 drought/heatwave vs wet 2023–2024), not long-term structural trends.',
  }},
  blm: {{
    title: 'BLM Bioavailable Metals vs UK WFD AA EQS',
    what: 'Assesses bioavailable fractions of Cu, Zn, Ni, Pb, and Mn against UK WFD Annual Average EQS values.',
    how: 'Uses Environment Agency Biotic Ligand Model (BLM) determinands (codes 4821, 4822, 3878, 3377, 4820) aggregated to site means across ~281–283 monitored sites, tested against AA EQS: Cu 1.0, Zn 10.9, Ni 4.0, Pb 1.2, Mn 123 µg/L.',
    caveat: 'Bioavailable metal data cover a subset of the RSN (~20% of sites) rather than the full 1,600-site network.',
  }},
  bioavail: {{
    title: 'DOC Moderation of Metal Bioavailability',
    what: 'Quantifies how Dissolved Organic Carbon (DOC), alkalinity, and pH reduce bioavailable metal fractions.',
    how: 'Computes the site-level ratio (BLM bioavailable median ÷ dissolved total median, capped at 2.0) and correlates it against site median DOC and alkalinity using Spearman rank correlation (ρ).',
    caveat: 'Observational cross-site correlation confirms organic complexation chemistry (especially for Cu, Pb, Zn, Ni) rather than experimental dosing.',
  }},
  screening: {{
    title: 'LC-MS / GC-MS Semi-Quantitative Screening',
    what: 'Reports organic contaminant detection frequencies and chemical use classes across screened RSN sites.',
    how: 'Uses true screened denominators from WIMS text flags (det 4994: 281 GC-MS sites, 3,918 samples; det 7299: 13 LC-MS sites, 163 samples) rather than detection-only rows. Detections (44,288 rows) are joined to the Target Database on (method, CAS) with a 91.7% match rate.',
    caveat: 'Semi-quantitative screens are only matched against target/library spectra; the unmatched 8.3% are tentatively identified non-target GC-MS library hits (e.g., TCPP).',
  }},
  cocktail: {{
    title: 'Chemical Cocktail Richness & Correlations',
    what: 'Counts unique organic compounds detected per GC-MS screened site (n=281, including 4 zero-detection sites).',
    how: 'Site-level compound counts are correlated via Spearman ρ against median Chloride, Orthophosphate, Nitrate, Ammoniacal N, and macroinvertebrate WHPT ASPT scores.',
    caveat: 'Richness counts compound diversity equally regardless of individual potency or concentration; it proxies cumulative urban/sewage exposure.',
  }},
  pca: {{
    title: 'PCA & K-Means Hydrochemical Typology',
    what: 'Groups England’s rivers into 4 objective chemical archetypes across 1,327 complete-chemistry sites.',
    how: 'Uses 10 site-median variables (log1p-transformed for skewed positive concentrations, then z-standardised). PCA extracts orthogonal axes (PC1–PC3 = 70.3% variance); K-Means (n_init=25) evaluated k=3–6 by silhouette score (selected k=4, sil=0.191 for interpretability).',
    caveat: 'Archetype labels are data-driven summaries of cluster centroids; boundary sites transition continuously between types.',
  }},
  heatmap: {{
    title: 'Spearman Rank Matrix with BH-FDR Correction',
    what: 'Maps monotonic associations between 13 chemistry/metal/habitat pressures and 8 biological indicators.',
    how: 'Computes pairwise site-level Spearman ρ across valid site overlaps (n ≥ 30) and adjusts all p-values using Benjamini-Hochberg False Discovery Rate (q_FDR). Markers indicate q < 0.05 (•) and q < 0.001 (••).',
    caveat: 'Monotonic association does not isolate causation because lowland geography, nutrients, and channel modification co-vary.',
  }},
  models: {{
    title: '5-Fold CV Random Forest & Ridge Variance Decomposition',
    what: 'Compares how well chemistry, physical habitat/silt, or both jointly predict WHPT ASPT (n=959) and RMNI (n=921).',
    how: '5-fold shuffled cross-validation evaluates Random Forest (200 trees, max_depth=12, min_samples_leaf=4) and Ridge regression (α=10, log1p+z-scaled). Feature importances use holdout permutation importance (15 repeats, Combined RF).',
    caveat: 'Correlated predictors (e.g., Conductivity and Alkalinity) can share permutation importance; focus on Chemistry vs Habitat block gains.',
  }},
  landuse: {{
    title: 'Modal Riparian Land Use & RHS Invasives',
    what: 'Summarises water chemistry, ecology, and channel modification across dominant bankside land-use types.',
    how: 'Assigns each site its modal Biosys primary_land_use class (first primary descriptor grouped into 9 classes, n ≥ 15 sites). Invasive plant prevalence aggregates RHS bankface/banktop presence (PRESENT or EXTENSIVE) across 1,057 ACCEPTED reaches.',
    caveat: 'Bankside land use describes the immediate riparian corridor, not the entire upstream catchment area.',
  }},
  dettable: {{
    title: 'Site-Level Summary & 1,000× Bootstrap 95% CI',
    what: 'Reference statistics across all 32 target determinands (core chemistry, BLM/dissolved metals, herbicides).',
    how: 'Aggregates to site medians (Mid 0.5×LOD) first, then computes P25, Median, P75, P90, and non-parametric 95% confidence intervals via 1,000 bootstrap resamples of sites (fixed seed=42).',
    caveat: 'Determinands with high % <LOD (e.g., herbicides, trace metals) are sensitive to censoring; review LOD shifts in the QA audit.',
  }},
}};

function showMethodTT(ev, pillEl) {{
  const m = METHODS[pillEl.dataset.method];
  if (!m) return;
  tt.classList.add('tt-wide');
  tt.innerHTML =
    `<div class="tt-title">${{esc(m.title)}}</div>` +
    `<div class="tt-section"><span class="tt-k">Method</span>${{esc(m.what)}}</div>` +
    `<div class="tt-section"><span class="tt-k">Details</span>${{esc(m.how)}}</div>` +
    `<div class="tt-caveat"><strong>Caveat:</strong> ${{esc(m.caveat)}}</div>`;
  tt.style.display = 'block';
  positionTT(ev, pillEl);
}}

function initMethodTooltips() {{
  $$('.method-pill').forEach(pill => {{
    pill.setAttribute('aria-label', `Methodology info: ${{METHODS[pill.dataset.method]?.title || pill.textContent.trim()}}`);
    pill.addEventListener('mouseenter', ev => {{ if (!pinnedMethodPill || pinnedMethodPill === pill) showMethodTT(ev, pill); }});
    pill.addEventListener('mousemove', ev => {{ if (!pinnedMethodPill) positionTT(ev, pill); }});
    pill.addEventListener('mouseleave', () => {{ if (!pinnedMethodPill) hideTT(); }});
    pill.addEventListener('focus', () => {{ if (!pinnedMethodPill) showMethodTT(null, pill); }});
    pill.addEventListener('blur', () => {{ if (!pinnedMethodPill) hideTT(); }});
    pill.addEventListener('click', ev => {{
      ev.stopPropagation();
      if (pinnedMethodPill === pill) {{
        pinnedMethodPill = null;
        hideTT();
      }} else {{
        pinnedMethodPill = pill;
        showMethodTT(null, pill);
      }}
    }});
  }});
  document.addEventListener('click', () => {{
    if (pinnedMethodPill) {{
      pinnedMethodPill = null;
      hideTT();
    }}
  }});
  document.addEventListener('keydown', ev => {{
    if (ev.key === 'Escape' && pinnedMethodPill) {{
      pinnedMethodPill = null;
      hideTT();
    }}
  }});
}}

function lerpColor(t, stops) {{
  const c = Math.max(0, Math.min(1, t));
  for (let i = 0; i < stops.length - 1; i++) {{
    const [p0, c0] = stops[i], [p1, c1] = stops[i+1];
    if (c >= p0 && c <= p1) {{
      const f = (c - p0) / (p1 - p0 || 1);
      const r = Math.round(c0[0] + (c1[0]-c0[0])*f);
      const g = Math.round(c0[1] + (c1[1]-c0[1])*f);
      const b = Math.round(c0[2] + (c1[2]-c0[2])*f);
      return `rgb(${{r}},${{g}},${{b}})`;
    }}
  }}
  const last = stops[stops.length-1][1];
  return `rgb(${{last[0]}},${{last[1]}},${{last[2]}})`;
}}
const PAL_BAD = [[0,[31,122,92]], [0.4,[230,185,80]], [0.75,[209,105,40]], [1,[184,59,59]]];
const PAL_GOOD = [[0,[184,59,59]], [0.35,[212,132,42]], [0.7,[72,158,125]], [1,[15,110,110]]];
const PAL_DIV = [[0,[184,59,59]], [0.5,[242,244,243]], [1,[15,110,110]]];

// ---------- Tab Routing ----------
$$('.tab-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    pinnedMethodPill = null;
    hideTT();
    $$('.tab-btn').forEach(b => b.classList.remove('active'));
    $$('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    $('#tab-' + btn.dataset.tab).classList.add('active');
  }});
}});

// ---------- TAB 1: OVERVIEW ----------
function renderKPIs() {{
  const cov = DATA.module1_network_qa.coverage_counts;
  const qa = DATA.module1_network_qa.qa_audit;
  const ms = DATA.module2_national_baseline.multi_stressor;
  const po4b = DATA.module2_national_baseline.benchmarks.find(b => b.label === 'Orthophosphate > Alk-Stratified');
  const no3b = DATA.module2_national_baseline.benchmarks.find(b => b.label === 'Nitrate > 5.0 mg/L N');
  const gly = DATA.module2_national_baseline.herbicides.find(h => h.det_code === '3007');
  const rich = DATA.module5_contaminants.cocktail_richness;
  const kpis = [
    {{ label:'Monitored WQ Sites', val:cov.water_quality_sites.toLocaleString('en-GB'), sub:`of ${{DATA.module1_network_qa.total_network_sites.toLocaleString('en-GB')}} RSN network sites · ${{qa.water_quality.unique_samples.toLocaleString('en-GB')}} samples`, cls:'primary' }},
    {{ label:'PO₄ Exceedance', val:po4b.pct_mid.toFixed(1)+'%', sub:'Site mean > alk-stratified indicative limit', cls:'bad' }},
    {{ label:'Nitrate > 5 mg/L N', val:no3b.pct_mid.toFixed(1)+'%', sub:'Eutrophication enrichment threshold', cls:'mod' }},
    {{ label:'2+ Core Stressors', val:ms.pct_two_plus.toFixed(1)+'%', sub:`Only ${{ms.pct_zero_stressors.toFixed(1)}}% pass all 5 core benchmarks`, cls:'bad' }},
    {{ label:'Glyphosate > 0.1 µg/L', val:gly.pct_sites_gt_01_low.toFixed(1)+'%', sub:`Confirmed detected (${{gly.n_sites}} sites, max ${{gly.max_detected}} µg/L)`, cls:'mod' }},
    {{ label:'Median Chem. Cocktail', val:Math.round(rich.median)+' cmpds', sub:`Per GC-MS screened site (n=${{rich.n_gcms_screened_sites}}, max ${{rich.max}})`, cls:'primary' }},
  ];
  $('#kpi-grid').innerHTML = kpis.map(k => `
    <div class="kpi-card">
      <div class="kpi-label">${{esc(k.label)}}</div>
      <div class="kpi-val ${{k.cls}}">${{esc(k.val)}}</div>
      <div class="kpi-sub">${{esc(k.sub)}}</div>
    </div>
  `).join('');
}}

let currentSens = 'mid';
function renderBenchmarks(sens) {{
  currentSens = sens;
  const items = DATA.module2_national_baseline.benchmarks.filter(b =>
    ['Orthophosphate > 0.05 mg/L P','Orthophosphate > Alk-Stratified','Orthophosphate > 0.10 mg/L P',
     'Nitrate > 5.0 mg/L N','Nitrate > 11.3 mg/L N (50 mg/L NO3)',
     'Ammoniacal N > 0.30 mg/L N (P90)','Ammoniacal N > Alk-Stratified (P90)',
     'Dissolved Oxygen < 70% (P10)','Dissolved Oxygen < 60% (P10)',
     'pH outside 6.0–9.0 (P5/P95)','AMPA > 0.1 µg/L (max)','Glyphosate > 0.1 µg/L (max)',
     'Zinc (BLM) > 10.9 µg/L','Copper (BLM) > 1.0 µg/L'].includes(b.label)
  );
  const key = 'pct_' + sens;
  items.sort((a,b) => b[key] - a[key]);
  const W = 680, rowH = 26, padL = 232, padR = 54, padT = 10, padB = 26;
  const H = padT + items.length * rowH + padB;
  const plotW = W - padL - padR;
  const maxV = Math.max(70, Math.ceil(Math.max(...items.map(d => d[key])) / 10) * 10);

  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  for (let g = 0; g <= maxV; g += 20) {{
    const x = padL + (g / maxV) * plotW;
    s += `<line x1="${{x}}" y1="${{padT}}" x2="${{x}}" y2="${{H-padB}}" stroke="#E6ECE8" stroke-dasharray="2,2"/>`;
    s += `<text x="${{x}}" y="${{H-8}}" text-anchor="middle" font-size="11" fill="#6C7D89">${{g}}%</text>`;
  }}
  items.forEach((d, i) => {{
    const y = padT + i * rowH;
    const v = d[key];
    const bw = (v / maxV) * plotW;
    const col = d.category === 'Herbicides' ? '#B87114' : (d.category === 'BLM Metals' ? '#2B6CB0' : (v >= 30 ? '#B83B3B' : (v >= 10 ? '#C97A16' : '#1F7A5C')));
    s += `<g class="hov-bar" data-idx="${{i}}" style="cursor:pointer;">`;
    s += `<text x="${{padL-10}}" y="${{y+15}}" text-anchor="end" font-size="11.5" fill="#14212B">${{esc(d.label)}}</text>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{plotW}}" height="15" rx="3" fill="#F2F5F3"/>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{Math.max(bw, 2)}}" height="15" rx="3" fill="${{col}}"/>`;
    s += `<text x="${{padL + bw + 6}}" y="${{y+16}}" font-size="11.5" font-weight="600" fill="#14212B">${{v.toFixed(1)}}%</text>`;
    s += `</g>`;
  }});
  s += `</svg>`;
  const el = $('#chart-benchmarks');
  el.innerHTML = s;
  $$('.hov-bar', el).forEach(g => {{
    const d = items[+g.dataset.idx];
    g.addEventListener('mousemove', e => showTT(e, d.label, [
      `Category: ${{esc(d.category)}}`,
      `Rule: ${{esc(d.threshold)}}`,
      `Exceedance (mid): <strong>${{d.pct_mid.toFixed(1)}}%</strong> (${{d.n_exceed_mid}}/${{d.n_sites}} sites)`,
      `Sensitivity [low / high]: ${{d.pct_low.toFixed(1)}}% – ${{d.pct_high.toFixed(1)}}%`,
    ]));
    g.addEventListener('mouseleave', hideTT);
  }});
}}
$$('#sens-toggle .seg-btn').forEach(b => {{
  b.addEventListener('click', () => {{
    $$('#sens-toggle .seg-btn').forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    renderBenchmarks(b.dataset.sens);
  }});
}});

function renderStressors() {{
  const ms = DATA.module2_national_baseline.multi_stressor;
  const dist = ms.distribution;
  const W = 460, H = 205, padL = 38, padR = 16, padT = 18, padB = 38;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const maxP = 45;
  const barW = plotW / dist.length * 0.62;
  const cols = ['#1F7A5C', '#74A98B', '#C97A16', '#C9562F', '#B83B3B'];
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  for (let g = 0; g <= 40; g += 10) {{
    const y = padT + plotH - (g/maxP)*plotH;
    s += `<line x1="${{padL}}" y1="${{y}}" x2="${{W-padR}}" y2="${{y}}" stroke="#E6ECE8" stroke-dasharray="2,2"/>`;
    s += `<text x="${{padL-6}}" y="${{y+4}}" text-anchor="end" font-size="10.5" fill="#6C7D89">${{g}}%</text>`;
  }}
  dist.forEach((d, i) => {{
    const cx = padL + (i + 0.5) * (plotW / dist.length);
    const bh = (d.pct / maxP) * plotH;
    const y = padT + plotH - bh;
    s += `<g class="st-bar" data-idx="${{i}}" style="cursor:pointer;">`;
    s += `<rect x="${{cx-barW/2}}" y="${{y}}" width="${{barW}}" height="${{bh}}" rx="4" fill="${{cols[i]}}"/>`;
    s += `<text x="${{cx}}" y="${{y-5}}" text-anchor="middle" font-size="11.5" font-weight="650" fill="#14212B">${{d.pct.toFixed(1)}}%</text>`;
    s += `<text x="${{cx}}" y="${{H-18}}" text-anchor="middle" font-size="11" fill="#50616E">${{esc(d.bucket)}}</text>`;
    s += `<text x="${{cx}}" y="${{H-5}}" text-anchor="middle" font-size="10" fill="#6C7D89">n=${{d.count}}</text>`;
    s += `</g>`;
  }});
  s += `</svg>`;
  $('#chart-stressors').innerHTML = s;
  $$('.st-bar').forEach(g => {{
    const d = dist[+g.dataset.idx];
    g.addEventListener('mousemove', e => showTT(e, d.bucket, [`${{d.count}} of ${{ms.n_sites_assessed}} sites (${{d.pct.toFixed(1)}}%)`]));
    g.addEventListener('mouseleave', hideTT);
  }});

  $('#stressor-pairs').innerHTML = ms.top_pairs.slice(0,5).map(p => `
    <div class="pair-row">
      <span style="color:var(--ink-muted);flex:1;min-width:0;">${{esc(p.pair)}}</span>
      <div class="pair-bar-bg"><div class="pair-bar-fill" style="width:${{Math.min(100, p.pct/25*100)}}%"></div></div>
      <span style="font-weight:650;width:78px;text-align:right;font-variant-numeric:tabular-nums;">${{p.pct.toFixed(1)}}% <span style="font-weight:400;color:var(--ink-soft);">(${{p.count}})</span></span>
    </div>
  `).join('');
}}

function renderCoverage() {{
  const c = DATA.module1_network_qa.coverage_counts;
  const rows = [
    {{ l:'Full GRTS Network Design', n:DATA.module1_network_qa.total_network_sites, col:'#4A6074' }},
    {{ l:'Water Quality Chemistry (WIMS)', n:c.water_quality_sites, col:'#0F6E6E' }},
    {{ l:'Macroinvertebrate Bio Surveys', n:c.macroinvertebrate_bio_sites, col:'#1F7A5C' }},
    {{ l:'Macrophyte Surveys (LEAFPACS)', n:c.macrophyte_sites, col:'#2B8A6E' }},
    {{ l:'Diatom Surveys (Phytobenthos)', n:c.diatom_sites, col:'#2B6CB0' }},
    {{ l:'River Habitat Surveys (RHS)', n:c.rhs_habitat_sites, col:'#C97A16' }},
    {{ l:'GC-MS Organic Screen (det 4994)', n:c.gcms_screened_sites_4994, col:'#7A4E9E' }},
    {{ l:'LC-MS Organic Screen (det 7299)', n:c.lcms_screened_sites_7299, col:'#B83B3B' }},
  ];
  const W = 980, rowH = 25, padL = 230, padR = 125, padT = 8, padB = 10;
  const H = padT + rows.length * rowH + padB;
  const plotW = W - padL - padR;
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  rows.forEach((r, i) => {{
    const y = padT + i * rowH;
    const bw = (r.n / 1600) * plotW;
    s += `<text x="${{padL-10}}" y="${{y+15}}" text-anchor="end" font-size="11.5" fill="#14212B">${{esc(r.l)}}</text>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{plotW}}" height="14" rx="3" fill="#F2F5F3"/>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{Math.max(bw, 3)}}" height="14" rx="3" fill="${{r.col}}"/>`;
    s += `<text x="${{padL+bw+8}}" y="${{y+16}}" font-size="11.5" font-weight="600" fill="#14212B">${{r.n.toLocaleString('en-GB')}} <tspan font-weight="400" fill="#6C7D89">(${{(r.n/16).toFixed(0)}}%)</tspan></text>`;
  }});
  s += `</svg>`;
  $('#chart-coverage').innerHTML = s;
}}

// ---------- TAB 2: SPATIAL MAP & REGIONS ----------
const mapSites = DATA.module3_spatial.sites_map_data;
const rbdsSorted = [...DATA.module3_spatial.rbd_summary].map(r => r.rbd).sort();
$('#map-rbd').innerHTML += rbdsSorted.map(r => `<option value="${{esc(r)}}">${{esc(r)}}</option>`).join('');

function projectLonLat(lon, lat) {{
  // Equirectangular with cosine-latitude aspect correction centred at 52.8°N
  const lonMin = -6.2, lonMax = 2.1, latMin = 49.85, latMax = 55.95;
  const cosLat = Math.cos(52.8 * Math.PI / 180);
  const mapW = 460, mapH = 540;
  const xSpan = (lonMax - lonMin) * cosLat;
  const ySpan = latMax - latMin;
  const scale = Math.min(mapW / xSpan, mapH / ySpan);
  const ox = (mapW - xSpan * scale) / 2;
  const oy = (mapH - ySpan * scale) / 2;
  return [
    ox + (lon - lonMin) * cosLat * scale,
    oy + (latMax - lat) * scale
  ];
}}

function ringToPath(ring) {{
  return ring.map((pt, i) => {{
    const [x, y] = projectLonLat(pt[0], pt[1]);
    return (i === 0 ? 'M' : 'L') + x.toFixed(1) + ',' + y.toFixed(1);
  }}).join('') + 'Z';
}}

function colorForSite(st, metric) {{
  const v = st[metric];
  if (v === null || v === undefined) return '#B8C4CC';
  if (metric === 'arch') return ARCH_COLORS[v] || '#8899A2';
  if (metric === 'po4') return lerpColor(Math.min(1, Math.log10(v + 0.005) / 1.5 + 1.48), PAL_BAD);
  if (metric === 'no3') return lerpColor(Math.min(1, v / 10), PAL_BAD);
  if (metric === 'nh4') return lerpColor(Math.min(1, Math.log10(v + 0.005) / 1.8 + 1.25), PAL_BAD);
  if (metric === 'do') return lerpColor(Math.max(0, Math.min(1, (v - 60) / 45)), PAL_GOOD);
  if (metric === 'sc') return ['#1F7A5C','#74A98B','#C97A16','#C9562F','#B83B3B','#7B1D1D'][Math.min(5, Math.max(0, v))];
  if (metric === 'whpt') return lerpColor(Math.max(0, Math.min(1, (v - 3.5) / 3.8)), PAL_GOOD);
  if (metric === 'rmni') return lerpColor(Math.max(0, Math.min(1, (v - 3.5) / 5.2)), PAL_BAD);
  if (metric === 'hms') return lerpColor(Math.min(1, v / 3000), PAL_BAD);
  if (metric === 'rich') return lerpColor(Math.min(1, v / 80), PAL_BAD);
  return '#0F6E6E';
}}

function renderMap() {{
  const metric = $('#map-metric').value;
  const rbdFilter = $('#map-rbd').value;
  const W = 460, H = 540;
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}" style="max-height:520px;margin:0 auto;">`;
  // Context nations (Wales & Scotland)
  ['Scotland', 'Wales'].forEach(n => {{
    (COAST[n] || []).forEach(ring => {{
      s += `<path d="${{ringToPath(ring)}}" fill="#E7ECEA" stroke="#CBD4D0" stroke-width="0.9"/>`;
    }});
  }});
  // England mainland + Isle of Wight
  (COAST['England'] || []).forEach(ring => {{
    s += `<path d="${{ringToPath(ring)}}" fill="#FFFFFF" stroke="#9AA9A4" stroke-width="1.2"/>`;
  }});

  // Labels
  const labels = [['Northumbria', -1.8, 55.15], ['North West', -2.9, 54.1], ['Humber', -0.9, 53.55], ['Anglian', 0.65, 52.4], ['Severn', -2.35, 52.15], ['Thames', -0.7, 51.55], ['South West', -3.75, 50.65], ['South East', 0.2, 51.05]];
  labels.forEach(([txt, lo, la]) => {{
    const [x, y] = projectLonLat(lo, la);
    s += `<text x="${{x}}" y="${{y}}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#8A99A2" style="pointer-events:none;opacity:0.8;">${{txt}}</text>`;
  }});

  mapSites.forEach((st, idx) => {{
    const active = (rbdFilter === 'ALL' || st.rbd === rbdFilter);
    const [x, y] = projectLonLat(st.lon, st.lat);
    const hasVal = st[metric] !== null && st[metric] !== undefined;
    const fill = colorForSite(st, metric);
    const r = active ? (rbdFilter === 'ALL' ? 3.5 : 5.2) : 2.3;
    const op = active ? (hasVal ? 0.88 : 0.35) : 0.10;
    s += `<circle class="map-pt" data-idx="${{idx}}" cx="${{x.toFixed(1)}}" cy="${{y.toFixed(1)}}" r="${{r}}" fill="${{fill}}" fill-opacity="${{op}}" stroke="#FFFFFF" stroke-width="${{active ? 0.5 : 0}}" style="pointer-events:${{active ? 'auto' : 'none'}};cursor:pointer;"/>`;
  }});
  s += `</svg>`;
  $('#map-container').innerHTML = s;

  // Legend
  const legEl = $('#map-legend');
  if (metric === 'arch') {{
    legEl.innerHTML = Object.entries(ARCH_COLORS).map(([k,c]) => `<span class="leg-item"><i class="leg-dot" style="background:${{c}}"></i>${{esc(k)}}</span>`).join('');
  }} else if (metric === 'sc') {{
    legEl.innerHTML = ['0','1','2','3','4–5'].map((l,i) => `<span class="leg-item"><i class="leg-dot" style="background:${{['#1F7A5C','#74A98B','#C97A16','#C9562F','#B83B3B'][i]}}"></i>${{l}}</span>`).join('');
  }} else if (metric === 'do' || metric === 'whpt') {{
    legEl.innerHTML = `<span style="color:var(--bad);font-weight:600;">Low / Poor</span><span style="width:120px;height:8px;border-radius:4px;background:linear-gradient(90deg,#B83B3B,#D4842A,#489E7D,#0F6E6E);display:inline-block;"></span><span style="color:var(--primary);font-weight:600;">High / Good</span><span style="margin-left:auto;">Grey = not sampled</span>`;
  }} else {{
    legEl.innerHTML = `<span style="color:var(--good);font-weight:600;">Low pressure</span><span style="width:120px;height:8px;border-radius:4px;background:linear-gradient(90deg,#1F7A5C,#E6B950,#D16928,#B83B3B);display:inline-block;"></span><span style="color:var(--bad);font-weight:600;">Elevated</span><span style="margin-left:auto;">Grey = not sampled</span>`;
  }}

  $$('.map-pt').forEach(pt => {{
    const st = mapSites[+pt.dataset.idx];
    pt.addEventListener('mousemove', e => showTT(e, `${{st.id}} · ${{st.name}}`, [
      `${{st.rbd}} · ${{st.mc}}`,
      `PO₄: <strong>${{fmtSmart(st.po4)}}</strong> mg/L · NO₃: <strong>${{fmtSmart(st.no3)}}</strong> mg/L`,
      `WHPT ASPT: <strong>${{st.whpt ?? '—'}}</strong> · Stressors: <strong>${{st.sc ?? '—'}}</strong>`,
      st.arch ? `Archetype: ${{esc(st.arch)}}` : 'Click for full details',
    ]));
    pt.addEventListener('mouseleave', hideTT);
    pt.addEventListener('click', () => showSiteDrawer(st));
  }});
}}

function showSiteDrawer(st) {{
  $('#site-drawer').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;">
      <div><strong>${{esc(st.id)}}</strong> — ${{esc(st.name)}} <span class="badge badge-neutral">${{esc(st.p)}}</span></div>
      <div style="font-size:11.5px;color:var(--ink-muted);">${{esc(st.rbd)}} · ${{esc(st.mc)}} (${{st.lat}}, ${{st.lon}})</div>
    </div>
    <div class="site-drawer-grid">
      <div><div class="sd-k">Orthophosphate</div><div class="sd-v">${{fmtSmart(st.po4)}} mg/L</div></div>
      <div><div class="sd-k">Nitrate (as N)</div><div class="sd-v">${{fmtSmart(st.no3)}} mg/L</div></div>
      <div><div class="sd-k">Ammoniacal N</div><div class="sd-v">${{fmtSmart(st.nh4)}} mg/L</div></div>
      <div><div class="sd-k">Dissolved O₂</div><div class="sd-v">${{fmtSmart(st.do)}} %</div></div>
      <div><div class="sd-k">WHPT ASPT</div><div class="sd-v">${{st.whpt ?? '—'}}</div></div>
      <div><div class="sd-k">RMNI / HMS</div><div class="sd-v">${{st.rmni ?? '—'}} / ${{st.hms ?? '—'}}</div></div>
      <div><div class="sd-k">Cocktail Richness</div><div class="sd-v">${{st.rich ?? '—'}} cmpds</div></div>
      <div><div class="sd-k">Archetype</div><div class="sd-v" style="font-size:11.5px;">${{esc(st.arch || '—')}}</div></div>
    </div>
  `;
}}
$('#map-metric').addEventListener('change', renderMap);
$('#map-rbd').addEventListener('change', renderMap);

function renderRBDChart() {{
  const m = $('#rbd-metric').value;
  const rows = [...DATA.module3_spatial.rbd_summary].sort((a,b) => (b[m] ?? -1) - (a[m] ?? -1));
  const W = 540, rowH = 26, padL = 132, padR = 64, padT = 8, padB = 22;
  const H = padT + rows.length * rowH + padB;
  const plotW = W - padL - padR;
  const hiKey = m === 'po4_median' ? 'po4_q75' : (m === 'no3_median' ? 'no3_q75' : null);
  const loKey = m === 'po4_median' ? 'po4_q25' : (m === 'no3_median' ? 'no3_q25' : null);
  const maxV = Math.max(...rows.map(r => (hiKey ? (r[hiKey] || r[m] || 0) : (r[m] || 0)))) * 1.12 || 1;
  const isGood = m === 'whpt_aspt_median';

  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  rows.forEach((r, i) => {{
    const y = padT + i * rowH;
    const v = r[m] ?? 0;
    const bw = (v / maxV) * plotW;
    const col = r.low_n_flag ? '#9AA9B0' : (isGood ? '#0F6E6E' : '#B84A39');
    s += `<g class="rbd-bar" data-idx="${{i}}" style="cursor:pointer;">`;
    const lbl = r.rbd + (r.low_n_flag ? ' *' : '');
    s += `<text x="${{padL-8}}" y="${{y+15}}" text-anchor="end" font-size="11.5" fill="${{r.low_n_flag ? '#6C7D89' : '#14212B'}}">${{esc(lbl)}}</text>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{plotW}}" height="14" rx="3" fill="#F2F5F3"/>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{Math.max(bw, 2)}}" height="14" rx="3" fill="${{col}}" fill-opacity="${{r.low_n_flag ? 0.55 : 0.9}}"/>`;
    if (loKey && r[loKey] !== null && r[hiKey] !== null) {{
      const x1 = padL + (r[loKey] / maxV) * plotW;
      const x2 = padL + (r[hiKey] / maxV) * plotW;
      s += `<line x1="${{x1}}" y1="${{y+12}}" x2="${{x2}}" y2="${{y+12}}" stroke="#14212B" stroke-width="1.5"/>`;
      s += `<line x1="${{x2}}" y1="${{y+8}}" x2="${{x2}}" y2="${{y+16}}" stroke="#14212B" stroke-width="1.5"/>`;
    }}
    s += `<text x="${{padL + (hiKey && r[hiKey] ? Math.max(bw, (r[hiKey]/maxV)*plotW) : bw) + 6}}" y="${{y+16}}" font-size="11" font-weight="600" fill="#14212B">${{fmtSmart(v)}}${{m.includes('pct')?'%':''}}</text>`;
    s += `</g>`;
  }});
  s += `<text x="${{padL}}" y="${{H-5}}" font-size="10.5" fill="#6C7D89">* Dee RBD has n=3 sites (insufficient for reliable regional inference).</text>`;
  s += `</svg>`;
  $('#chart-rbd').innerHTML = s;
  $$('.rbd-bar').forEach(g => {{
    const r = rows[+g.dataset.idx];
    g.addEventListener('mousemove', e => showTT(e, `${{r.rbd}} RBD (n=${{r.n_wq_sites}} WQ sites)`, [
      `PO₄ median: ${{fmtSmart(r.po4_median)}} mg/L (${{r.po4_exceed_pct}}% exceed)`,
      `NO₃ median: ${{fmtSmart(r.no3_median)}} mg/L (${{r.no3_exceed_pct}}% exceed)`,
      `WHPT ASPT: ${{r.whpt_aspt_median ?? '—'}} · HMS: ${{r.hms_median ?? '—'}}`,
      `Himalayan balsam: ${{r.balsam_pct ?? '—'}}% of RHS sites`,
    ]));
    g.addEventListener('mouseleave', hideTT);
  }});

  const kwMap = {{ po4_median:'Orthophosphate', no3_median:'Nitrate', po4_exceed_pct:'Orthophosphate', no3_exceed_pct:'Nitrate', whpt_aspt_median:'WHPT ASPT', hms_median:'RHS Habitat Mod. Score' }};
  const kw = DATA.module3_spatial.kruskal_wallis.find(k => k.metric === kwMap[m]);
  $('#kw-stats').innerHTML = kw
    ? `<strong>Kruskal-Wallis (9 major RBDs, excl. Dee):</strong> H = ${{kw.H_stat}}, p ${{fmtPEq(kw.p_value)}}, ε² = <strong>${{kw.epsilon_sq}}</strong> (n = ${{kw.n_sites}} sites)`
    : `<strong>Note:</strong> Kruskal-Wallis test computed across the 9 major RBDs (excluding Dee n=3).`;
}}
$('#rbd-metric').addEventListener('change', renderRBDChart);

function renderGradTable() {{
  const rows = DATA.module3_spatial.geographic_gradients;
  $('#grad-table').innerHTML = `<table><thead><tr><th>Determinand</th><th class="num">East–West ρ (Lon)</th><th class="num">North–South ρ (Lat)</th></tr></thead><tbody>` +
    rows.map(g => `<tr><td>${{esc(g.metric)}}</td><td class="num" style="font-weight:600;color:${{g.rho_east_west>0?'var(--bad)':'var(--good)'}}">${{g.rho_east_west>0?'+':''}}${{g.rho_east_west.toFixed(3)}}</td><td class="num" style="color:var(--ink-muted)">${{g.rho_north_south>0?'+':''}}${{g.rho_north_south.toFixed(3)}}</td></tr>`).join('') +
    `</tbody></table>`;
}}

let mcSortCol = 'po4_median', mcSortAsc = false;
function renderManCatTable() {{
  const q = $('#mc-search').value.trim().toLowerCase();
  let rows = DATA.module3_spatial.mancat_summary.filter(r => !q || r.mancat.toLowerCase().includes(q) || r.rbd.toLowerCase().includes(q));
  rows.sort((a,b) => {{
    const av = a[mcSortCol], bv = b[mcSortCol];
    if (typeof av === 'string') return mcSortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    return mcSortAsc ? (av ?? -1e9) - (bv ?? -1e9) : (bv ?? -1e9) - (av ?? -1e9);
  }});
  $('#mc-table tbody').innerHTML = rows.slice(0, 40).map(r => `
    <tr>
      <td><strong>${{esc(r.mancat)}}</strong></td>
      <td>${{esc(r.rbd)}}</td>
      <td class="num">${{r.n_sites}}</td>
      <td class="num">${{fmtSmart(r.po4_median)}}</td>
      <td class="num">${{fmtSmart(r.no3_median)}}</td>
      <td class="num">${{fmtSmart(r.nh4_median)}}</td>
      <td class="num">${{fmtSmart(r.do_median)}}</td>
      <td class="num"><span class="badge ${{r.whpt_aspt>=6?'badge-good':(r.whpt_aspt>=5?'badge-mod':'badge-bad')}}">${{fmt(r.whpt_aspt,2)}}</span></td>
      <td class="num">${{r.hms_median !== null ? Math.round(r.hms_median) : '—'}}</td>
      <td class="num">${{fmt(r.stressor_mean,2)}}</td>
    </tr>
  `).join('');
}}
$$('#mc-table th[data-sort]').forEach(th => {{
  th.addEventListener('click', () => {{
    const col = th.dataset.sort;
    if (mcSortCol === col) mcSortAsc = !mcSortAsc; else {{ mcSortCol = col; mcSortAsc = (col === 'mancat' || col === 'rbd'); }}
    renderManCatTable();
  }});
}});
$('#mc-search').addEventListener('input', renderManCatTable);

// ---------- TAB 3: SEASONALITY & TRENDS ----------
const seasKeys = Object.keys(DATA.module4_temporal.monthly_regimes);
$('#seas-det').innerHTML = seasKeys.map(k => `<option value="${{k}}">${{esc(DATA.module4_temporal.monthly_regimes[k].label)}}</option>`).join('');
$('#p00-det').innerHTML = DATA.module4_temporal.panel00_longitudinal.map(r => `<option value="${{r.det_code}}">${{esc(r.label)}}</option>`).join('');
const MONTH_NAMES = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

function renderSeasonal() {{
  const code = $('#seas-det').value;
  const obj = DATA.module4_temporal.monthly_regimes[code];
  const m = obj.monthly;
  const W = 960, H = 260, padL = 56, padR = 24, padT = 18, padB = 34;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const valsAll = m.flatMap(d => [d.q25, d.q75]);
  const lo = Math.min(...valsAll) * 0.85, hi = Math.max(...valsAll) * 1.1;
  const xPos = i => padL + (i / 11) * plotW;
  const yPos = v => padT + plotH - ((v - lo) / (hi - lo || 1)) * plotH;

  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  for (let i = 0; i <= 4; i++) {{
    const gv = lo + (i/4)*(hi - lo);
    const y = yPos(gv);
    s += `<line x1="${{padL}}" y1="${{y}}" x2="${{W-padR}}" y2="${{y}}" stroke="#E6ECE8" stroke-dasharray="2,2"/>`;
    s += `<text x="${{padL-8}}" y="${{y+4}}" text-anchor="end" font-size="11" fill="#6C7D89">${{fmtSmart(gv)}}</text>`;
  }}
  // Shaded IQR ribbon
  const top = m.map((d,i) => `${{xPos(i)}},${{yPos(d.q75)}}`).join(' ');
  const bot = [...m].reverse().map((d,i) => `${{xPos(11-i)}},${{yPos(d.q25)}}`).join(' ');
  s += `<polygon points="${{top}} ${{bot}}" fill="#0F6E6E" fill-opacity="0.14"/>`;
  // Median line
  s += `<polyline points="${{m.map((d,i)=>`${{xPos(i)}},${{yPos(d.median)}}`).join(' ')}}" fill="none" stroke="#0F6E6E" stroke-width="2.5"/>`;
  m.forEach((d, i) => {{
    s += `<circle class="s-pt" data-i="${{i}}" cx="${{xPos(i)}}" cy="${{yPos(d.median)}}" r="4.5" fill="#0F6E6E" stroke="#FFFFFF" stroke-width="1.5" style="cursor:pointer;"/>`;
    s += `<text x="${{xPos(i)}}" y="${{H-10}}" text-anchor="middle" font-size="11.5" fill="#50616E">${{MONTH_NAMES[i]}}</text>`;
  }});
  s += `<text x="${{padL}}" y="12" font-size="11" fill="#6C7D89">${{esc(obj.unit)}} — bold line = median, shaded band = Q25–Q75</text>`;
  s += `</svg>`;
  $('#chart-seasonal').innerHTML = s;
  $$('.s-pt').forEach(pt => {{
    const d = m[+pt.dataset.i];
    pt.addEventListener('mousemove', e => showTT(e, `${{MONTH_NAMES[d.month-1]}} — ${{obj.label}}`, [
      `Median: <strong>${{fmtSmart(d.median)}} ${{esc(obj.unit)}}</strong>`,
      `IQR (Q25–Q75): ${{fmtSmart(d.q25)}} – ${{fmtSmart(d.q75)}}`,
      `Samples: n = ${{d.n.toLocaleString('en-GB')}}`,
    ]));
    pt.addEventListener('mouseleave', hideTT);
  }});

  const sr = DATA.module4_temporal.seasonal_regimes[code].seasonal;
  $('#season-cards').innerHTML = sr.map(x => `
    <div style="background:var(--surface-subtle);border:1px solid var(--border);border-radius:6px;padding:10px 12px;">
      <div style="font-size:11px;font-weight:600;color:var(--ink-soft);text-transform:uppercase;">${{esc(x.season)}}</div>
      <div style="font-size:20px;font-weight:700;color:var(--ink);font-variant-numeric:tabular-nums;">${{fmtSmart(x.median)}} <span style="font-size:12px;font-weight:400;color:var(--ink-muted);">${{esc(obj.unit)}}</span></div>
      <div style="font-size:11px;color:var(--ink-muted);">IQR: ${{fmtSmart(x.q25)}}–${{fmtSmart(x.q75)}} · n=${{x.n.toLocaleString('en-GB')}}</div>
    </div>
  `).join('');
}}
$('#seas-det').addEventListener('change', renderSeasonal);

function renderPanel00() {{
  const code = $('#p00-det').value;
  const r = DATA.module4_temporal.panel00_longitudinal.find(x => x.det_code === code);
  const yrs = ['2021','2022','2023','2024'];
  const allVals = yrs.flatMap(y => [r.panel00_medians[y], r.panel00_jja_medians[y], r.all_sites_medians[y]]).filter(v => v !== null);
  const lo = Math.min(...allVals) * 0.85, hi = Math.max(...allVals) * 1.12;
  const W = 560, H = 250, padL = 54, padR = 24, padT = 26, padB = 34;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const xPos = i => padL + (i / 3) * plotW;
  const yPos = v => padT + plotH - ((v - lo) / (hi - lo || 1)) * plotH;

  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  for (let i = 0; i <= 4; i++) {{
    const gv = lo + (i/4)*(hi - lo);
    s += `<line x1="${{padL}}" y1="${{yPos(gv)}}" x2="${{W-padR}}" y2="${{yPos(gv)}}" stroke="#E6ECE8" stroke-dasharray="2,2"/>`;
    s += `<text x="${{padL-8}}" y="${{yPos(gv)+4}}" text-anchor="end" font-size="10.5" fill="#6C7D89">${{fmtSmart(gv)}}</text>`;
  }}
  // Highlight 2022 drought band
  const x22 = xPos(1);
  s += `<rect x="${{x22-24}}" y="${{padT}}" width="48" height="${{plotH}}" fill="#FBF2E3" opacity="0.75"/>`;
  s += `<text x="${{x22}}" y="${{padT+12}}" text-anchor="middle" font-size="9.5" fill="#8A530B" font-weight="600">2022 drought</text>`;

  const series = [
    {{ name:'Panel_00 Annual (paired)', vals:yrs.map(y=>r.panel00_medians[y]), col:'#0F6E6E', dash:'', labelMode:'auto' }},
    {{ name:'Panel_00 Summer (JJA)', vals:yrs.map(y=>r.panel00_jja_medians[y]), col:'#B83B3B', dash:'', labelMode:'above' }},
    {{ name:'All Sites (unpaired mix)', vals:yrs.map(y=>r.all_sites_medians[y]), col:'#8899A2', dash:'5,4', labelMode:'none' }},
  ];
  const jjaVals = yrs.map(y => r.panel00_jja_medians[y]);
  series.forEach(sr => {{
    s += `<polyline points="${{sr.vals.map((v,i)=>`${{xPos(i)}},${{yPos(v)}}`).join(' ')}}" fill="none" stroke="${{sr.col}}" stroke-width="2.3" stroke-dasharray="${{sr.dash}}"/>`;
    sr.vals.forEach((v,i) => {{
      s += `<circle class="p00-pt" data-sr="${{esc(sr.name)}}" data-yr="${{yrs[i]}}" data-val="${{fmtSmart(v)}}" cx="${{xPos(i)}}" cy="${{yPos(v)}}" r="4" fill="${{sr.col}}" stroke="#fff" stroke-width="1.4" style="cursor:pointer;"/>`;
      if (sr.labelMode === 'above') {{
        const nearAnn = Math.abs(yPos(v) - yPos(series[0].vals[i])) < 20 && v < series[0].vals[i];
        const dy = nearAnn ? 16 : -9;
        s += `<text x="${{xPos(i)}}" y="${{yPos(v)+dy}}" text-anchor="middle" font-size="10" font-weight="600" fill="${{sr.col}}">${{fmtSmart(v)}}</text>`;
      }} else if (sr.labelMode === 'auto') {{
        const nearJja = Math.abs(yPos(v) - yPos(jjaVals[i])) < 22 && v <= jjaVals[i];
        const dy = nearJja ? 16 : -9;
        s += `<text x="${{xPos(i)}}" y="${{yPos(v)+dy}}" text-anchor="middle" font-size="10" font-weight="600" fill="${{sr.col}}">${{fmtSmart(v)}}</text>`;
      }}
    }});
  }});
  yrs.forEach((y,i) => s += `<text x="${{xPos(i)}}" y="${{H-10}}" text-anchor="middle" font-size="12" font-weight="600" fill="#50616E">${{y}}</text>`);
  // Legend
  let lx = padL;
  series.forEach(sr => {{
    s += `<line x1="${{lx}}" y1="12" x2="${{lx+16}}" y2="12" stroke="${{sr.col}}" stroke-width="2.5" stroke-dasharray="${{sr.dash}}"/>`;
    s += `<text x="${{lx+20}}" y="15" font-size="10.5" fill="#50616E">${{sr.name}}</text>`;
    lx += 168;
  }});
  s += `</svg>`;
  $('#chart-panel00').innerHTML = s;
  $$('.p00-pt', $('#chart-panel00')).forEach(el => {{
    el.addEventListener('mousemove', e => showTT(e, `${{el.dataset.sr}} · ${{el.dataset.yr}}`, [
      `${{esc(r.label)}}: <strong>${{el.dataset.val}} ${{esc(r.unit)}}</strong>`,
    ]));
    el.addEventListener('mouseleave', hideTT);
  }});
  $('#p00-stats').innerHTML = `<strong>Friedman Test (n=${{r.n_paired_sites}} paired Panel_00 sites):</strong> χ² = ${{r.friedman_chi2}}, p ${{fmtPEq(r.friedman_p)}} · Sites increasing: <strong>${{r.pct_sites_increasing}}%</strong> · Median Theil-Sen slope: <span class="mono">${{r.median_theil_sen_slope_per_yr > 0 ? '+' : ''}}${{r.median_theil_sen_slope_per_yr}}/yr</span>`;
}}
$('#p00-det').addEventListener('change', renderPanel00);

function renderPanel00Table() {{
  const rows = DATA.module4_temporal.panel00_longitudinal;
  $('#p00-table').innerHTML = `<table><thead><tr><th>Determinand</th><th class="num">2021</th><th class="num">2022</th><th class="num">2023</th><th class="num">2024</th><th class="num">χ²</th><th class="num">p</th><th class="num">% Inc.</th></tr></thead><tbody>` +
    rows.map(r => `<tr>
      <td><strong>${{esc(r.label.replace(' (as P)','').replace(' (as N)',''))}}</strong></td>
      <td class="num">${{fmtSmart(r.panel00_medians['2021'])}}</td>
      <td class="num">${{fmtSmart(r.panel00_medians['2022'])}}</td>
      <td class="num">${{fmtSmart(r.panel00_medians['2023'])}}</td>
      <td class="num">${{fmtSmart(r.panel00_medians['2024'])}}</td>
      <td class="num">${{r.friedman_chi2}}</td>
      <td class="num"><span class="badge ${{r.friedman_p<0.05?'badge-mod':'badge-neutral'}}">${{fmtP(r.friedman_p)}}</span></td>
      <td class="num">${{r.pct_sites_increasing}}%</td>
    </tr>`).join('') + `</tbody></table>`;
}}

// ---------- TAB 4: METALS & EMERGING CHEMICALS ----------
function renderContaminants() {{
  // BLM EQS exceedance bars
  const blm = DATA.module5_contaminants.blm_eqs_exceedance;
  const W = 500, rowH = 34, padL = 138, padR = 70, padT = 8, padB = 18;
  const H = padT + blm.length * rowH + padB;
  const plotW = W - padL - padR;
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  blm.forEach((b, i) => {{
    const y = padT + i * rowH;
    const bw = Math.max(2, (b.pct_mid / 6) * plotW);
    s += `<text x="${{padL-8}}" y="${{y+18}}" text-anchor="end" font-size="11.5" fill="#14212B">${{esc(b.label.split(' > ')[0])}}</text>`;
    s += `<rect x="${{padL}}" y="${{y+7}}" width="${{plotW}}" height="16" rx="3" fill="#F2F5F3"/>`;
    s += `<rect x="${{padL}}" y="${{y+7}}" width="${{bw}}" height="16" rx="3" fill="${{b.pct_mid > 2 ? '#C97A16' : '#1F7A5C'}}"/>`;
    s += `<text x="${{padL+bw+8}}" y="${{y+19}}" font-size="11.5" font-weight="600" fill="#14212B">${{b.pct_mid.toFixed(1)}}% <tspan font-weight="400" fill="#6C7D89">(EQS ${{b.eqs_value}} µg/L)</tspan></text>`;
  }});
  s += `</svg>`;
  $('#chart-blm').innerHTML = s;

  // Bioavailability table
  const bv = DATA.module5_contaminants.metal_bioavailability;
  $('#bioavail-table').innerHTML = `<table><thead><tr><th>Metal</th><th class="num">n</th><th class="num">Diss. (µg/L)</th><th class="num">BLM (µg/L)</th><th class="num">Bioav. %</th><th class="num">ρ (DOC)</th><th class="num">ρ (Alk)</th></tr></thead><tbody>` +
    bv.map(r => `<tr>
      <td><strong>${{esc(r.metal)}}</strong></td>
      <td class="num">${{r.n_sites}}</td>
      <td class="num">${{fmtSmart(r.diss_median_ug_l)}}</td>
      <td class="num">${{fmtSmart(r.blm_median_ug_l)}}</td>
      <td class="num"><span class="badge badge-info">${{(r.median_bioavail_ratio*100).toFixed(1)}}%</span></td>
      <td class="num" style="font-weight:600;color:var(--primary-dark)">${{r.rho_ratio_vs_doc.toFixed(3)}}</td>
      <td class="num">${{r.rho_ratio_vs_alk>0?'+':''}}${{r.rho_ratio_vs_alk.toFixed(3)}}</td>
    </tr>`).join('') + `</tbody></table>`;

  // Category filter dropdown
  const cats = DATA.module5_contaminants.category_breakdown;
  $('#chem-cat-filter').innerHTML = `<option value="ALL">All classes</option>` + cats.map(c => `<option value="${{esc(c.category)}}">${{esc(c.category)}}</option>`).join('');

  // Chemical categories bar
  const cw = 480, crowH = 26, cpadL = 195, cpadR = 54;
  const ch = 12 + cats.length * crowH + 10;
  const cplotW = cw - cpadL - cpadR;
  const maxD = Math.max(...cats.map(c => c.n_detections));
  let cs = `<svg viewBox="0 0 ${{cw}} ${{ch}}">`;
  cats.forEach((c, i) => {{
    const y = 8 + i * crowH;
    const bw = (c.n_detections / maxD) * cplotW;
    cs += `<text x="${{cpadL-8}}" y="${{y+15}}" text-anchor="end" font-size="11" fill="#14212B">${{esc(c.category)}}</text>`;
    cs += `<rect x="${{cpadL}}" y="${{y+5}}" width="${{cplotW}}" height="14" rx="3" fill="#F2F5F3"/>`;
    cs += `<rect x="${{cpadL}}" y="${{y+5}}" width="${{bw}}" height="14" rx="3" fill="${{CAT_COLORS[c.category] || '#4A6074'}}"/>`;
    cs += `<text x="${{cpadL+bw+6}}" y="${{y+16}}" font-size="11" font-weight="600" fill="#14212B">${{c.pct_of_detections.toFixed(1)}}%</text>`;
  }});
  cs += `</svg>`;
  $('#chart-chem-cats').innerHTML = cs;

  // Cocktail richness histogram
  const hist = DATA.module5_contaminants.cocktail_richness.histogram;
  const hw = 460, hh = 155, hpL = 36, hpR = 14, hpT = 14, hpB = 28;
  const hpW = hw - hpL - hpR, hpH = hh - hpT - hpB;
  const maxH = Math.max(...hist.map(x => x.count)) * 1.15;
  const bw = hpW / hist.length * 0.64;
  let hs = `<svg viewBox="0 0 ${{hw}} ${{hh}}">`;
  hist.forEach((d, i) => {{
    const cx = hpL + (i + 0.5) * (hpW / hist.length);
    const bh = (d.count / maxH) * hpH;
    hs += `<rect x="${{cx-bw/2}}" y="${{hpT+hpH-bh}}" width="${{bw}}" height="${{bh}}" rx="3" fill="#0F6E6E" fill-opacity="${{0.45 + 0.1*i}}"/>`;
    hs += `<text x="${{cx}}" y="${{hpT+hpH-bh-4}}" text-anchor="middle" font-size="10.5" font-weight="650" fill="#14212B">${{d.count}}</text>`;
    hs += `<text x="${{cx}}" y="${{hh-10}}" text-anchor="middle" font-size="10.5" fill="#50616E">${{esc(d.bin)}}</text>`;
  }});
  hs += `</svg>`;
  $('#chart-cocktail-hist').innerHTML = hs;

  // Correlation badges
  $('#cocktail-corr-badges').innerHTML = DATA.module5_contaminants.cocktail_richness.correlations.map(c =>
    `<span class="badge ${{Math.abs(c.rho)>0.4?'badge-info':'badge-neutral'}}">${{esc(c.metric.split(' ')[0])}} ρ=${{c.rho>0?'+':''}}${{c.rho.toFixed(2)}}</span>`
  ).join('');

  // Scatter plot: richness vs PO4 (log10 y)
  const pts = DATA.module5_contaminants.cocktail_richness.scatter_sites;
  const sw = 1000, sh = 290, spL = 58, spR = 24, spT = 16, spB = 40;
  const spW = sw - spL - spR, spH = sh - spT - spB;
  const xMax = 160;
  const logMin = Math.log10(0.002), logMax = Math.log10(1.2);
  const xp = v => spL + (v / xMax) * spW;
  const yp = v => spT + spH - ((Math.log10(Math.max(0.002, v)) - logMin) / (logMax - logMin)) * spH;
  let ss = `<svg viewBox="0 0 ${{sw}} ${{sh}}">`;
  [0.005, 0.01, 0.05, 0.1, 0.5, 1.0].forEach(g => {{
    ss += `<line x1="${{spL}}" y1="${{yp(g)}}" x2="${{sw-spR}}" y2="${{yp(g)}}" stroke="#E6ECE8" stroke-dasharray="${{g===0.1?'4,3':'2,2'}}"/>`;
    ss += `<text x="${{spL-8}}" y="${{yp(g)+4}}" text-anchor="end" font-size="10.5" fill="#6C7D89">${{g}}</text>`;
  }});
  [0, 30, 60, 90, 120, 150].forEach(g => {{
    ss += `<text x="${{xp(g)}}" y="${{sh-20}}" text-anchor="middle" font-size="10.5" fill="#6C7D89">${{g}}</text>`;
  }});
  ss += `<text x="${{spL + spW/2}}" y="${{sh-4}}" text-anchor="middle" font-size="11.5" fill="#50616E">Unique organic compounds detected per site (GC-MS screen)</text>`;
  ss += `<text x="14" y="${{spT+spH/2}}" transform="rotate(-90,14,${{spT+spH/2}})" text-anchor="middle" font-size="11.5" fill="#50616E">Median PO₄ (mg/L, log scale)</text>`;
  pts.forEach((p, idx) => {{
    const fill = p.whpt === null ? '#9AA9B0' : lerpColor(Math.max(0, Math.min(1, (p.whpt - 3.5) / 3.8)), PAL_GOOD);
    ss += `<circle class="ck-pt" data-i="${{idx}}" cx="${{xp(p.richness).toFixed(1)}}" cy="${{yp(p.po4).toFixed(1)}}" r="4.6" fill="${{fill}}" fill-opacity="0.82" stroke="#fff" stroke-width="0.6" style="cursor:pointer;"/>`;
  }});
  ss += `</svg>`;
  $('#chart-cocktail-scatter').innerHTML = ss;
  $$('.ck-pt').forEach(el => {{
    const p = pts[+el.dataset.i];
    el.addEventListener('mousemove', e => showTT(e, `${{p.id}} · ${{p.rbd}}`, [
      `Unique compounds: <strong>${{p.richness}}</strong>`,
      `Median PO₄: <strong>${{fmtSmart(p.po4)}}</strong> mg/L`,
      `Caffeine median: ${{p.caffeine !== null ? fmtSmart(p.caffeine)+' µg/L' : 'Not detected'}}`,
      `WHPT ASPT: <strong>${{p.whpt ?? '—'}}</strong>`,
    ]));
    el.addEventListener('mouseleave', hideTT);
  }});

  renderTopCompounds();
}}

function renderTopCompounds() {{
  const cat = $('#chem-cat-filter').value;
  let items = DATA.module5_contaminants.top_25_compounds.filter(c => cat === 'ALL' || c.category === cat).slice(0, 16);
  const W = 600, rowH = 24, padL = 228, padR = 64, padT = 8, padB = 18;
  const H = padT + items.length * rowH + padB;
  const plotW = W - padL - padR;
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  items.forEach((c, i) => {{
    const y = padT + i * rowH;
    const bw = (c.pct_screened_sites / 100) * plotW;
    const shortName = c.compound.length > 34 ? c.compound.slice(0,32)+'…' : c.compound;
    s += `<g class="tc-bar" data-i="${{i}}" style="cursor:pointer;">`;
    s += `<text x="${{padL-8}}" y="${{y+15}}" text-anchor="end" font-size="11" fill="#14212B">${{esc(shortName)}}</text>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{plotW}}" height="13" rx="3" fill="#F2F5F3"/>`;
    s += `<rect x="${{padL}}" y="${{y+5}}" width="${{bw}}" height="13" rx="3" fill="${{CAT_COLORS[c.category] || '#4A6074'}}"/>`;
    s += `<text x="${{padL+bw+6}}" y="${{y+15}}" font-size="11" font-weight="600" fill="#14212B">${{c.pct_screened_sites.toFixed(1)}}%</text>`;
    s += `</g>`;
  }});
  s += `</svg>`;
  $('#chart-top-compounds').innerHTML = s;
  $$('.tc-bar').forEach(el => {{
    const c = items[+el.dataset.i];
    el.addEventListener('mousemove', e => showTT(e, c.compound, [
      `Class: ${{esc(c.category)}} (${{c.method}})`,
      `Site freq.: <strong>${{c.pct_screened_sites.toFixed(1)}}%</strong> (${{c.n_sites}} sites)`,
      `Median detected: <strong>${{fmtSmart(c.median_ug_l)}} µg/L</strong> (P90: ${{fmtSmart(c.p90_ug_l)}})`,
      c.in_target_db ? 'Matched in Target Database' : 'Non-target / library match',
    ]));
    el.addEventListener('mouseleave', hideTT);
  }});
}}
$('#chem-cat-filter').addEventListener('change', renderTopCompounds);

// ---------- TAB 5: ARCHETYPES & ECOLOGY ----------
function renderEcology() {{
  // PCA biplot
  const typ = DATA.module6_typology;
  const W = 560, H = 370, padL = 46, padR = 20, padT = 18, padB = 38;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const xMin = -5.2, xMax = 6.2, yMin = -4.2, yMax = 5.0;
  const xp = v => padL + ((v - xMin) / (xMax - xMin)) * plotW;
  const yp = v => padT + plotH - ((v - yMin) / (yMax - yMin)) * plotH;
  let s = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  s += `<line x1="${{xp(0)}}" y1="${{padT}}" x2="${{xp(0)}}" y2="${{H-padB}}" stroke="#DCE2DE"/>`;
  s += `<line x1="${{padL}}" y1="${{yp(0)}}" x2="${{W-padR}}" y2="${{yp(0)}}" stroke="#DCE2DE"/>`;
  typ.pca_points.forEach((p, idx) => {{
    s += `<circle class="pca-pt" data-i="${{idx}}" cx="${{xp(p.pc1).toFixed(1)}}" cy="${{yp(p.pc2).toFixed(1)}}" r="3.1" fill="${{ARCH_COLORS[p.arch] || '#8899A2'}}" fill-opacity="0.58" style="cursor:pointer;"/>`;
  }});
  // Loading vectors scaled up for visibility with collision-free label offsets
  const vScale = 6.2;
  const lblOff = {{
    'Alkalinity': [6, 3, 'start'],
    'Nitrate': [-6, 15, 'end'],
    'Conductivity': [6, -2, 'start'],
    'Water Temp': [5, 11, 'start'],
    'Chloride': [6, 2, 'start'],
    'Orthophosphate': [6, -4, 'start'],
    'Ammoniacal N': [6, -2, 'start'],
    'DOC': [0, -7, 'middle'],
    'pH': [6, 5, 'start'],
    'DO (% sat)': [-6, 5, 'end'],
  }};
  typ.loadings.forEach(l => {{
    const x2 = xp(l.pc1 * vScale), y2 = yp(l.pc2 * vScale);
    const [dx, dy, anch] = lblOff[l.feature] || [l.pc1>=0?4:-4, l.pc2>=0?-3:10, l.pc1>=0?'start':'end'];
    s += `<line x1="${{xp(0)}}" y1="${{yp(0)}}" x2="${{x2}}" y2="${{y2}}" stroke="#14212B" stroke-width="1.3" opacity="0.8"/>`;
    s += `<text x="${{x2 + dx}}" y="${{y2 + dy}}" text-anchor="${{anch}}" font-size="10" font-weight="650" fill="#14212B">${{esc(l.feature)}}</text>`;
  }});
  s += `<text x="${{padL+plotW/2}}" y="${{H-8}}" text-anchor="middle" font-size="11.5" fill="#50616E">PC1 (${{typ.explained_variance_pct[0]}}% variance) — Ionic / Nutrient Enrichment</text>`;
  s += `<text x="14" y="${{padT+plotH/2}}" transform="rotate(-90,14,${{padT+plotH/2}})" text-anchor="middle" font-size="11.5" fill="#50616E">PC2 (${{typ.explained_variance_pct[1]}}%) — DOC / Low-O₂ vs pH</text>`;
  s += `</svg>`;
  $('#chart-pca').innerHTML = s;
  $$('.pca-pt').forEach(el => {{
    const p = typ.pca_points[+el.dataset.i];
    el.addEventListener('mousemove', e => showTT(e, `${{p.id}} · ${{p.rbd}}`, [
      `Archetype: <strong>${{esc(p.arch)}}</strong>`,
      `PO₄: ${{fmtSmart(p.po4)}} · NO₃: ${{fmtSmart(p.no3)}} · WHPT: ${{p.whpt ?? '—'}}`,
    ]));
    el.addEventListener('mouseleave', hideTT);
  }});

  $('#arch-cards').innerHTML = typ.archetypes.map(a => `
    <div class="arch-card">
      <div class="arch-head"><i class="arch-swatch" style="background:${{ARCH_COLORS[a.archetype]}}"></i>${{esc(a.archetype)}}</div>
      <div style="font-size:11.5px;color:var(--ink-soft);margin-bottom:6px;">${{a.n_sites}} sites (${{a.pct_sites}}%) · Top RBD: ${{esc(Object.keys(a.top_rbds)[0])}}</div>
      <div class="arch-metrics">
        <span>PO₄: <strong>${{fmtSmart(a.po4_median)}}</strong></span>
        <span>NO₃: <strong>${{fmtSmart(a.no3_median)}}</strong></span>
        <span>Alk: <strong>${{Math.round(a.alk_median)}}</strong></span>
        <span>DOC: <strong>${{fmtSmart(a.doc_median)}}</strong></span>
        <span>WHPT: <strong>${{a.whpt_aspt_median}}</strong></span>
        <span>HMS: <strong>${{Math.round(a.hms_median)}}</strong></span>
      </div>
    </div>
  `).join('');
  $('#sil-summary').textContent = typ.silhouette_evaluation.map(x => `k=${{x.k}}:${{x.silhouette}}`).join('  ');

  // Spearman Heatmap
  const eco = DATA.module7_ecosystem;
  const pLabs = eco.pressure_labels, bLabs = eco.bio_labels;
  const cellMap = {{}};
  eco.spearman_matrix.forEach(c => cellMap[c.pressure+'||'+c.bio] = c);
  const hw = 920, cw = 88, ch = 26, hpL = 152, hpT = 82;
  const hh = hpT + pLabs.length * ch + 14;
  let hs = `<svg viewBox="0 0 ${{hw}} ${{hh}}" style="min-width:740px;">`;
  bLabs.forEach((b, j) => {{
    const cx = hpL + j*cw + cw/2;
    hs += `<text x="${{cx}}" y="${{hpT-10}}" transform="rotate(-28,${{cx}},${{hpT-10}})" text-anchor="start" font-size="11" font-weight="600" fill="#14212B">${{esc(b)}}</text>`;
  }});
  pLabs.forEach((p, i) => {{
    const y = hpT + i*ch;
    hs += `<text x="${{hpL-10}}" y="${{y+17}}" text-anchor="end" font-size="11.5" fill="#14212B">${{esc(p)}}</text>`;
    bLabs.forEach((b, j) => {{
      const c = cellMap[p+'||'+b];
      if (!c) return;
      const t = (c.rho + 0.8) / 1.6;
      const bg = lerpColor(t, PAL_DIV);
      const dark = Math.abs(c.rho) > 0.42;
      const stars = c.sig_strong ? '••' : (c.sig ? '•' : '');
      hs += `<g class="hm-cell" data-p="${{esc(p)}}" data-b="${{esc(b)}}" style="cursor:pointer;">`;
      hs += `<rect x="${{hpL+j*cw+2}}" y="${{y+2}}" width="${{cw-4}}" height="${{ch-4}}" rx="3" fill="${{bg}}"/>`;
      hs += `<text x="${{hpL+j*cw+cw/2}}" y="${{y+17}}" text-anchor="middle" font-size="11" font-weight="600" fill="${{dark?'#FFFFFF':'#14212B'}}">${{c.rho>0?'+':''}}${{c.rho.toFixed(2)}}${{stars}}</text>`;
      hs += `</g>`;
    }});
  }});
  hs += `</svg>`;
  $('#chart-heatmap').innerHTML = hs;
  $$('.hm-cell').forEach(el => {{
    const c = cellMap[el.dataset.p+'||'+el.dataset.b];
    el.addEventListener('mousemove', e => showTT(e, `${{c.pressure}} × ${{c.bio}}`, [
      `Spearman ρ = <strong>${{c.rho>0?'+':''}}${{c.rho.toFixed(3)}}</strong>`,
      `FDR q-value: ${{fmtP(c.q_fdr)}} · n = ${{c.n}} sites`,
    ]));
    el.addEventListener('mouseleave', hideTT);
  }});

  // Land Use Table
  $('#landuse-table').innerHTML = `<table><thead><tr><th>Primary Bankside Land Use</th><th class="num">Sites</th><th class="num">PO₄</th><th class="num">NO₃</th><th class="num">WHPT</th><th class="num">HMS</th></tr></thead><tbody>` +
    eco.land_use.map(l => `<tr>
      <td><strong>${{esc(l.land_use)}}</strong></td>
      <td class="num">${{l.n_sites}}</td>
      <td class="num">${{fmtSmart(l.po4_median)}}</td>
      <td class="num">${{fmtSmart(l.no3_median)}}</td>
      <td class="num"><span class="badge ${{l.whpt_aspt_median>=6?'badge-good':(l.whpt_aspt_median>=5?'badge-mod':'badge-bad')}}">${{l.whpt_aspt_median.toFixed(2)}}</span></td>
      <td class="num">${{Math.round(l.hms_median)}}</td>
    </tr>`).join('') + `</tbody></table>`;

  // Invasives chart by RBD
  const inv = eco.invasive_species.by_rbd.filter(x => x.n_rhs_sites >= 10);
  const iw = 500, irowH = 22, ipL = 112, ipR = 46;
  const ih = 20 + inv.length * irowH + 14;
  const ipW = iw - ipL - ipR;
  let isvg = `<svg viewBox="0 0 ${{iw}} ${{ih}}">`;
  isvg += `<text x="${{ipL}}" y="12" font-size="10.5" fill="#50616E">■ Himalayan balsam   ■ Japanese knotweed</text>`;
  inv.forEach((r, i) => {{
    const y = 20 + i * irowH;
    const bw1 = (r.balsam_pct / 60) * ipW;
    const bw2 = (r.knotweed_pct / 60) * ipW;
    isvg += `<text x="${{ipL-8}}" y="${{y+13}}" text-anchor="end" font-size="11" fill="#14212B">${{esc(r.rbd)}}</text>`;
    isvg += `<rect x="${{ipL}}" y="${{y+3}}" width="${{ipW}}" height="7" rx="2" fill="#F2F5F3"/>`;
    isvg += `<rect x="${{ipL}}" y="${{y+3}}" width="${{bw1}}" height="7" rx="2" fill="#0F6E6E"/>`;
    isvg += `<rect x="${{ipL}}" y="${{y+12}}" width="${{bw2}}" height="5" rx="2" fill="#B83B3B"/>`;
    isvg += `<text x="${{ipL+bw1+5}}" y="${{y+10}}" font-size="10" font-weight="600" fill="#14212B">${{r.balsam_pct.toFixed(0)}}%</text>`;
  }});
  isvg += `</svg>`;
  $('#chart-invasives').innerHTML = isvg;

  renderModel('whpt_aspt');
}}

function renderModel(key) {{
  const m = DATA.module7_ecosystem.models[key];
  const blocks = Object.entries(m.blocks);
  const bw = 520, bh = 118, bpL = 160, bpR = 54;
  let s = `<svg viewBox="0 0 ${{bw}} ${{bh}}">`;
  blocks.forEach(([bname, bv], i) => {{
    const y = 12 + i * 34;
    const plotW = bw - bpL - bpR;
    const wRf = bv.rf_r2 * plotW, wRg = bv.ridge_r2 * plotW;
    s += `<text x="${{bpL-10}}" y="${{y+16}}" text-anchor="end" font-size="11.5" font-weight="600" fill="#14212B">${{esc(bname)}}</text>`;
    s += `<rect x="${{bpL}}" y="${{y+2}}" width="${{plotW}}" height="11" rx="2" fill="#F2F5F3"/>`;
    s += `<rect x="${{bpL}}" y="${{y+2}}" width="${{wRf}}" height="11" rx="2" fill="#0F6E6E"/>`;
    s += `<text x="${{bpL+wRf+6}}" y="${{y+11}}" font-size="10.5" font-weight="650" fill="#0F6E6E">RF ${{bv.rf_r2.toFixed(3)}}</text>`;
    s += `<rect x="${{bpL}}" y="${{y+16}}" width="${{wRg}}" height="8" rx="2" fill="#7FA8A8"/>`;
    s += `<text x="${{bpL+wRg+6}}" y="${{y+23}}" font-size="9.5" fill="#50616E">Ridge ${{bv.ridge_r2.toFixed(3)}}</text>`;
  }});
  s += `</svg>`;
  $('#chart-model-r2').innerHTML = s;

  const imps = m.permutation_importance.slice(0, 8);
  const maxI = Math.max(...imps.map(x => x.importance));
  const iw = 520, irowH = 22, ipL = 158, ipR = 54;
  const ih = 8 + imps.length * irowH + 6;
  let is = `<svg viewBox="0 0 ${{iw}} ${{ih}}">`;
  imps.forEach((f, i) => {{
    const y = 6 + i * irowH;
    const w = Math.max(2, (f.importance / maxI) * (iw - ipL - ipR));
    const col = f.block === 'Chemistry' ? '#0F6E6E' : '#C97A16';
    is += `<text x="${{ipL-8}}" y="${{y+14}}" text-anchor="end" font-size="11" fill="#14212B">${{esc(f.feature)}}</text>`;
    is += `<rect x="${{ipL}}" y="${{y+4}}" width="${{w}}" height="13" rx="3" fill="${{col}}"/>`;
    is += `<text x="${{ipL+w+6}}" y="${{y+14}}" font-size="10.5" font-weight="600" fill="#14212B">${{f.importance.toFixed(3)}}</text>`;
  }});
  is += `</svg>`;
  $('#chart-model-imp').innerHTML = is;
}}
$$('#model-toggle .seg-btn').forEach(b => {{
  b.addEventListener('click', () => {{
    $$('#model-toggle .seg-btn').forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    renderModel(b.dataset.model);
  }});
}});

// ---------- TAB 6: DETERMINAND TABLE & QA ----------
let detSortCol = 'n_samples', detSortAsc = false;
function renderDetTable() {{
  const grp = $('#det-group-filter').value;
  const q = $('#det-search').value.trim().toLowerCase();
  let rows = DATA.module2_national_baseline.determinands.filter(d =>
    (grp === 'ALL' || d.group === grp) &&
    (!q || d.label.toLowerCase().includes(q) || d.det_code.includes(q))
  );
  rows.sort((a,b) => {{
    const av = a[detSortCol], bv = b[detSortCol];
    if (typeof av === 'string') return detSortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    return detSortAsc ? (av ?? -1e9) - (bv ?? -1e9) : (bv ?? -1e9) - (av ?? -1e9);
  }});
  $('#det-table tbody').innerHTML = rows.map(d => `
    <tr>
      <td class="mono">${{esc(d.det_code)}}</td>
      <td><strong>${{esc(d.label)}}</strong></td>
      <td>${{esc(d.unit)}}</td>
      <td class="num">${{d.n_sites.toLocaleString('en-GB')}}</td>
      <td class="num">${{d.n_samples.toLocaleString('en-GB')}}</td>
      <td class="num"><span class="badge ${{d.pct_censored>30?'badge-mod':'badge-neutral'}}">${{d.pct_censored.toFixed(1)}}%</span></td>
      <td class="num"><strong>${{fmtSmart(d.site_median)}}</strong></td>
      <td class="num" style="color:var(--ink-muted);white-space:nowrap;">${{fmtSmart(d.median_ci_low)}}–${{fmtSmart(d.median_ci_high)}}</td>
      <td class="num">${{fmtSmart(d.site_p25)}}</td>
      <td class="num">${{fmtSmart(d.site_p75)}}</td>
      <td class="num">${{fmtSmart(d.site_p90)}}</td>
    </tr>
  `).join('');
}}
$$('#det-table th[data-sort]').forEach(th => {{
  th.addEventListener('click', () => {{
    const col = th.dataset.sort;
    if (detSortCol === col) detSortAsc = !detSortAsc; else {{ detSortCol = col; detSortAsc = (col === 'label' || col === 'det_code'); }}
    renderDetTable();
  }});
}});
$('#det-group-filter').addEventListener('change', renderDetTable);
$('#det-search').addEventListener('input', renderDetTable);

function renderQA() {{
  const qa = DATA.module1_network_qa.qa_audit;
  $('#qa-summary-grid').innerHTML = `
    <div>
      <ul>
        <li><strong>Water quality records:</strong> ${{qa.water_quality.raw_rows.toLocaleString('en-GB')}} raw → ${{qa.water_quality.clean_numeric_rows.toLocaleString('en-GB')}} cleaned numeric (${{qa.water_quality.outliers_flagged_and_excluded}} physically impossible values excluded: 1 pH, 2 DO%, 37 negative concentrations).</li>
        <li><strong>Left-censored (&lt;LOD):</strong> ${{qa.water_quality.pct_censored_all_numeric}}% of all numeric results are censored. Never dropped; primary analysis uses 0.5×LOD with explicit Lower (0) and Upper (LOD) sensitivity bounds.</li>
        <li><strong>LOD shifts (≥1.5×):</strong> ${{qa.water_quality.determinands_with_lod_shift_flag}} determinands across the full archive (including Dissolved Al, Orthophosphate, Dissolved Cu, Total N) show inter-annual median LOD changes.</li>
        <li><strong>Sample purposes:</strong> MN (national routine) = ${{qa.water_quality.purpose_counts.MN.toLocaleString('en-GB')}}; PN = ${{qa.water_quality.purpose_counts.PN.toLocaleString('en-GB')}}.</li>
      </ul>
    </div>
    <div>
      <ul>
        <li><strong>Ecology QA flags:</strong> Excluded <em>review_flag = Yes</em> records (${{qa.ecology_and_habitat.macroinvertebrates.review_flag_yes_excluded}} macroinvertebrate, ${{qa.ecology_and_habitat.macrophytes.review_flag_yes_excluded}} macrophyte, ${{qa.ecology_and_habitat.diatoms.review_flag_yes_excluded}} diatom).</li>
        <li><strong>Superseded sample points:</strong> <code>RSN1803</code> (WQ &amp; Ecology) and <code>RSN0790</code> (Ecology) carry superseded+current rows; current points retained.</li>
        <li><strong>Screening denominators:</strong> GC-MS uses <code>det 4994</code> (${{qa.screening_denominators.gcms_4994_sites}} sites, ${{qa.screening_denominators.gcms_4994_samples.toLocaleString('en-GB')}} samples); LC-MS uses <code>det 7299</code> (${{qa.screening_denominators.lcms_7299_sites}} sites, ${{qa.screening_denominators.lcms_7299_samples}} samples). Target DB match rate = <strong>${{qa.lcms_gcms.target_db_match_rate_pct}}%</strong>.</li>
        <li><strong>No statutory WFD class:</strong> Per Data Dictionary Caveat #8, RSN sites were not designed for direct RICT/LEAFPACS2/DARLEQ3 classification without eligibility screening.</li>
      </ul>
    </div>
  `;
}}

// ---------- Init ----------
renderKPIs();
renderBenchmarks('mid');
renderStressors();
renderCoverage();
renderMap();
renderRBDChart();
renderGradTable();
renderManCatTable();
renderSeasonal();
renderPanel00();
renderPanel00Table();
renderContaminants();
renderEcology();
renderDetTable();
renderQA();
initMethodTooltips();
</script>
</body>
</html>
"""


def main() -> int:
    analysis = json.loads((PROC_DIR / "analysis_results.json").read_text(encoding="utf-8"))
    coast = json.loads((PROC_DIR / "uk_coastline.json").read_text(encoding="utf-8"))
    html = build_html(
        json.dumps(analysis, separators=(",", ":"), ensure_ascii=False),
        json.dumps(coast, separators=(",", ":"), ensure_ascii=False),
    )
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[ok] Wrote {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
