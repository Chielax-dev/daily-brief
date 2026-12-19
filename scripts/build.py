#!/usr/bin/env python3
"""Build the daily brief site from data/YYYY-MM-DD.json files.

Usage:
  python3 scripts/build.py            # rebuild index.html, archive.html and briefs/*.html
  python3 scripts/build.py --preview out.html   # one self-contained page of the latest issue

Standard library only. Every value from the JSON is escaped before it goes into HTML.
"""
import html, json, os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = "每日早报"
COUNTER_JS = "https://busuanzi.ibruce.info/busuanzi/2.3/busuanzi.pure.mini.js"


def e(s):
    return html.escape(str(s), quote=True)


def url(u):
    u = str(u).strip()
    if u.startswith("http://"):
        u = "https://" + u[7:]
    if not u.startswith("https://"):
        return "#"
    return e(u)


def cn_date(d, wd=""):
    y, m, dd = d.split("-")
    s = f"{int(y)} 年 {int(m)} 月 {int(dd)} 日"
    return f"{s} {wd}".strip()


def sources(src):
    if not src:
        return ""
    links = " · ".join(f'<a href="{url(u)}" target="_blank" rel="noopener">{e(n)}</a>' for n, u in src)
    return f'<p class="src">来源：{links}</p>'


def card(c, cls):
    stats = "".join(f'<div><b>{e(v)}</b><span>{e(t)}</span></div>' for v, t in c.get("stats", []))
    return (f'<figure class="{cls} card"><div class="cd"><p class="ck">{e(c.get("kicker", ""))}</p>{stats}</div>'
            f'<figcaption>数据图卡：数字来自本条所附原文</figcaption></figure>')


def figure(img, cls="", link=None):
    if not img:
        return ""
    if img.get("card"):
        return card(img["card"], cls)
    note = f'{e(img["note"])} · ' if img.get("note") else ""
    cap = f'{note}图：{e(img.get("credit", ""))}'
    href = link or ""
    inner = (f'<img src="{url(img["src"])}" alt="{e(img.get("alt", ""))}" loading="lazy" '
             f'referrerpolicy="no-referrer" data-f>'
             f'<span class="ph" aria-hidden="true">{e(img.get("alt", ""))}</span>')
    if href:
        inner = f'<a href="{url(href)}" target="_blank" rel="noopener">{inner}</a>'
    return f'<figure class="{cls}">{inner}<figcaption>{cap}</figcaption></figure>'


def feature(f):
    body = "".join(f"<p>{e(p)}</p>" for p in f.get("body", []))
    key = f'<p class="key"><span>要点</span>{e(f["key"])}</p>' if f.get("key") else ""
    first = f.get("src", [[None, None]])[0][1]
    fig = figure(f.get("img"), "cover", first)
    return (f'<article class="feat{"" if fig else " nofig"}"><div class="txt"><h3>{e(f["title"])}</h3>{key}'
            f'<div class="body">{body}</div>{sources(f.get("src"))}</div>{fig}</article>')


def brief(b):
    date = f'<span class="date">{e(b["date"])}</span>' if b.get("date") else ""
    thumb = figure(b.get("img"), "thumb", b.get("src", [[None, None]])[0][1]) if b.get("img") else ""
    body = f'<p>{e(b["body"])}</p>' if b.get("body") else ""
    return (f'<li class="{"has" if thumb else ""}">{thumb}<div><h4>{e(b["title"])}{date}</h4>'
            f'{body}{sources(b.get("src"))}</div></li>')


def fmt(v):
    return f"{v:,.2f}"


