---
name: scroll-ad-video
description: 滚动效广告视频（内置 cinematic-scroll 网页模板与滚动引擎）——可先用内置 10 套 MotionSites 滚动设计模板 + scrub.js 引擎制作电影感滚动叙事网页，再加 edge-tts 连续配音、字幕和轻背景音乐，离线逐帧渲染成 16:9 横屏或 9:16 竖屏产品广告短视频 MP4；也支持直接把现成滚动网页转成广告片。当用户要做滚动叙事网页/产品滚动广告、滚动网页转宣传片、配音短视频，或提到「滚动效广告视频」时使用。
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

## 两种工作模式（先判断走哪条路）
- **模式 A：从已有网页开始 → 动效重制新网页 → 出片（默认，唯一推荐）**。用户给出一个品牌官网/电商页/参考网页 URL（或现有网页目录）时，**绝不从零凭空编品牌、配色、文案和素材**：
  1. **先抓原站**：用 Playwright 打开原网页，截图 + 提取真实主色、字体、板块结构、正文文案、logo/产品图/实拍图，下载素材到本地 `assets/`。口播与字幕只使用原站真实信息，不编造价格、年份、功效。
  2. **再做动效滚动新网页**：保留原站品牌色、logo、真实文案与真实图片，按第 0 步选一套内置模板的动效语言，重制一个全新 `index.html`（视差、遮罩揭示、画中画拉远、分层炸开、年份计数、产品轨道等），**重点是「同一个品牌，动效升级」**，不是另起炉灶。
  3. **拍成广告视频**：读新网页滚动机制 → 写连贯口播 → 按配音排滚动 `s` → 逐帧拍网页 → 加字幕/轻 BGM 混流。**最终优化后的网页目录（含 `index.html` 与本地素材）必须与 MP4 一起交付**。
- **模式 B：只拍现成网页（用户明确要求不改原网页时）**。不重写其动效逻辑，只做拍摄适配（暴露 `window.__film`、窄屏 CSS、`layouts[画幅].hide` 隐藏网页专属 UI），再走第 1–5 步出片。

> 本 skill 已整合原 `cinematic-scroll-websites`（Motionsites-AI/cinematic-scroll，MIT 许可证，见 `LICENSE-cinematic-scroll.txt`）的 10 套设计 prompt、`references/craft.md`、`references/media.md` 与 `assets/scrub.js`，**不再需要单独安装上游 skill**。

## 输入
- 一个可运行的滚动网站目录（含 `index.html`，媒体在本地或 http 可访问；本地 file:// 不行，脚本会自己起 http 服务），或一个已部署的 http(s) 网页地址。
- 用户的产品故事/卖点重点（没有就根据网页文案提炼，并在交付时列出你编写的口播文案）。
- 画幅要求：默认 **16:9 与 9:16 各出一版**（用户只要一种就出指定版本）。

## 标准流程

> **完整参考案例（两个不同风格与素材路径，均含网页成品与压缩成片）**：
> - `examples/aura-h1/`：科技数码（AURA H1 降噪耳机，50.2s）。在线网页：https://liangdabiao.github.io/scroll-ad-video/ 。展示抠图产品跨幕复用、爆炸图引线、多配色交叉淡化、`s_anchors` 含 `"t:秒数"` 与 `sToTime/sAtTime` 反推。
> - `examples/qiaoxintang/`：品牌官网出发的动效重制（侨新堂新会陈皮，48.8s，起点为 https://qiaoxintang.com/ ）。在线网页：https://liangdabiao.github.io/scroll-ad-video/qiaoxintang/ 。展示「抓原站主色 `#C7000B`/logo/真实文案/30 张真实图 → 7 幕滚动动效重制（首屏还原+红幕拉开、四格视差、圆形遮罩双图、年份红罐轨道与计数、三卡扇形、理念交错、红金定版）」，全部素材来自原站、零新增生图，口播只用原站真实信息。
> 做产品广告前先看对应品类的案例 README、`script.json` 与 `index.html` 复用结构。
> 参考案例固定保留 `aura-h1`、`qiaoxintang` 两个即可；之后做的新产品案例不要默认拷入 `examples/`（除非用户明确要求），避免仓库膨胀。
> 注意：两个案例展示的是「网页 + 成片」的完整结果与排版规范。模式 A 必须先把用户给的网页抓下来再动效重制；模式 B 不改原网页动效。无论哪种模式，只要网页在配合口播时做了优化，**都必须把最终优化后的网页目录（含 `index.html` 与本地素材）作为成品交付给用户**。

### 第 0 步：从已有网页出发，建动效滚动网页（模式 A；模式 B 跳到第 1 步）

