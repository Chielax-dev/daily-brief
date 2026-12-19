#!/usr/bin/env python3
"""Build the bilingual daily brief site from data/YYYY-MM-DD.json files.

Output
  index.html, briefs/<date>.html, archive.html            Chinese edition
  en/index.html, en/briefs/<date>.html, en/archive.html   English edition

Issues written by scripts/fetch.py ("v": 2) are rendered in both languages; an
edition is skipped for an issue that has no text in that language. Older issues
(before the bilingual rebuild) keep their existing Chinese pages and are listed
in the Chinese archive.

Standard library only. Every value from the JSON is escaped before it goes into HTML.
"""
import datetime as dt
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The person shown as the site's creator (header byline and footer card). Change these to update every page.
CREATOR = {
    "name": "Chielax",
    "avatar": "https://github.com/Chielax-dev.png?size=96",
    "url": "https://github.com/Chielax-dev",
}
COUNTER_JS = "https://busuanzi.ibruce.info/busuanzi/2.3/busuanzi.pure.mini.js"
LANGS = ("zh", "en")

T = {
    "zh": {"site": "每日早报", "archive": "往期", "keys": "今日要点", "top": "头条", "key": "要点",
           "more": "更多报道", "img": "图", "switch": "English", "markets": "市场",
           "latest": "最新一期", "archive_title": "往期早报",
           "page_pv": "本期阅读 {} 次", "site_pv": "本站累计访问 {} 次", "site_uv": "访客 {} 人",
           "kl_title": "标普 500 指数日 K 线（近 {} 个交易日）", "kl_note": "红色为收涨，绿色为收跌。",
           "bars": "主要股指涨跌幅", "src": "来源", "data": "数据",
           "by": "由 {} 编辑", "creator": "创作者", "creator_line": "每日早报由 {} 创建和编辑，每天早上自动更新。",
           "foot": "本站每天早上自动更新，不转载新闻正文；配图来自各报道发布方提供的缩略图，没有可用图片时用自动生成的封面。"
                   "行情和 K 线数据来自所注明的公开行情数据。访问统计由第三方服务“不蒜子”提供。"},
    "en": {"site": "Daily Brief", "archive": "Archive", "keys": "Key points", "top": "Top stories", "key": "Key",
           "more": "More stories", "img": "Image", "switch": "中文", "markets": "Markets",
           "latest": "Latest issue", "archive_title": "Past issues",
           "page_pv": "{} views of this issue", "site_pv": "{} site visits", "site_uv": "{} visitors",
           "kl_title": "S&P 500 daily candles (last {} sessions)", "kl_note": "Green: closed up. Red: closed down.",
           "bars": "Major indexes, daily change", "src": "Source", "data": "Data",
           "by": "Curated by {}", "creator": "Creator", "creator_line": "Daily Brief is created and curated by {}, and updated automatically every morning.",
           "foot": "Updated automatically every morning. No article text is reproduced; pictures are the publishers' own "
                   "thumbnails, or a generated cover when none is usable. Market data and candles come from the public "
                   "market data named. Visit counts by the third-party service Busuanzi."},
}

COLORS = {"ai": "#6d28d9", "business": "#0f766e", "world": "#c2410c", "china": "#be123c", "science": "#1d4ed8"}
ICONS = {  # 24x24 line icons
    "ai": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/>'
          '<path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "business": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-7"/><path d="M15 7h5v5"/>',
    "world": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9'
             'c-2.5-2.6-3.8-5.6-3.8-9s1.3-6.4 3.8-9z"/>',
    "china": '<path d="M4 21h16M6 21V10M18 21V10M3 10l9-6 9 6M10 21v-5h4v5"/>',
    "science": '<path d="M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7.5 15h9"/>',
}


SOURCE_NAMES = {  # source names shown in each edition
    "IT之家": ("IT之家", "IT Home"), "德国之声中文": ("德国之声中文", "DW Chinese"), "BBC 中文": ("BBC 中文", "BBC Chinese"),
    "FT中文网": ("FT中文网", "FT Chinese"), "The Guardian": ("卫报", "The Guardian"), "Al Jazeera": ("半岛电视台", "Al Jazeera"),
    "SCMP": ("南华早报", "SCMP"), "MIT Technology Review": ("麻省理工科技评论", "MIT Technology Review"),
}


