#!/usr/bin/env python3
"""FreeTV 每日台单更新（服务器脚本版，2026-12-08 起替代 agent cron 省额度）。
流程：git pull → gen-public-m3u 生成 → 判死台分片复测 → 北京存活追踪三方对照（防误杀）
→ 片段/VOD 排查（ENDLIST/序号冻结）→ 重写 channels.json/live.m3u → SEO 刷新 → git push
→ 电报群同步帖 → 写状态日志供 08:25 报告读取。
用法：daily-update.py [--dry-run]（dry-run 不 push 不发群，只出报告）
"""
import json, os, re, sys, subprocess, time, urllib.request, urllib.parse, concurrent.futures
from datetime import datetime, timezone, timedelta

REPO = "/home/ubuntu/iptv-web-push/repo"
AUTO = "/home/ubuntu/freetv-auto"
LOGDIR = os.path.join(AUTO, "logs")
DRY = "--dry-run" in sys.argv
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
EPG = "https://freetv.us.ci/epg.xml"
LOGO_BASE = "https://img.freetv.us.ci/"
IP_RE = re.compile(r"^https?://\d{1,3}(\.\d{1,3}){3}[:/]")

# ---- 范围守卫：只收 CN+HK+TW+SG+MY（2026-12-11 用户定案，52 台外国台全剔）----
# 摄入阶段过滤，与县级过滤同标准：外国台不进候选、不进台单。
_SCOPE_FLAGS = {"🇨🇳", "🇭🇰", "🇹🇼", "🇸🇬", "🇲🇾", "🇲🇴"}
_FLAG_RE = re.compile(r"[\U0001F1E6-\U0001F1FF]{2}")
_FOREIGN_COUNTRY = [
    "韩国", "韩·", "日本", "日·", "日テレ", "印度", "泰国", "泰·", "美国", "美·",
    "加拿大", "英国", "法国", "德国", "西班牙", "墨西哥", "芬兰", "哥斯达黎加",
    "俄罗斯", "土耳其", "卡塔尔", "半岛", "联合国", "意大利", "蒙古", "沙特",
    "南非", "越南", "菲律宾", "印尼", "澳大利亚", "巴西", "荷兰", "瑞典", "挪威",
    "丹麦", "波兰", "乌克兰", "以色列", "埃及", "伊朗", "伊拉克", "巴基斯坦",
    "孟加拉", "斯里兰卡", "尼泊尔", "缅甸", "柬埔寨", "老挝", "朝鲜", "阿里郎",
]
_FOREIGN_BRAND_RE = re.compile(
    r"(BBC|Newsmax|Euronews|Rai News|CNBC|Sky News|RT News|TRT|Global News|WION|"
    r"Bharatvarsh|彭博|Alcarria|Canal 8|UNTV|Ariang|\bTBS\b|KoreaTV|Gsmyshop|GS Shop|"
    r"EBD|EBS|KBS|tvN|Asianet|Bhojpuri|Action Hollywood|MovieBox|MovieSphere|C31|"
    r"24 Hour Free Movies|Discovery|History Hit|Trace|Wild Earth|Asharq|France 24|"
    r"Fox|CNN|Al Jazeera|NHK|Bloomberg|Reuters|Alfa)",
    re.IGNORECASE,
)
_SCOPE_ALLOW = ("CNA", "ASTRO", "CGTN", "CCTV", "内蒙古")


def is_foreign_channel(name):
    """范围外外国台判定：非 CN/HK/TW/SG/MY/MO 国旗、国名、外国品牌命中即剔。"""
    n = (name or "").strip()
    if any(n.startswith(a) for a in _SCOPE_ALLOW):
        return False
    for f in _FLAG_RE.findall(n):
        if f not in _SCOPE_FLAGS:
            return True
    if any(w in n for w in _FOREIGN_COUNTRY):
        return True
    if _FOREIGN_BRAND_RE.search(n):
        return True
    return False

def log(*a):
    print(datetime.now(timezone(timedelta(hours=8))).strftime("%H:%M:%S"), *a, flush=True)

def fetch(u, timeout=12):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=timeout).read(262144)