def nice_step(span):
    for s in (10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if span / s <= 5:
            return s
    return 10000


def kline(k):
    """Candlestick chart as inline SVG. Red = closed up, green = closed down (Chinese convention)."""
    rows = [r for r in k.get("ohlc", []) if len(r) == 5]
    if len(rows) < 2:
        return ""
    extra = [x for x in k.get("close_only", []) if len(x) >= 2]
    n = len(rows) + len(extra)
    W, H, L, R, T, B = 720, 300, 58, 92, 14, 30
    lo = min([float(r[3]) for r in rows] + [float(x[1]) for x in extra])
    hi = max([float(r[2]) for r in rows] + [float(x[1]) for x in extra])
    pad = (hi - lo) * 0.06 or 1
    lo, hi = lo - pad, hi + pad
    y = lambda v: T + (hi - float(v)) / (hi - lo) * (H - T - B)
    step = (W - L - R) / n
    bw = max(3.0, step * 0.58)
    out = []
    st = nice_step(hi - lo)
    t = (int(lo // st) + 1) * st
    while t < hi:
        out.append(f'<line class="g" x1="{L}" x2="{W - R + 8}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>'
                   f'<text class="ax" x="{L - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t:,.0f}</text>')
        t += st
    for i, (d, o, h, l, c) in enumerate(rows):
        x = L + step * (i + 0.5)
        cls = "up" if float(c) >= float(o) else "dn"
        top, bot = y(max(float(o), float(c))), y(min(float(o), float(c)))
        out.append(f'<g class="{cls}"><title>{e(d)} 开 {fmt(o)} 高 {fmt(h)} 低 {fmt(l)} 收 {fmt(c)}</title>'
                   f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}"/>'
                   f'<rect x="{x - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(1.2, bot - top):.1f}"/></g>')
        if i == 0 or i == len(rows) - 1 or i % 5 == 0:
            out.append(f'<text class="ax" x="{x:.1f}" y="{H - 10}" text-anchor="middle">{e(d[5:].replace("-", "/"))}</text>')
    px, py = L + step * (len(rows) - 0.5), y(rows[-1][4])
    for j, x_ in enumerate(extra):
        d, c = x_[0], x_[1]
        x = L + step * (len(rows) + j + 0.5)
        out.append(f'<line class="dash" x1="{px:.1f}" y1="{py:.1f}" x2="{x:.1f}" y2="{y(c):.1f}"/>'
                   f'<circle class="pt" cx="{x:.1f}" cy="{y(c):.1f}" r="4.5"><title>{e(d)} 收 {fmt(c)}</title></circle>'
                   f'<text class="lb" x="{x + 9:.1f}" y="{y(c) + 4:.1f}">{fmt(c)}</text>'
                   f'<text class="ax" x="{x:.1f}" y="{H - 10}" text-anchor="middle">{e(d[5:].replace("-", "/"))}</text>')
        px, py = x, y(c)
    hr = max(rows, key=lambda r: float(r[2]))
    lr = min(rows, key=lambda r: float(r[3]))
    first = float(rows[0][4])
    last_d, last = (extra[-1][0], float(extra[-1][1])) if extra else (rows[-1][0], float(rows[-1][4]))
    chg = (last / first - 1) * 100
    md = lambda s: f"{int(s[5:7])} 月 {int(s[8:10])} 日"
    summ = (f"区间最高 {fmt(hr[2])}（{md(hr[0])}），最低 {fmt(lr[3])}（{md(lr[0])}）；"
            f"收盘从 {md(rows[0][0])}的 {fmt(first)} 到 {md(last_d)}的 {fmt(last)}，"
            f"<b class=\"{'up' if chg >= 0 else 'dn'}\">{chg:+.1f}%</b>。")
    svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(k.get("title", "K 线图"))}">'
           f'{"".join(out)}</svg>')
    return (f'<figure class="kl"><figcaption class="kt"><b>{e(k.get("title", ""))}</b>'
            f'<span>{e(k.get("note", ""))}</span></figcaption>{svg}<p class="ks">{summ}</p>'
            f'{sources(k.get("src"))}</figure>')


def sign(v):
    s = str(v).strip()
    return "up" if s.startswith("+") else ("dn" if s.startswith("-") else "")


