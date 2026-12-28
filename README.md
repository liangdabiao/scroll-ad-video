# 参考案例：AURA H1 旗舰降噪耳机广告

完整可运行的产品广告案例（网页 + 素材 + 口播脚本 + 连续人声轨 + 双画幅成片）。
产品「AURA H1」、卖点参数与首发价为演示虚构，仅作版式与流程参考。

## 在线预览网页

- **GitHub Pages 在线版**：<https://liangdabiao.github.io/scroll-ad-video/>（直接在浏览器滚动浏览本目录的 `index.html`）。

## 成片预览（压缩版）

| 画幅 | 规格 | 文件 |
|---|---|---|
| 16:9 横屏 | 1920×1080，30fps，50.2s，H.264（CRF 27 压缩） | [videos/aura-h1-ad-16x9.mp4](videos/aura-h1-ad-16x9.mp4) |
| 9:16 竖屏 | 1080×1920，30fps，50.2s，H.264（CRF 27 压缩） | [videos/aura-h1-ad-9x16.mp4](videos/aura-h1-ad-9x16.mp4) |

> 仓库内视频为压缩预览版；用下方命令在本机重渲会得到 `--crf 19` 的原始高码率版本。

| 开场产品 + 核心卖点 | 爆炸拆解 + 规格引线 |
|---|---|
| ![hero](stills/01-hero.jpg) | ![driver](stills/03-driver.jpg) |
| **材质与四色切换** | **规格宫格 + 价格 CTA 定版** |
| ![craft](stills/06-craft.jpg) | ![specs](stills/07-specs.jpg) |

## 为什么选这个案例做参考

1. **产品全程在场**：`index.html` 里舞台固定，每幕有独立的产品图实例（避免跨幕复用同一个 `<img>` 导致交叉淡化互相抢位置），7 幕连续讲产品，不切到无关抽象场景。
2. **生图用在合适的地方，运动交给代码**：
   - 生图素材：抠好的产品母图（`assets/p-master.webp`）、核心单元 5 层爆炸图（`assets/p-driver.webp`）、材质微距（`assets/macro.webp`）、月光银/深海蓝/香槟沙配色变体（`p-silver` / `p-blue` / `p-sand.webp`）。
   - 代码动效：数字跳动、噪音对比条、声波衰减、前后双 canvas 空间音频轨道穿绕（产品在环中间）、72 格电量刻度环、四色交叉淡化与光晕联动、微距推镜。成片不依赖 MP4 影片。
3. **切幕与词级口播时间对齐**：
   - `script.json` 的 `s_anchors` 把每幕 `s` 区间锚到 `speech_start / speech_end` 和固定秒点 `t:14.05`；整篇口播只合成一次 edge-tts（`zh-CN-XiaoxiaoNeural`，`rate: "+18%"`），中间无 ≥0.8s 静音。
   - 页面加载 `assets/keyframes.js`（即 `timeline.json` 的 `s_keyframes`），用单调反函数 `sToTime(s)` / `sAtTime(t)` 反推视频时间：前幕文字先上移淡出、后幕再淡入（不叠字），参数高亮与换色卡在对应口播瞬间。
4. **16:9 与 9:16 双套排版**：同一 `index.html` 内分别为横屏和窄屏（540 CSS px 宽命中 `@media (max-width: 820px)`）布置卡片、引线标签和爆炸图参数位，字幕不压产品。

## 7 幕结构

| 幕 id | 内容 | 口播关键词（画面锚点） |
|---|---|---|
| `hero` | 暗场亮相 + `-48dB / 40mm / 60h` 三张卖点卡 | 「把喧嚣关在门外」 |
| `anc` | `-48dB` 大字、环境噪音对比条、声波衰减 canvas | 「六麦克风阵列」「负四十八分贝」 |
| `driver` | 5 层爆炸图 + 3 张声学卡（40kHz / 40mm / 14Hz 按物理高度排列，引线不交叉） | `t:14.05` / `15.75` / `18.85` 依次点亮 |
| `spatial` | 前后双 canvas 扁椭圆轨道在产品前后穿绕 + 头部追踪卡 | 「三百六十度空间音频」 |
| `battery` | 60h 大数字 + 72 格电量环 + 快充卡 | 「六十小时超长续航」 |
| `craft` | 四款配色切换 + 联动光晕 + 拉丝铝/铜圈/蛋白皮微距卡 | 「四款配色随心选」 |
| `specs` | 6 宫格规格 + ¥2,499 价格卡 + 预约 CTA，片尾静止定版 1.8s | 「首发价两千四百九十九元」 |