def seg_rate(url):
    """下载分片算倍率：返回 (ok, rate)。ok=播放列表+分片可拉。"""
    try:
        pl = fetch(url).decode("utf-8", "ignore")
        if "#EXTM3U" not in pl:
            return False, 0.0
        lines = [l.strip() for l in pl.splitlines() if l.strip() and not l.startswith("#")]
        if not lines:
            return False, 0.0
        if ".m3u8" in lines[0]:
            return seg_rate(urllib.parse.urljoin(url, lines[0]))
        durs = [float(x) for x in re.findall(r"#EXTINF:([0-9.]+)", pl)]
        total_dur = sum(durs[:3]) if durs else 18.0
        t0 = time.time(); got = 0
        for seg in lines[:3]:
            data = fetch(urllib.parse.urljoin(url, seg), timeout=15)
            got += len(data)
            if time.time() - t0 > 30:
                break
        dt = time.time() - t0
        rate = total_dur / dt if dt > 0 else 0.0
        return got > 0, rate
    except Exception:
        return False, 0.0

def playlist_seq(url):
    try:
        pl = fetch(url).decode("utf-8", "ignore")
        lines = [l.strip() for l in pl.splitlines() if l.strip() and not l.startswith("#")]
        if lines and ".m3u8" in lines[0]:
            return playlist_seq(urllib.parse.urljoin(url, lines[0]))
        vod = "#EXT-X-ENDLIST" in pl or "PLAYLIST-TYPE:VOD" in pl
        seq = None
        for line in pl.splitlines():
            if line.startswith("#EXT-X-MEDIA-SEQUENCE:"):
                seq = int(line.split(":")[1])
        return vod, seq
    except Exception:
        return None, None

def beijing_alive_names():
    """读北京 survival-log.json，返回最近一天判活的台名集合；不可达返回 None。"""
    try:
        out = subprocess.run(
            ["ssh", "-i", "/home/ubuntu/.ssh/beijing-key", "-o", "ConnectTimeout=15",
             "-o", "StrictHostKeyChecking=accept-new", "root@47.93.121.23",
             "cat /root/freetv-gen/survival-log.json"],
            capture_output=True, text=True, timeout=40)
        d = json.loads(out.stdout)
        alive = set()
        for name, v in d.items():
            days = v.get("days", {})
            if not days:
                continue
            latest = max(days.keys())
            if days[latest]:
                alive.add(name)
        return alive
    except Exception as e:
        log("beijing survival-log unreachable:", e)
        return None

def beijing_alive_urls():
    """读北京 source-survival.json，返回最近一天判活的 URL 集合；不可达返回 None。"""
    try:
        out = subprocess.run(
            ["ssh", "-i", "/home/ubuntu/.ssh/beijing-key", "-o", "ConnectTimeout=15",
             "-o", "StrictHostKeyChecking=accept-new", "root@47.93.121.23",
             "cat /root/freetv-gen/source-survival.json"],
            capture_output=True, text=True, timeout=40)
        d = json.loads(out.stdout)
        alive = set()
        for url, v in d.items():
            days = v.get("days", {})
            if days and days[max(days.keys())]:
                alive.add(url)
        return alive
    except Exception as e:
        log("beijing source-survival unreachable:", e)
        return None

def channel_urls(c):
    """主源 + 备线（sources 数组，兼容旧 backup 字段），去重保序。"""
    urls = []
    for u in [c.get("url")] + list(c.get("sources") or []) + ([c.get("backup")] if c.get("backup") else []):
        if isinstance(u, dict):
            u = u.get("url")
        if u and u not in urls:
            urls.append(u)
    return urls

def check_url(url):
    """单条线路存活：HLS 须 #EXTM3U+分片行；FLV/TS 直流须拉到足够字节。"""
    try:
        body = fetch(url, timeout=10)
        text = body.decode("utf-8", "ignore")
        if "#EXTM3U" in text:
            lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
            return len(lines) >= 1
        low = url.lower()
        if ".flv" in low or ".ts" in low or "flive" in low:
            return len(body) > 10000
        return False
    except Exception:
        return False