def markets(m):
    if not m:
        return ""
    figs = "".join(
        f'<div class="fig"><span class="k">{e(n)}</span><b>{e(v)}</b>'
        f'<span class="d {sign(d)}">{e(d)}</span></div>'
        for n, v, d in m.get("figures", []))
    bars = m.get("bars", [])
    mx = max([abs(float(v)) for _, v, _ in bars] + [0.01])
    rows = "".join(
        f'<div class="row"><span>{e(n)}<small>{e(w)}</small></span>'
        f'<div class="bar"><i class="{"up" if float(v) >= 0 else "dn"}" style="width:{abs(float(v)) / mx * 100:.1f}%"></i></div>'
        f'<b class="{"up" if float(v) >= 0 else "dn"}">{float(v):+.2f}%</b></div>' for n, v, w in bars)
    chart = (f'<div class="chart"><h3>主要股指涨跌幅</h3><p class="note">{e(m.get("asof", ""))}</p>{rows}'
             f'{sources(m.get("src"))}</div>') if bars else ""
    return (f'{kline(m["kline"]) if m.get("kline") else ""}'
            f'<div class="mkt"><div class="figs">{figs}</div>{chart}</div>')


def section(s, i):
    feats = "".join(feature(f) for f in s.get("features", []))
    briefs = "".join(brief(b) for b in s.get("briefs", []))
    more = f'<h3 class="more">简讯</h3><ul class="briefs">{briefs}</ul>' if briefs else ""
    return (f'<section class="sec" id="{e(s["id"])}"><header class="sh"><h2><span class="no">{i:02d}</span>{e(s["name"])}</h2>'
            f'<p>{e(s.get("tagline", ""))}</p></header>'
            f'{markets(s.get("markets"))}<div class="feats">{feats}</div>{more}</section>')


