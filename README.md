# 滚动效广告视频（scroll-ad-video）

本skill先制作滚动效广告网页，然后把「滚动就是播放键」的叙事网页（cinematic scroll / scrollytelling 网站）制作成带连贯口播配音、同步字幕和轻背景音乐的 **16:9 横屏 / 9:16 竖屏产品广告短视频 MP4**。
灵感来自：Motionsites-AI/cinematic-scroll ，它是制作动效网页，我思考，为什么不直接再进一步，动效网页转为 动效视频！ 然后就做出来了，效果不错！

## 最简单用法：

在 AI Agent : : 基于这个网页的风格和内容， 制作一个 动效滚动效果 的 新网页 index， 然后再基于它来进行 视频制作， 我现在给你例子：： https://qiaoxintang.com/

在 AI Agent : : 直接把你的店铺商品链接发给这个skill, 它就会给你制作广告片

## 交付产品：  

视频例子： https://www.bilibili.com/video/BV1cB1ZzaESs/ 

滚动效网页： https://liangdabiao.github.io/scroll-ad-video/ 

新案例·新会陈皮网页： https://liangdabiao.github.io/scroll-ad-video/chenpi/ 

<img width="2103" height="1134" alt="image" src="https://github.com/user-attachments/assets/5b008bab-5595-46df-810f-84590a8c8fc3" />


## 是什么与能力

- **从已有网页出发，动效重制新网页再出片（默认流程）**：给定品牌官网/商品页 URL 时，先抓取原站真实主色、logo、文案与图片素材，再用内置 `cinematic-scroll`（MotionSites）10 套滚动设计模板与 `scrub.js` 引擎重制一个「同品牌、强动效」的新 `index.html`，最后出片。绝不凭空编造品牌、配色与卖点。
- **也支持纯「网页转视频」模式**：用户明确要求不改原网页动效时，只做窄屏与拍摄适配后输出带配音字幕的 MP4 广告片。
- **离线逐帧精确渲染，不是实时录屏**：注入虚拟时钟接管 `requestAnimationFrame`、Web Animations 与 `performance.now`，按帧推进滚动进度 `s`，调用 CDP 截图管道喂给 ffmpeg。无掉帧、无拖影、音画零漂移。
- **保留网页全部 DOM 与代码特效**：不像 ffmpeg 重剪 mp4 会丢掉 HTML 大字、引线标签与纯代码 Canvas 场景，本工具直接在浏览器里拍原页面。
- **整篇连续配音**：使用免费的 `edge-tts` 将整篇口播稿一次性合成（语调连贯、自然换气），再按词级时间戳把画面切幕与滚动锚点卡进句间停顿，杜绝「一段一段念」。
- **双画幅原生支持**：16:9（默认 1920×1080）与 9:16（默认 1080×1920），支持按画幅注入 CSS 与隐藏网页专属 UI（聊天球、假按钮等）。
 

## 依赖与安装

系统需自备（不随仓库分发）：
- Node.js ≥ 18
- Python ≥ 3.9（并安装 `edge-tts`：`pip install edge-tts`）
- `ffmpeg` 与 `ffprobe`（加入 PATH）
- 本机官方 **Google Chrome**（自带 H.264 解码，供 WebCodecs 解码影片使用；也可通过 `--chrome` 指定路径）

安装本 skill：
1. 将本仓库克隆或复制到技能目录（例如 `~/.workbuddy/skills/scroll-ad-video/`，或作为 Claude Code / 其他支持 SKILL.md 的 Agent 的技能目录）。注意：**仓库根目录本身就是 skill 根目录**（`SKILL.md` 在根下）。
2. 安装 Node 渲染依赖（只需一次，`playwright-core` 不下载浏览器）：
   ```bash
   cd scripts && npm install --omit=dev
   ```

## 快速开始

- **从已有网页出发做滚动广告（默认）**：直接给 Agent 一个品牌官网/商品页 URL（如 `https://qiaoxintang.com/`），Agent 会先抓原站主色、logo、真实文案与图片，再动效重制全新 `index.html`，配音渲染双画幅 MP4。
- **已有滚动网页只转视频**：
  1. 在网页目录准备 `script.json`（口播稿、`s` 区间、`s_anchors` 等字段完整说明见 `SKILL.md` 与 `references/script-guide.md`）。
2. 生成连续配音与时间轴：
   ```bash
   python scripts/build_timeline.py /path/to/script.json --workdir /path/to/build
   # macOS / Linux 也可用 python3
   ```
3. 逐帧渲染并混流：
   ```bash
   node scripts/render_ad.mjs --site /path/to/site --timeline /path/to/build/timeline.json --aspect 16:9 --out ad-16x9.mp4
   node scripts/render_ad.mjs --site /path/to/site --timeline /path/to/build/timeline.json --aspect 9:16 --out ad-9x16.mp4 --bgm /path/to/bgm.wav
   ```
4. 每次运行会在 `<输出名>_qc/` 自动导出片头、各幕中点、片尾截图供验收。

## 内置参考案例（两个完整可复跑案例）

### 案例一：AURA H1 耳机广告（科技数码风，50.2s）

**本 skill 的完整交付物包含两部分**：
1. 带配音字幕的 **MP4 广告成片**（16:9 / 9:16）；
2. **最终滚动网页成品 `index.html`（含整站 `assets/`）**——拍摄时的窄屏适配与对齐优化都会保留在网页里，用户可直接本地浏览或部署到 GitHub Pages 等静态托管在线分享。

仓库自带一个完整可复跑的参考案例 `examples/aura-h1/`（虚构耳机产品「AURA H1」，50.2 秒、7 幕、16:9 与 9:16 双画幅），展示「产品全程在场 + 生图素材与代码动效分工 + 词级口播卡切幕」的做法，并已部署在线预览：

