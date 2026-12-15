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
    first = f.get("src", [[None, None]])[0][1]
    return (f'<article class="feat">{figure(f.get("img"), "cover", first)}'
            f'<div class="txt"><h3>{e(f["title"])}</h3>{body}{sources(f.get("src"))}</div></article>')


def brief(b):
    date = f'<span class="date">{e(b["date"])}</span>' if b.get("date") else ""
    thumb = figure(b.get("img"), "thumb", b.get("src", [[None, None]])[0][1]) if b.get("img") else ""
    return (f'<li class="{"has" if thumb else ""}">{thumb}<div><h4>{e(b["title"])}{date}</h4>'
            f'<p>{e(b.get("body", ""))}</p>{sources(b.get("src"))}</div></li>')


def markets(m):
    if not m:
        return ""
    figs = "".join(
        f'<div class="fig"><span class="k">{e(n)}</span><b>{e(v)}</b>'
        f'<span class="d">{"▼ " if str(d).startswith("-") else ("▲ " if str(d).startswith("+") else "")}{e(str(d).lstrip("+-"))}</span></div>'
        for n, v, d in m.get("figures", []))
    bars = m.get("bars", [])
    mx = max([abs(float(v)) for _, v, _ in bars] + [0.01])
    rows = "".join(
        f'<div class="row"><span>{e(n)}<small>{e(w)}</small></span>'
        f'<div class="bar"><i style="width:{abs(float(v)) / mx * 100:.1f}%"></i></div>'
        f'<b>{float(v):+.2f}%</b></div>' for n, v, w in bars)
    return (f'<div class="mkt"><div class="figs">{figs}</div>'
            f'<div class="chart"><h3>主要股指涨跌幅</h3><p class="note">{e(m.get("asof", ""))}</p>{rows}</div>'
            f'</div>{sources(m.get("src"))}')


def section(s, i):
    feats = "".join(feature(f) for f in s.get("features", []))
    briefs = "".join(brief(b) for b in s.get("briefs", []))
    n = len(s.get("features", [])) + len(s.get("briefs", []))
    more = f'<h3 class="more">更多{e(s["name"])}</h3><ul class="briefs">{briefs}</ul>' if briefs else ""
    return (f'<section class="panel" id="{e(s["id"])}"><header class="ph-head"><span class="no">{i:02d}</span>'
            f'<div><h2>{e(s["name"])}</h2><p>{e(s.get("tagline", ""))}</p></div><span class="cnt">{n} 条</span></header>'
            f'{markets(s.get("markets"))}<div class="feats">{feats}</div>{more}</section>')


