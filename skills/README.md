# FreeTV 免费技能包

独立开发者实战里沉淀的 Agent 技能（Skill），免费开源，拿去改成你自己的。

这些技能来自 [FreeTV看电视](https://freetv.us.ci/) 的日常运营：直播源验活、用户反馈处理、SEO 审计、App 宣传片制作。全部脱敏，不含任何源地址、令牌和私人数据。

## 技能列表

| 技能 | 干什么 |
|---|---|
| [iptv-channel-screening](skills/iptv-channel-screening/SKILL.md) | 台单筛查验真：抓帧验内容、序号推进防假流、错标台剔除 |
| [feedback-cluster](skills/feedback-cluster/SKILL.md) | 用户反馈聚类：群消息+日志聚合出 Top5 优先级 |
| [seo-audit](skills/seo-audit/SKILL.md) | SEO/GEO 自动审计：标题描述、canonical、断链、JSON-LD、llms.txt |
| [code-driven-promo](skills/code-driven-promo/SKILL.md) | 代码驱动宣传片：一条 timeline JSON 驱动真实录屏+逐句字幕+配音 |

## 怎么用

把对应目录的 `SKILL.md` 放进你的 Agent 技能目录（Claude Code / Codex / 其他支持 Skill 的工具），或直接把内容贴给 AI 当操作手册。

## 在线工具

不想自己跑？直接用网页版直播源扫描工具，粘贴台单一次测 300 台：

👉 https://freetv.us.ci/checker.html

更多免费工具（订阅生成器、台标下载、格式转换、M3U 编辑器）：https://freetv.us.ci/

## 许可

MIT。随便用，注明出处更好。