def main():
    os.makedirs(LOGDIR, exist_ok=True)
    today = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    status = {"date": today, "dry_run": DRY}
    subprocess.run(["git", "-C", REPO, "pull", "--rebase", "origin", "master"],
                   capture_output=True, text=True, timeout=120)
    chans = json.load(open(os.path.join(REPO, "channels-public.json"), encoding="utf-8"))
    if isinstance(chans, dict):
        chans = chans.get("channels", [])
    _foreign = [c["name"] for c in chans if is_foreign_channel(c["name"])]
    if _foreign:
        chans = [c for c in chans if not is_foreign_channel(c["name"])]
        log(f"scope-guard dropped foreign channels: {_foreign}")
    old = json.load(open(os.path.join(REPO, "channels.json"), encoding="utf-8"))
    old_alive = {c["name"] for c in old["channels"] if c.get("alive")}
    log(f"curated={len(chans)} old_alive={len(old_alive)}")

    # 1) 基础存活检测（逐线路：主源 + sources 备线）
    urls_of = [channel_urls(c) for c in chans]
    flat = [(i, j, u) for i, us in enumerate(urls_of) for j, u in enumerate(us)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        flat_ok = list(ex.map(lambda t: check_url(t[2]), flat))
    url_alive = [[False] * len(us) for us in urls_of]
    for (i, j, u), ok in zip(flat, flat_ok):
        url_alive[i][j] = bool(ok)
    xsmt = [i for i, c in enumerate(chans) if "smt.php" in c["url"]]
    xsmt_pass = sum(1 for i in xsmt if any(url_alive[i])) / max(1, len(xsmt))
    if xsmt_pass < 0.40:
        for i in xsmt:
            url_alive[i] = [True] * len(url_alive[i])
        log(f"xsmt pass {xsmt_pass:.2f} <0.4, keep all xsmt")

    # 2) 判死线路分片复测（域名型 HLS）；IP:端口线路不以东京判定
    dead_flat = [(i, j, u) for (i, j, u), ok in zip(flat, flat_ok) if not ok]
    revived = []
    def retest(t):
        i, j, u = t
        if ".flv" in u.lower() or ".ts" in u.lower():
            return i, j, False, 0.0
        ok, rate = seg_rate(u)
        return i, j, ok and rate >= 0.5, rate
    domain_dead = [t for t in dead_flat if not IP_RE.match(t[2])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for i, j, ok, rate in ex.map(retest, domain_dead):
            if ok:
                url_alive[i][j] = True
                revived.append(f"{chans[i]['name']}#{j}")
    log(f"dead_urls={len(dead_flat)} revived_by_retest={revived}")

    # 3) 北京对照：北京线路级判活一律保留；北京台名判活保留主源；
    #    北京不可达时 IP:端口线路保留待复测
    bj = beijing_alive_names()
    bj_urls = beijing_alive_urls()
    bj_revived, ip_kept = [], []
    for i, j, u in dead_flat:
        if url_alive[i][j]:
            continue
        name = chans[i]["name"]
        if bj_urls is not None and u in bj_urls:
            url_alive[i][j] = True
            bj_revived.append(f"{name}#{j}")
        elif j == 0 and bj is not None and name in bj:
            url_alive[i][j] = True
            bj_revived.append(f"{name}#0(name)")
        elif bj_urls is None and bj is None and IP_RE.match(u):
            url_alive[i][j] = True
            ip_kept.append(f"{name}#{j}")
    log(f"beijing_revived={bj_revived} ip_kept_no_beijing={ip_kept}")

    # 4) 片段/VOD 排查（逐线路）：仅东京可达的域名型 HLS 线路；
    #    ENDLIST 或序号三次不动 → 该线路下线（台有其他活线仍保留）
    clip = []
    # Beijing-alive URLs are exempt from Tokyo clip checks: some relays
    # (e.g. YanG) serve a VOD snapshot to non-mainland IPs but a live
    # stream to mainland IPs, so Tokyo ENDLIST/seq evidence is invalid.
    # YanG is geo-gated: Tokyo only ever sees a VOD snapshot, so when
    # Beijing is unreachable there is no valid clip evidence for its
    # lines; keep them (Beijing-verified at publish) until Beijing
    # verdicts return. When bj_urls is available, Beijing decides.
    cand = [(i, j, u) for i, us in enumerate(urls_of) for j, u in enumerate(us)
            if url_alive[i][j] and not IP_RE.match(u)
            and ".flv" not in u.lower() and ".ts" not in u.lower()
            and not (bj_urls is not None and u in bj_urls)
            and not (bj_urls is None and "iptv.yang-1989.xyz" in u)]
    seqs = {}
    for round_no in range(3):
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for t, (vod, seq) in zip(cand, ex.map(lambda t: playlist_seq(t[2]), cand)):
                seqs.setdefault(t, []).append((vod, seq))
        if round_no < 2:
            time.sleep(40)
    for t in cand:
        i, j, u = t
        obs = seqs[t]
        if any(v for v, s in obs):
            url_alive[i][j] = False; clip.append((f"{chans[i]['name']}#{j}", "ENDLIST"))
            continue
        ss = [s for v, s in obs if s is not None]
        if len(ss) == 3 and ss[0] == ss[1] == ss[2]:
            url_alive[i][j] = False; clip.append((f"{chans[i]['name']}#{j}", f"seq frozen {ss[0]} x3"))
    log(f"clip_removed={clip}")

    alive = [any(us) for us in url_alive]
    final_alive = {chans[i]["name"] for i, ok in enumerate(alive) if ok}
    removed = sorted(old_alive - final_alive)
    added = sorted(final_alive - old_alive)
    status.update({"curated": len(chans), "alive": len(final_alive),
                    "removed": removed, "added": added,
                    "revived_retest": revived, "revived_beijing": bj_revived,
                    "ip_kept": ip_kept, "clip": clip, "beijing_reachable": bj is not None})
    log(f"final alive={len(final_alive)} removed={removed} added={added}")

    # 熔断：存活 < 策展 40% 不推送
    if len(final_alive) < 0.40 * len(chans):
        status["result"] = "halted-low-alive"
        json.dump(status, open(os.path.join(LOGDIR, f"daily-{today}.json"), "w"), ensure_ascii=False, indent=1)
        log("HALT: alive below 40%, no push")
        return

    # 5) 重写 channels.json + live.m3u（多线路：每条活线一条 EXTINF）
    from urllib.parse import quote
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    chans_out = []
    for c, ok, us, uok in zip(chans, alive, urls_of, url_alive):
        cc = dict(c); cc["alive"] = bool(ok)
        cc["logo"] = LOGO_BASE + quote(c["logo"]) if c.get("logo") else ""
        cc["sources"] = us[1:]
        cc["alive_sources"] = [u for u, o in zip(us[1:], uok[1:]) if o]
        cc["alive_urls"] = [u for u, o in zip(us, uok) if o]
        chans_out.append(cc)
    json.dump({"updated": now, "total": len(chans), "alive": len(final_alive), "channels": chans_out},
              open(os.path.join(REPO, "channels.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    kept = [c for c, ok in zip(chans, alive) if ok]
    order = ["央视卫视", "港澳台", "新闻", "电影", "纪录片"]
    kept_idx = sorted([i for i, ok in enumerate(alive) if ok],
                      key=lambda i: (order.index(chans[i]["group"]) if chans[i]["group"] in order else 99, chans[i]["name"]))
    lines = [f'#EXTM3U x-tvg-url="{EPG}" url-tvg="{EPG}"',
             f"# FreeTV 免费直播源 · 生成于 {now} (Asia/Shanghai) · 共 {len(kept_idx)} 个频道",
             "# 本站直播源收集自互联网公开资源，仅供学习交流测试，请在24小时内删除。"]
    for i in kept_idx:
        c = chans[i]
        logo = LOGO_BASE + quote(c["logo"]) if c.get("logo") else ""
        for u, o in zip(urls_of[i], url_alive[i]):
            if not o:
                continue
            lines.append(f'#EXTINF:-1 tvg-id="{c["name"]}" tvg-name="{c["name"]}" tvg-logo="{logo}" group-title="{c["group"]}",{c["name"]}')
            lines.append(u)
    open(os.path.join(REPO, "live.m3u"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # 5b) TVBox 台数动态同步（防 tvbox.json/html 标注过期，2026-12-08 加）
    try:
        from collections import Counter
        gc = Counter(c["group"] for c in kept)
        total = len(kept)
        tj = json.load(open(os.path.join(REPO, "tvbox.json"), encoding="utf-8"))
        tj["lives"][0]["name"] = f"FreeTV 精选直连（{total}台·每日验活）"
        json.dump(tj, open(os.path.join(REPO, "tvbox.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        th = open(os.path.join(REPO, "tvbox.html"), encoding="utf-8").read()
        th = re.sub(r"即可看 \d+ 台精选直连直播", f"即可看 {total} 台精选直连直播", th)
        th = re.sub(r"精选直连 \d+ 台", f"精选直连 {total} 台", th)
        th = re.sub(r"央视卫视 \d+、港澳台 \d+、新闻 \d+、电影 \d+、纪录片 \d+",
                    f"央视卫视 {gc.get('央视卫视',0)}、港澳台 {gc.get('港澳台',0)}、新闻 {gc.get('新闻',0)}、电影 {gc.get('电影',0)}、纪录片 {gc.get('纪录片',0)}", th)
        open(os.path.join(REPO, "tvbox.html"), "w", encoding="utf-8").write(th)
        status["tvbox_synced"] = total
    except Exception as e:
        status["tvbox_synced"] = f"failed: {e}"
        log("tvbox sync failed:", e)

    # 5c) EPG 节目单刷新（失败不中断，旧 epg.xml 保留）
    r = subprocess.run(["python3", "gen-epg.py"], cwd=REPO, capture_output=True, text=True, timeout=180)
    status["epg_ok"] = r.returncode == 0
    if r.returncode != 0:
        log("epg failed:", r.stderr[-300:])

    # 6) SEO 刷新（失败不中断）
    r = subprocess.run(["python3", "gen-seo-pages.py"], cwd=REPO, capture_output=True, text=True, timeout=300)
    status["seo_ok"] = r.returncode == 0
    if r.returncode != 0:
        log("seo failed:", r.stderr[-300:])

    if DRY:
        status["result"] = "dry-run"
        json.dump(status, open(os.path.join(LOGDIR, f"daily-{today}.json"), "w"), ensure_ascii=False, indent=1)
        subprocess.run(["git", "-C", REPO, "checkout", "--", "."], capture_output=True)
        log("dry-run done, working tree restored")
        return

    # 7) 提交推送
    subprocess.run(["git", "-C", REPO, "add", "-A"], capture_output=True)
    diff = subprocess.run(["git", "-C", REPO, "diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        status["result"] = "no-change"
        log("no change, skip push")
    else:
        subprocess.run(["git", "-C", REPO, "-c", "user.name=FreeTV Bot", "-c", "user.email=freetv-bot@localhost",
                        "commit", "-m", f"daily update {today}: {len(final_alive)} alive"], capture_output=True)
        p = subprocess.run(["git", "-C", REPO, "push", "origin", "master"], capture_output=True, text=True, timeout=180)
        status["result"] = "pushed" if p.returncode == 0 else "push-failed"
        log("push:", status["result"], p.stderr[-200:] if p.returncode else "")
        if p.returncode == 0:
            time.sleep(45)
            try:
                online = json.loads(fetch(f"https://freetv.us.ci/channels.json?v={int(time.time())}", timeout=20))
                status["online_alive"] = online.get("alive")
            except Exception as e:
                status["online_check"] = str(e)
            # 8) 电报群同步帖
            try:
                ys = json.loads(fetch(f"https://freetv.us.ci/yingshi.json?v={int(time.time())}", timeout=20))
                ys_n = ys.get("total", "?")
            except Exception:
                ys_n = "?"
            change = []
            if added: change.append("新增：" + "、".join(added))
            if removed: change.append("下线：" + "、".join(removed))
            msg = (f"📺 FreeTV 每日同步（{today}）\n精选台单：{len(final_alive)} 台在播"
                   + ("（" + "；".join(change) + "）" if change else "（无变化）")
                   + f"\n影视直播间：{ys_n} 间\n订阅：https://freetv.us.ci/live.m3u\n播不出来的台在群里报「台名 + 播放器名」。")
            subprocess.run(["python3", "/home/ubuntu/freetv-tg-bot/tg-group-post.py", msg], capture_output=True, timeout=30)
            status["tg_posted"] = True
    json.dump(status, open(os.path.join(LOGDIR, f"daily-{today}.json"), "w"), ensure_ascii=False, indent=1)
    log("done:", status["result"])

if __name__ == "__main__":
    main()
