---
name: code-driven-promo
description: Make app promo videos and Shorts from a single timeline JSON driving real screen recordings, per-sentence captions and voiceover; edit copy by editing JSON and re-rendering.
---

# 代码驱动 App 宣传片

一条 timeline JSON 驱动画面/字幕/声音，改文案只改 JSON 重跑，不重新剪辑。

## 红线

- 素材只用真实截图/官网录屏/真机实拍；合成画面、假封面不做成片，用户一眼看穿。
- 配音用合成声要在上传时勾 AI 内容披露。
- 成片先给负责人看，点头才发布。

## 做法

1. 备真实素材（录屏/截图）+ 配音 mp3，放同一目录。
2. 写 `timeline.json`：

```json
{"width":1080,"height":1920,"audio":"voice.mp3",
 "scenes":[{"video":"rec.mp4","caption":"逐句字幕","duration":3.0},
           {"image":"shot.png","caption":"下一句","duration":2.5}]}
```

Shorts 竖屏 1080×1920，长视频 1920×1080。每句字幕一个 scene，duration 按配音逐句时长对齐（约 2.5 秒一镜）。

3. 用 ffmpeg 按 timeline 拼接画面、烧字幕、混音轨渲染。
4. **验收（数字，不用感觉）**：ffprobe 时长 ≈ 配音时长、分辨率对、抽 3 帧看字幕不溢出不遮关键画面、volumedetect 确认全程有声。任一不过改 JSON 重跑，不带病交付。
5. 发布：标题带用户原话问题，简介和置顶评论放下载/工具链接。
