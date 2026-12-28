---
name: scroll-ad-video
description: 滚动效广告视频——把做好的滚动叙事网页（cinematic scroll / scrollytelling 网站）加上 edge-tts 配音、字幕和轻背景音乐，离线逐帧渲染成 16:9 横屏或 9:16 竖屏产品广告短视频 MP4。当用户要把滚动网页/滚动特效网站转成广告片、宣传片、配音短视频、产品讲解视频，或提到「滚动效广告视频」时使用。
---

# 滚动效广告视频

把一个「滚动就是播放键」的网页变成带口播配音、字幕、轻 BGM 的产品广告视频（16:9 横屏 / 9:16 竖屏，MP4）。
核心原则：**不实时录屏**。用虚拟时钟 + 按帧设置滚动位置逐帧离线渲染，音画严格对齐、无掉帧。

## 前置依赖（先检查，缺啥装啥）
- `ffmpeg` 与 `ffprobe` 在 PATH。
- Python 包 `edge-tts`（`pip install edge-tts`；非 Windows 系统命令通常是 `python3`）。
- 本机官方 **Google Chrome**（自带 H.264 解码，WebCodecs 用；不要用无 H.264 的开源 Chromium）。macOS/Linux/非默认路径用 `--chrome` 指定。
- `scripts/` 目录内依赖 `playwright-core`（首次克隆后 `cd scripts && npm install`；`node_modules` 不入 Git 仓库）。无需下载 Playwright 浏览器，脚本自动找本机 Chrome。
- 若目标网页自身从 unpkg/jsDelivr 拉取 Lenis 等脚本，出片时需保证网络能访问这些 CDN（mp4box 已由本 skill 本地接管，不走外网）。

## 核心边界（必须遵守）
- **本 skill 零素材生成**：绝不调用任何生图或生视频模型，也不新建/重写网页动效来冒充原网页。素材与动效全部来自上游已经做好的滚动网页（纯代码场景、three.js、canvas、或 `scrub.js` 滚动逐帧影片皆可）；本 skill 只做「读网页滚动机制 → 写连贯口播 → 按配音排滚动 `s` → 逐帧拍网页 → 加字幕/轻 BGM 混流」。
- 若用户还没有网页，先交由上游网页 skill（如 `cinematic-scroll-websites`）把网页做好，再回到本 skill 出片。

## 输入
- 一个可运行的滚动网站目录（含 `index.html`，媒体在本地或 http 可访问；本地 file:// 不行，脚本会自己起 http 服务），或一个已部署的 http(s) 网页地址。
- 用户的产品故事/卖点重点（没有就根据网页文案提炼，并在交付时列出你编写的口播文案）。
- 画幅要求：默认 **16:9 与 9:16 各出一版**（用户只要一种就出指定版本）。

## 标准流程

> **完整参考案例（两个不同风格与素材路径，均含网页成品与压缩成片）**：
> - `examples/aura-h1/`：科技数码（AURA H1 降噪耳机，50.2s）。在线网页：https://liangdabiao.github.io/scroll-ad-video/ 。展示抠图产品跨幕复用、爆炸图引线、多配色交叉淡化、`s_anchors` 含 `"t:秒数"` 与 `sToTime/sAtTime` 反推。
> - `examples/chenpi/`：东方风物/食品茶饮（新会陈皮，55.3s，基于用户 3 张实拍图制作）。在线网页：https://liangdabiao.github.io/scroll-ad-video/chenpi/ 。展示实拍包装原字保留（径向遮罩融底）+ i2i 透明底单瓣母图、中文字体 `text=` 子集化（约 78KB）、`__SUBS` 分句时间戳反推关键词 `kwTime()` 点亮卡片、宋体衬线标题风。
> 做产品广告前先看对应品类的案例 README、`script.json` 与 `index.html` 复用结构。
> 注意：本 skill 本身只负责把现成网页拍成视频；两个案例展示的是「上游网页 + 本 skill 成片」的完整结果与排版规范，而不是让你重写用户已有网页。若网页在配合口播时做了优化，**必须把最终优化后的网页目录（含 `index.html` 与本地素材）作为成品交付给用户**（并建议/协助部署到 GitHub Pages 等静态托管便于在线分享）。

### 1. 摸清网页的滚动时间轴
读网页代码，确认：
- 滚动进度 `s`（0..1）怎么算：`window.scrollY / (N * innerHeight)` 还是 `scrollY / maxScroll`。
  - 若是 `N` 屏故事区（如 `N=6`），在 `script.json` 里写 `"scroll_span_screens": 6`，保证 `s` 精确对应。
- 每个场景 `s` 区间、影片 `t` 区间、文案窗口（哪个 `s` 区间大字最完整、无遮挡）。
- **找到最佳视觉窗口**：每个场景选一个「大字清晰 + 主体漂亮 + 标签齐全」的 `s` 区间，广告脚本围绕这些窗口写。
- 若影片通过 `createFilm`（`scrub.js`）解码，让页面把实例挂在 `window.__film`（或 `window.film`）上——渲染脚本会等 `film.ready === true` 才开拍，避免前几秒用静态海报冒充血肉影片。
  - 网页用的是 `scrub.js` 且没暴露实例时：在页面 script 里给 `const film = createFilm(...)` 补一句 `window.__film = film;`（一行即可，不改变任何交互）。
- 网页如果有固定聊天悬浮球、假链接导航、Next/Prev 按钮等「网页专属 UI」，记进 `layouts[画幅].hide`，拍摄时隐藏。

