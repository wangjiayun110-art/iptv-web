---
name: seo-audit
description: Deterministic monthly SEO/GEO audit for small sites - title/description length, canonical, broken internal links, JSON-LD, llms.txt and sitemap checks with a no-change precheck.
---

# SEO/GEO 自动审计

小站不用买工具，一条确定性脚本每月跑一遍就够。

## 查什么

- sitemap 里全部页面：标题长度、描述长度（中文站描述 50–160 字）、canonical 是否自指
- 同站内链断链（注意跳转外站的 `/go/` 类路径是误报，要在脚本里排除）
- JSON-LD 能否解析、FAQ 结构化数据与可见正文是否一致
- `llms.txt` / `llms-full.txt` 是否存在且口径最新（版本号、台数、站数这类易过期数字重点查）
- robots.txt、sitemap.xml 是否可达且包含新页面

## GEO 补充（让 AI 搜索引用你）

1. 列用户原话问题清单（"老人免费看央视卫视用什么"这种），逐个查 FAQ 有没有覆盖。
2. 场景页结论先行：第一段直接给答案，AI 摘录时才选你。
3. 同一事实在官网、导航站、GitHub 三处用不同说法铺开，不要复制粘贴同一段。
4. 每周在豆包/Kimi/ChatGPT 问一遍你的核心问题，看引用的是谁。

## 运行纪律

- 带 `--precheck` 预检：关键页哈希比对，无变化一句话收尾，不深挖不浪费额度。
- 有变化或预检失败才跑完整审计；确定性问题（描述太长、缺 canonical）直接修上线并复验，判断性问题只报不改。
- 每月 1 次足够，小站内容变化慢，跑勤了没增量。
