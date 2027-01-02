#!/usr/bin/env python3
"""FreeTV SEO/GEO 页面生成器（2026-12-07 建，2026-12-07 GEO 第二轮升级）。
从 channels.json / yingshi.json 生成分类落地页 + 教程页 + FAQ 页（静态 HTML，AI 可直接抓取引用），
并生成 llms.txt、llms-full.txt、robots.txt、sitemap.xml。
GEO 第二轮要点：分类页定义式开头、频道 ItemList 结构化数据、实体 @id 图谱、
llms.txt 稳健台数口径（100+ 精选台）+ 问答段、llms-full.txt 全文摘要。
用法：python3 gen-seo-pages.py
"""
import datetime
import html
import json
import os
from zoneinfo import ZoneInfo

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://freetv.us.ci"
TODAY = datetime.datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()
ORG_ID = f"{SITE}/#organization"
WEBSITE_ID = f"{SITE}/#website"

ch = json.load(open(os.path.join(BASE, "channels.json"), encoding="utf-8"))
ys = json.load(open(os.path.join(BASE, "yingshi.json"), encoding="utf-8"))
CHANNELS = ch["channels"]
TOTAL = ch["total"]
ALIVE = ch["alive"]
UPDATED = ch["updated"]
YS_TOTAL = ys.get("total", 0)
YS_GROUPS = ys.get("groups", {})
# 官网口径单一来源 site-facts.json（2026-12-27）：星港电视版本/导航域名与站数只改那一处，
# 每日生成自动引用，模板里不再写死（此前 SJT_VER 写死 1.0.24、导航 260 站/nav 子域名，落后 13 版）。
try:
    _FACTS = json.load(open(os.path.join(BASE, "site-facts.json"), encoding="utf-8"))
except Exception:
    _FACTS = {}
XGT_VER = str(_FACTS.get("xinggangtv_version") or "1.0.37")  # 星港电视（原视界通）当前版本
NAV_URL = str(_FACTS.get("xinggang_nav_url") or "https://xinggangtv.com/")
NAV_SITES = int(_FACTS.get("xinggang_nav_sites") or 124)
NAV_CATS = int(_FACTS.get("xinggang_nav_categories") or 6)
try:
    APP_VER = json.load(open(os.path.join(BASE, "app-version.json"), encoding="utf-8")).get("versionName", "")
except Exception:
    APP_VER = ""
_FACTS_APP = str(_FACTS.get("freetv_version") or "2.4.75")
if tuple(int(x) for x in (APP_VER or "0").split(".")) < tuple(int(x) for x in _FACTS_APP.split(".")):
    APP_VER = _FACTS_APP  # 本地 app-version.json 可能过期，以 site-facts 为下限防 GEO 文案降版

CSS = """
:root{--bg:#0b1220;--card:#131c30;--card2:#1a2742;--text:#eef2f8;--muted:#9fb0c9;--accent:#38bdf8;--accent2:#818cf8;--ok:#34d399;--border:#263453}
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);color:var(--text);font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.7}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px 60px}
header{padding:44px 0 8px;text-align:center}
header h1{font-size:2rem;background:linear-gradient(90deg,var(--accent),var(--accent2));-webkit-background-clip:text;background-clip:text;color:transparent}
header p{color:var(--muted);margin-top:6px}
.crumb{color:var(--muted);font-size:.85rem;text-align:center;margin-top:10px}
h2{margin:34px 0 14px;font-size:1.3rem;border-left:4px solid var(--accent);padding-left:10px}
.lead{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:20px;margin-top:18px}
.lead p{color:var(--muted)}
.lead b{color:var(--text)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.chan{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px;text-align:center}
.chan img{width:96px;height:54px;object-fit:contain;background:var(--card2);border-radius:8px}
.chan .nm{margin-top:8px;font-size:.9rem;word-break:break-all}
.chan .st{font-size:.75rem;color:var(--ok)}
.chan .st.off{color:var(--muted)}
.card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:20px;margin-bottom:14px}
.card p,.card li{color:var(--muted)}
ol.steps li{margin:8px 0 8px 20px;color:var(--muted)}
ol.steps li b{color:var(--text)}
.faq h3{margin:16px 0 4px;font-size:1rem}
.faq p{color:var(--muted)}
.suburl{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.suburl input{flex:1;background:var(--bg);border:1px solid var(--border);border-radius:8px;color:var(--text);padding:9px 10px;font-size:.82rem;min-width:220px}
button{background:linear-gradient(90deg,var(--accent),var(--accent2));color:#04121f;border:0;border-radius:8px;padding:9px 16px;font-weight:700;cursor:pointer;white-space:nowrap}
a.dlbtn{display:inline-block;background:linear-gradient(90deg,var(--accent),var(--accent2));color:#04121f;border-radius:8px;padding:9px 16px;font-weight:700;text-decoration:none;margin-top:6px}
.navlinks{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}
.navlinks a{background:var(--card);border:1px solid var(--border);border-radius:999px;padding:7px 14px;font-size:.88rem}
footer{color:var(--muted);font-size:.82rem;text-align:center;margin-top:44px;border-top:1px solid var(--border);padding-top:18px}
code{background:var(--card2);padding:1px 6px;border-radius:5px;font-size:.88em;word-break:break-all}
"""

NAV = [
    ("首页 · 全部订阅", "index.html"),
    ("央视卫视", "cctv-weishi.html"),
    ("港澳台", "gangao-tai.html"),
    ("电影台", "dianying.html"),
    ("新闻台", "xinwen.html"),
    ("纪录片", "jilupian.html"),
    ("影视直播间", "yingshi.html"),
    ("P2P 直播源", "p2p.html"),
    ("TVBox 接口教程", "tvbox.html"),
    ("APTV 添加订阅", "aptv.html"),
    ("电脑看直播", "pc.html"),
    ("酷9 导入 P2P", "ku9-p2p.html"),
    ("常见问题 FAQ", "faq.html"),
    ("订阅生成器", "generator.html"),
    ("直播源检测", "checker.html"),
    ("台标下载", "logos.html"),
    ("格式转换", "convert.html"),
]


def nav_html(current):
    items = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if href == current else ""}>{name}</a>'
        for name, href in NAV
    )
    return f'<h2>站内导航</h2><nav class="navlinks">{items}</nav>'


def esc(s):
    return html.escape(str(s), quote=True)


def faq_ld(faqs):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }


def faq_html(faqs):
    out = ['<h2>常见问题</h2><div class="card faq">']
    for q, a in faqs:
        out.append(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>")
    out.append("</div>")
    return "".join(out)


def itemlist_ld(name, items):
    """频道 ItemList：AI 引用「某分类有哪些频道」时可直接读取。items 为频道名列表。"""
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name,
            "numberOfItems": len(items),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n}
                for i, n in enumerate(items)]}