CSS = r"""
:root{color-scheme:light dark;--bg:light-dark(#e4e4df,#121211);--card:light-dark(#fff,#1d1d1b);--ink:light-dark(#141414,#efefea);--mut:light-dark(#5d5d58,#a9a9a2);--rule:light-dark(#d8d8d4,#33332f);--mast:#141414;--acc:#ffe600;--soft:light-dark(#f3f3ef,#262624)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.75 "Hanken Grotesk","Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;overflow-x:clip}
html{scroll-padding-top:72px}
a{color:inherit;text-decoration-color:var(--mut);text-underline-offset:3px}
a:hover{text-decoration-color:var(--ink)}
.w{max-width:1240px;margin:0 auto;padding-inline:max(16px,4vw)}
.mast{background:var(--mast);color:#f4f4ef;padding-block:clamp(24px,4vw,48px)}
.mast .w{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:clamp(20px,4vw,48px);align-items:center}
@media(max-width:820px){.mast .w{grid-template-columns:minmax(0,1fr)}}
.brand{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 14px}
.brand b{font-size:15px;background:var(--acc);color:#141414;padding:2px 10px;border-radius:4px}
.brand span{color:#bdbdb6;font-size:14px}
.mast h1{font-size:clamp(32px,5vw,52px);line-height:1.1;margin:0 0 14px;font-weight:800}
.mast .lede{color:#d6d6d0;margin:0 0 16px;max-width:62ch}
.cnt-line{font-size:13.5px;color:#bdbdb6;margin:0}
.cnt-line b{color:var(--acc);font-weight:700}
.mast figure{margin:0}
.mast figure a{display:block;aspect-ratio:16/10;border-radius:14px;overflow:hidden;background:#2a2a27;position:relative}
.mast figcaption{color:#a9a9a2}
.top{background:var(--card);border-bottom:1px solid var(--rule)}
.top ol{list-style:none;margin:0;padding:18px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:12px 24px;counter-reset:t}
.top li{counter-increment:t;font-size:15px;line-height:1.55;padding-left:34px;position:relative}
.top li::before{content:counter(t);position:absolute;left:0;top:1px;width:24px;height:24px;border-radius:50%;background:var(--ink);color:var(--card);font:700 13px/24px "Hanken Grotesk",sans-serif;text-align:center}
.top li b{display:block}
nav.scroll{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--rule)}
nav.scroll .w{display:flex;gap:8px;overflow-x:auto;padding-block:10px}
nav.scroll a{flex:none;text-decoration:none;font-weight:600;font-size:15px;padding:8px 16px;border-radius:999px;background:var(--card);min-height:40px;display:inline-flex;align-items:center}
nav.scroll a:hover,nav.scroll a:focus-visible{background:var(--ink);color:var(--card)}
nav.scroll a.arc{margin-left:auto;background:transparent;border:1px solid var(--rule)}
main .w{display:grid;gap:clamp(18px,3vw,32px);padding-block:clamp(18px,3vw,32px)}
.panel{background:var(--card);border-radius:20px;padding:clamp(18px,3vw,36px);box-shadow:0 1px 0 var(--rule)}
.ph-head{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:16px;align-items:start;padding-bottom:18px;margin-bottom:22px;border-bottom:2px solid var(--ink)}
.ph-head .no{font:800 clamp(30px,4vw,44px)/1 "Hanken Grotesk",sans-serif;background:var(--acc);color:#141414;padding:6px 10px;border-radius:8px}
.ph-head h2{font-size:clamp(26px,3.4vw,36px);line-height:1.15;margin:0 0 4px;font-weight:800}
.ph-head p{margin:0;color:var(--mut);max-width:70ch}
.ph-head .cnt{font-size:13.5px;color:var(--mut);white-space:nowrap;padding-top:8px}
.feats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:clamp(18px,3vw,32px)}
.feat h3{font-size:clamp(19px,2.2vw,23px);line-height:1.35;margin:14px 0 8px}
.feat p{margin:0 0 10px;max-width:70ch}
figure{margin:0}
figure a{display:block;position:relative;overflow:hidden;background:var(--soft);border-radius:12px}
figure img{display:block;width:100%;height:100%;object-fit:cover}
.cover a{aspect-ratio:16/9}
.ph{display:none;position:absolute;inset:0;align-items:end;padding:16px;font-weight:700;font-size:17px;line-height:1.4;background:linear-gradient(135deg,#d8d8d4,#bdbdb6);color:#141414}
.failed img{display:none}.failed .ph{display:flex}
figcaption{font-size:13px;color:var(--mut);margin-top:6px;line-height:1.45}
.src{font-size:13.5px;color:var(--mut);margin:6px 0 0}
.src a{color:var(--ink)}
.more{font-size:17px;margin:30px 0 4px;padding-top:18px;border-top:1px solid var(--rule)}
.briefs{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:0 32px}
.briefs li{padding:16px 0;border-bottom:1px solid var(--rule)}
.briefs li.has{display:grid;grid-template-columns:112px minmax(0,1fr);gap:14px;align-items:start}
.thumb a{aspect-ratio:1/1;border-radius:10px}
.thumb .ph{font-size:12px;padding:8px}
.thumb figcaption{font-size:11.5px;display:none}
.briefs h4{font-size:16.5px;line-height:1.45;margin:0 0 4px}
.briefs p{margin:0;font-size:15.5px;line-height:1.7}
.date{font-weight:400;font-size:12.5px;color:var(--mut);margin-left:8px;white-space:nowrap}
.mkt{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(18px,3vw,32px);margin-bottom:8px}
@media(max-width:820px){.mkt{grid-template-columns:minmax(0,1fr)}}
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.fig{background:var(--soft);border-radius:12px;padding:12px 14px;display:grid}
.fig .k{font-size:13.5px;color:var(--mut)}
.fig b{font:800 clamp(22px,2.6vw,28px)/1.2 "Hanken Grotesk",sans-serif}
.fig .d{font-size:13.5px;font-weight:600}
.chart{background:var(--soft);border-radius:12px;padding:16px 18px}
.chart h3{margin:0;font-size:17px}.note{margin:0 0 8px;font-size:13px;color:var(--mut)}
.row{display:grid;grid-template-columns:8.5em minmax(0,1fr) 4.4em;gap:10px;align-items:center;margin:9px 0;font-size:14.5px}
.row small{display:block;font-size:12px;color:var(--mut);line-height:1.2}
.bar{height:18px;background:var(--rule);border-radius:4px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--ink)}
.row b{text-align:right;font-variant-numeric:tabular-nums}
.mkt+.src{margin-bottom:24px}
.cd{aspect-ratio:16/9;border-radius:12px;background:#141414;color:#f4f4ef;padding:clamp(16px,2.4vw,26px);display:grid;align-content:center;gap:clamp(6px,1.2vw,12px)}
.cd .ck{margin:0;font-size:14px;color:#bdbdb6}
.cd div{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 14px;align-items:baseline}
.cd b{font:800 clamp(22px,3vw,32px)/1.15 "Hanken Grotesk","Noto Sans SC",sans-serif;color:#ffe600;white-space:nowrap}
.cd span{font-size:14.5px;line-height:1.45;color:#e4e4df}
@media(max-width:480px){.cd{aspect-ratio:auto}.cd div{grid-template-columns:minmax(0,1fr)}}
.pv{background:var(--acc);color:#141414;font-size:14.5px;padding-block:10px}
footer{padding-block:28px 48px;font-size:13.5px;color:var(--mut)}
footer p{margin:0 0 6px;max-width:80ch}
.arch{list-style:none;padding:0;margin:0}
.arch li{padding:14px 0;border-bottom:1px solid var(--rule)}
.arch a{font-weight:700;font-size:18px}
:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
@media(max-width:600px){.briefs li.has{grid-template-columns:84px minmax(0,1fr)}.ph-head{grid-template-columns:auto minmax(0,1fr)}.ph-head .cnt{display:none}}
"""