## 目录说明

```
index.html               完整滚动网页（7 幕、横竖屏自适应、纯 s 驱动 + keyframes 时间反推）
script.json              口播稿、s 区间、s_anchors（含 t:秒数 锚点）、双画幅配置
assets/                  产品图 webp、Geist 字体、keyframes.js（s_keyframes 镜像）
build/
  timeline.json          已生成的时间轴（voice_wav 指向同目录 voice.m4a，可直接渲染）
  voice.m4a              整篇一次合成的连续人声轨（AAC，原 build 的 wav 压缩版）
  bgm.m4a                轻衬底氛围音（渲染时用 --bgm-gain 0.02）
  subtitles.srt          分句字幕
  narration_full.txt     送去 TTS 的完整口播原文
videos/                  16:9 与 9:16 压缩参考成片
stills/                  代表性画面截图（取自 _qc 抽帧）
tools/
  remove_bg.py           上游素材工具：绿幕产品母图去背 + 去绿溢色（PIL + numpy）
  sync_keyframes.py      重跑 build_timeline.py 后同步 keyframes.js
```

## 直接重渲（不重新调 TTS，最快）

在 `scripts/` 所在 skill 根目录执行（已假设 `scripts/node_modules` 装好）：

```bash
# 16:9（约几分钟，取决于机器）
node scripts/render_ad.mjs \
  --site examples/aura-h1 \
  --timeline examples/aura-h1/build/timeline.json \
  --aspect 16:9 \
  --out /tmp/aura-16x9.mp4 \
  --bgm examples/aura-h1/build/bgm.m4a \
  --bgm-gain 0.02 \
  --warmup-ms 500

# 9:16
node scripts/render_ad.mjs \
  --site examples/aura-h1 \
  --timeline examples/aura-h1/build/timeline.json \
  --aspect 9:16 \
  --out /tmp/aura-9x16.mp4 \
  --bgm examples/aura-h1/build/bgm.m4a \
  --bgm-gain 0.02 \
  --warmup-ms 500
```

## 改口播后重跑完整链路

```bash
# 1. 重新合成连续 TTS 与时间轴（输出到临时目录，避免覆盖仓库自带参考 build）
python scripts/build_timeline.py examples/aura-h1/script.json --workdir /tmp/aura-build

# 2. 同步 s_keyframes 到网页 assets/keyframes.js
python examples/aura-h1/tools/sync_keyframes.py /tmp/aura-build/timeline.json

# 3. 用新的 timeline 渲染（人声自动读取 /tmp/aura-build/voice.wav）
node scripts/render_ad.mjs \
  --site examples/aura-h1 \
  --timeline /tmp/aura-build/timeline.json \
  --aspect 16:9 \
  --out /tmp/aura-16x9-new.mp4 \
  --bgm examples/aura-h1/build/bgm.m4a \
  --bgm-gain 0.02 \
  --warmup-ms 500
```
注意：改台词后各幕 `speech_start` 会变，若 `index.html` 里写死了 `sAtTime(14.0)` 等秒数，需要同步检查参数点亮/换色时刻。

## 本地浏览网页

```bash
python -m http.server 8000 --directory examples/aura-h1
# 浏览器打开 http://127.0.0.1:8000 手动滚动即可预览（页面暴露 window.__renderAt(s) 与 window.__ready 供调试）
```

## 素材来源说明

- 产品母图、微距、爆炸图、三款换色图均由生图模型产出，母图经 `tools/remove_bg.py` 去绿幕后转 WebP。
- 网页字体为 Geist（随 `assets/fonts/` 本地分发，SIL Open Font License）。