- **在线预览滚动网页成品（GitHub Pages）**：<https://liangdabiao.github.io/scroll-ad-video/>（源文件即 `examples/aura-h1/index.html`，托管自 `gh-pages` 分支根目录；`qiaoxintang/` 子目录为第二个案例）。
- **压缩参考成片**（CRF 27 压缩便于仓库分发）：
  - [16:9 横屏 1920×1080 MP4](examples/aura-h1/videos/aura-h1-ad-16x9.mp4)
  - [9:16 竖屏 1080×1920 MP4](examples/aura-h1/videos/aura-h1-ad-9x16.mp4)
- **完整源文件**：网页 `index.html`、产品图与字体 `assets/`、`script.json`（含 `s_anchors` 与 `"t:秒数"` 锚点）、已生成的人声轨 `voice.m4a` / BGM `bgm.m4a` / `timeline.json`、抽帧截图与案例说明。
- **拿来即用**：无需重新请求 TTS，直接执行 `examples/aura-h1/README.md` 里的渲染命令即可在本机重渲两版视频，或用 `script.json` 改口播重跑。

### 案例二：侨新堂官网动效重制（从已有网页出发，48.8s）

位于 `examples/qiaoxintang/`，起点是真实品牌官网 **https://qiaoxintang.com/**：先提取原站主色 `#C7000B`、logo、四大根基与产品系列文案、30 张真实图片，再重制为 7 幕动效滚动网页——首屏还原+红幕拉开、四格视差、圆形遮罩双图、红底年份红罐轨道与计数、陈皮+三卡扇形、企业风采 01–04 交错滑入、红金定版。全部素材来自原站、零新增生图；口播只用原站真实信息，字号按硬性下限放大（16:9 最小 34px、9:16 最小 23px CSS）。

- **在线预览滚动网页成品（GitHub Pages）**：<https://liangdabiao.github.io/scroll-ad-video/qiaoxintang/>
- **压缩参考成片**：
  - [16:9 横屏 1920×1080 MP4](examples/qiaoxintang/videos/qiaoxintang-ad-16x9.mp4)
  - [9:16 竖屏 1080×1920 MP4](examples/qiaoxintang/videos/qiaoxintang-ad-9x16.mp4)
- **详细说明与重渲命令**：见 [examples/qiaoxintang/README.md](examples/qiaoxintang/README.md)。

## 目录结构

```
SKILL.md                        Agent 执行主文档（流程、规则、验收清单）
README.md                       项目说明文档
LICENSE                         MIT 许可证
references/
  script-guide.md               script.json 字段、s_anchors 语法、参数表与避坑参考
  craft.md                      滚动网页动效与排版规范（整合自 cinematic-scroll）
  media.md                      首尾帧母图与无缝影片素材制作指南（整合自 cinematic-scroll）
  prompts/*.md                  10 套 MotionSites 滚动设计完整 prompt（分层拆解/光丝/俯冲/环绕等）
scripts/
  build_timeline.py             连续 TTS + WordBoundary 字对齐 + s 曲线 + SRT/人声轨
  render_ad.mjs                 虚拟时钟逐帧渲染 + 字幕/隐藏层 + ffmpeg 混流
  package.json                  Node 依赖声明（playwright-core）
assets/
  scrub.js                      滚动逐帧影片解码画布引擎（WebCodecs + mp4box，整合自 cinematic-scroll）
  vendor/
  mp4box.all.min.js             内置 mp4box.js 0.5.2（避免页面运行时从 CDN 拉取失败）
  LICENSE.mp4box.txt            mp4box.js 的 BSD-3-Clause 许可证
examples/
  aura-h1/                      完整参考案例一：AURA H1 耳机广告（科技风，含网页、成片、人声轨与截图）
  qiaoxintang/                  完整参考案例二：侨新堂官网动效重制（含网页、成片、人声轨与原站真实素材）
```

### 在线预览网页成品（GitHub Pages）

- AURA H1：<https://liangdabiao.github.io/scroll-ad-video/>
- 侨新堂：<https://liangdabiao.github.io/scroll-ad-video/qiaoxintang/>
（托管自 `gh-pages` 分支：根目录为 AURA H1，子目录 `qiaoxintang/` 为侨新堂，`chenpi/` 保留为早期陈皮页面。更新网页后可用临时 worktree 检出 `gh-pages` 复制对应案例的 `index.html` 与 `assets/` 再推送更新。）

## 成本与合规

- **软件与配音成本**：`edge-tts` 免费（需联网访问微软语音接口），离线渲染全部本地 CPU 计算，无 API 调用费。
- **素材成本**：若走一条龙建网页模式，图片/影片素材成本取决于所选模板与生成工具（纯代码模板如 Ambrel 无需生成影片；首尾帧影片模板需 4–5 张 still + 若干段 i2v 视频）。
- **商用提示**：`edge-tts` 使用微软在线语音服务，适合预览与演示；大规模商业投放前请确认语音服务商用条款或接入企业采购的 TTS（产出符合相同 `timeline.json` 结构即可）。第三方组件 `mp4box.js` 采用 BSD-3-Clause 许可证，其原始版权声明见 `assets/vendor/LICENSE.mp4box.txt`。

## License

MIT（第三方内置文件 `mp4box.all.min.js` 适用其自身的 BSD-3-Clause 许可证；整合自 Motionsites-AI/cinematic-scroll 的模板 prompt、`scrub.js`、`craft.md`、`media.md` 适用原项目 MIT 许可证，原文见 `LICENSE-cinematic-scroll.txt`）。

感谢 https://linux.do 社区支持