JS = r"""
{
const fail=i=>i.closest('figure')?.classList.add('failed');
for(const i of document.querySelectorAll('img[data-f]')){
  if(i.complete&&!i.naturalWidth)fail(i);
  i.addEventListener('error',()=>fail(i));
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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;600;700;800&family=Noto+Sans+SC:wght@400;600;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
{body}
<script>{JS}</script>
{cjs}
</body>
</html>
"""


DESC = ("一份中文每日新闻早报，分为 AI 科技动态、前沿模型公司、政治新闻和财经报告四个独立栏目。"
        "每个栏目有两条配图的重点报道和若干简讯，财经栏有主要股指涨跌图和市场数据，每条都附原文链接。"
        "黑色报头、灰白底色、白色栏目卡片，亮黄色点缀，类似新闻网站的晨报版面。")


PREVIEW_NOTE = ('<div class="pv"><div class="w">这是预览页。预览环境不允许加载外部图片，所以照片在这里显示为灰色占位块；'
                '在 GitHub 网站上照片会正常显示，访问统计也会出现数字。</div></div>')


def issue_html(d, root, counter=True):
    secs = d["sections"]
    nav = "".join(f'<a href="#{e(s["id"])}">{e(s["name"])}</a>' for s in secs)
    nav += f'<a class="arc" href="{root}archive.html">往期</a>'
    top = "".join(f"<li><b>{e(k)}</b>{e(v)}</li>" for k, v in d.get("top", []))
    cover = d.get("cover")
    cov = figure(cover, "", cover.get("link")) if cover else ""
    label = f'<span>{e(d["label"])}</span>' if d.get("label") else ""
    body = f"""<header class="mast"><div class="w">
<div>
<p class="brand"><b>{SITE_NAME}</b><span>{e(cn_date(d["date"], d.get("weekday", "")))}</span>{label}</p>
<h1>{e(d["headline"])}</h1>
<p class="lede">{e(d["lede"])}</p>
{counter_line(True)}
</div>
{cov}
</div></header>
{PREVIEW_NOTE if not counter else ""}<div class="top"><div class="w"><ol>{top}</ol></div></div>
<nav class="scroll" aria-label="栏目"><div class="w">{nav}</div></nav>
<main><div class="w">{"".join(section(s, i + 1) for i, s in enumerate(secs))}</div></main>
<footer><div class="w">
<p>{e(d.get("coverage", ""))}。每条内容都来自所附原文，部分条目引用的是新闻汇总页面，标明“据报道”“据称”的内容尚未得到官方确认。</p>
<p>照片只用允许转载的图片（如维基共享资源），并在下方注明作者和许可；没有可转载照片的新闻配数据图卡，数字都来自所附原文。访问统计由第三方服务“不蒜子”提供。</p>
<p><a href="{root}archive.html">查看往期早报</a></p>
</div></footer>"""
    return page(f'{SITE_NAME} · {cn_date(d["date"])}', body, DESC, counter)


def archive_html(items):
    rows = "".join(
        f'<li><a href="briefs/{e(d["date"])}.html">{e(cn_date(d["date"], d.get("weekday", "")))}</a>'
        f'<p>{e(d["headline"])}</p></li>' for d in items)
    body = f"""<header class="mast"><div class="w" style="grid-template-columns:minmax(0,1fr)">
<div><p class="brand"><b>{SITE_NAME}</b><span>往期</span></p><h1>往期早报</h1>{counter_line(False)}</div>
</div></header>
<nav class="scroll"><div class="w"><a href="index.html">回到最新一期</a></div></nav>
<main><div class="w"><section class="panel"><ul class="arch">{rows}</ul></section></div></main>"""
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