0. **抓原站（模式 A 的第一动作，不可跳过）**：
   - Playwright 打开用户给的 URL，按视口高度逐屏截图拼图，记录主色（统计 CSS 高频色值）、标题/正文字号、板块顺序、全部 `<img>` 与 CSS `background-image` URL。
   - 下载关键素材（logo、首屏主视觉、产品图、实拍图、背景纹理）到项目 `assets/`，生成缩略拼图确认每张图内容后再选用；弃用与产品不符的生图。
   - 新网页 `index.html` 必须沿用原站品牌色、logo、真实文案与真实产品图，首幕可从「原站首屏的还原」开始，再进入滚动动效升级。口播只引用原站真实信息。
1. **读需求**：产品是什么、核心卖点、结尾行动指令（CTA）、目标画幅（16:9 / 9:16）。优先复用原站素材或用户提供的实拍图/商品官方图。
2. **选一套最贴产品形态的滚动模板**（先一句话告诉用户选了哪套、为什么），**完整读对应的 `references/prompts/*.md`**，它是版式、尺寸、配色与滚动节奏的规格书：

   | 模板（prompt 路径 `references/prompts/…`） | 滚动时画面发生什么 | 适合什么产品 | 素材形态 |
   |---|---|---|---|
   | Emberbun 分层拆解 `burger-stack.md` | 堆叠主体浮起拆成带标注的层，合拢后归入全系产品 | 多层结构、食品配料、由部件组成的产品 | 分层图或分段影片 |
   | Ambrel 光丝流形 `energy-fibres.md` | 光丝随场景变换形态，最后收束成数据面板 | 软件、能源、金融、数据、抽象科技 | **纯代码，无需影片** |
   | Coffee Spiral 镜头俯冲 `coffee-spiral-scroll.md` | 镜头钻进旋转的产品肌理内部，再拉出到产品阵列 | 饮品、美妆、液体、强肌理质感 | 首尾帧影片 |
   | Stone Mill Matcha 工序叙事 `stone-mill-matcha.md` | 一页一道制作工序，最后落进商店 | 工艺、手作、餐饮、制作过程 | 工序影片/场景图 |
   | Knitwear 物穿其境 `knitwear.md` | 一个物件穿行于一个「原来就是产品本身」的世界里 | 时尚、家居、玩具、旅行、品牌故事 | 首尾帧影片 |
   | Stride 3D 单品巡礼 `protein-bars.md` | 一个 3D 产品旋转、沿页面行进，最后落进购买区 | 包装消费品、多规格/多配色产品 | 3D/序列影片或代码 |
   | Haulpoint 流程演示 `freight-services-hero.md` | 一件事从头做到尾，随后服务项目依次滑过 | 服务、物流、维修、B2B 流程 | 首尾帧影片 |
   | Novu 环绕主角 `fox-couture.md` | 镜头围绕一个角色/单品环绕并拉远 | 时尚、IP 角色、单一核心大单品 | 环绕影片/多角度 |
   | Mossline 飞越场景 `moss-island.md` | 镜头飞入一片景观，降落在信息所在处 | 自然、文旅、地产、户外、香氛 | 首尾帧影片 |
   | Renaissance Film 画中拉远 `renaissance-film.md` | 一次连续拉远：每幅画面都在更大的画面里 | 文化、工作室、展览、老字号/品牌历史（如陈皮年份叙事） | 嵌套画幅影片 |

3. **控制成本与工期（重要）**：
   - 影片类模板按 `references/media.md` 做「每场交界 1 张母图（4–5 张 still）→ 相邻 still 之间 i2v 首尾帧生成 4–6s 无缝片段」，成本与时间较高；赶时间或测试阶段优先选 **纯代码模板（如 Ambrel）** 或「**抠图产品/场景图 + 代码运镜/拆解/旋转 + 局部生视频**」的轻量混合路线（保留模板的分镜节奏与版式，不强求整段 scrub 影片）。
   - 用 `scrub.js` 做影片滚动时，把 `<skill>/assets/scrub.js` 复制进网站目录（如 `assets/scrub.js`），**不要用 `<video>.currentTime` 硬拉**（会卡）。mp4box 在出片时由渲染脚本自动接管为本地文件，建站自测时可联网加载或手动指定本地路径。