### 2. 写广告口播与分镜 `script.json`
规范见 `references/script-guide.md`（文案字数、节奏、前后 3 秒钩子、CTA 定版、`waypoints` 写法）。
要点：
- **必须写「整篇能一口气读完」的连贯口播稿**：场景只是画面分段，口播绝不能一幕一段各自起句收尾。相邻场景之间优先用逗号衔接（上一幕 `narration` 末尾写 `，` 而不是 `。`），全片只在真正大转折用句号。`build_timeline.py` 会把所有场景 `narration` 拼成一篇**单次调用 edge-tts**（保证语调连贯、自然换气），再用词级时间戳把画面切幕点卡进句间停顿。
- **严禁给每幕单独生成 TTS 再按 lead_in/hold_after 拼静音**（这是「语音一段一段不连贯」的根因，已被实测否决）。
- 先定场景顺序与 `s_start / s_end`，再写口播；每幕对应口播约 16–26 字，全片 4–5 幕控制在 75–110 字（约 18–25 秒）。
- **字幕分句 ≤17 字**（脚本按句号分块、逗号切分并用词边界对齐时间），口播说要点、页面大字给记忆点，两者不必逐字相同但绝不能互相矛盾。
- **用 `s_anchors` 让画面踩在口播词点上**（推荐）：网页的大字显隐、标签出现、影片段落都绑在固定 `s` 值上，把 `s` 锚到 `场景id.speech_start / speech_end / speech_mid` 加减秒数偏移上，让大字在对应口播响起前刚好亮出、标签在念卖点时全部亮起。不填时才退回按场景区间 `waypoints` 均摊。
- 最后一幕留 1.5–2.0 秒品牌与行动指令定版（末幕 `hold_after` 默认 1.8），不加「scroll to explore / 向下滚动探索」这类只给网页访客看的话。

### 3. 生成配音与时间轴
```bash
python <skill>/scripts/build_timeline.py script.json --workdir ./build
```
产出：
- `build/timeline.json`（时长、`s_keyframes`、字幕时间窗、隐藏选择器、人声 wav 路径）
- `build/tts/full_voice.mp3`（整篇一次性合成的 edge-tts 连续配音，带缓存）
- `build/voice.wav`（片头加 `start_pad`、中间零人为插入静音的连续人声轨）
- `build/narration_full.txt`（实际送去合成的整篇口播原文）与 `build/subtitles.srt`

常用音色（edge-tts 免费，中文）：
- 女声清亮有食欲/亲和：`zh-CN-XiaoxiaoNeural`（默认，`rate: "+10%"`）
- 男声沉稳品质感：`zh-CN-YunjianNeural` 或 `zh-CN-YunxiNeural`（`rate: "+8%"`）
- 更详细的参数与边界说明见 `references/script-guide.md`。

### 4. 逐帧渲染 + 混流
16:9（默认输出 1920×1080）与 9:16（默认输出 1080×1920）：
```bash
node <skill>/scripts/render_ad.mjs --site <网站目录> --timeline ./build/timeline.json --aspect 16:9 --out ad-16x9.mp4 --bgm <bgm文件>
node <skill>/scripts/render_ad.mjs --site <网站目录> --timeline ./build/timeline.json --aspect 9:16 --out ad-9x16.mp4 --bgm <bgm文件>
```
- BGM 音量默认 `0.02`（极轻衬底，BGM 均值比人声低约 28 dB、峰值比人声峰值低 30 dB 以上，句间停顿不抬音量）。不要调高到盖过人声；没有授权明确的 BGM 就不要乱抓音乐，可留空不加 BGM 或合成简单的无版权垫底氛围音。
- `--mp4box` 已自动路由到本地 `assets/vendor/mp4box.all.min.js`（避免 `importScripts` 走外网失败导致静默退回静态图）。
- 运行结束会在 `<out文件名>_qc/` 自动生成片头、每场景中点、片尾的截图。

### 5. 验收（必须自己先看，再交付）
1. **看抽帧**：用看图工具逐张查看 `_qc/` 下的图：
   - 无黑屏、无静态海报顶替影片、无邻近帧跳变残影；
   - 文字不被主体压住、字幕不压主体、9:16 标签没有被裁掉；
   - 片尾定版信息清晰完整。
2. **查音轨与时长**：`ffprobe` 确认视频流（H.264 yuv420p，分辨率 1920×1080 或 1080×1920，30fps）与音频流（AAC 48kHz）都在，时长与 `timeline.duration` 一致（误差 <0.1s）。
3. **查人声连贯度（必做）**：跑 `ffmpeg -i build/voice.wav -af silencedetect=noise=-40dB:d=0.8 -f null -` 检查静音段——除片头 `start_pad` 和片尾定版留白外，中间**不应出现 ≥0.8s 的静音**（出现即说明口播被拆断，必须改回整篇连续合成）。
4. 发现问题（如某个场景构图挤、字幕挡产品、滚动区间没走到最佳画面）就改 `script.json` 的 `waypoints`/`layouts` 或网页的窄屏布局，**重跑对应画幅**，改好再给。
5. **交付（三类产物一起给，缺一不可）**：
   - **视频成片 MP4**：16:9（及用户需要的 9:16）文件路径，用 `present_files` 呈现；
   - **最终滚动网页 `index.html` 与整站目录**：用户同样要这份网页成品（用于本地打开、发给别人或自行部署到 GitHub Pages 等静态托管）。若拍摄时给网页做过窄屏排版、`window.__film` 暴露、`overflow-x: clip` 等优化，**必须把优化后的网页源文件保留/复制到交付目录**（例如与 MP4 同级的 `site/` 目录或直接更新用户网站目录），不要只留 MP4；同时在回复里给出本地预览方式（`python -m http.server 8000 --directory <网站目录>`）和部署建议；
   - **文案说明**：列出实际口播稿、由你补写的卖点/价格提示供用户核对，并说明口播音色和 BGM 来源。