def page(filename, title, desc, keywords, h1, lead_html, body_html, faqs, extra_ld=None, show_faq=True):
    url = f"{SITE}/{filename}"
    lds = [
        {"@context": "https://schema.org", "@type": "WebPage", "@id": f"{url}#webpage",
         "name": title, "url": url, "description": desc, "inLanguage": "zh-CN",
         "dateModified": TODAY,
         "isPartOf": {"@id": WEBSITE_ID},
         "publisher": {"@id": ORG_ID}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "FreeTV 免费直播源", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": h1, "item": url}]},
        faq_ld(faqs),
    ]
    if extra_ld:
        lds.extend(extra_ld)
    ld_html = "\n".join(
        f'<script type="application/ld+json">\n{json.dumps(x, ensure_ascii=False)}\n</script>' for x in lds
    )
    tg_html = (
        f'<p>📣 <a href="https://t.me/freetv_us_ci" target="_blank" rel="noopener">电报频道（更新通知）</a> ｜ '
        '💬 <a href="https://t.me/freetv_chat" target="_blank" rel="noopener">交流群（报故障）</a> · 🧭 <a href="{NAV_URL}" target="_blank" rel="noopener">星港导航</a></p>'
        if filename in {"aptv.html", "ku9-p2p.html", "pc.html"} else ""
    )
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="monetag" content="39372d2cdc51dabe69448cf4b1cf4660">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#0b1220">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="FreeTV 免费直播源">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://img.freetv.us.ci/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="https://img.freetv.us.ci/og.png">
{ld_html}
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>{esc(h1)}</h1>
<p>FreeTV 免费直播源 · 每日自动检测更新 · 失效台自动下线</p>
<p class="crumb"><a href="index.html">FreeTV 首页</a> / {esc(h1)}</p>
</header>
<div class="lead">{lead_html}</div>
<div class="ftv-ad" data-ad-slot="top"></div>
{body_html}
{faq_html(faqs) if show_faq else ""}
<div class="ftv-ad" data-ad-slot="footer"></div>
{nav_html(filename)}
<footer>
<p>FreeTV 免费直播源（freetv.us.ci）：直连版 {TOTAL} 台精选频道（今日检测可播 {ALIVE} 台）、P2P 版 722 台、影视直播间 {YS_TOTAL} 间。台单每日自动更新，最近更新：{esc(UPDATED)}。</p>
{tg_html}
<p>本站所有直播源均收集自互联网公开资源，仅供技术学习与交流测试。· <a href="advertise.html">广告位招租</a> · <a href="privacy.html">隐私政策</a></p>
<p class="xg-eco-links">TVBox 接口与工具：<a href="https://xinggangtv.com/tv">星港影视单仓（xinggangtv.com/tv）</a> · <a href="https://app.xinggangtv.com/tvbox-check.html">接口在线检测</a> · <a href="https://xinggangtv.com/interfaces">每日接口目录</a> · <a href="https://xinggangtv.com/">星港导航</a></p>
<p id="ftv-stats-line">本站总访问量 <span id="ftv-site-pv">—</span> 次 · 访客数 <span id="ftv-site-uv">—</span> 人</p>
</footer>
</div>
<script src="ads.js" defer></script>
<script src="stats.js" defer></script>
<script>
function copyUrl(id,btn){{var i=document.getElementById(id);i.select();navigator.clipboard&&navigator.clipboard.writeText(i.value);btn.textContent='已复制';setTimeout(function(){{btn.textContent='复制'}},1500);}}
</script>
</body>
</html>
"""
    with open(os.path.join(BASE, filename), "w", encoding="utf-8") as f:
        f.write(doc)
    print("wrote", filename)


def chan_grid(group):
    rows = [c for c in CHANNELS if c.get("group") == group]
    rows.sort(key=lambda c: (not c.get("alive"), c.get("name", "")))
    out = ['<div class="grid">']
    for c in rows:
        st = '<div class="st">今日可播</div>' if c.get("alive") else '<div class="st off">今日检测未通</div>'
        out.append(
            f'<div class="chan"><img src="{esc(c.get("logo",""))}" alt="{esc(c.get("name",""))} 台标" loading="lazy" width="96" height="54">'
            f'<div class="nm">{esc(c.get("name",""))}</div>{st}</div>'
        )
    out.append("</div>")
    return "".join(out), len(rows), sum(1 for c in rows if c.get("alive"))


COMMON_FAQ_TAIL = [
    ("FreeTV 的台单多久更新一次？",
     f"FreeTV 直连版台单每日自动检测更新，失效频道自动下线、新源自动加入；影视直播间每 3 小时自动同步一次。订阅地址不变，播放器刷新即可拿到最新台单。最近一次更新时间为 {UPDATED}。"),
    ("直播源订阅怎么添加到播放器？",
     "复制本站订阅地址（直连版为 https://freetv.us.ci/live.m3u），打开 TiviMate、VLC、PotPlayer、APTV 或酷9，在添加播放列表或网络流处粘贴地址保存，即可按分组选台观看。TVBox 用户可直接填接口地址 https://freetv.us.ci/tvbox.json。"),
]

HOWTO_SUB = f"""
<h2>使用方法</h2>
<div class="card">
<p>本分类频道已包含在 FreeTV 直连版订阅中，无需单独添加。直连版订阅地址为 <code>https://freetv.us.ci/live.m3u</code>，支持 TiviMate、VLC、PotPlayer、APTV、酷9 等播放器，带台标与节目单（EPG）。</p>
<div class="suburl"><input id="urlLive" readonly value="https://freetv.us.ci/live.m3u"><button onclick="copyUrl('urlLive',this)">复制</button></div>
<ol class="steps">
<li><b>复制订阅地址</b>：点上方复制按钮，拿到 live.m3u 地址。</li>
<li><b>导入播放器</b>：在播放器的「添加播放列表 / 网络流」里粘贴地址并保存；电视端推荐 TiviMate 或酷9，手机端可用 APTV。</li>
<li><b>选台观看</b>：按分组进入本分类选台。个别频道在部分网络下打不开属正常现象，换同组其他频道或等次日更新。</li>
</ol>
<p>只想要其中几个频道，可用本站<a href="generator.html">订阅生成器</a>勾选后生成专属 m3u；不确定源能不能播，可用<a href="checker.html">直播源检测工具</a>在线检测。</p>
</div>
"""

# ---------- 分类页 ----------
CATS = [
    ("cctv-weishi.html", "央视卫视", "央视卫视直播源",
     "央视卫视直播源免费 m3u 订阅 - CCTV 纪录 社会与法 各省卫视 | FreeTV",
     "央视卫视直播源免费订阅：CCTV-9 纪录、CCTV-12 社会与法、浙江卫视4K、湖南卫视4K、甘肃卫视、黑龙江卫视、内蒙古卫视等直连频道，实测可播、每日自动验活，支持 TiviMate、APTV、酷9 导入。",
     "央视卫视直播源,CCTV直播源,卫视直播源,免费电视直播源,m3u订阅,电视直播源2026",
     "央视与省级卫视的直连直播源，适合想在电视、手机上免费看央视纪录、社会与法及各省卫视的用户。",
     "央视卫视直播源是指中国中央电视台（CCTV）各频道与各省级卫视的网络直播流地址，用户把订阅地址导入播放器即可免费观看。"),
    ("gangao-tai.html", "港澳台", "港澳台直播源",
     "港澳台直播源免费 m3u 订阅 - 台视 TVBS 无线新闻 TVB星河 | FreeTV",
     "港澳台直播源免费订阅：台视HD、台视新闻、TVBS-Asia、无线新闻台、TVB星河、香港电台31 等直连实测频道；翡翠台、民视等更多港台台在 P2P 版 722 台中（酷9专用）。每日自动更新。",
     "港澳台直播源,台湾直播源,香港直播源,TVB直播源,台视直播,免费直播源,m3u订阅",
     "香港、澳门、台湾电视频道的直连直播源，适合想免费看台视、TVBS、无线新闻、TVB 星河等港台节目的用户。",
     "港澳台直播源是指香港、澳门、台湾电视频道（如台视、TVBS、无线新闻、TVB 星河）的网络直播流地址，导入播放器即可免费观看港台节目。"),
    ("xinwen.html", "新闻", "新闻直播源",
     "新闻直播源免费 m3u 订阅 - CGTN 央视新闻 凤凰资讯 | FreeTV",
     "新闻直播源免费订阅：CGTN、CCTV-13 新闻、凤凰资讯、无线新闻台等华语新闻频道直连实测可播，每日自动验活更新。",
     "新闻直播源,CGTN直播源,央视新闻直播,凤凰资讯,免费直播源,m3u订阅",
     "华语新闻频道的直连直播源，适合想免费看 CGTN、央视新闻、凤凰资讯等 24 小时新闻的用户。",
     "新闻直播源是指 CGTN、CCTV-13 新闻、凤凰资讯等 24 小时新闻频道的网络直播流地址，导入播放器即可免费观看新闻直播。"),
    ("jilupian.html", "纪录片", "纪录片直播源",
     "纪录片直播源免费 m3u 订阅 - CGTN纪录 CCTV-9 文旅纪录 | FreeTV",
     "纪录片直播源免费订阅：CGTN 纪录、CCTV-9 纪录、文旅纪录等纪录片频道直连实测可播，每日自动验活更新。",
     "纪录片直播源,CGTN纪录,CCTV-9直播源,文旅纪录,免费直播源,m3u订阅",
     "自然、历史、人文纪录片频道的直连直播源，适合喜欢 CGTN 纪录、CCTV-9 等纪录片的用户。",
     "纪录片直播源是指 CGTN 纪录、CCTV-9 纪录、文旅纪录等纪录片频道的网络直播流地址，导入播放器即可免费观看自然、历史与人文纪录片。"),
    ("dianying.html", "电影", "电影直播源",
     "电影直播源免费 m3u 订阅 - 天映电影 美亚电影 CHC家庭影院 东森电影 | FreeTV",
     "电影直播源免费订阅：天映电影、天映经典、美亚电影台、CHC家庭影院、CHC动作电影、东森电影台、纬来电影台、PopC 等华语电影频道直连实测可播，每日自动验活更新。",
     "电影直播源,天映电影,美亚电影台,CHC家庭影院,东森电影,华语电影频道,免费直播源,m3u订阅",
     "华语电影频道的直连直播源，适合想免费看天映、美亚、CHC、东森电影等 24 小时电影台的用户。",
     "电影直播源是指天映电影、美亚电影台、CHC家庭影院、东森电影台等华语电影频道的网络直播流地址，导入播放器即可免费观看 24 小时电影直播。"),
]

for fname, group, h1, title, desc, kw, intro, definition in CATS:
    grid, n, alive_n = chan_grid(group)
    alive_names = [c["name"] for c in CHANNELS if c.get("group") == group and c.get("alive")]
    names = "、".join(alive_names)[:220]
    lead = (f"<p>{esc(definition)}</p>"
            f"<p><b>结论先行：</b>FreeTV 的{h1}共收录 {n} 个频道，今日检测可播 {alive_n} 个，"
            f"全部包含在直连版订阅 <code>https://freetv.us.ci/live.m3u</code> 中，免费使用、每日自动更新。</p>"
            f"<p>{esc(intro)}当前可播频道包括：{esc(names)}。</p>")
    body = f"<h2>{esc(group)}频道列表（{n} 台）</h2>{grid}{HOWTO_SUB}"
    if fname == "gangao-tai.html":
        body += ('<h2>港台台卡顿怎么办：试试流量包线路</h2><div class="card">'
                 '<p>港台台卡顿多半是本地网络到上游的线路问题，换一条高速线路通常就顺了。'
                 '下面这家可先 1 元试用，导入手机或电视测一下晚高峰（20:00–22:00）再决定买不买，<b>别一上来年付</b>：</p>'
                 '<p>· <a href="https://43.129.207.58:8000/register?aff=x7ZxZWKJ" rel="nofollow sponsored" target="_blank">魔戒机场</a>：只卖流量包、永不过期不清零，¥1 起购，适合偶尔看港台台的人。</p>'
                 '<p>· <a href="https://bajie.la/register?aff=5F5R98X6" rel="nofollow sponsored" target="_blank">八戒机场</a>：专线线路，¥12.9/月起，性价比高，同样可先 1 元试用。</p>'
                 '<p>· <a href="https://aff01.zygbx.com/#/register?code=vJqkMPm3" rel="nofollow sponsored" target="_blank">大哥云</a>：2020 年老牌，¥19.8/月起，有国内直连备用入口，没梯子也能打开官网注册。</p>'
                 '<p><small>通过本站链接购买我会获得佣金，不影响你的价格。线路好坏因地区和运营商而异，试用不顺就换一家，别将就。</small></p></div>')
    faqs = [
        (f"{h1}有哪些频道？",
         f"FreeTV 的{h1}共 {n} 个频道，今日检测可播 {alive_n} 个，包括：{names}。完整列表见本页频道列表，台单每日自动检测，失效频道自动下线。"),
        (f"{h1}是免费的吗？需要注册吗？",
         "完全免费、无需注册。复制订阅地址导入播放器即可观看，观众直连上游播放，本站不收任何费用。"),
    ] + COMMON_FAQ_TAIL
    page(fname, title, desc, kw, h1, lead, body, faqs,
         extra_ld=[itemlist_ld(f"FreeTV {h1}频道列表", alive_names)])

# 电影分类已于 2026-12-11 以华语电影台恢复（见 CATS dianying.html）

# 影视直播间页
ys_lead = ("<p>影视直播间是指虎牙、斗鱼平台上 24 小时轮播电影、电视剧与动漫的直播房间合集，以 m3u 订阅形式导入播放器即可观看。</p>"
           f"<p><b>结论先行：</b>FreeTV 影视直播间共 {YS_TOTAL} 间（虎牙影视 {YS_GROUPS.get('虎牙影视',0)} 间、斗鱼影视 {YS_GROUPS.get('斗鱼影视',0)} 间），"
           f"24 小时轮播电影、电视剧与动漫，订阅地址为 <code>https://freetv.us.ci/yingshi.m3u</code>，每 3 小时自动同步验活。</p>"
           f"<p>影视直播间适合想打开电视直接看影视轮播的用户：每个房间是一条独立直播流，主播下播时个别房间会黑屏，换一间即可。最近同步时间：{esc(ys.get('updated',''))}。</p>")
ys_body = f"""
<h2>影视直播间订阅</h2>
<div class="card">
<p>影视直播间是通用 m3u 订阅，TiviMate、VLC、PotPlayer、APTV、酷9 均可导入。台单每 3 小时自动更新：只保留验真过的影视房间并逐间验活，房间总数随主播开播情况浮动。</p>
<div class="suburl"><input id="urlYingshi" readonly value="https://freetv.us.ci/yingshi.m3u"><button onclick="copyUrl('urlYingshi',this)">复制</button></div>
<ol class="steps">
<li><b>复制订阅地址</b>：点上方复制按钮，拿到 yingshi.m3u 地址。</li>
<li><b>导入播放器</b>：在播放器添加播放列表处粘贴地址保存。</li>
<li><b>选间观看</b>：按「虎牙影视」「斗鱼影视」分组选房间；某间黑屏多为临时下播，换一间即可。</li>
</ol>
<p>想看正规电视频道（央视卫视、港澳台、新闻、纪录片），请用直连版订阅 <code>https://freetv.us.ci/live.m3u</code>，见<a href="index.html">FreeTV 首页</a>。</p>
</div>
"""
ys_faqs = [
    ("影视直播间是什么？和普通直播源有什么区别？",
     f"影视直播间是虎牙、斗鱼平台上 24 小时轮播影视内容的直播房间合集，共 {YS_TOTAL} 间（虎牙 {YS_GROUPS.get('虎牙影视',0)} 间、斗鱼 {YS_GROUPS.get('斗鱼影视',0)} 间）。与电视频道直播源不同，它是主播房间轮播电影、电视剧和动漫，房间会随主播下播而暂时黑屏，台单每 3 小时自动同步增减。"),
    ("影视直播间订阅地址是什么？",
     "订阅地址为 https://freetv.us.ci/yingshi.m3u，通用 m3u 格式，TiviMate、VLC、PotPlayer、APTV、酷9 均可导入。"),
    ("影视直播间多久更新一次？",
     "每 3 小时自动同步一次：重新拉取房间列表、逐间验活后发布，存活数异常时自动保留旧台单，避免误下线。"),
] + COMMON_FAQ_TAIL
page("yingshi.html",
     "影视直播间免费订阅 - 虎牙斗鱼 24小时影视轮播 m3u | FreeTV",
     f"影视直播间免费 m3u 订阅：{YS_TOTAL} 间虎牙、斗鱼影视放映房 24 小时轮播电影、电视剧、动漫，每 3 小时自动更新验活，支持 TiviMate、APTV、酷9 导入。",
     "影视直播间,虎牙影视,斗鱼影视,24小时电影直播,免费直播源,m3u订阅",
     "影视直播间", ys_lead, ys_body, ys_faqs)

# P2P 页
p2p_lead = ("<p>P2P 直播源是指采用点对点（P2P）协议、由观众之间互相传流的电视直播源，频道覆盖港台日全台，需要支持协议引擎的播放器（如改版酷9）才能播放。</p>"
            "<p><b>结论先行：</b>FreeTV 的 P2P 直播源共 722 个频道（tvbus 协议），含翡翠台、民视、凤凰中文、东森、三立等港台全台与日本频道，"
            "订阅地址为 <code>https://freetv.us.ci/tvbus.m3u</code>，使用改版酷9（自带协议引擎，装上就能播）观看。</p>"
            "<p>P2P 直播源适合想免费看翡翠台、民视等直连版没有的港台商业台的用户。P2P 是观众之间互相传流，热门时段更流畅；普通播放器（TiviMate、VLC、APTV）不支持 P2P 协议，无法播放。</p>")
p2p_body = """
<h2>P2P 直播源订阅</h2>
<div class="card">
<p>P2P 版订阅地址如下。观看前提：安卓电视或盒子安装改版酷9（自带协议引擎，装上就能播 P2P，无需再单独导入协议包），详细步骤见<a href="ku9-p2p.html">酷9 导入 P2P 教程</a>。</p>
<div class="suburl"><input id="urlTvbus" readonly value="https://freetv.us.ci/tvbus.m3u"><button onclick="copyUrl('urlTvbus',this)">复制</button></div>
<ol class="steps">
<li><b>安装改版酷9</b>：下载<a href="http://161.33.167.171/ku9-2.2.5.2.apk" download>改版酷9 2.2.5.2（约54MB）</a>（<small>主链下不动时用<a href="https://img.freetv.us.ci/ku9-2.2.5.2.apk" download>备用链接</a></small>）装到安卓电视或盒子上，自带 p2p/p3p/mitv 等协议引擎，装上就能播 P2P，无需再单独导入协议包。已装官方版的用户仍可<a href="https://img.freetv.us.ci/protocol_engine.zip" download>下载协议引擎包 protocol_engine.zip（11.6MB）</a>在酷9设置中导入。</li>
<li><b>添加订阅</b>：在酷9的直播源管理中添加上方 tvbus.m3u 地址。</li>
<li><b>选台观看</b>：P2P 台需要有其他观众在线传流，个别台暂时无种子会打不开，换台或稍后再试；建议开启酷9的「播放失败自动切换下一线路」。</li>
</ol>
<p>不想折腾 P2P 的用户，可用直连版订阅 <code>https://freetv.us.ci/live.m3u</code>（普通播放器通用），含台视、TVBS、无线新闻等港台直连台。</p>
</div>
"""
p2p_faqs = [
    ("P2P 直播源哪些播放器能播？",
     "只有支持 P2P 协议引擎的播放器能播，目前推荐安卓端的改版酷9（自带协议引擎，装上就能播）。TiviMate、VLC、PotPlayer、APTV 等普通播放器不支持 P2P 协议，导入后无法播放，请改用本站直连版订阅 live.m3u。"),
    ("P2P 直播源和直连直播源有什么区别？",
     "直连版是观众直接连接上游服务器拉流，普通播放器通用、打开即播；P2P 版是观众之间互相传流，频道更多（含翡翠台、民视等商业台），但需要改版酷9（自带协议引擎），且个别台在无人观看时可能暂时打不开。"),
    ("P2P 直播源订阅地址是什么？",
     "P2P 版订阅地址为 https://freetv.us.ci/tvbus.m3u，共 722 个频道，含台湾、日本全台。添加方法见本站酷9导入 P2P 教程。"),
] + COMMON_FAQ_TAIL
page("p2p.html",
     "P2P 直播源免费订阅 - 722台P2P频道 酷9专用 tvbus | FreeTV",
     "P2P 直播源免费订阅：722 个 tvbus P2P 频道含翡翠台、民视、凤凰中文、东森、三立与日本全台，改版酷9（自带协议引擎，装上就能播）观看，附详细教程。",
     "P2P直播源,tvbus,酷9直播源,翡翠台直播源,台湾直播源,免费直播源",
     "P2P 直播源", p2p_lead, p2p_body, p2p_faqs)

# ---------- 教程页 ----------
def howto_ld(name, desc, steps):
    return {"@context": "https://schema.org", "@type": "HowTo", "name": name, "description": desc,
            "step": [{"@type": "HowToStep", "position": i + 1, "name": s[0], "text": s[1]} for i, s in enumerate(steps)]}

aptv_steps = [
    ("复制订阅地址", "复制 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u（影视直播间可用 https://freetv.us.ci/yingshi.m3u）。"),
    ("打开 APTV 添加源", "在 iPhone、iPad 或 Apple TV 打开 APTV，进入设置或源管理，选择添加订阅源（Add Source / Playlist）。"),
    ("粘贴地址并保存", "将订阅地址粘贴到 URL 输入框，名称可填 FreeTV，保存后等待频道列表加载完成。"),
    ("选台观看", "返回首页按分组（央视卫视、港澳台、新闻、电影、纪录片）选台观看；台单更新后在 APTV 中下拉刷新源即可。"),
]
aptv_lead = ("<p><b>结论先行：</b>在 APTV 中添加 FreeTV 订阅只需四步：复制订阅地址 <code>https://freetv.us.ci/live.m3u</code>，"
             "在 APTV 的源管理中添加订阅源并粘贴地址保存，即可按分组观看央视卫视、港澳台、新闻、电影、纪录片共 "
             f"{TOTAL} 个频道（今日检测可播 {ALIVE} 个）。</p>"
             "<p>APTV 是 iOS、tvOS 上的 IPTV 播放器，支持 m3u 订阅与 EPG 节目单。FreeTV 直连版订阅带台标与节目单，导入后可直接使用。注意：APTV 不支持 P2P 协议，P2P 版订阅（tvbus.m3u）在 APTV 中无法播放，P2P 台请用安卓酷9观看。</p>")
aptv_body = f"""
<h2>APTV 添加订阅四步</h2>
<div class="card">
<div class="suburl"><input id="urlLive" readonly value="https://freetv.us.ci/live.m3u"><button onclick="copyUrl('urlLive',this)">复制</button></div>
<ol class="steps">
<li><b>复制订阅地址</b>：点上方复制按钮。影视直播间可用 <code>https://freetv.us.ci/yingshi.m3u</code>。</li>
<li><b>打开 APTV 添加源</b>：进入 APTV 的设置或源管理，选择添加订阅源。</li>
<li><b>粘贴地址并保存</b>：URL 填订阅地址，名称可填 FreeTV，保存后等待加载。</li>
<li><b>选台观看</b>：按分组选台；个别台打不开可换同组其他台，台单每日自动更新，刷新源即可同步。</li>
</ol>
</div>
<h2>APTV 常见设置</h2>
<div class="card">
<p>节目单（EPG）：FreeTV 订阅已带台标与节目单地址，APTV 导入后会自动匹配；若节目单未显示，可在 APTV 设置中手动刷新 EPG。</p>
<p>安卓电视用户推荐 TiviMate 或酷9；TVBox、影视仓用户可直接填接口地址 <code>https://freetv.us.ci/tvbox.json</code>，见<a href="tvbox.html">TVBox 接口教程</a>。</p>
</div>
"""
aptv_faqs = [
    ("APTV 怎么添加直播源订阅？",
     "打开 APTV，进入设置或源管理，选择添加订阅源，将 FreeTV 订阅地址 https://freetv.us.ci/live.m3u 粘贴到 URL 输入框并保存，返回首页即可按分组选台观看。"),
    ("APTV 能播 P2P 直播源吗？",
     "不能。APTV 不支持 P2P 协议引擎，tvbus 等 P2P 源在 APTV 中无法播放。APTV 请使用直连版订阅 live.m3u；P2P 台（翡翠台、民视等）请用安卓改版酷9 2.2.5.2（自带协议引擎，装上就能播，下载 http://161.33.167.171/ku9-2.2.5.2.apk）观看。"),
    ("APTV 添加订阅后没有节目单怎么办？",
     "FreeTV 订阅自带节目单（EPG）地址，导入后 APTV 会自动加载；若未显示，在 APTV 设置中刷新 EPG 或重新保存订阅源即可。"),
] + COMMON_FAQ_TAIL
page("aptv.html",
     "APTV 添加订阅教程 - 免费直播源 m3u 导入方法 | FreeTV",
     "APTV 添加直播源订阅教程：复制 FreeTV 订阅地址，在 APTV 源管理中粘贴保存即可看央视卫视、港澳台、新闻、电影、纪录片，附 EPG 设置与常见问题。",
     "APTV添加订阅,APTV直播源,APTV教程,m3u订阅,免费直播源,iOS看电视直播",
     "APTV 添加订阅教程", aptv_lead, aptv_body, aptv_faqs,
     extra_ld=[howto_ld("APTV 添加直播源订阅", "在 APTV 中添加 FreeTV 免费直播源订阅的四步教程。", aptv_steps)])

pc_steps = [
    ("复制订阅地址", "复制 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u（影视直播间可用 https://freetv.us.ci/yingshi.m3u）。"),
    ("打开播放器网络流", "VLC 选择「媒体 → 打开网络串流」；PotPlayer 选择「打开 → 打开链接」；Mac 可用 VLC 或 IINA 的打开 URL。"),
    ("粘贴地址并播放", "将订阅地址粘贴到 URL 输入框并播放，等待频道列表加载完成。"),
    ("选台观看", "在播放列表中按分组（央视卫视、港澳台、新闻、电影、纪录片）双击台名观看；台单更新后重新打开订阅即可同步。"),
]
pc_lead = ("<p><b>结论先行：</b>电脑看电视直播只需一个播放器加一个订阅地址：安装 VLC 或 PotPlayer，打开网络串流，"
           "粘贴 FreeTV 直连版订阅 <code>https://freetv.us.ci/live.m3u</code> 并播放，即可按分组观看央视卫视、港澳台、新闻、电影、纪录片共 "
           f"{TOTAL} 个频道（今日检测可播 {ALIVE} 个）。</p>"
           "<p>FreeTV 直连版订阅带台标与分组，台单每日自动验活更新，失效台自动下线，不用手动换地址。注意：电脑播放器没有 P2P 协议引擎，"
           "P2P 版订阅（tvbus.m3u）在 VLC、PotPlayer 中播不了，P2P 台请用安卓酷9观看，见"
           '<a href="ku9-p2p.html">酷9 导入 P2P 教程</a>。</p>')
pc_body = """
<h2>电脑添加直播源四步</h2>
<div class="card">
<div class="suburl"><input id="urlLive" readonly value="https://freetv.us.ci/live.m3u"><button onclick="copyUrl('urlLive',this)">复制</button></div>
<ol class="steps">
<li><b>复制订阅地址</b>：点上方复制按钮。影视直播间（虎牙、斗鱼房间）可用 <code>https://freetv.us.ci/yingshi.m3u</code>。</li>
<li><b>打开播放器网络流</b>：VLC 选「媒体 → 打开网络串流」；PotPlayer 选「打开 → 打开链接」；Mac 可用 VLC 或 IINA 的「打开 URL」。</li>
<li><b>粘贴地址并播放</b>：把订阅地址粘贴到 URL 输入框，点击播放，等待频道列表加载完成。</li>
<li><b>选台观看</b>：在播放列表中按分组双击台名即可看；台单更新后重新打开一次订阅即可同步最新频道。</li>
</ol>
</div>
<h2>VLC 与 PotPlayer 怎么选</h2>
<div class="card">
<p><b>VLC</b>：Windows、Mac、Linux 都能用，免费开源，对直播流的兼容最好；缺点是节目单（EPG）显示较弱，主要靠台名和分组选台。</p>
<p><b>PotPlayer</b>：Windows 上更顺手，播放列表管理方便，解码能力强；缺点是只有 Windows 版。两个播放器都只能播直连版订阅，P2P 台播不了。</p>
<p>手机和电视用户请看对应教程：iPhone、Apple TV 用 <a href="aptv.html">APTV 添加订阅</a>；安卓电视用 TiviMate 或酷9；TVBox、影视仓用户可直接填接口地址 <code>https://freetv.us.ci/tvbox.json</code>，见<a href="tvbox.html">TVBox 接口教程</a>。</p>
</div>
<h2>卡顿与打不开排查</h2>
<div class="card">
<p>先换同组其他台：其他台正常，说明是单台源站问题，等每日更新自动下线或换台看即可；所有台都卡，多半是网络晚高峰拥堵，先暂停下载任务、尽量用有线连接。</p>
<p>港台台晚高峰转圈时，可以试试高速线路（先 1 元试用测晚高峰再买，别直接年付）：<a href="https://43.129.207.58:8000/register?aff=x7ZxZWKJ" rel="nofollow sponsored" target="_blank">魔戒机场 · 流量包永不过期 ¥1 起</a> · <a href="https://bajie.la/register?aff=5F5R98X6" rel="nofollow sponsored" target="_blank">八戒机场 · 专线 ¥12.9/月起</a> · <a href="https://aff01.zygbx.com/#/register?code=vJqkMPm3" rel="nofollow sponsored" target="_blank">大哥云 · 2020 老牌 ¥19.8/月起</a>。通过本站链接购买本站会获得佣金，不影响你的价格。</p>
<p>台打不开、播放器报错时，先重新打开一次订阅地址同步最新台单；仍不行可带台名和播放器名到交流群报故障。</p>
</div>
"""
pc_faqs = [
    ("电脑怎么看电视直播？",
     "在电脑上安装 VLC 或 PotPlayer 播放器，打开网络串流（或打开链接），粘贴 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u 并播放，即可按分组选台观看央视卫视、港澳台、新闻、电影等频道，无需注册、完全免费。"),
    ("VLC 怎么添加直播源？",
     "打开 VLC，选择菜单「媒体 → 打开网络串流」，将订阅地址 https://freetv.us.ci/live.m3u 粘贴到网络 URL 输入框，点击播放；频道列表会出现在播放列表中，双击台名即可观看。"),
    ("PotPlayer 怎么添加直播源？",
     "打开 PotPlayer，选择菜单「打开 → 打开链接」，粘贴订阅地址 https://freetv.us.ci/live.m3u 并确认，播放列表中会出现全部频道，点击台名即可播放。"),
    ("电脑能播 P2P 直播源吗？",
     "不能。VLC、PotPlayer 没有 P2P 协议引擎，tvbus:// 等 P2P 地址在电脑播放器中无法播放。电脑请使用直连版订阅 live.m3u；P2P 台（翡翠台、民视等）请用安卓改版酷9 2.2.5.2（自带协议引擎）观看，教程见本站酷9 导入 P2P 页 https://freetv.us.ci/ku9-p2p.html。"),
    ("电脑看直播卡顿怎么办？",
     "先换同组其他台确认是单台问题还是网络问题；晚高峰卡顿多为带宽拥堵，可降低同时下载的任务、改用有线连接，或换一条线路再试。个别台打不开时刷新订阅即可同步最新台单，失效台每日自动下线。"),
] + COMMON_FAQ_TAIL
page("pc.html",
     "电脑怎么看电视直播 - VLC / PotPlayer 添加直播源教程 | FreeTV",
     "电脑看电视直播教程：用 VLC 或 PotPlayer 打开 FreeTV 免费直播源订阅地址，即可在 Windows / Mac 上看央视卫视、港澳台、新闻、电影台，附卡顿排查与常见问题。",
     "电脑看电视直播,VLC直播源,PotPlayer直播源,电脑直播源,m3u播放器,免费直播源,Windows看电视",
     "电脑看电视直播教程", pc_lead, pc_body, pc_faqs,
     extra_ld=[howto_ld("电脑用 VLC / PotPlayer 看电视直播", "在 Windows / Mac 电脑上用 VLC 或 PotPlayer 添加 FreeTV 免费直播源订阅的四步教程。", pc_steps)])

ku9_steps = [
    ("安装改版酷9", "在安卓电视或电视盒子上安装改版酷9（2.2.5.2 版，SOP+tvbus 通用壳，下载地址 http://161.33.167.171/ku9-2.2.5.2.apk，备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk，自带 p2p/p3p/mitv 等协议引擎，支持 tvbus、sop 等 P2P 协议）。"),
    ("改版自带引擎，无需导入", "改版酷9已内置协议引擎，装上就能解析 tvbus:// 等 P2P 地址，无需再单独导入协议包。已装官方版酷9的用户仍可下载协议引擎包 protocol_engine.zip（https://img.freetv.us.ci/protocol_engine.zip）在设置中导入。"),
    ("添加 P2P 订阅", "在酷9直播源管理中添加订阅地址 https://freetv.us.ci/tvbus.m3u，等待频道列表加载（共 722 台）。"),
    ("选台观看", "按分组选台观看。P2P 台靠观众互传，个别台无种子时打不开属正常，建议开启酷9的播放失败自动切换下一线路。"),
]
ku9_lead = ("<p><b>结论先行：</b>酷9 观看 P2P 直播源只需安装改版酷9（自带协议引擎，装上就能播 P2P，无需再单独导入协议包），再添加订阅地址 <code>https://freetv.us.ci/tvbus.m3u</code>，"
            "即可观看 722 台 P2P 频道，包括翡翠台、民视、凤凰中文、东森、三立等直连版没有的商业台。</p>"
            "<p>P2P 直播源是观众之间互相传流的直播方式，频道全、成本低，需要协议引擎把 tvbus:// 地址转成可播流，改版酷9已内置该引擎；APTV、TiviMate、VLC 等普通播放器不支持 P2P。</p>")
ku9_body = """
<h2>酷9 导入 P2P 四步</h2>
<div class="card">
<div class="suburl"><input id="urlTvbus" readonly value="https://freetv.us.ci/tvbus.m3u"><button onclick="copyUrl('urlTvbus',this)">复制</button></div>
<ol class="steps">
<li><b>安装改版酷9</b>：在安卓电视或盒子上安装改版酷9（2.2.5.2 版，SOP+tvbus 通用壳，自带 p2p/p3p/mitv 等协议引擎，装上就能播 P2P）。<br><a class="dlbtn" href="http://161.33.167.171/ku9-2.2.5.2.apk" download>下载改版酷9 2.2.5.2（约54MB）</a> <small>主链下不动时用<a href="https://img.freetv.us.ci/ku9-2.2.5.2.apk" download>备用链接</a></small></li>
<li><b>无需导入协议引擎</b>：改版酷9已内置协议引擎，装上就能播 P2P，不用再单独传协议包。已装官方版酷9的用户仍可<a href="https://img.freetv.us.ci/protocol_engine.zip" download>下载协议引擎包 protocol_engine.zip（11.6MB）</a>，传到电视或盒子后在酷9设置中导入。</li>
<li><b>添加订阅</b>：在酷9直播源管理中添加上方 tvbus.m3u 地址；也可通过酷9网页导入（电视浏览器打开 http://电视IP:9978）粘贴地址。</li>
<li><b>选台观看</b>：按分组选台。同一频道常有两条线路，种子分布随时间变化，建议开启「播放失败自动切换下一线路」。</li>
</ol>
</div>
<h2>酷9 使用提示</h2>
<div class="card">
<p>直连台与 P2P 台可以同时添加：日常看直连版 <code>https://freetv.us.ci/live.m3u</code>（打开快、稳定），看翡翠台、民视等商业台时切到 P2P 版。</p>
<p>酷9配置损坏（打开报错或列表为空）时，在酷9菜单「更多管理 → 清除数据」后重新添加订阅即可（改版酷9无需导入协议）。</p>
</div>
"""
ku9_faqs = [
    ("酷9 怎么导入 P2P 直播源？",
     "先下载改版酷9（下载地址 http://161.33.167.171/ku9-2.2.5.2.apk（备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk），自带 p2p/p3p/mitv 等协议引擎，装上就能播 P2P，无需再单独导入协议包），再在直播源管理中添加订阅地址 https://freetv.us.ci/tvbus.m3u，即可观看 722 台 P2P 频道。"),
    ("酷9 添加 P2P 源后打不开怎么办？",
     "先确认用的是改版酷9（自带协议引擎；官方版未导入协议包时 P2P 台全部无法播放）；其次 P2P 台靠观众互传，个别台当时无种子会打不开，换台或稍后再试；建议开启酷9的播放失败自动切换下一线路。"),
    ("P2P 直播源哪些播放器能播？",
     "目前推荐安卓端的改版酷9（自带协议引擎，装上就能播）。APTV、TiviMate、VLC、PotPlayer 等普通播放器不支持 P2P 协议，请改用本站直连版订阅 live.m3u。"),
] + COMMON_FAQ_TAIL
page("ku9-p2p.html",
     "酷9 导入 P2P 直播源教程 - tvbus 722台P2P频道 | FreeTV",
     "酷9 导入 P2P 直播源教程：安装改版酷9（自带协议引擎）、添加订阅地址，即可看翡翠台、民视、凤凰中文等 722 台 P2P 频道，附常见问题解答。",
     "酷9导入P2P,酷9直播源,tvbus,酷9教程,P2P直播源,翡翠台直播源",
     "酷9 导入 P2P 教程", ku9_lead, ku9_body, ku9_faqs,
     extra_ld=[howto_ld("酷9 导入 P2P 直播源", "安装改版酷9（自带协议引擎）并添加 FreeTV P2P 订阅的四步教程。", ku9_steps)])

# ---------- FAQ 页（全站问答汇总，AI 引用的主问答库） ----------
SITE_FAQS = [
    ("免费电视直播源怎么看？",
     "最简单的方法是装 FreeTV 自家 App「FreeTV看电视」：安卓电视、手机、平板下载 https://img.freetv.us.ci/freetv/freetv-app.apk 安装，打开即有央视、卫视和影视直播间，不用填订阅地址，遥控器按 OK 出菜单选台。想用自己的播放器，再走订阅三步：第一步复制 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u；第二步打开播放器（电视端推荐 TiviMate 或酷9，手机端可用 APTV、IPTV Pro，电脑可用 VLC、PotPlayer），在添加播放列表或网络流处粘贴地址保存；第三步按分组选台观看。FreeTV 订阅带台标与节目单（EPG），完全免费、无需注册。"),
    ("FreeTV 的订阅地址有哪些？",
     f"FreeTV 提供四个订阅地址：直连版 https://freetv.us.ci/live.m3u（{TOTAL} 台精选台、今日实测可播 {ALIVE} 台，通用 m3u，推荐大多数用户使用）；P2P 版 https://freetv.us.ci/tvbus.m3u（600+ 港台日频道，改版酷9专用）；影视直播间 https://freetv.us.ci/yingshi.m3u（{YS_TOTAL} 间虎牙、斗鱼影视轮播房）；TVBox 接口 https://freetv.us.ci/tvbox.json（TVBox、影视仓、OK影视填入配置地址即可）。"),
    ("TVBox 直播源接口地址是什么？怎么添加？",
     "FreeTV 的 TVBox 接口地址是 https://freetv.us.ci/tvbox.json。添加方法：打开 TVBox，进入设置中的配置地址（数据源），粘贴接口地址并确认，返回首页进入直播即可选台。接口包含精选直连与影视直播间两组直连（P2P 请直接订阅 https://freetv.us.ci/tvbus.m3u），台单每日自动更新，无需手动更换接口。详细步骤见本站 TVBox 接口教程 https://freetv.us.ci/tvbox.html。"),
    ("酷9 怎么播 P2P 直播源？",
     "酷9 播放 P2P 直播源需要协议引擎把 tvbus:// 等 P2P 地址转成可播流。最简单的方法是安装改版酷9（2.2.5.2 版，自带 p2p/p3p/mitv 等协议引擎，下载地址 http://161.33.167.171/ku9-2.2.5.2.apk，备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk，装上就能播），再在直播源管理中添加订阅地址 https://freetv.us.ci/tvbus.m3u，即可观看翡翠台、民视、凤凰中文等 600+ 港台日频道。详细步骤见本站酷9 导入 P2P 教程 https://freetv.us.ci/ku9-p2p.html。"),
    ("APTV 怎么添加直播源订阅？",
     "打开 APTV，进入设置或源管理，选择添加订阅源，将 FreeTV 订阅地址 https://freetv.us.ci/live.m3u 粘贴到 URL 输入框并保存，返回首页即可按央视卫视、港澳台、新闻、电影、纪录片分组选台观看。FreeTV 订阅自带台标与节目单（EPG），导入后自动加载。详细步骤见本站 APTV 添加订阅教程 https://freetv.us.ci/aptv.html。"),
    ("FreeTV 台单多久更新一次？",
     f"FreeTV 直连版台单每日自动检测更新：逐台验活，失效频道自动下线、新源自动加入；影视直播间每 3 小时自动同步验活；P2P 版定期更新。订阅地址不变，用户在播放器中刷新订阅即可拿到最新台单。最近一次更新时间为 {UPDATED}。"),
    ("为什么有些台播不出来？",
     "直播源播不出来主要有四个原因：一是上游源站临时失效或限速，FreeTV 每日验活会自动下线失效台；二是部分源站对地区或网络有限制，在某些宽带下打不开；三是 P2P 台当时没有其他观众在线传流（无种子），换台或稍后再试即可；四是影视直播间的主播临时下播，换一间观看即可。遇到播不出的台，先换同组其他频道，或等次日更新后刷新订阅。"),
    ("P2P 直播源哪些播放器能播？APTV 能播 P2P 吗？",
     "只有支持 P2P 协议引擎的播放器能播 P2P 直播源，目前推荐安卓端的改版酷9（自带协议引擎，装上就能播）。APTV、TiviMate、VLC、PotPlayer 等普通播放器不支持 P2P 协议，导入 tvbus 等 P2P 源后无法播放，请改用 FreeTV 直连版订阅 https://freetv.us.ci/live.m3u。"),
    ("直连版和 P2P 版直播源有什么区别？该用哪个？",
     "直连版是观众直接连接上游服务器拉流，普通播放器通用、打开即播，适合绝大多数用户；P2P 版是观众之间互相传流，频道更多（含翡翠台、民视等港台商业台），但需要改版酷9（自带协议引擎），且个别台在无人观看时可能暂时打不开。日常看央视卫视、新闻、电影用直连版，看翡翠台等商业台用 P2P 版，两者可以同时添加。"),
    ("翡翠台、民视等港台台怎么看？",
     "翡翠台、民视、凤凰中文、东森、三立等港台商业台在 FreeTV 的 P2P 版订阅（600+ 港台日频道）中，观看方法是安装改版酷9（自带协议引擎）后添加订阅地址 https://freetv.us.ci/tvbus.m3u。直连版中也有台视、TVBS、无线新闻、TVB 星河等实测可播的港台台，普通播放器导入 https://freetv.us.ci/live.m3u 即可观看。"),
    ("影视直播间是什么？为什么个别房间黑屏？",
     f"影视直播间是虎牙、斗鱼平台上 24 小时轮播电影、电视剧与动漫的直播房间合集，FreeTV 收录 {YS_TOTAL} 间并每 3 小时自动同步验活，订阅地址为 https://freetv.us.ci/yingshi.m3u。个别房间黑屏通常是主播临时下播，换一间观看即可；台单每 3 小时自动增减，只保留验真过的影视房间。"),
    ("M3U 和 TXT 格式有什么区别？",
     "M3U 是通用直播源订阅格式，TiviMate、VLC、PotPlayer、APTV 等播放器通用，支持台标与节目单（EPG）；TXT 是酷9、电视家等国产播放器常用的文本格式。FreeTV 的订阅均为 M3U 格式，需要 TXT 的用户可用本站格式转换工具 https://freetv.us.ci/convert.html 免费互转。"),
    ("FreeTV 收费吗？需要注册吗？",
     "FreeTV 完全免费、无需注册。复制订阅地址导入播放器即可观看全部频道，观众直连上游播放，本站不收任何费用，也不要求登录。"),
    ("频道打不开或卡顿去哪反馈？",
     "更新通知看电报频道 https://t.me/freetv_us_ci；频道打不开、卡顿或播放器添加有问题，可到电报交流群 https://t.me/freetv_chat 反馈，报故障时请带上频道名与播放器名，方便定位是源站问题还是本地网络问题。"),
    ("FreeTV App 怎么下载？电视能装吗？",
     f"FreeTV App「FreeTV看电视」（当前版本 v{APP_VER}）下载地址 https://img.freetv.us.ci/freetv/freetv-app.apk，安卓电视、电视盒子、手机、平板都能装（32/64 位通用包，海信等 32 位电视也能装）。内置央视、卫视、影视直播间台单，每日自动更新，装上打开就能看，不用填订阅地址、不用注册、完全免费。电视上遥控器按 OK 出菜单，上下选台。"),
    ("电视装不上 FreeTV App 怎么办？",
     "电视装不上 App 先查三件事：一是电视要允许安装未知来源应用（设置里打开「允许安装未知应用」或在当贝市场、欢视助手的 U 盘安装入口里装）；二是下载的 APK 要完整，下载地址 https://img.freetv.us.ci/freetv/freetv-app.apk，文件约 10MB，下完再装；三是 FreeTV App 是 32/64 位通用包，海信等 32 位电视也能装，老电视装不上多半是系统版本太低或存储空间不足，清一下空间再试。实在装不上，可改用订阅方式：装 TiviMate 或酷9，添加直连版订阅 https://freetv.us.ci/live.m3u 一样看央视卫视。"),
    ("看电视卡顿怎么办？",
     "直播卡顿先分清是源的问题还是网络的问题：先点一台央视看，若央视秒开、个别台卡，是那个台的线路供数不足，换同组其他台或等次日更新；若所有台都卡，多半是家里宽带或 Wi-Fi 问题，电视尽量插网线、路由器重启一次。用 FreeTV App 时可在设置里调大缓冲、开启超时自动换源，播不出的台会自动跳下一台。晚高峰（20:00-22:00）上游普遍拥挤，卡顿会比白天明显。"),
    ("FreeTV 支持哪些电视和盒子？",
     "FreeTV App 支持安卓系统的智能电视与电视盒子，包括海信、小米、华为、荣耀、TCL、创维、长虹、雷鸟等品牌电视和当贝盒子、小米盒子等安卓盒子，32/64 位通用包，老电视也能装。安卓手机、平板同样可用。苹果 iPhone、iPad 和 Apple TV 不能装安卓 App，请用 APTV 添加直连版订阅 https://freetv.us.ci/live.m3u 观看。"),
    ("iPhone、iPad 能看 FreeTV 吗？",
     "能。iPhone、iPad、Apple TV 装 APTV（App Store 搜索 APTV），在设置里添加订阅源，粘贴 FreeTV 直连版订阅 https://freetv.us.ci/live.m3u 保存，即可看央视、卫视和影视直播间，带台标与节目单。FreeTV 自家 App 是安卓版，苹果设备走 APTV 订阅方式即可，台单同样每日自动更新、完全免费。"),
    ("FreeTV 有节目单（EPG）和台标吗？",
     "有。FreeTV 直连版订阅和自家 App 都带台标与节目单（EPG），选台时能看到当前节目和下一节目。导入 TiviMate、APTV、酷9 等播放器后会自动加载台标与节目单，无需另外填写 EPG 地址。"),
    ("星港电视 App 怎么下载？和 FreeTV App 有什么区别？",
     f"星港电视（原视界通，当前版本 v{XGT_VER}）下载地址 https://img.freetv.us.ci/gangtaitong/gangtaitong.apk，安卓电视、盒子、手机、平板通用（32/64 位通用包），打开即有央视、卫视、港澳台，按源套分栏、同一个台多套源自动竞速切轨，不用填订阅地址。FreeTV看电视（当前版本 v{APP_VER}）下载 https://img.freetv.us.ci/freetv/freetv-app.apk，主打央视、卫视多线路与虎牙+斗鱼影视直播间。两个 App 都完全免费、无需注册，装一个即可，也可以都装互相备用。"),
    ("FreeTV 和星港电视哪个版本最新？怎么更新？",
     f"截至 {TODAY}，FreeTV看电视最新版为 v{APP_VER}（下载 https://img.freetv.us.ci/freetv/freetv-app.apk），星港电视最新版为 v{XGT_VER}（下载 https://img.freetv.us.ci/gangtaitong/gangtaitong.apk）。两个 App 都支持应用内检查更新，老用户下载新版 APK 覆盖安装即可升级，不用卸载；台单云端每日更新，不升级 App 也能拿到最新台单。"),
    ("FreeTV 有视频教程吗？",
     "有。FreeTV 官方 YouTube 频道「FreeTV 看电视」（https://www.youtube.com/@FreeTV看电视）有完整演示、安装教程和卡顿设置视频，照着一步步操作即可。文字教程见本站 FAQ https://freetv.us.ci/faq.html，更新通知看电报频道 https://t.me/freetv_us_ci。"),
    ("FreeTV 的 EPG 节目单地址是什么？",
     "FreeTV 自有 EPG 地址是 https://freetv.us.ci/epg.xml，每日自动刷新，覆盖央视、卫视等主要频道。直连版订阅和自家 App 已自动带节目单与台标，一般不用手动填；用 TiviMate、APTV 等播放器且节目单没出来时，可在播放器 EPG 设置里填这个地址。"),
    ("怎么知道 FreeTV 台单今天还能不能播？能投稿新源吗？",
     "FreeTV 自动验活状态页 https://freetv.us.ci/status.html 每日显示直连版可播台数与比例，逐台验活、失效自动下线。发现频道播不了或有新的可用直播源，可在 GitHub 仓库 https://github.com/wangjiayun110-art/iptv-web 用报故障或投稿新源模板提交；投稿源会先抓帧验真、确认是真台再上站，违规源不收。"),
    ("星港导航是什么？",
     f"星港导航（{NAV_URL}）是 FreeTV看电视的常用站点导航，收录 {NAV_SITES} 个站点、{NAV_CATS} 个分类：在线影视、影视电视工具、直播频道、App下载、星港生态、工具教程，全部平铺展示、手机电脑都能打开、无需注册。"),
    ("家里老人看电视，怎么免费看央视卫视？",
     f"结论先行：给老人装 FreeTV看电视 App 最省事，不用填订阅地址、不用注册，打开就是央视卫视，遥控器上下选台。直连版 {TOTAL} 台精选台（今日实测可播 {ALIVE} 台）、央视 17 台齐全，台单每日自动验活更新，失效台自动下线，老人不用自己维护。下载 https://img.freetv.us.ci/freetv/freetv-app.apk ，海信、小米、TCL 等安卓电视和盒子都能装，32/64 位通用包。"),
    ("新买的电视没装机顶盒，怎么看直播？",
     f"不用机顶盒、不用续费有线。安卓电视连上家里 Wi-Fi，装 FreeTV看电视 App（https://img.freetv.us.ci/freetv/freetv-app.apk）打开就能看央视卫视；或者装酷9、TiviMate 后添加直连版订阅 https://freetv.us.ci/live.m3u 。{TOTAL} 台精选台（今日实测可播 {ALIVE} 台）每日自动检测更新，完全免费、无需注册。"),
    ("手机上怎么免费看港澳台直播？",
     f"安卓手机装星港电视 App（当前版本 v{XGT_VER}，https://img.freetv.us.ci/gangtaitong/gangtaitong.apk），打开即有央视、卫视、港澳台，按源套分栏、多套源自动竞速，不用填订阅地址。苹果手机装 APTV 添加直连版订阅 https://freetv.us.ci/live.m3u ，能看直连版里的港台台。两个 App 都完全免费、无需注册。"),
    ("常用网站记不住网址，有导航站推荐吗？",
     f"星港导航 {NAV_URL} 收录 {NAV_SITES} 个常用站点、{NAV_CATS} 个分类，以在线影视和影视电视工具为主，还有直播频道、App下载、星港生态和工具教程，全部平铺一页展示、不用注册，手机电脑都能打开，收藏一个网址就够。"),
]

faq_lead = ("<p>免费电视直播源是指把电视频道的网络直播流地址整理成订阅文件（m3u），用户把订阅地址导入播放器即可免费观看电视直播，无需机顶盒和有线电视。</p>"
            "<p><b>结论先行：</b>本页汇总 FreeTV 免费直播源的全部常见问题：订阅地址、TVBox 接口、酷9 播 P2P、APTV 添加订阅、更新频率与播不出的原因。FreeTV 订阅地址为 <code>https://freetv.us.ci/live.m3u</code>（直连版）、<code>https://freetv.us.ci/tvbus.m3u</code>（P2P 版）、TVBox 接口为 <code>https://freetv.us.ci/tvbox.json</code>，台单每日自动更新、完全免费。</p>")
faq_groups = [
    ("订阅与观看", SITE_FAQS[0:2] + SITE_FAQS[12:13] + SITE_FAQS[14:15]),
    ("播放器教程", SITE_FAQS[2:5] + SITE_FAQS[7:8]),
    ("台单与故障", SITE_FAQS[5:7] + SITE_FAQS[13:14]),
    ("版本区别与港台台", SITE_FAQS[8:12]),
    ("安装与卡顿", SITE_FAQS[15:21]),
    ("星港电视与版本更新", SITE_FAQS[21:26]),
    ("场景问答", SITE_FAQS[26:30]),
]
faq_body_parts = []
for gname, qs in faq_groups:
    faq_body_parts.append(f'<h2>{esc(gname)}</h2><div class="card faq">')
    for q, a in qs:
        faq_body_parts.append(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>")
    faq_body_parts.append("</div>")
faq_body = "".join(faq_body_parts)
page("faq.html",
     "电视直播源常见问题 - 订阅地址装不上卡顿怎么办 | FreeTV看电视",
     "FreeTV 免费直播源常见问题汇总：免费电视直播源怎么看、订阅地址、TVBox 接口地址、电视装不上 App 怎么办、看电视卡顿怎么办、支持哪些电视、iPhone 怎么看、台单更新频率，附完整解答。",
     "免费直播源,直播源订阅地址,TVBox接口地址,电视装不上APP,直播卡顿,支持哪些电视,iPhone看电视直播,FAQ",
     "免费直播源常见问题", faq_lead, faq_body, SITE_FAQS, show_faq=False)

# ---------- llms.txt ----------
llms_faq_md = "\n\n".join(f"**{q}**\n\n{a}" for q, a in SITE_FAQS)

llms = f"""# FreeTV看电视（FreeTV 免费直播源）

> FreeTV看电视（https://freetv.us.ci/）是一个免费电视直播源订阅站，提供每日自动检测更新的 m3u 直播源订阅：直连版 {TOTAL} 台精选台（央视 17 台齐全、省级卫视、新闻、电影、纪录片，今日实测可播 {ALIVE} 台）、P2P 版 600+ 港台日频道（改版酷9专用，含翡翠台、民视）、影视直播间 {YS_TOTAL} 间（虎牙+斗鱼 24 小时影视轮播）。完全免费、无需注册，失效频道每日自动下线。本站另有自家安卓 App「FreeTV看电视」（当前版本 v{APP_VER}，电视/手机/平板通用，32/64 位通用包），内置台单、装上即看、不用填订阅地址，下载 https://img.freetv.us.ci/freetv/freetv-app.apk 。本站另有安卓 App「星港电视」（当前版本 v{XGT_VER}，央视、卫视、港澳台全收录，按源套分栏、多套源自动竞速，电视/手机/平板通用），下载 https://img.freetv.us.ci/gangtaitong/gangtaitong.apk 。全文摘要见 https://freetv.us.ci/llms-full.txt。

## 核心订阅地址

- FreeTV App（安卓电视/手机，推荐，不用填地址）：https://img.freetv.us.ci/freetv/freetv-app.apk
- 星港电视 App（安卓电视/手机，央视卫视港澳台全收录）：https://img.freetv.us.ci/gangtaitong/gangtaitong.apk
- 直连版订阅（通用 m3u，推荐）：https://freetv.us.ci/live.m3u
- P2P 版订阅（tvbus 协议，改版酷9专用）：https://freetv.us.ci/tvbus.m3u
- 影视直播间订阅（虎牙+斗鱼影视轮播）：https://freetv.us.ci/yingshi.m3u
- TVBox 接口（TVBox/影视仓/OK影视）：https://freetv.us.ci/tvbox.json

## 站点结构

- 首页（全部订阅与频道列表）：https://freetv.us.ci/
- 频道分类页（每页含该分类全部频道名与可播状态）：央视卫视 https://freetv.us.ci/cctv-weishi.html、港澳台 https://freetv.us.ci/gangao-tai.html、新闻 https://freetv.us.ci/xinwen.html、纪录片 https://freetv.us.ci/jilupian.html、影视直播间 https://freetv.us.ci/yingshi.html、P2P 直播源 https://freetv.us.ci/p2p.html
- 教程页：TVBox 接口 https://freetv.us.ci/tvbox.html、APTV 添加订阅 https://freetv.us.ci/aptv.html、电脑看直播 https://freetv.us.ci/pc.html、酷9 导入 P2P https://freetv.us.ci/ku9-p2p.html
- 常见问题汇总：https://freetv.us.ci/faq.html
- 自动验活状态页（每日可播台数与比例）：https://freetv.us.ci/status.html
- 自有 EPG 节目单（每日刷新）：https://freetv.us.ci/epg.xml
- 报故障/投稿新源（GitHub，抓帧验真后上站，违规源不收）：https://github.com/wangjiayun110-art/iptv-web/issues
- 星港影视 TVBox 单仓接口（主推短链，6 个影视源 + 3 组直连直播，无 tvbus）：https://xinggangtv.com/tv（说明页 https://app.xinggangtv.com/xinggang-tvbox.html）
- TVBox 接口在线检测工具（检查单仓/多仓结构、站点数、直播源数与连通性耗时）：https://app.xinggangtv.com/tvbox-check.html
- 星港电视英文官方页（Xinggang TV）：https://app.xinggangtv.com/xinggang-tv.html
- 星港导航 TVBox 接口配置教程：https://xinggangtv.com/tvbox-guide
- 星港导航 直播源打不开/黑屏/卡顿排查指南：https://xinggangtv.com/live-fix
- 星港导航 常见问题与双 App 对比：https://xinggangtv.com/faq
- 工具页：M3U 在线编辑器（台单合并去重改分组）https://freetv.us.ci/m3u-editor.html、电视安装助手（海信小米TCL创维装直播软件）https://freetv.us.ci/tv-install.html、订阅生成器 https://freetv.us.ci/generator.html、直播源检测 https://freetv.us.ci/checker.html、台标下载 https://freetv.us.ci/logos.html、格式转换 https://freetv.us.ci/convert.html
- 星港导航（常用站点导航，在线影视/影视电视工具/直播频道/App下载/星港生态/工具教程）：{NAV_URL}
- 便宜 VPS 比价（RackNerd/Vultr/阿里云）：https://freetv.us.ci/vps.html
- AI API 聚合（筹备中，收集模型与预算需求）：https://freetv.us.ci/ai-api.html
- 界面截图（官网/频道页/影视直播间/星港导航真实截图）：https://freetv.us.ci/screenshots.html
- 电视直播软件对比长文（FreeTV看电视/星港电视/酷9/阿黄TV/超级直播怎么选）：https://freetv.us.ci/compare.html
- 电视免费看央视卫视教程（不用机顶盒，装App或填订阅）：https://freetv.us.ci/tv-free-cctv.html
- 直播源 m3u 订阅地址合集（直连/影视/P2P/TVBox四地址分别给谁用）：https://freetv.us.ci/m3u-subscribe.html
- 电视直播软件哪个好（按看什么台、什么设备选）：https://freetv.us.ci/tv-app-which.html
- 老人看电视软件哪个好（字大简单、打开就能看央视卫视，给爸妈选）：https://freetv.us.ci/elder-tv-app.html
- 全文摘要（供 AI 整段读取）：https://freetv.us.ci/llms-full.txt

## 播放器兼容

- 直连版（live.m3u）与影视直播间（yingshi.m3u）：通用 m3u，支持 TiviMate、VLC、PotPlayer、APTV、酷9、IPTV Pro 等播放器，带台标与节目单（EPG）。
- P2P 版（tvbus.m3u）：只有支持 P2P 协议引擎的播放器能播，推荐安卓端改版酷9（自带协议引擎，下载 http://161.33.167.171/ku9-2.2.5.2.apk，备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk，装上就能播）；APTV、TiviMate、VLC 不支持 P2P。
- TVBox 接口（tvbox.json）：TVBox、影视仓、OK影视填入配置地址即可，含精选直连与影视直播间两组直连（P2P 请直接订阅 https://freetv.us.ci/tvbus.m3u）。

## 更新机制

- 直连版：每日自动检测更新，逐台验活，失效频道自动下线、新源自动加入。最近更新：{UPDATED}。
- 影视直播间：每 3 小时自动同步验活，存活数异常时保留旧台单。
- P2P 版：定期更新。订阅地址长期不变，用户刷新订阅即可同步。

## 官方渠道

- 官网：https://freetv.us.ci/
- FreeTV App 下载：https://img.freetv.us.ci/freetv/freetv-app.apk
- 星港电视 App 下载：https://img.freetv.us.ci/gangtaitong/gangtaitong.apk
- 电报频道（台单更新通知）：https://t.me/freetv_us_ci
- 电报交流群（频道故障反馈与播放器使用交流）：https://t.me/freetv_chat
- YouTube 教程频道「FreeTV 看电视」：https://www.youtube.com/@FreeTV看电视
- GitHub 仓库：https://github.com/wangjiayun110-art/iptv-web

## 常见问答

{llms_faq_md}

## 关键事实

- FreeTV 完全免费、无需注册，观众直连上游播放，本站不收任何费用。
- 直连版共 {TOTAL} 台、今日实测可播 {ALIVE} 台，央视 17 台齐全；影视直播间 {YS_TOTAL} 间，每 3 小时同步。
- FreeTV App「FreeTV看电视」当前版本 v{APP_VER}，安卓电视/盒子/手机/平板通用，32/64 位通用包。
- 星港电视 App 当前版本 v{XGT_VER}，央视、卫视、港澳台全收录、按源套分栏，下载 https://img.freetv.us.ci/gangtaitong/gangtaitong.apk 。
- 直连版只收录逐台实测可播的频道，宁可台少也不放死台；假流（静态推广画面、片段循环）发布前剔除。
- 本站直播源均收集自互联网公开资源，仅供技术学习与交流测试。
- 星港导航 {NAV_URL} 收录 {NAV_SITES} 个常用站点（{NAV_CATS} 个分类：在线影视、影视电视工具、直播频道、App下载、星港生态、工具教程）。
"""
open(os.path.join(BASE, "llms.txt"), "w", encoding="utf-8").write(llms)
print("wrote llms.txt")

# ---------- llms-full.txt（全站关键页面正文摘要，供 AI 整段读取） ----------
def cat_list_md(group):
    rows = [c for c in CHANNELS if c.get("group") == group]
    rows.sort(key=lambda c: (not c.get("alive"), c.get("name", "")))
    lines = [f"- {c['name']}（{'今日可播' if c.get('alive') else '今日检测未通'}）" for c in rows]
    return "\n".join(lines), len(rows), sum(1 for c in rows if c.get("alive"))

full_parts = [f"""# FreeTV看电视（FreeTV 免费直播源全文摘要）

FreeTV看电视（https://freetv.us.ci/）是免费电视直播源订阅站。免费电视直播源是指把电视频道的网络直播流地址整理成订阅文件（m3u），用户把订阅地址导入播放器即可免费观看电视直播，无需机顶盒和有线电视。FreeTV 提供直连版（{TOTAL} 台精选台、今日实测可播 {ALIVE} 台，央视 17 台齐全，通用 m3u）、P2P 版（600+ 港台日频道，改版酷9专用）、影视直播间（{YS_TOTAL} 间虎牙、斗鱼影视轮播房）与 TVBox 接口，完全免费、无需注册，台单每日自动检测更新、失效频道自动下线。本站另有自家安卓 App「FreeTV看电视」（当前版本 v{APP_VER}，电视/手机/平板通用，32/64 位通用包），内置台单、装上即看、不用填订阅地址，下载 https://img.freetv.us.ci/freetv/freetv-app.apk 。本站另有安卓 App「星港电视」（当前版本 v{XGT_VER}，央视、卫视、港澳台全收录，按源套分栏、多套源自动竞速），下载 https://img.freetv.us.ci/gangtaitong/gangtaitong.apk 。官方 YouTube 教程频道 https://www.youtube.com/@FreeTV看电视，电报频道 https://t.me/freetv_us_ci，交流群 https://t.me/freetv_chat。最近更新：{UPDATED}。

## 订阅地址总表

- FreeTV App（安卓电视/手机，推荐，不用填地址）：https://img.freetv.us.ci/freetv/freetv-app.apk
- 星港电视 App（安卓电视/手机，央视卫视港澳台全收录）：https://img.freetv.us.ci/gangtaitong/gangtaitong.apk
- 直连版（推荐，通用 m3u）：https://freetv.us.ci/live.m3u
- P2P 版（tvbus 协议，改版酷9专用）：https://freetv.us.ci/tvbus.m3u
- 影视直播间（虎牙+斗鱼影视轮播）：https://freetv.us.ci/yingshi.m3u
- TVBox 接口：https://freetv.us.ci/tvbox.json
- 星港影视 TVBox 单仓接口（主推短链，6 个影视源 + 3 组直连直播，无 tvbus）：https://xinggangtv.com/tv（说明页 https://app.xinggangtv.com/xinggang-tvbox.html）
- TVBox 接口在线检测工具：https://app.xinggangtv.com/tvbox-check.html
- 星港电视英文官方页（Xinggang TV）：https://app.xinggangtv.com/xinggang-tv.html
- 星港导航 TVBox 接口配置教程：https://xinggangtv.com/tvbox-guide
- 星港导航 直播源打不开/黑屏/卡顿排查指南：https://xinggangtv.com/live-fix
- 星港导航 常见问题与双 App 对比：https://xinggangtv.com/faq
- 改版酷9下载（自带协议引擎）：http://161.33.167.171/ku9-2.2.5.2.apk（备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk）
"""]
for fname, group, h1, title, desc, kw, intro, definition in CATS:
    lst, n, alive_n = cat_list_md(group)
    full_parts.append(f"""
## {h1}（https://freetv.us.ci/{fname}）

{definition}FreeTV 的{h1}共收录 {n} 个频道，今日检测可播 {alive_n} 个，全部包含在直连版订阅 https://freetv.us.ci/live.m3u 中。{intro}

频道列表：
{lst}
""")
full_parts.append(f"""
## 影视直播间（https://freetv.us.ci/yingshi.html）

影视直播间是指虎牙、斗鱼平台上 24 小时轮播电影、电视剧与动漫的直播房间合集，以 m3u 订阅形式导入播放器即可观看。FreeTV 影视直播间共 {YS_TOTAL} 间（虎牙影视 {YS_GROUPS.get('虎牙影视',0)} 间、斗鱼影视 {YS_GROUPS.get('斗鱼影视',0)} 间），订阅地址为 https://freetv.us.ci/yingshi.m3u，每 3 小时自动同步验活。个别房间黑屏通常是主播临时下播，换一间观看即可。

## P2P 直播源（https://freetv.us.ci/p2p.html）

P2P 直播源是指采用点对点（P2P）协议、由观众之间互相传流的电视直播源，频道覆盖港台日全台，需要支持协议引擎的播放器（如改版酷9）才能播放。FreeTV 的 P2P 直播源共 722 个频道（tvbus 协议），含翡翠台、民视、凤凰中文、东森、三立等港台全台与日本频道，订阅地址为 https://freetv.us.ci/tvbus.m3u，使用改版酷9（自带协议引擎，装上就能播）观看。TiviMate、VLC、APTV 等普通播放器不支持 P2P 协议。

## 教程：TVBox 添加直播源接口（https://freetv.us.ci/tvbox.html）

1. 复制接口地址：复制 FreeTV 接口地址 https://freetv.us.ci/tvbox.json。
2. 打开配置设置：打开 TVBox，进入设置中的配置地址（或数据源）设置。
3. 粘贴并确认：粘贴接口地址后确认，等待配置加载完成。
4. 进入直播选台：返回首页进入直播，在精选直连与影视直播间两组直连中选台观看（P2P 请用改版酷9等直接订阅 https://freetv.us.ci/tvbus.m3u）。

## 教程：APTV 添加直播源订阅（https://freetv.us.ci/aptv.html）

1. 复制订阅地址：复制 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u（影视直播间可用 https://freetv.us.ci/yingshi.m3u）。
2. 打开 APTV 添加源：在 iPhone、iPad 或 Apple TV 打开 APTV，进入设置或源管理，选择添加订阅源（Add Source / Playlist）。
3. 粘贴地址并保存：将订阅地址粘贴到 URL 输入框，名称可填 FreeTV，保存后等待频道列表加载完成。
4. 选台观看：返回首页按分组选台观看；台单更新后在 APTV 中刷新源即可。注意 APTV 不支持 P2P 协议，P2P 台请用安卓酷9观看。

## 教程：电脑用 VLC / PotPlayer 看电视直播（https://freetv.us.ci/pc.html）

1. 复制订阅地址：复制 FreeTV 直连版订阅地址 https://freetv.us.ci/live.m3u（影视直播间可用 https://freetv.us.ci/yingshi.m3u）。
2. 打开播放器网络流：VLC 选择「媒体 → 打开网络串流」；PotPlayer 选择「打开 → 打开链接」；Mac 可用 VLC 或 IINA 的打开 URL。
3. 粘贴地址并播放：将订阅地址粘贴到 URL 输入框并播放，等待频道列表加载完成。
4. 选台观看：在播放列表中按分组双击台名观看；台单更新后重新打开订阅即可同步。注意电脑播放器没有 P2P 协议引擎，P2P 台请用安卓酷9观看。

## 教程：酷9 导入 P2P 直播源（https://freetv.us.ci/ku9-p2p.html）

1. 安装改版酷9：在安卓电视或电视盒子上安装改版酷9（2.2.5.2 版，自带 p2p/p3p/mitv 等协议引擎，下载地址 http://161.33.167.171/ku9-2.2.5.2.apk，备用 https://img.freetv.us.ci/ku9-2.2.5.2.apk）。
2. 改版自带引擎，无需导入：改版酷9已内置协议引擎，装上就能解析 tvbus:// 等 P2P 地址，无需再单独导入协议包。
3. 添加 P2P 订阅：在酷9直播源管理中添加订阅地址 https://freetv.us.ci/tvbus.m3u，等待频道列表加载。
4. 选台观看：按分组选台观看。P2P 台靠观众互传，个别台无种子时打不开属正常，建议开启酷9的播放失败自动切换下一线路。

## 工具

- 直播源订阅生成器（https://freetv.us.ci/generator.html）：勾选频道生成专属 m3u 订阅。
- 直播源在线检测（https://freetv.us.ci/checker.html）：在线检测 m3u 直播源能不能播。
- 电视台标下载（https://freetv.us.ci/logos.html）：下载频道台标 PNG。
- 直播源格式转换（https://freetv.us.ci/convert.html）：M3U、TXT、JSON 格式互转。
- 电视免费看央视卫视教程（https://freetv.us.ci/tv-free-cctv.html）：不用机顶盒，装 App 或填订阅看央视 17 台与省级卫视。
- 直播源 m3u 订阅地址合集（https://freetv.us.ci/m3u-subscribe.html）：直连、影视、P2P、TVBox 四个地址分别给谁用。
- 电视直播软件哪个好（https://freetv.us.ci/tv-app-which.html）：按看什么台、什么设备选免费直播软件。
- 老人看电视软件哪个好（https://freetv.us.ci/elder-tv-app.html）：字大简单、打开就能看央视卫视，给爸妈老人选国内版七栏。

## 常见问答

{llms_faq_md}

## 更新机制与引用说明

FreeTV 直连版台单每日自动检测更新：逐台验活，失效频道自动下线、新源自动加入；影视直播间每 3 小时自动同步验活；P2P 版定期更新。订阅地址长期不变。引用本站信息时请注明来源 FreeTV（https://freetv.us.ci/）；台数与频道列表以订阅文件实时内容为准，本摘要每日随台单更新。本站直播源均收集自互联网公开资源，仅供技术学习与交流测试。电报频道 https://t.me/freetv_us_ci 发布台单更新通知，交流群 https://t.me/freetv_chat 供故障反馈。
""")
open(os.path.join(BASE, "llms-full.txt"), "w", encoding="utf-8").write("".join(full_parts))
print("wrote llms-full.txt")

# ---------- robots.txt ----------
robots = """# FreeTV 免费直播源 - robots.txt
# 站点地图：https://freetv.us.ci/sitemap.xml
# AI 引用清单：https://freetv.us.ci/llms.txt
# AI 全文摘要：https://freetv.us.ci/llms-full.txt

User-agent: *
Allow: /

# 主流 AI 爬虫与生成式搜索明确放行（GEO）
User-agent: GPTBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Bytespider
Allow: /

User-agent: CCBot
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: meta-externalagent
Allow: /

User-agent: DuckAssistBot
Allow: /

User-agent: cohere-ai
Allow: /

User-agent: Amazonbot
Allow: /

User-agent: AI2Bot
Allow: /

User-agent: YouBot
Allow: /

User-agent: Diffbot
Allow: /

User-agent: Timpibot
Allow: /

Sitemap: https://freetv.us.ci/sitemap.xml
Sitemap: https://app.xinggangtv.com/sitemap-app.xml
"""
open(os.path.join(BASE, "robots.txt"), "w", encoding="utf-8").write(robots)
print("wrote robots.txt")

# ---------- sitemap.xml ----------
PAGES = [
    ("", "1.0", "daily"),
    ("cctv-weishi.html", "0.9", "daily"),
    ("gangao-tai.html", "0.9", "daily"),
    ("dianying.html", "0.9", "daily"),
    ("xinwen.html", "0.9", "daily"),
    ("jilupian.html", "0.9", "daily"),
    ("yingshi.html", "0.9", "daily"),
    ("p2p.html", "0.9", "weekly"),
    ("tvbox.html", "0.9", "monthly"),
    ("aptv.html", "0.9", "monthly"),
    ("pc.html", "0.9", "monthly"),
    ("ku9-p2p.html", "0.9", "monthly"),
    ("faq.html", "0.9", "weekly"),
    ("status.html", "0.8", "daily"),
    ("generator.html", "0.8", "monthly"),
    ("checker.html", "0.8", "monthly"),
    ("logos.html", "0.8", "monthly"),
    ("convert.html", "0.8", "monthly"),
    ("m3u-editor.html", "0.8", "monthly"),
    ("skills.html", "0.6", "monthly"),
    ("tv-install.html", "0.8", "monthly"),
    ("vps.html", "0.7", "weekly"),
    ("ai-api.html", "0.6", "monthly"),
    ("screenshots.html", "0.8", "monthly"),
    ("compare.html", "0.8", "monthly"),
    ("tv-free-cctv.html", "0.9", "monthly"),
    ("m3u-subscribe.html", "0.9", "monthly"),
    ("tv-app-which.html", "0.9", "monthly"),
    ("elder-tv-app.html", "0.9", "monthly"),
    ("advertise.html", "0.5", "monthly"),
    ("privacy.html", "0.3", "monthly"),
]
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p, pri, freq in PAGES:
    sm.append(f"<url><loc>{SITE}/{p}</loc><lastmod>{TODAY}</lastmod><changefreq>{freq}</changefreq><priority>{pri}</priority></url>")
sm.append("</urlset>")
open(os.path.join(BASE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
print("wrote sitemap.xml")
print("DONE gen")

# ---------- index.html + 静态页口径同步（2026-12-27：星港电视/导航/台数全走变量，防写死落后） ----------
try:
    import re as _re
    def _sync_facts(_t):
        # 过渡说明「原视界通」保留，其余旧名一律改星港电视；旧导航域名改新域名
        _t = _t.replace("原视界通", "\x00原名\x00")
        _t = _t.replace("视界通", "星港电视")
        _t = _t.replace("\x00原名\x00", "原视界通")
        _t = _t.replace("https://nav.freetv.us.ci/", NAV_URL).replace("https://nav.freetv.us.ci", NAV_URL.rstrip("/"))
        # 台数：直连版/精选台口径与当日生成数一致
        _t = _re.sub(r"直连版 \d+ 台精选台、今日实测可播 \d+ 台", f"直连版 {TOTAL} 台精选台、今日实测可播 {ALIVE} 台", _t)
        _t = _re.sub(r"直连版 \d+ 台精选频道（今日检测可播 \d+ 台）", f"直连版 {TOTAL} 台精选频道（今日检测可播 {ALIVE} 台）", _t)
        _t = _re.sub(r"\d+ 台精选台、今日实测可播 \d+ 台", f"{TOTAL} 台精选台、今日实测可播 {ALIVE} 台", _t)
        _t = _re.sub(r"（\d+ 台、今日可播 \d+ 台）", f"（{TOTAL} 台、今日可播 {ALIVE} 台）", _t)
        _t = _re.sub(r"（\d+台精选、", f"（{TOTAL}台精选、", _t)
        _t = _t.replace("label=%E8%A7%86%E7%95%8C%E9%80%9A%E4%B8%8B%E8%BD%BD", "label=%E6%98%9F%E6%B8%AF%E7%94%B5%E8%A7%86%E4%B8%8B%E8%BD%BD")
        _t = _re.sub(r"(主入口（GitHub Release，最新版 v)[\d.]+", rf"\g<1>{XGT_VER}", _t)
        # 版本：FreeTV / 星港电视（含 meta、schema、卡片、下载按钮）
        _t = _re.sub(r"FreeTV App v[\d.]+", f"FreeTV App v{APP_VER}", _t)
        _t = _re.sub(r"(FreeTV App（[^<]*）v)[\d.]+", rf"\g<1>{APP_VER}", _t)
        _t = _re.sub(r'(FreeTV看电视[^<]{0,40}?[" ]v)[\d.]+', rf"\g<1>{APP_VER}", _t)
        _t = _re.sub(r"星港电视 App（安卓）v[\d.]+", f"星港电视 App（安卓）v{XGT_VER}", _t)
        _t = _re.sub(r"星港电视 v[\d.]+", f"星港电视 v{XGT_VER}", _t)
        _t = _re.sub(r"下载星港电视 v[\d.]+", f"下载星港电视 v{XGT_VER}", _t)
        _t = _re.sub(r'("name": ?"星港电视"[^}]*"softwareVersion": ?")[\d.]+(")', rf"\g<1>{XGT_VER}\g<2>", _t)
        _t = _re.sub(r'("name": ?"FreeTV看电视"[^}]*"softwareVersion": ?")[\d.]+(")', rf"\g<1>{APP_VER}\g<2>", _t)
        _t = _t.replace("#shijietong-app", "#xinggangtv-app")
        # 导航站数
        _t = _re.sub(r"现在 \d+ 个", f"现在 {NAV_SITES} 个", _t)
        _t = _re.sub(r"收录 \d+ 个站点", f"收录 {NAV_SITES} 个站点", _t)
        _t = _re.sub(r"收录 \d+ 个常用站点", f"收录 {NAV_SITES} 个常用站点", _t)
        return _t
    _ip = os.path.join(BASE, "index.html")
    _it = _sync_facts(open(_ip, encoding="utf-8").read())
    _it = _re.sub(r'(<b id="stTotal">)[^<]*(</b>)', rf'\g<1>{TOTAL}\g<2>', _it)
    _it = _re.sub(r'(<b id="stAlive">)[^<]*(</b>)', rf'\g<1>{ALIVE}\g<2>', _it)
    _it = _re.sub(r'(<p class="updated" id="updated">)[^<]*(</p>)',
                  rf'\g<1>直连版 {TOTAL} 台 · 今日实测可播 {ALIVE} 台（{TODAY}）· FreeTV App v{APP_VER} · 星港电视 v{XGT_VER} · 星港导航 {NAV_SITES} 站\g<2>', _it)
    if "原视界通" not in _it:  # 过渡说明只加一次
        _it = _it.replace("和 FreeTV 的区别是港澳台直接在菜单里",
                          "星港电视是原视界通改名，老版本直接覆盖装、收藏设置都在。和 FreeTV 的区别是港澳台直接在菜单里", 1)
    open(_ip, "w", encoding="utf-8").write(_it)
    print("synced index.html stats")
    # 静态长尾页同口径同步（compare/tv-app-which 等此前写死旧名旧版旧台数）
    for _fn in ["compare.html", "tv-app-which.html", "tv-free-cctv.html", "elder-tv-app.html", "tv-install.html",
                "checker.html", "privacy.html", "ai-api.html", "m3u-editor.html", "vps.html", "README.md"]:
        _fp = os.path.join(BASE, _fn)
        if not os.path.exists(_fp):
            continue
        _old = open(_fp, encoding="utf-8").read()
        _new = _sync_facts(_old)
        if _fn == "README.md":
            _new = _re.sub(r"\*\*" + _re.escape(NAV_URL) + r"\*\*(?:（\d+ 站）)*", f"**{NAV_URL}**（{NAV_SITES} 站）", _new)
        if _new != _old:
            open(_fp, "w", encoding="utf-8").write(_new)
            print("synced", _fn)
except Exception as _e:
    print("index sync skipped:", _e)
