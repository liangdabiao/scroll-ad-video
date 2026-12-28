# 参考案例：新会陈皮东方风物广告

基于用户提供的 3 张新会陈皮实拍图制作的完整产品广告案例（网页 + 素材 + 口播脚本 + 连续人声轨 + 双画幅成片）。与 `aura-h1`（科技数码、冷色蓝金、爆炸参数）不同，本案例演示**东方风物/食品茶饮**风格，以及**如何基于用户实拍图做产品片**。

## 在线预览网页成品

- **GitHub Pages 在线版**：<https://liangdabiao.github.io/scroll-ad-video/chenpi/>（源文件即本目录 `index.html`，直接浏览器滚动即可体验）。

## 成片预览（压缩版）

| 画幅 | 规格 | 文件 |
|---|---|---|
| 16:9 横屏 | 1920×1080，30fps，55.3s，H.264（CRF 27 压缩） | [videos/chenpi-ad-16x9.mp4](videos/chenpi-ad-16x9.mp4) |
| 9:16 竖屏 | 1080×1920，30fps，55.3s，H.264（CRF 27 压缩） | [videos/chenpi-ad-9x16.mp4](videos/chenpi-ad-9x16.mp4) |

## 网页设计要点（可复用到其他茶饮/食品/风物案例）

1. **东方审美配色与字体**：深檀木黑底（`#110B07`）+ 琥珀金点缀（`#E3B26B`）+ 朱砂印章标识；大标题用 `Noto Serif SC`（宋体）衬线体、数字用 `Geist`。
   - **中文字体子集化**：中文字体全量几 MB~20MB，不适合放 Git 仓库。用 Google Fonts CSS2 的 `text=` 参数只取网页用到的约 390 个汉字，下载单个 `woff2` 子集仅约 **78KB**，存到本地 `assets/fonts/` 离线分发。
2. **用户实拍图的使用原则**：
   - **包装标签字保留原图**：玻璃罐和礼袋上的「新會陳皮」书法字直接取用户原图 `photo3.webp`，用 CSS 径向遮罩（`mask-image: radial-gradient(...)`）把原图黑底边缘融入深色舞台——不重绘文字，书法笔触 100% 清晰真实。
   - **i2i 参考生图补角度与场景**：以用户实拍图作参考图（不能纯文生图凭空编材质），分别生成：外皮油胞面三瓣透明底母图、内囊橘白面三瓣透明底母图、外皮油胞微距、琥珀茶汤场景。
   - **透明底后处理**：`tools/clean_alpha.py` 清除生图透明通道里的微弱雾底（alpha 6~22 区间平滑过渡）并裁边转 WebP。
3. **时间轴数据全注入网页，关键词点亮严格跟口播**：`assets/keyframes.js` 由 `build/timeline.json` 导出 `__KF`（s-t 曲线）、`__SCENES`（每幕起止与口播起止）、`__SUBS`（分句时间戳）、`__DURATION`。网页用 `kwTime('正三刀开皮')` 在分句字幕里按字数比例插值出关键词说出的精确时刻，驱动工艺步骤、三张产地卡、三张品鉴卡、冲泡模式切换的点亮——改台词重跑 TTS 后只需执行 `tools/sync_keyframes.py` 同步数据，不用手改网页里的秒数。
4. **双画幅排版纪律**：所有场景内容都放在 `#safe` 安全盒内（桌面 bottom 128px，竖屏 bottom 152px），字幕永远压不到卡片。SVG 引线/标注放在各幕自己的容器内，随整幕 `opacity`/`visibility` 一起隐藏，不会漏线到相邻幕。并列选项（3 种冲泡方式）高亮互斥，工艺步骤（3 道工序）顺序累亮点亮。

## 7 幕结构