def src_name(name, lang):
    pair = SOURCE_NAMES.get(name)
    return (pair[0] if lang == "zh" else pair[1]) if pair else (name or "")


def e(s):
    return html.escape(str(s), quote=True)


def url(u):
    u = str(u or "").strip()
    if u.startswith("http://"):
        u = "https://" + u[7:]
    return e(u) if u.startswith("https://") else "#"


def L(x, lang):
    if isinstance(x, dict):
        return x.get(lang) or ""
    return x if (lang == "zh" and isinstance(x, str)) else ""


def long_date(iso, lang):
    d = dt.date.fromisoformat(iso)
    if lang == "zh":
        return f"{d.year} 年 {d.month} 月 {d.day} 日 星期{'一二三四五六日'[d.weekday()]}"
    return f"{d:%A}, {d:%B} {d.day}, {d.year}"


def short_time(iso, lang):
    try:
        d = dt.datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    return f"{d.month}/{d.day} {d:%H:%M}" if lang == "zh" else f"{d:%b} {d.day}, {d:%H:%M}"


def icon(sid, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS.get(sid, ICONS["world"])}</svg>')


# ---------- pieces ----------

def picture(it, sid, lang, cls=""):
    """The story's picture over a generated cover; the cover shows when there is no picture or it fails to load."""
    img = it.get("image") or {}
    cover = (f'<div class="gen" style="--c:{COLORS.get(sid, "#444")}">{icon(sid, "gi")}'
             f'<span>{e(src_name(it.get("source"), lang))}</span></div>')
    pic = ""
    if img.get("src"):
        pic = (f'<img src="{url(img["src"])}" alt="" loading="lazy" decoding="async" '
               f'referrerpolicy="no-referrer" data-f>')
    # the caption names the publisher in the page's language; the photographer credit stays in the tooltip
    tip = f' title="{e(img["credit"])}"' if img.get("credit") else ""
    cap = (f'<span class="cr"{tip}>{e(T[lang]["img"])}{"：" if lang == "zh" else ": "}{e(src_name(it.get("source"), lang))}</span>'
           if img.get("src") else "")
    return (f'<a class="pic {cls}" href="{url(it.get("link"))}" target="_blank" rel="noopener" tabindex="-1">'
            f'{cover}{pic}{cap}</a>')


def meta(it, lang):
    t = short_time(it.get("date"), lang)
    return (f'<p class="meta"><a href="{url(it.get("link"))}" target="_blank" rel="noopener">{e(src_name(it.get("source"), lang))}</a>'
            f'{f"<span>{e(t)}</span>" if t else ""}</p>')


def card(it, sid, lang, kind):
    title = L(it.get("title"), lang)
    summ = L(it.get("summary"), lang)
    key = L(it.get("key"), lang)
    keyh = f'<p class="key"><span>{e(T[lang]["key"])}</span>{e(key)}</p>' if key and kind in ("feat", "hero") else ""
    h = "h2" if kind == "hero" else "h3"
    return (f'<article class="card {kind}" style="--c:{COLORS.get(sid, "#444")}">{picture(it, sid, lang)}'
            f'<div class="body"><{h}><a href="{url(it.get("link"))}" target="_blank" rel="noopener">{e(title)}</a></{h}>'
            f'{keyh}{f"<p class=sum>{e(summ)}</p>" if summ else ""}{meta(it, lang)}</div></article>')


def fmt(v):
    return f"{v:,.2f}"