4. **写代码前必读 `references/craft.md`**：一个主循环驱动全页、文字窗口绑同一个滚动进度、sticky 舞台 + 每幕约 1.2–1.8 屏滚动距离、文字绝不压主体、末幕落行动指令。
5. **建站时就为「拍片 + 手机竖屏」留好接口**（少返工的关键）：
   - 把 `createFilm(...)` 实例挂到 `window.__film`（渲染脚本会等 `__film.ready === true` 才开拍，绝不拿静态海报冒充影片）。
   - 单一大舞台影片：让 `film.draw(t)` 的 `t` 跟随滚动进度；页面暴露清晰的 `s`（`scrollY / (N * innerHeight)` 或 `scrollY / maxScroll`，记录 `N` 供 `script.json` 的 `scroll_span_screens` 使用）。若代码里有 `s += (goal - s) * …` 平滑追赶，渲染器会推进虚拟时钟收敛，但尽量让窗口中点处画面稳定停留（平坦段）。
   - 模板自带的顶部假导航、购物车按钮、「scroll to explore」提示、Next/Prev 按钮等**网页专属 UI 尽量做精简**，或在出片时写进 `script.json` 的 `layouts[画幅].hide` 隐藏；文案里绝不出现「向下滚动探索」。
   - **9:16 竖屏**：`scrub.js` 配好 `focus: t => …` 保证主体不被裁掉；大字与标签在窄屏下不溢出、不压字幕安全区（竖屏 CSS 视口 540×960 下，主要内容底边保持在 y≈780 以上）。
   - 页面通过本地 HTTP 打开预览，无控制台报错、无外部 CDN 字体/脚本阻断（中文字体建议子集化本地 `woff2`）。
   - **不要用 `id="film"` 或 `id="story"` 等会形成 `window.film` 的 DOM id**：浏览器会把带 id 的元素挂到 `window`，渲染器误判为 `scrub.js` 影片句柄并一直等 `.ready` 超时。纯代码页面用 `id="filmLayer"` 之类命名；滚动占位高度须为 `(SPAN+1)*100vh`，否则末幕 `s` 被浏览器滚动上限截断。

### 第 0 步实战经验（从已有网页重制时逐条核对）
- **先定区间再写动画**：把 `build/timeline.json` 的 `s_keyframes` 直接作为每幕 `RANGE` 边界，并让每幕动画按局部进度 `loc(i)` 归一化；末幕出场系数必须固定为 `0`（写成 `1` 会让终章整段空白）。
- **首幕避重影**：原站首屏 banner 若自带大字，叠新标题时加强渐变遮罩（竖屏上部 ≥0.96 不透明）或改用无字产品图，否则同一句文案会双影重叠。
- **竖屏排版防断词**：两列中文卡片在 540px CSS 宽下会把「品质至上 客户为本」拆成断词，改为单列四行 + `grid-template-columns:52px 1fr`；主要内容底边控制在 ≤83vh（字幕在 86vh 以下）。
- **字号验收只量可见叶子节点**：`getComputedStyle` 遍历时跳过 `visibility:hidden` / `opacity:0` 与含子元素的容器，否则末帧会误报无文字；子集化字体后按页面实际文案做缺字校验。
- **素材取舍**：只用抓到的原站真实图，且先拼缩略图逐张确认；生图一旦与原品尺寸/形态不符即弃用，不要勉强入镜。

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
   - **字号下限（硬性）**：16:9 页面最小文字 ≥34px、字幕 ≥38px；9:16 页面最小文字 ≥23px CSS（输出 ≥46px）、字幕 ≥22px CSS（输出 ≥44px）。绝不允许出现看不清的小字；渲染时用 `--subFontPx 38`（横屏）/ `--subFontPx 22`（竖屏），并用 DOM 实测最小 `fontSize`（仅限可见叶子节点）验收；
   - 片尾定版信息清晰完整。
2. **查音轨与时长**：`ffprobe` 确认视频流（H.264 yuv420p，分辨率 1920×1080 或 1080×1920，30fps）与音频流（AAC 48kHz）都在，时长与 `timeline.duration` 一致（误差 <0.1s）。
3. **查人声连贯度（必做）**：跑 `ffmpeg -i build/voice.wav -af silencedetect=noise=-40dB:d=0.8 -f null -` 检查静音段——除片头 `start_pad` 和片尾定版留白外，中间**不应出现 ≥0.8s 的静音**（出现即说明口播被拆断，必须改回整篇连续合成）。
4. 发现问题（如某个场景构图挤、字幕挡产品、滚动区间没走到最佳画面）就改 `script.json` 的 `waypoints`/`layouts` 或网页的窄屏布局，**重跑对应画幅**，改好再给。
5. **交付（三类产物一起给，缺一不可）**：
   - **视频成片 MP4**：16:9（及用户需要的 9:16）文件路径，用 `present_files` 呈现；
   - **最终滚动网页 `index.html` 与整站目录**：用户同样要这份网页成品（用于本地打开、发给别人或自行部署到 GitHub Pages 等静态托管）。若拍摄时给网页做过窄屏排版、`window.__film` 暴露、`overflow-x: clip` 等优化，**必须把优化后的网页源文件保留/复制到交付目录**（例如与 MP4 同级的 `site/` 目录或直接更新用户网站目录），不要只留 MP4；同时在回复里给出本地预览方式（`python -m http.server 8000 --directory <网站目录>`）和部署建议；
   - **文案说明**：列出实际口播稿、由你补写的卖点/价格提示供用户核对，并说明口播音色和 BGM 来源。
