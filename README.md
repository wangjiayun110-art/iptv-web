# 📺 FreeTV看电视

免费电视直播源 + 电视 App。**130 台精选直连、今日可播 126 台，每日验活，死台自动下线**——台数不贪多，能看、稳定优先。

- 央视 17 台齐全，卫视、电影、少儿、纪录片等精选频道
- 影视直播间约 947 间（随每 3 小时同步浮动）
- 每日自动逐台检测存活，失效台自动移除，不留一堆死台

[![今日可播](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Ffreetv.us.ci%2Fchannels.json&query=%24.alive&label=%E4%BB%8A%E6%97%A5%E5%8F%AF%E6%92%AD&color=35a853)](https://freetv.us.ci/status.html) [![台单总数](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Ffreetv.us.ci%2Fchannels.json&query=%24.total&label=%E5%8F%B0%E5%8D%95%E6%80%BB%E6%95%B0&color=38bdf8)](https://freetv.us.ci/status.html)

## 官网

**https://freetv.us.ci/**

## 怎么看

### 1. FreeTV App（推荐，电视/手机通用）

下载：https://img.freetv.us.ci/freetv/freetv-app.apk（备用：https://freetv.us.ci/freetv-app.apk）

打开就能看央视卫视，遥控器 OK 选台、上下键换台，播不出的台自动跳下一台。

v2.4.92 更新：开机支付宝红包海报修复（老安卓电视 https 失败自动回退 http），首次启动也能显示。

### 2. 星港电视 App（央视卫视港澳台，电视/手机通用）

![星港电视下载](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fimg.freetv.us.ci%2Fgangtaitong-stats%2Fcount.json&query=%24.downloads&label=%E6%98%9F%E6%B8%AF%E7%94%B5%E8%A7%86%E4%B8%8B%E8%BD%BD&color=7c5cd6) ![星港电视使用设备](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fimg.freetv.us.ci%2Fgangtaitong-stats%2Fcount.json&query=%24.installs&label=%E4%BD%BF%E7%94%A8%E8%AE%BE%E5%A4%87&color=35a853)

**主入口（GitHub Release，最新版 v1.0.56）：https://github.com/wangjiayun110-art/iptv-web/releases**

直接下载：https://img.freetv.us.ci/gangtaitong/gangtaitong.apk
仓库直链（APK + 版本信息）：https://github.com/wangjiayun110-art/iptv-web/blob/master/gangtaitong.apk · https://github.com/wangjiayun110-art/iptv-web/blob/master/gangtaitong-version.json

央视、卫视、港澳台全收录，按源套分类分栏（直链 / tvbus / vstc 共 13 个源栏），同一个台多套源自动竞速、卡顿自动切轨。打开即看，台单云端更新，新版本自动推送。32/64 位通用，海信电视可装。完全免费，收费的都是盗版。

### 3. 订阅地址（m3u）

```
https://freetv.us.ci/live.m3u
```

支持 TiviMate、VLC、PotPlayer、酷9 等播放器，带台标与节目单。

### 4. TVBox 接口（主推短链，无 tvbus）
```
https://xinggangtv.com/tv
```
6 个国内实测影视源 + 3 组直连直播（含 FreeTV 精选与星港电视港台频道），无 tvbus。[使用教程](https://app.xinggangtv.com/xinggang-tvbox.html) · 更多接口见[星港导航接口目录](https://xinggangtv.com/interfaces)。
纯直播旧地址（供参考）：`https://freetv.us.ci/tvbox.json`。

## 工具

官网免费工具（打开就能用，不用注册）：

- [TVBox 接口在线检测](https://app.xinggangtv.com/tvbox-check.html)：粘贴网址或 JSON，检查单仓/多仓结构、站点数、直播源数与响应耗时
- [M3U 在线编辑器](https://freetv.us.ci/m3u-editor.html)：台单合并、去重、改台名分组，导出 m3u/txt
- [电视安装助手](https://freetv.us.ci/tv-install.html)：海信/小米/TCL/创维等品牌装直播软件步骤
- [直播源检测](https://freetv.us.ci/checker.html)：在线测 m3u 能不能播、分辨率码率
- 直播源扫描：批量测活、去重、导出可用单 https://freetv.us.ci/checker.html
- [订阅生成器](https://freetv.us.ci/generator.html) · [格式转换](https://freetv.us.ci/convert.html) · [台标下载](https://freetv.us.ci/logos.html)
- [便宜 VPS 比价](https://freetv.us.ci/vps.html)：RackNerd / Vultr / 阿里云配置价格续费对比（购买链接含推广返佣，不影响你的价格）

## 星港导航

免费无广告的影视与电视工具导航（在线影视、影视电视工具、直播频道、App下载、星港生态、工具教程），建议收藏：**https://xinggangtv.com/**（124 站）· [TVBox / IPTV 接口目录](https://xinggangtv.com/interfaces)


## 节目单（EPG）与存活状态

- EPG 节目单：https://freetv.us.ci/epg.xml （台单已带 `x-tvg-url` 指向它，`tvg-id` 与台名对齐，播放器自动加载）
- 存活状态页：https://freetv.us.ci/status.html （每日验活结果逐台公开）
- 原始数据：https://freetv.us.ci/channels.json

## 社区投稿

学 iptv-org 的社区打法，欢迎投稿和报故障：

- [投稿新源](https://github.com/wangjiayun110-art/iptv-web/issues/new?template=new-source.yml)：写台名、链接、地区，我们抓帧验真后收录。**成人源一律不收**；范围央视/卫视/港澳台/新马华语，假流错标不收。
- [报故障](https://github.com/wangjiayun110-art/iptv-web/issues/new?template=bug-report.yml)：台播不了/卡顿/错台，带台名 + 播放器名。

## 社区

- 电报频道（台单更新通知）：https://t.me/freetv_us_ci
- 电报交流群（报故障带台名+播放器名）：https://t.me/freetv_chat
- YouTube 频道「FreeTV 看电视」@FreeTV看电视：安装与卡顿教程

## 自动更新

每日 07:00（北京时间）自动逐台验活后重生成台单；影视直播间每 3 小时同步一次。

## 免责声明

本站所有直播源均收集自互联网公开资源，仅供技术学习与交流测试，请在 24 小时内删除。如涉及版权问题，请联系处理。
