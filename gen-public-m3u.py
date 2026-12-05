#!/usr/bin/env python3
"""FreeTV 公开台单生成器：读 channels-public.json，逐台检测存活，生成 live.m3u 与 channels.json。

检测口径：GET 播放列表（跟随跳转），须含 #EXTM3U 且至少一行分片/子列表地址。
兜底：xsmt 台通过率 <40% 视为检测环境异常，保留全部 xsmt 台（避免检测机网络问题误杀整单）；
最终台数 < 策展总数 40% 时不覆盖旧 live.m3u。
"""
import json, os, re, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'channels-public.json')
M3U = os.path.join(BASE, 'live.m3u')
CJ = os.path.join(BASE, 'channels.json')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
EPG = 'https://epg.112114.xyz/pp.xml'
LOGO_BASE = 'https://epg.112114.xyz/logo/'

def check(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read(65536).decode('utf-8', 'ignore')
        if '#EXTM3U' not in body:
            return False
        lines = [l.strip() for l in body.splitlines() if l.strip() and not l.startswith('#')]
        return len(lines) >= 1
    except Exception:
        return False

def main():
    chans = json.load(open(SRC, encoding='utf-8'))
    with ThreadPoolExecutor(max_workers=16) as ex:
        alive = list(ex.map(lambda c: check(c['url']), chans))
    xsmt = [i for i, c in enumerate(chans) if 'smt.php' in c['url']]
    xsmt_pass = sum(1 for i in xsmt if alive[i]) / max(1, len(xsmt))
    keep_all_xsmt = xsmt_pass < 0.40
    kept = []
    for c, ok in zip(chans, alive):
        c = dict(c)
        c['alive'] = bool(ok)
        if ok or (keep_all_xsmt and 'smt.php' in c['url']):
            kept.append(c)
    now = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
    print(f'curated={len(chans)} alive={sum(alive)} xsmt_pass={xsmt_pass:.2f} keep_all_xsmt={keep_all_xsmt} kept={len(kept)}')
    json.dump({'updated': now, 'total': len(chans), 'alive': sum(alive), 'channels': chans},
              open(CJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if len(kept) < 0.40 * len(chans) and os.path.exists(M3U):
        print('kept too few; keep previous live.m3u')
        return
    order = ['央视卫视', '港澳台', '新闻', '电影', '纪录片']
    kept.sort(key=lambda c: (order.index(c['group']) if c['group'] in order else 99, c['name']))
    from urllib.parse import quote
    lines = [f'#EXTM3U x-tvg-url="{EPG}" url-tvg="{EPG}"',
             f'# FreeTV 免费直播源 · 生成于 {now} (Asia/Shanghai) · 共 {len(kept)} 个频道',
             '# 本站直播源收集自互联网公开资源，仅供学习交流测试，请在24小时内删除。']
    for c in kept:
        logo = LOGO_BASE + quote(c['logo']) + '.png'
        lines.append(f'#EXTINF:-1 tvg-id="{c["name"]}" tvg-name="{c["name"]}" tvg-logo="{logo}" group-title="{c["group"]}",{c["name"]}')
        lines.append(c['url'])
    open(M3U, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', M3U, len(kept), 'channels')

if __name__ == '__main__':
    main()
