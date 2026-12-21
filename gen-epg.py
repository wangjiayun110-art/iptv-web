#!/usr/bin/env python3
"""生成自有 EPG 节目单 epg.xml（学 iptv-org/epg 打法）。

上游节目数据取自 epg.112114.xyz/pp.xml（此前台单直接引用它），
本脚本把上游 channel id 重映射到本站台单 tvg-id（=台名），
只保留本站台单里有的台，输出 epg.xml 挂官网：
  https://freetv.us.ci/epg.xml
台单 live.m3u 头 x-tvg-url 指向它，播放器按 tvg-id 对齐节目单。
每日更新由 daily-update-tokyo.py 调用；也可单独跑：python3 gen-epg.py
"""
import json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.abspath(__file__))
UPSTREAM = "https://epg.112114.xyz/pp.xml"

# 本站台名 -> 上游 id（自动匹配不到时用别名）
ALIAS = {
    "齐鲁频道": "山东齐鲁",
    "怀旧剧场": "CCTV怀旧剧场",
    "湖南卫视4K": "湖南卫视",
    "东方卫视4K": "东方卫视",
    "CGTN Documentary": "CGTN纪录",
    "CGTN 纪录": "CGTN纪录",
    "CCTV-5+ 体育赛事": "CCTV5+",
    "山东教育": "山东教育卫视",
}


def norm(s):
    return re.sub(r"[\s\-·]", "", s).upper()


def match(name, idmap):
    if name in ALIAS and ALIAS[name] in idmap.values():
        return ALIAS[name]
    cands = [norm(name)]
    m = re.match(r"CCTV-(\d+\+?)", name)
    if m:
        cands.append("CCTV" + m.group(1))
    if norm(name) in idmap:
        return idmap[norm(name)]
    for c in cands:
        if c in idmap:
            return idmap[c]
    return None


def main():
    chans = json.load(open(os.path.join(REPO, "channels-public.json"), encoding="utf-8"))
    names = []
    for c in chans:
        if c["name"] not in names:
            names.append(c["name"])

    req = urllib.request.Request(UPSTREAM, headers={"User-Agent": "Mozilla/5.0 FreeTV-EPG"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    root = ET.fromstring(raw)

    idmap = {}
    for ch in root.findall("channel"):
        cid = ch.get("id")
        if cid:
            idmap[norm(cid)] = cid

    # 上游 id -> 本站台名（一个上游 id 只映射第一个台名）
    rev = {}
    matched = []
    for n in names:
        up = match(n, idmap)
        if up and up not in rev:
            rev[up] = n
            matched.append(n)

    tv = ET.Element("tv", {"info-name": "FreeTV EPG", "info-url": "https://freetv.us.ci/"})
    for up, n in rev.items():
        ch = ET.SubElement(tv, "channel", {"id": n})
        dn = ET.SubElement(ch, "display-name", {"lang": "zh"})
        dn.text = n
    prog = 0
    for p in root.findall("programme"):
        up = p.get("channel")
        if up not in rev:
            continue
        np = ET.SubElement(tv, "programme",
                           {"channel": rev[up], "start": p.get("start", ""), "stop": p.get("stop", "")})
        for child in p:
            np.append(child)
        prog += 1

    out = os.path.join(REPO, "epg.xml")
    ET.ElementTree(tv).write(out, encoding="utf-8", xml_declaration=True)
    print(f"epg.xml: {len(matched)}/{len(names)} 台匹配, {prog} 条节目, {os.path.getsize(out)} 字节")
    print("匹配台:", "、".join(matched))
    if prog == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