def nice_step(span):
    for s in (10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if span / s <= 5:
            return s
    return 10000


def kline(k, lang):
    rows = [r for r in (k or {}).get("ohlc", []) if len(r) == 5]
    if len(rows) < 2:
        return ""
    W, H, Lm, R, Tm, B = 720, 290, 58, 24, 14, 30
    lo = min(float(r[3]) for r in rows)
    hi = max(float(r[2]) for r in rows)
    pad = (hi - lo) * 0.06 or 1
    lo, hi = lo - pad, hi + pad
    y = lambda v: Tm + (hi - float(v)) / (hi - lo) * (H - Tm - B)
    step = (W - Lm - R) / len(rows)
    bw = max(3.0, step * 0.58)
    out = []
    st = nice_step(hi - lo)
    t = (int(lo // st) + 1) * st
    while t < hi:
        out.append(f'<line class="g" x1="{Lm}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>'
                   f'<text class="ax" x="{Lm - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t:,.0f}</text>')
        t += st
    o_, h_, l_, c_ = ("开", "高", "低", "收") if lang == "zh" else ("O", "H", "L", "C")
    for i, (d, o, h, l, c) in enumerate(rows):
        x = Lm + step * (i + 0.5)
        cls = "up" if float(c) >= float(o) else "dn"
        top, bot = y(max(float(o), float(c))), y(min(float(o), float(c)))
        out.append(f'<g class="{cls}"><title>{e(d)} {o_} {fmt(o)} {h_} {fmt(h)} {l_} {fmt(l)} {c_} {fmt(c)}</title>'
                   f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}"/>'
                   f'<rect x="{x - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(1.2, bot - top):.1f}"/></g>')
        if i == 0 or i == len(rows) - 1 or i % 5 == 0:
            out.append(f'<text class="ax" x="{x:.1f}" y="{H - 10}" text-anchor="middle">{e(d[5:].replace("-", "/"))}</text>')
    hr = max(rows, key=lambda r: float(r[2]))
    lr = min(rows, key=lambda r: float(r[3]))
    first, last = float(rows[0][4]), float(rows[-1][4])
    chg = (last / first - 1) * 100
    d0, d1 = rows[0][0], rows[-1][0]

    def md(s):
        x = dt.date.fromisoformat(s)
        return f"{x.month} 月 {x.day} 日" if lang == "zh" else f"{x:%b} {x.day}"
    cls = "up" if chg >= 0 else "dn"
    if lang == "zh":
        summ = (f"区间最高 {fmt(hr[2])}（{md(hr[0])}），最低 {fmt(lr[3])}（{md(lr[0])}）；收盘从 {md(d0)}的 {fmt(first)} "
                f"到 {md(d1)}的 {fmt(last)}，<b class=\"{cls}\">{chg:+.1f}%</b>。")
    else:
        summ = (f"High {fmt(hr[2])} ({md(hr[0])}), low {fmt(lr[3])} ({md(lr[0])}). Close went from {fmt(first)} on "
                f"{md(d0)} to {fmt(last)} on {md(d1)}, <b class=\"{cls}\">{chg:+.1f}%</b>.")
    title = T[lang]["kl_title"].format(len(rows))
    src = k.get("src") or {}
    srch = (f'<p class="src">{e(T[lang]["data"])}: <a href="{url(src.get("url"))}" target="_blank" rel="noopener">'
            f'{e(L(src.get("name"), lang))}</a></p>') if src else ""
    return (f'<figure class="kl"><figcaption><b>{e(title)}</b><span>{e(T[lang]["kl_note"])}</span></figcaption>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(title)}">{"".join(out)}</svg>'
            f'<p class="ks">{summ}</p>{srch}</figure>')


def chg_cls(v):
    s = str(v).strip()
    return "up" if s.startswith("+") else ("dn" if s.startswith("-") else "")


def markets(m, lang):
    if not m:
        return ""
    figs = "".join(
        f'<div class="fig"><span class="k">{e(L(f.get("name"), lang))}</span><b>{e(f.get("value", ""))}</b>'
        f'<span class="d {chg_cls(L(f.get("change"), lang) or f.get("change"))}">'
        f'{e(L(f.get("change"), lang) if isinstance(f.get("change"), dict) else f.get("change", ""))}</span></div>'
        for f in m.get("figures", []) if isinstance(f, dict))
    bars = [b for b in m.get("bars", []) if isinstance(b, dict)]
    mx = max([abs(float(b["pct"])) for b in bars] + [0.01])
    rows = "".join(
        f'<div class="row"><span>{e(L(b["name"], lang))}<small>{e(L(b.get("when"), lang))}</small></span>'
        f'<div class="bar"><i class="{"up" if b["pct"] >= 0 else "dn"}" style="width:{abs(b["pct"]) / mx * 100:.1f}%"></i></div>'
        f'<b class="{"up" if b["pct"] >= 0 else "dn"}">{b["pct"]:+.2f}%</b></div>' for b in bars)
    src = m.get("src") or {}
    srch = (f'<p class="src">{e(T[lang]["data"])}: <a href="{url(src.get("url"))}" target="_blank" rel="noopener">'
            f'{e(L(src.get("name"), lang))}</a> · {e(L(m.get("asof"), lang))}</p>') if src else ""
    chart = f'<div class="bars"><h3>{e(T[lang]["bars"])}</h3>{rows}</div>' if rows else ""
    return (f'<div class="mkt"><div class="figs">{figs}</div>{kline(m.get("kline"), lang)}{chart}{srch}</div>')


def section(s, i, lang, lead_ids):
    sid = s["id"]
    items = [it for it in s.get("items", []) if L(it.get("title"), lang) and id(it) not in lead_ids]
    if not items and not s.get("markets"):
        return ""
    feats = "".join(card(it, sid, lang, "feat") for it in items[:2])
    rest = "".join(card(it, sid, lang, "mini") for it in items[2:])
    more = (f'<h3 class="more">{e(T[lang]["more"])}</h3><div class="grid">{rest}</div>') if rest else ""
    return (f'<section class="sec" id="{e(sid)}" style="--c:{COLORS.get(sid, "#444")}">'
            f'<header class="sh">{icon(sid, "si")}<div><h2>{e(L(s.get("name"), lang))}</h2>'
            f'<p>{e(L(s.get("tagline"), lang))}</p></div></header>'
            f'{markets(s.get("markets"), lang) if lang else ""}<div class="feats">{feats}</div>{more}</section>')


CSS = r"""
:root{color-scheme:light dark;--bg:light-dark(#f5f4f0,#111112);--card:light-dark(#fff,#1b1b1d);--ink:light-dark(#17171a,#ededea);
--mut:light-dark(#62626a,#a3a3a8);--rule:light-dark(#e4e2dc,#2c2c30);--soft:light-dark(#efede8,#232326);--acc:light-dark(#b91c1c,#f87171);
--up:light-dark(#cf2e2e,#ff6b6b);--dn:light-dark(#0e8f55,#3fcf8e);--serif:"Noto Serif SC","Source Han Serif SC","Songti SC",Georgia,"Times New Roman",serif}
html[lang=en]{--up:light-dark(#0e8f55,#3fcf8e);--dn:light-dark(#cf2e2e,#ff6b6b)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;overflow-x:clip}
html{scroll-padding-top:64px;scroll-behavior:smooth}
a{color:inherit;text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
.w{max-width:1200px;margin:0 auto;padding-inline:max(16px,3.5vw)}
.up{color:var(--up)}.dn{color:var(--dn)}
nav.bar{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--rule)}
nav.bar .w{display:flex;align-items:center;gap:14px;height:56px}
.logo{font:800 19px/1 var(--serif);flex:none;letter-spacing:.02em}
.links{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;flex:1}
.links::-webkit-scrollbar{display:none}
.links a{flex:none;font-size:14.5px;font-weight:600;color:var(--mut);padding:7px 11px;border-radius:999px;min-height:38px;display:inline-flex;align-items:center;gap:6px}
.links a:hover,.links a[aria-current]{color:var(--ink);background:var(--soft);text-decoration:none}
.links a .dot{width:7px;height:7px;border-radius:50%;background:var(--c)}
.lsw{flex:none;display:inline-flex;border:1.5px solid var(--ink);border-radius:999px;overflow:hidden;font-size:13.5px;font-weight:800}
.lsw a{padding:6px 13px;min-height:34px;display:inline-flex;align-items:center;letter-spacing:.02em}
.lsw a:hover{text-decoration:none;background:var(--soft)}
.lsw a.on{background:var(--ink);color:var(--bg)}
@media(max-width:640px){nav.bar .w{height:auto;flex-wrap:wrap;padding-block:8px 6px;gap:6px 10px}.links{order:3;flex-basis:100%}.lsw{margin-left:auto}}
.by{display:inline-flex;align-items:center;gap:7px;color:var(--ink);font-weight:600}
.av{border-radius:50%;background:var(--soft);object-fit:cover;flex:none}
.by .av{width:22px;height:22px}
.author{display:flex;gap:14px;align-items:center;background:var(--card);border-radius:14px;padding:14px 16px;margin-bottom:16px;max-width:560px}
.author .av{width:48px;height:48px}
.author b{font-size:16px;color:var(--ink);margin-right:8px}
.author span{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.08em}
.author p{margin:2px 0 0;font-size:13.5px}
.hd{padding-block:clamp(22px,4vw,40px) 6px}
.dl{margin:0 0 8px;color:var(--mut);font-size:14px;display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px}
.dl .tag{color:var(--acc);font-weight:700}
h1{font:800 clamp(28px,4.2vw,46px)/1.18 var(--serif);margin:0 0 12px;max-width:26ch;letter-spacing:-.005em}
html[lang=en] h1{max-width:32ch}
.lede{margin:0 0 10px;color:var(--mut);max-width:70ch;font-size:17px}
.cnt{font-size:13px;color:var(--mut);margin:0}
.cnt b{color:var(--ink);font-variant-numeric:tabular-nums}
.top{display:grid;grid-template-columns:minmax(0,2.1fr) minmax(0,1fr);gap:18px;margin-block:22px 8px}
@media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)}}
.leads{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.leads .hero{grid-column:1/-1}
@media(max-width:560px){.leads{grid-template-columns:minmax(0,1fr)}}
.keys{background:var(--card);border-radius:16px;padding:20px 22px;border-top:4px solid var(--acc);align-self:start}
.keys h2{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--acc);margin:0 0 10px}
.keys ol{margin:0;padding:0;list-style:none;counter-reset:k;display:grid;gap:12px}
.keys li{counter-increment:k;display:grid;grid-template-columns:26px minmax(0,1fr);gap:8px;font-size:15px;line-height:1.55}
.keys li::before{content:counter(k);font:800 20px/1.1 var(--serif);color:var(--acc)}
.keys li b{display:block;font-size:13px;color:var(--mut);font-weight:700}
.card{background:var(--card);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 1px 2px rgba(0,0,0,.05);transition:transform .15s,box-shadow .15s}
.card:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(0,0,0,.08)}
.card .body{padding:14px 16px 16px;display:flex;flex-direction:column;gap:6px;flex:1}
.card h2,.card h3{margin:0;font-family:var(--serif);font-weight:700;line-height:1.35}
.card h3{font-size:17.5px}
.hero h2{font-size:clamp(22px,2.6vw,30px);line-height:1.25}
.hero .body{padding:18px 22px 22px}
.mini h3{font-size:16px}
.sum{margin:0;color:light-dark(#3a3a40,#cfcfcb);font-size:15px;line-height:1.65}
.mini .sum{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;font-size:14.5px}
.key{margin:0;font-weight:700;font-size:15px;line-height:1.55}
.key span{display:inline-block;font-size:11.5px;color:#fff;background:var(--c);border-radius:4px;padding:0 6px;margin-right:7px;line-height:1.75;vertical-align:1px}
.meta{margin:auto 0 0;padding-top:6px;font-size:12.5px;color:var(--mut);display:flex;gap:10px;flex-wrap:wrap}
.meta a{font-weight:700;color:var(--c)}
.pic{position:relative;display:block;aspect-ratio:16/9;overflow:hidden;background:var(--soft)}
.hero .pic{aspect-ratio:2/1}
.mini .pic{aspect-ratio:16/10}
.pic img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.pic.noimg img,.pic.noimg .cr{display:none}
.cr{position:absolute;right:6px;bottom:6px;font-size:10.5px;color:#fff;background:rgba(0,0,0,.45);padding:1px 6px;border-radius:4px;max-width:80%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gen{position:absolute;inset:0;display:flex;align-items:flex-end;padding:14px 16px;color:#fff;
background:radial-gradient(120% 90% at 100% 0%,color-mix(in srgb,var(--c) 55%,#fff) 0%,transparent 55%),linear-gradient(135deg,var(--c),color-mix(in srgb,var(--c) 55%,#000))}
.gen .gi{position:absolute;right:8%;top:50%;width:38%;max-width:150px;height:auto;transform:translateY(-50%);opacity:.32}
.gen span{font-weight:800;font-size:14px;letter-spacing:.03em;text-shadow:0 1px 2px rgba(0,0,0,.25)}
.sec{padding-block:clamp(26px,4vw,40px) 6px}
.sh{display:flex;align-items:center;gap:12px;margin-bottom:16px;padding-bottom:12px;border-bottom:2px solid var(--c)}
.sh .si{width:34px;height:34px;padding:6px;border-radius:10px;background:var(--c);color:#fff;flex:none}
.sh h2{margin:0;font:800 clamp(22px,2.8vw,28px)/1.2 var(--serif)}
.sh p{margin:2px 0 0;color:var(--mut);font-size:14.5px}
.feats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
@media(max-width:700px){.feats{grid-template-columns:minmax(0,1fr)}}
.more{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:var(--mut);margin:24px 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr));gap:14px}
@media(max-width:560px){.grid{grid-template-columns:minmax(0,1fr)}.mini{flex-direction:row}.mini .pic{flex:0 0 112px;aspect-ratio:1/1}.mini .body{padding:10px 12px}.mini .sum{-webkit-line-clamp:2}.mini .gen span,.mini .cr{display:none}}
.mkt{background:var(--card);border-radius:16px;padding:16px 18px;margin-bottom:18px;display:grid;gap:14px}
.figs{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px}
.fig{background:var(--soft);border-radius:10px;padding:9px 12px;display:grid}
.fig .k{font-size:12.5px;color:var(--mut)}
.fig b{font-size:18px;font-variant-numeric:tabular-nums}
.fig .d{font-size:12.5px;font-weight:700}
.kl{margin:0}
.kl figcaption{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;font-size:12.5px;color:var(--mut);margin-bottom:6px}
.kl figcaption b{font-size:16px;color:var(--ink)}
.kl svg{display:block;width:100%;height:auto}
.kl .g{stroke:var(--rule)}
.kl .ax{fill:var(--mut);font-size:12px;font-variant-numeric:tabular-nums}
.kl g.up line,.kl g.up rect{stroke:var(--up);fill:var(--up)}
.kl g.dn line,.kl g.dn rect{stroke:var(--dn);fill:var(--dn)}
.kl g line{stroke-width:1.4}
.ks{margin:6px 0 0;font-size:13.5px;color:var(--mut)}
.bars h3{margin:0 0 4px;font-size:15px}
.row{display:grid;grid-template-columns:9em minmax(0,1fr) 4.6em;gap:10px;align-items:center;margin:6px 0;font-size:13.5px}
.row small{display:block;font-size:11px;color:var(--mut);line-height:1.2}
.bar{height:12px;background:var(--soft);border-radius:3px;overflow:hidden}
.bar i{display:block;height:100%;background:currentColor}
.row b{text-align:right;font-variant-numeric:tabular-nums}
.src{font-size:12.5px;color:var(--mut);margin:0}
.src a{text-decoration:underline;text-underline-offset:2px}
footer{margin-top:36px;border-top:1px solid var(--rule);padding-block:24px 48px;font-size:13px;color:var(--mut)}
footer p{margin:0 0 6px;max-width:90ch}
footer a{text-decoration:underline}
.arch{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:10px}
.arch li{background:var(--card);border-radius:12px;padding:14px 18px}
.arch a{font-weight:700;font-size:17px}
.arch p{margin:2px 0 0;color:var(--mut)}
:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
"""

JS = r"""
{
const fail=i=>i.closest('.pic')?.classList.add('noimg');
for(const i of document.querySelectorAll('img[data-f]')){
  if(i.complete&&!i.naturalWidth)fail(i);
  i.addEventListener('error',()=>fail(i));
  i.addEventListener('load',()=>{if(i.naturalWidth<80)fail(i)});
}
const links=[...document.querySelectorAll('.links a[href^="#"]')];
if(links.length&&'IntersectionObserver'in window){
  const io=new IntersectionObserver(es=>{for(const x of es)if(x.isIntersecting){
    for(const a of links)a.toggleAttribute('aria-current',a.hash==='#'+x.target.id);}},{rootMargin:'-30% 0px -60% 0px'});
  for(const a of links){const s=document.getElementById(a.hash.slice(1));if(s)io.observe(s);}
}
}
"""


def counter(lang, page_scope):
    t = T[lang]
    parts = []
    if page_scope:
        parts.append(t["page_pv"].format('<b id="busuanzi_value_page_pv">—</b>'))
    parts.append(t["site_pv"].format('<b id="busuanzi_value_site_pv">—</b>'))
    parts.append(t["site_uv"].format('<b id="busuanzi_value_site_uv">—</b>'))
    return f'<p class="cnt">{" · ".join(parts)}</p>'


def page(lang, title, body, desc, counter_on=True):
    cjs = f'<script async src="{COUNTER_JS}"></script>' if counter_on else ""
    return f"""<!DOCTYPE html>
<html lang="{"zh-Hans" if lang == "zh" else "en"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="claude:search" content="{e(desc)}">
<meta name="referrer" content="no-referrer-when-downgrade">
<style>{CSS}</style>
</head>
<body>
{body}
<script>{JS}</script>
{cjs}
</body>
</html>
"""


DESC = {"zh": "每天早上自动更新的中英文双语资讯站：头条、AI 与科技、商业与市场、国际、中国、科学与健康，每条配图并附原文链接，财经栏有标普 500 K 线图。",
        "en": "A bilingual daily news site updated every morning: top stories, AI & Tech, Business & Markets, World, China and Science & Health, each with a picture and a link to the original, plus S&P 500 candles."}


def nav(lang, links, switch_href, home_href):
    t = T[lang]
    zh_href, en_href = ("#", switch_href) if lang == "zh" else (switch_href, "#")
    pill = (f'<div class="lsw" role="group" aria-label="Language / 语言">'
            f'<a href="{zh_href}" lang="zh-Hans"{" aria-current=page class=on" if lang == "zh" else ""}>中文</a>'
            f'<a href="{en_href}" lang="en"{" aria-current=page class=on" if lang == "en" else ""}>EN</a></div>')
    return (f'<nav class="bar" aria-label="{e(t["site"])}"><div class="w"><a class="logo" href="{home_href}">{e(t["site"])}</a>'
            f'<div class="links">{links}</div>{pill}</div></nav>')


def avatar(size):
    return (f'<img class="av" src="{url(CREATOR["avatar"])}" alt="" width="{size}" height="{size}" '
            f'loading="lazy" referrerpolicy="no-referrer">')


def byline(lang):
    return (f'<a class="by" href="{url(CREATOR["url"])}" target="_blank" rel="noopener">{avatar(22)}'
            f'<span>{e(T[lang]["by"].format(CREATOR["name"]))}</span></a>')


def author_card(lang):
    t = T[lang]
    return (f'<div class="author"><a href="{url(CREATOR["url"])}" target="_blank" rel="noopener">{avatar(48)}</a>'
            f'<div><b><a href="{url(CREATOR["url"])}" target="_blank" rel="noopener">{e(CREATOR["name"])}</a></b>'
            f'<span>{e(t["creator"])}</span><p>{e(t["creator_line"].format(CREATOR["name"]))}</p></div></div>')


def has_lang(d, lang):
    return d.get("v") == 2 and bool(L(d.get("headline"), lang)) and any(
        L(it.get("title"), lang) for s in d.get("sections", []) for it in s.get("items", []))


def issue_html(d, lang, root, switch_href, counter_on=True):
    t = T[lang]
    secs = d.get("sections", [])
    # the top block: stories marked as lead, in section order
    leads = [(s["id"], it) for s in secs for it in s.get("items", []) if it.get("lead") and L(it.get("title"), lang)][:5]
    lead_ids = {id(it) for _, it in leads}
    hero = "".join(card(it, sid, lang, "hero" if i == 0 else "feat") for i, (sid, it) in enumerate(leads))
    keys = "".join(f"<li><span><b>{e(k)}</b>{e(v)}</span></li>" for k, v in (L(d.get("top"), lang) or []) if v)
    keysh = f'<aside class="keys"><h2>{e(t["keys"])}</h2><ol>{keys}</ol></aside>' if keys else ""
    body_secs = "".join(section(s, i, lang, lead_ids) for i, s in enumerate(secs))
    links = (f'<a href="#top">{e(t["top"])}</a>' if hero else "") + "".join(
        f'<a href="#{e(s["id"])}" style="--c:{COLORS.get(s["id"], "#444")}"><i class="dot"></i>{e(L(s.get("name"), lang))}</a>'
        for s in secs if any(L(it.get("title"), lang) for it in s.get("items", [])) or s.get("markets"))
    links += f'<a href="{root}archive.html">{e(t["archive"])}</a>'
    claude = (d.get("auto") or {}).get("claude")
    body = f"""{nav(lang, links, switch_href, root + "index.html")}
<header class="w hd" id="top">
<p class="dl"><span>{e(long_date(d["date"], lang))}</span>{byline(lang)}</p>
<h1>{e(L(d.get("headline"), lang))}</h1>
<p class="lede">{e(L(d.get("lede"), lang))}</p>
{counter(lang, True)}
</header>
<div class="w top"><div class="leads">{hero}</div>{keysh}</div>
<main class="w">{body_secs}</main>
<footer><div class="w">
{author_card(lang)}
<p>{e(L(d.get("coverage"), lang))}. {e(L(d.get("note"), lang))}</p>
<p>{e(t["foot"])}</p>
<p><a href="{root}archive.html">{e(t["archive_title"])}</a></p>
</div></footer>"""
    title = f'{t["site"]} · {long_date(d["date"], lang)}'
    return page(lang, title, body, DESC[lang], counter_on)


def archive_html(lang, entries, switch_href):
    t = T[lang]
    rows = "".join(f'<li><a href="{href}">{e(long_date(date, lang))}</a><p>{e(head)}</p></li>'
                   for date, head, href in entries)
    body = f"""{nav(lang, f'<a href="index.html">{e(t["latest"])}</a>', switch_href, "index.html")}
<header class="w hd"><p class="dl">{byline(lang)}</p><h1>{e(t["archive_title"])}</h1>{counter(lang, False)}</header>
<main class="w"><ul class="arch">{rows}</ul></main>
<footer><div class="w">{author_card(lang)}</div></footer>"""
    return page(lang, f'{t["site"]} · {t["archive"]}', body, DESC[lang])


def load_all():
    items = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.json")), reverse=True):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", os.path.basename(p)):
            with open(p, encoding="utf-8") as f:
                items.append(json.load(f))
    return items


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    items = load_all()
    if not items:
        sys.exit("no data/*.json")
    preview = len(sys.argv) == 3 and sys.argv[1] == "--preview"
    v2 = [d for d in items if d.get("v") == 2]
    zh = [d for d in v2 if has_lang(d, "zh")]
    en = [d for d in v2 if has_lang(d, "en")]
    if preview:
        d = (zh or en)[0]
        lang = "zh" if zh else "en"
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(issue_html(d, lang, "", "#", counter_on=False))
        return
    en_dates = {d["date"] for d in en}
    zh_dates = {d["date"] for d in zh}
    for d in zh:
        sw = f'../en/briefs/{d["date"]}.html' if d["date"] in en_dates else "../en/index.html"
        write(f'briefs/{d["date"]}.html', issue_html(d, "zh", "../", sw))
    for d in en:
        sw = f'../../briefs/{d["date"]}.html' if d["date"] in zh_dates else "../../index.html"
        write(f'en/briefs/{d["date"]}.html', issue_html(d, "en", "../", sw))
    if zh:
        write("index.html", issue_html(zh[0], "zh", "", "en/index.html"))
    if en:
        write("en/index.html", issue_html(en[0], "en", "", "../index.html"))
    # archives; older (pre-bilingual) issues keep their existing Chinese pages
    zh_entries = []
    for d in items:
        if d.get("v") == 2 and d in zh:
            zh_entries.append((d["date"], L(d.get("headline"), "zh"), f'briefs/{d["date"]}.html'))
        elif d.get("v") != 2 and os.path.exists(os.path.join(ROOT, "briefs", f'{d["date"]}.html')):
            zh_entries.append((d["date"], d.get("headline", ""), f'briefs/{d["date"]}.html'))
    write("archive.html", archive_html("zh", zh_entries, "en/archive.html"))
    write("en/archive.html", archive_html("en", [(d["date"], L(d.get("headline"), "en"), f'briefs/{d["date"]}.html')
                                                  for d in en], "../archive.html"))
    print(f"built {len(zh)} Chinese and {len(en)} English issue(s); latest {items[0]['date']}")


if __name__ == "__main__":
    main()