CSS = r"""
:root{color-scheme:light dark;--bg:light-dark(#fff,#151515);--ink:light-dark(#151515,#ececea);--mut:light-dark(#66666a,#a3a3a0);--rule:light-dark(#e6e6e3,#2e2e2c);--soft:light-dark(#f5f5f2,#1f1f1e);--acc:light-dark(#1f5fbf,#7fa8ff);--up:light-dark(#cf2e2e,#ff6b6b);--dn:light-dark(#0e8f55,#3fcf8e)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.75 "Noto Sans SC","PingFang SC","Microsoft YaHei",system-ui,sans-serif;overflow-x:clip}
html{scroll-padding-top:64px;scroll-behavior:smooth}
a{color:inherit;text-decoration-color:var(--rule);text-underline-offset:3px}
a:hover{text-decoration-color:var(--ink)}
.w{max-width:1080px;margin:0 auto;padding-inline:max(16px,4vw)}
.up{color:var(--up)}.dn{color:var(--dn)}
nav.bar{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 94%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--rule)}
nav.bar .w{display:flex;align-items:center;gap:clamp(8px,2vw,24px);height:56px}
.logo{font-weight:800;font-size:17px;text-decoration:none;flex:none}
.links{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;margin-left:auto}
.links::-webkit-scrollbar{display:none}
.links a{flex:none;text-decoration:none;font-size:15px;font-weight:600;color:var(--mut);padding:8px 12px;border-radius:8px;min-height:40px;display:inline-flex;align-items:center}
.links a:hover,.links a[aria-current]{color:var(--ink);background:var(--soft)}
.links a[aria-current]{box-shadow:inset 0 -2px 0 var(--acc)}
@media(max-width:560px){nav.bar .w{height:auto;flex-wrap:wrap;padding-block:8px 4px;gap:2px}.links{margin-left:0;width:100%}.links a{padding:6px 10px}}
.hd{padding-block:clamp(28px,5vw,56px) 8px}
.meta{margin:0 0 10px;color:var(--mut);font-size:14.5px;display:flex;flex-wrap:wrap;gap:4px 14px}
.meta .tag{color:var(--acc);font-weight:600}
h1{font-size:clamp(28px,4.4vw,44px);line-height:1.2;margin:0 0 14px;font-weight:800;max-width:24ch}
.lede{margin:0 0 12px;color:var(--mut);max-width:68ch;font-size:17px}
.cnt-line{font-size:13.5px;color:var(--mut);margin:0}
.cnt-line b{color:var(--ink);font-variant-numeric:tabular-nums}
.keys{margin-block:22px 8px}
.keys>div{background:var(--soft);border-left:4px solid var(--acc);border-radius:4px 12px 12px 4px;padding:clamp(16px,2.4vw,24px) clamp(16px,3vw,28px)}
.keys h2{font-size:15px;margin:0 0 8px;color:var(--acc);letter-spacing:.04em}
.keys ol{margin:0;padding-left:1.4em;display:grid;gap:6px}
.keys li{font-size:16.5px;line-height:1.6}
.keys li b{margin-right:8px}
.sec{padding-block:clamp(28px,4vw,44px);border-top:1px solid var(--rule)}
.keys+main .sec:first-child{border-top:0}
.sh{margin-bottom:22px}
.sh h2{font-size:clamp(24px,3vw,30px);line-height:1.2;margin:0 0 6px;font-weight:800;display:flex;align-items:baseline;gap:12px}
.sh .no{font-size:14px;font-weight:700;color:var(--acc);font-variant-numeric:tabular-nums}
.sh p{margin:0;color:var(--mut);max-width:70ch}
.feats{display:grid;gap:clamp(22px,3vw,34px)}
.feat{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.62fr);gap:clamp(16px,3vw,32px);align-items:start}
@media(max-width:760px){.feat{grid-template-columns:minmax(0,1fr)}.feat figure{order:-1}}
.feat.nofig{grid-template-columns:minmax(0,1fr)}
.feat h3{font-size:clamp(19px,2.2vw,22px);line-height:1.4;margin:0 0 10px}
.key{margin:0 0 12px;font-weight:700;font-size:16.5px;line-height:1.6}
.key span{display:inline-block;font-size:12.5px;font-weight:700;color:var(--bg);background:var(--acc);border-radius:4px;padding:0 6px;margin-right:8px;line-height:1.7;vertical-align:1px}
.feat p{margin:0 0 10px;max-width:68ch}
.feat .body p{color:light-dark(#333336,#d4d4d0)}
figure{margin:0}
figure a{display:block;position:relative;overflow:hidden;background:var(--soft);border-radius:10px}
figure img{display:block;width:100%;height:100%;object-fit:cover}
.cover a{aspect-ratio:16/10}
.ph{display:none;position:absolute;inset:0;align-items:end;padding:14px;font-weight:700;font-size:15px;line-height:1.4;background:var(--soft);color:var(--mut)}
.failed img{display:none}.failed .ph{display:flex}
figcaption{font-size:12.5px;color:var(--mut);margin-top:6px;line-height:1.45}
.src{font-size:13px;color:var(--mut);margin:6px 0 0}
.src a{color:var(--mut)}
.src a:hover{color:var(--ink)}
.more{font-size:15px;color:var(--mut);margin:32px 0 0;letter-spacing:.04em}
.briefs{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 36px}
.briefs li{padding:14px 0;border-bottom:1px solid var(--rule)}
.briefs li.has{display:grid;grid-template-columns:76px minmax(0,1fr);gap:12px;align-items:start}
.thumb a{aspect-ratio:1/1;border-radius:8px}
.thumb .ph{font-size:11px;padding:6px}
.thumb figcaption{display:none}
.briefs h4{font-size:16px;line-height:1.5;margin:0 0 4px}
.briefs p{margin:0;font-size:15px;line-height:1.7;color:light-dark(#3a3a3d,#cfcfcb)}
.date{font-weight:400;font-size:12.5px;color:var(--mut);margin-left:8px;white-space:nowrap}
.kl{border:1px solid var(--rule);border-radius:12px;padding:clamp(14px,2.4vw,22px);margin-bottom:20px}
.kt{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin:0 0 8px;font-size:13px}
.kt b{font-size:17px;color:var(--ink)}
.kl svg{display:block;width:100%;height:auto}
.kl .g{stroke:var(--rule);stroke-width:1}
.kl .ax{fill:var(--mut);font-size:12px;font-variant-numeric:tabular-nums}
.kl g.up line,.kl g.up rect{stroke:var(--up);fill:var(--up)}
.kl g.dn line,.kl g.dn rect{stroke:var(--dn);fill:var(--dn)}
.kl g line{stroke-width:1.4}
.kl .dash{stroke:var(--dn);stroke-width:1.6;stroke-dasharray:4 4}
.kl .pt{fill:var(--bg);stroke:var(--dn);stroke-width:2.4}
.kl .lb{fill:var(--ink);font-size:13px;font-weight:700}
.ks{margin:8px 0 0;font-size:14px;color:var(--mut)}
.mkt{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(16px,3vw,28px);margin-bottom:30px}
@media(max-width:760px){.mkt{grid-template-columns:minmax(0,1fr)}}
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 18px;align-content:start}
.fig{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:baseline;gap:0 8px;padding:9px 0;border-bottom:1px solid var(--rule)}
.fig .k{font-size:13.5px;color:var(--mut);grid-column:1/-1}
.fig b{font-size:19px;font-variant-numeric:tabular-nums}
.fig .d{font-size:13.5px;font-weight:600;text-align:right}
.chart h3{margin:0;font-size:16px}.note{margin:0 0 6px;font-size:13px;color:var(--mut)}
.row{display:grid;grid-template-columns:8.5em minmax(0,1fr) 4.4em;gap:10px;align-items:center;margin:7px 0;font-size:14px}
.row small{display:block;font-size:11.5px;color:var(--mut);line-height:1.2}
.bar{height:14px;background:var(--soft);border-radius:3px;overflow:hidden}
.bar i{display:block;height:100%;background:currentColor}
.row b{text-align:right;font-variant-numeric:tabular-nums}
.cd{aspect-ratio:16/10;border-radius:10px;background:var(--soft);padding:clamp(14px,2.2vw,22px);display:grid;align-content:center;gap:clamp(6px,1.2vw,12px)}
.cd .ck{margin:0;font-size:13px;color:var(--mut)}
.cd div{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 12px;align-items:baseline}
.cd b{font-size:clamp(20px,2.6vw,26px);line-height:1.2;font-weight:800;color:var(--acc);white-space:nowrap;font-variant-numeric:tabular-nums}
.cd span{font-size:14px;line-height:1.45;color:var(--ink)}
@media(max-width:480px){.cd{aspect-ratio:auto}.cd div{grid-template-columns:minmax(0,1fr)}}
.pv{background:var(--soft);font-size:14px;padding-block:10px;border-bottom:1px solid var(--rule)}
footer{border-top:1px solid var(--rule);padding-block:24px 48px;font-size:13px;color:var(--mut)}
footer p{margin:0 0 6px;max-width:80ch}
.arch{list-style:none;padding:0;margin:0}
.arch li{padding:14px 0;border-bottom:1px solid var(--rule)}
.arch a{font-weight:700;font-size:18px}
.arch p{margin:2px 0 0;color:var(--mut)}
:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
"""

