#!/usr/bin/env python3
"""FreeTV 公开台单生成器：读 channels-public.json，逐线路检测存活，生成 live.m3u 与 channels.json。

多线路：条目可带 sources 数组（备线 URL 列表，兼容旧 backup 字段）。
台存活 = 任一线路可播；live.m3u 每条活线一条 EXTINF（同 tvg-id）。
兜底：xsmt 台通过率 <40% 视为检测环境异常，保留全部 xsmt 台；
最终台数 < 策展总数 40% 时不覆盖旧 live.m3u。
"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'channels-public.json')
M3U = os.path.join(BASE, 'live.m3u')
CJ = os.path.join(BASE, 'channels.json')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
EPG = 'https://epg.112114.xyz/pp.xml'
LOGO_BASE = 'https://img.freetv.us.ci/'

def channel_urls(c):
    urls = []
    for u in [c.get('url')] + list(c.get('sources') or []) + ([c.get('backup')] if c.get('backup') else []):
        if isinstance(u, dict):
            u = u.get('url')
        if u and u not in urls:
            urls.append(u)
    return urls

def check(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read(65536)
        text = body.decode('utf-8', 'ignore')
        if '#EXTM3U' in text:
            lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith('#')]
            return len(lines) >= 1
        low = url.lower()
        if '.flv' in low or '.ts' in low or 'flive' in low:
            return len(body) > 10000
        return False
    except Exception:
        return False

def main():
    chans = json.load(open(SRC, encoding='utf-8'))
    if isinstance(chans, dict):
        chans = chans.get('channels', [])
    urls_of = [channel_urls(c) for c in chans]
    flat = [(i, j, u) for i, us in enumerate(urls_of) for j, u in enumerate(us)]
    with ThreadPoolExecutor(max_workers=16) as ex:
        flat_ok = list(ex.map(lambda t: check(t[2]), flat))
    url_alive = [[False] * len(us) for us in urls_of]
    for (i, j, u), ok in zip(flat, flat_ok):
        url_alive[i][j] = bool(ok)
    xsmt = [i for i, c in enumerate(chans) if 'smt.php' in c['url']]
    xsmt_pass = sum(1 for i in xsmt if any(url_alive[i])) / max(1, len(xsmt))
    keep_all_xsmt = xsmt_pass < 0.40
    if keep_all_xsmt:
        for i in xsmt:
            url_alive[i] = [True] * len(url_alive[i])
    alive = [any(us) for us in url_alive]
    now = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
    print(f'curated={len(chans)} alive={sum(alive)} xsmt_pass={xsmt_pass:.2f} keep_all_xsmt={keep_all_xsmt}')
    chans_out = []
    for c, ok, us, uok in zip(chans, alive, urls_of, url_alive):
        cc = dict(c)
        cc['alive'] = bool(ok)
        cc['logo'] = LOGO_BASE + quote(c['logo']) if c.get('logo') else ''
        cc['sources'] = us[1:]
        cc['alive_sources'] = [u for u, o in zip(us[1:], uok[1:]) if o]
        cc['alive_urls'] = [u for u, o in zip(us, uok) if o]
        chans_out.append(cc)
    json.dump({'updated': now, 'total': len(chans), 'alive': sum(alive), 'channels': chans_out},
              open(CJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if sum(alive) < 0.40 * len(chans) and os.path.exists(M3U):
        print('kept too few; keep previous live.m3u')
        return
    order = ['央视卫视', '港澳台', '新闻', '电影', '纪录片']
    kept_idx = sorted([i for i, ok in enumerate(alive) if ok],
                      key=lambda i: (order.index(chans[i]['group']) if chans[i]['group'] in order else 99, chans[i]['name']))
    lines = [f'#EXTM3U x-tvg-url="{EPG}" url-tvg="{EPG}"',
             f'# FreeTV 免费直播源 · 生成于 {now} (Asia/Shanghai) · 共 {len(kept_idx)} 个频道',
             '# 本站直播源收集自互联网公开资源，仅供学习交流测试，请在24小时内删除。']
    n_entries = 0
    for i in kept_idx:
        c = chans[i]
        logo = LOGO_BASE + quote(c['logo']) if c.get('logo') else ''
        for u, o in zip(urls_of[i], url_alive[i]):
            if not o:
                continue
            lines.append(f'#EXTINF:-1 tvg-id="{c["name"]}" tvg-name="{c["name"]}" tvg-logo="{logo}" group-title="{c["group"]}",{c["name"]}')
            lines.append(u)
            n_entries += 1
    open(M3U, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', M3U, len(kept_idx), 'channels', n_entries, 'lines')

if __name__ == '__main__':
    main()