| 幕 id | 内容 | 视觉主角 | 口播同步设计 |
|---|---|---|---|
| `hero` | 风物概览：玻璃罐+礼袋实拍融合展示，「一片陈皮，岁月生香」+ 3 卖点卡 | `photo3.webp` | 前 3s 标题与三卡依次落位 |
| `terroir` | 产区风土：外皮三瓣母图 + 罗盘刻度环与等高线，`22.5°N · 113.0°E` | `peel-outer.webp` | 念到「西江与潭江」「温润季风」「茶枝柑」依次点亮三卡 |
| `craft` | 三瓣开皮：内囊三瓣母图 + 三瓣引线标签 + 开皮/生晒/慢陈三步 | `peel-inner.webp` | 按「正三刀开皮」「阳光生晒」「油胞与内囊」推进步骤与标签 |
| `oilcell` | 油胞微距：大图推镜 + 油胞标记线 + 挥发油/风味积淀卡 | `macro-oil.webp` | 念到「油胞颗粒」「金黄油室」时标记点亮 |
| `tea` | 汤色品鉴：琥珀茶汤大图 + 实时蒸汽 canvas + 初泡/出味/久煮色带 + 观色闻香品味卡 | `tea-amber.webp` | 「金黄透亮」「陈香随」「醇厚甘润」对应三卡点亮 |
| `brew` | 品饮之道：外皮/内囊双母图环绕冲泡模式光环 + 焖泡/壶煮/入膳三卡 | `peel-outer` + `peel-inner` | 「焖泡」「慢煮」「入汤入膳」互斥切换模式与中心文案 |
| `gift` | 礼盒定版：包装实拍 + 储存三要点 + CTA 定版卡，片尾静止 2s | `photo3.webp` | 储存提示随词点亮，念到「新会陈皮」时 CTA 落位 |

## 素材来源与 i2i 提示词摘要

- 用户原图：`photo1.webp`（外皮三瓣原图）、`photo2.webp`（内囊三瓣原图）、`photo3.webp`（玻璃罐与礼袋包装图，网页直接使用）。
- `peel-outer.webp`：参考 `photo1`，要求「保留原图深红褐外皮与密集油胞颗粒质感，完整三瓣开皮单瓣悬浮，透明背景，无碗无道具无字」。参数 `background: transparent, aspect_ratio: 1:1`。
- `peel-inner.webp`：参考 `photo2`，要求「保留原图金黄橘白海绵内囊与孔隙油室质感，完整三瓣内囊朝上悬浮，透明背景，无碗无道具」。参数 `background: transparent, aspect_ratio: 1:1`。
- `macro-oil.webp`：参考 `photo1`，微距特写油胞凹点与红褐革质表皮，暖金侧逆光勾出颗粒立体感，深咖啡色背景，16:9。
- `tea-amber.webp`：参考 `photo1`，玻璃公道杯与白瓷茶杯盛金黄透亮陈皮茶汤，三瓣陈皮在水中舒展，热气升腾，深褐背景暖金逆光，16:9。

> 注意：本案例**不编造具体陈化年份与价格，不写任何医疗/保健功效词**（止咳、祛湿等均不用），口播与网页只围绕产区风土、开皮工艺、油胞外观、汤色香气口感与冲泡方式；页脚注明「具体年份、等级与规格以实物为准」。

## 目录说明与重渲

目录结构与 `aura-h1` 相同：`build/timeline.json` 已配好同目录 `voice.m4a` 人声轨，`build/bgm.m4a` 为五声音阶合成的极轻氛围底音（渲染用 `--bgm-gain 0.02`）。无需重新调 TTS 即可直接重渲：

```bash
node scripts/render_ad.mjs \
  --site examples/chenpi \
  --timeline examples/chenpi/build/timeline.json \
  --aspect 16:9 \
  --out /tmp/chenpi-16x9.mp4 \
  --bgm examples/chenpi/build/bgm.m4a \
  --bgm-gain 0.02 \
  --warmup-ms 500

# 9:16 把 --aspect 改为 9:16、--out 改为 /tmp/chenpi-9x16.mp4 即可
```

改口播重跑完整链路：

```bash
python scripts/build_timeline.py examples/chenpi/script.json --workdir /tmp/chenpi-build
python examples/chenpi/tools/sync_keyframes.py /tmp/chenpi-build/timeline.json
node scripts/render_ad.mjs --site examples/chenpi --timeline /tmp/chenpi-build/timeline.json --aspect 16:9 --out /tmp/chenpi-new.mp4 --bgm examples/chenpi/build/bgm.m4a --bgm-gain 0.02 --warmup-ms 500
```
（`sync_keyframes.py` 默认读案例内 `build/timeline.json`，传参时可读任意路径；若想网页本地浏览时也同步到该 timeline，可把 `keyframes.js` 直接写入 `examples/chenpi/assets/` 或重定向输出。）