JS = r"""
{
const fail=i=>i.closest('figure')?.classList.add('failed');
for(const i of document.querySelectorAll('img[data-f]')){
  if(i.complete&&!i.naturalWidth)fail(i);
  i.addEventListener('error',()=>fail(i));
}
const links=[...document.querySelectorAll('.links a[href^="#"]')];
if(links.length&&'IntersectionObserver'in window){
  const io=new IntersectionObserver(es=>{for(const x of es)if(x.isIntersecting){
    for(const a of links)a.toggleAttribute('aria-current',a.hash==='#'+x.target.id);}},{rootMargin:'-30% 0px -60% 0px'});
  for(const a of links){const s=document.getElementById(a.hash.slice(1));if(s)io.observe(s);}
}
}
"""


def counter_line(page_scope):
    page = ('<span>本期阅读 <b id="busuanzi_value_page_pv">—</b> 次</span> · ' if page_scope else "")
    return (f'<p class="cnt-line">{page}<span>本站累计访问 <b id="busuanzi_value_site_pv">—</b> 次</span> · '
            f'<span>访客 <b id="busuanzi_value_site_uv">—</b> 人</span></p>')


def page(title, body, desc, counter=True):
    cjs = f'<script async src="{COUNTER_JS}"></script>' if counter else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="claude:search" content="{e(desc)}">
<meta name="description" content="{e(desc)}">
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


DESC = ("一份中文每日新闻早报，分为 AI 动态、大模型公司、时政要闻和财经市场四个栏目，顶部有栏目导航和今日要点。"
        "每条重点报道先给一句加粗要点，再展开，并附原文链接；财经栏有标普 500 日 K 线图和主要市场数据。"
        "白底、细分隔线、蓝色点缀的简约版面。")


PREVIEW_NOTE = ('<div class="pv"><div class="w">这是预览页。预览环境不允许加载外部图片，所以照片在这里显示为灰色占位块；'
                '在 GitHub 网站上照片会正常显示，访问统计也会出现数字。</div></div>')


def nav(links, root):
    return (f'<nav class="bar" aria-label="栏目导航"><div class="w"><a class="logo" href="{root}index.html">{SITE_NAME}</a>'
            f'<div class="links">{links}</div></div></nav>')


def issue_html(d, root, counter=True):
    secs = d["sections"]
    links = "".join(f'<a href="#{e(s["id"])}">{e(s["name"])}</a>' for s in secs)
    links += f'<a href="{root}archive.html">往期</a>'
    top = "".join(f"<li><b>{e(k)}</b>{e(v)}</li>" for k, v in d.get("top", []))
    label = f'<span class="tag">{e(d["label"])}</span>' if d.get("label") else ""
    body = f"""{nav(links, root)}
{PREVIEW_NOTE if not counter else ""}<header class="w hd">
<p class="meta"><span>{e(cn_date(d["date"], d.get("weekday", "")))}</span>{label}</p>
<h1>{e(d["headline"])}</h1>
<p class="lede">{e(d["lede"])}</p>
{counter_line(True)}
</header>
<section class="w keys" aria-label="今日要点"><div><h2>今日要点</h2><ol>{top}</ol></div></section>
<main class="w">{"".join(section(s, i + 1) for i, s in enumerate(secs))}</main>
<footer><div class="w">
<p>{e(d.get("coverage", ""))}。{e(d["note"]) if d.get("note") else "每条内容都来自所附原文，部分条目引用的是新闻汇总页面，标明“据报道”“据称”的内容尚未得到官方确认。"}</p>
<p>{"本站每天早上自动更新。不转载新闻正文和新闻社照片；K 线图和行情数字来自所注明的公开行情数据。" if d.get("auto") else "照片只用允许转载的图片（如维基共享资源），并注明作者和许可；没有可转载照片的新闻配数据图卡。图卡和 K 线图的数字都来自所附来源。"}访问统计由第三方服务“不蒜子”提供。</p>
<p><a href="{root}archive.html">查看往期早报</a></p>
</div></footer>"""
    return page(f'{SITE_NAME} · {cn_date(d["date"])}', body, DESC, counter)


def archive_html(items):
    rows = "".join(
        f'<li><a href="briefs/{e(d["date"])}.html">{e(cn_date(d["date"], d.get("weekday", "")))}</a>'
        f'<p>{e(d["headline"])}</p></li>' for d in items)
    body = f"""{nav('<a href="index.html">最新一期</a>', "")}
<header class="w hd"><h1>往期早报</h1>{counter_line(False)}</header>
<main class="w"><ul class="arch">{rows}</ul></main>"""
    return page(f"{SITE_NAME} · 往期", body, "每日早报的往期目录，按日期列出每一期的标题和链接。")


def load_all():
    items = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.json")), reverse=True):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", os.path.basename(p)):
            with open(p, encoding="utf-8") as f:
                items.append(json.load(f))
    return items


def main():
    items = load_all()
    if not items:
        sys.exit("no data/*.json")
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(issue_html(items[0], "", counter=False))
        return
    os.makedirs(os.path.join(ROOT, "briefs"), exist_ok=True)
    for d in items:
        with open(os.path.join(ROOT, "briefs", f'{d["date"]}.html'), "w", encoding="utf-8") as f:
            f.write(issue_html(d, "../"))
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(issue_html(items[0], ""))
    with open(os.path.join(ROOT, "archive.html"), "w", encoding="utf-8") as f:
        f.write(archive_html(items))
    print(f"built {len(items)} issue(s); latest {items[0]['date']}")


if __name__ == "__main__":
    main()
