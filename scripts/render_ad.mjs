#!/usr/bin/env node
/**
 * 滚动效广告视频：网页逐帧离线渲染 + 配音 + BGM 合成（16:9 / 9:16）。
 * 依赖：playwright-core（本目录 npm install）、本机 Chrome（自带 H.264 解码）、ffmpeg/ffprobe。
 *
 * 示例：
 *   node render_ad.mjs --site ./site --timeline ./build/timeline.json --aspect 16:9 --out ad-16x9.mp4 --bgm bgm.wav
 *
 * 原理：
 *  - addInitScript 注入虚拟时钟接管 performance.now / rAF / WAAPI，外部按帧推进；
 *  - 按 timeline.s_keyframes 平滑插值出滚动进度 s，换算为 scrollY 驱动原页面；
 *  - 每帧先推进虚拟时间，再真实等待 createImageBitmap 微任务落缓存并 flush 重绘，避免 scrub.js 抓到邻近旧帧；
 *  - CDP 逐帧截图喂 ffmpeg image2pipe，与人声轨、低音量 BGM 一次混流成 H.264/AAC。
 */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');

function parseArgs(argv) {
  const o = { fps: 30, aspect: '16:9', crf: 19, bgmGain: 0.02, voiceGain: 1.0, readyTimeout: 120000 };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const k = a.slice(2).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
    const v = argv[i + 1] !== undefined && !argv[i + 1].startsWith('--') ? argv[++i] : true;
    o[k] = typeof v === 'string' && v !== '' && !Number.isNaN(Number(v)) && !/^0\d/.test(v) ? Number(v) : v;
  }
  return o;
}

function findChrome(opts) {
  if (opts.chrome) return String(opts.chrome);
  const cands = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
  ];
  for (const c of cands) if (fs.existsSync(c)) return c;
  throw new Error('找不到 Chrome，请用 --chrome 指定可执行文件路径（建议官方 Chrome，自带 H.264 解码）');
}

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.mp4': 'video/mp4', '.webm': 'video/webm', '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf',
};

function startStaticServer(rootDir) {
  return new Promise(resolve => {
    const server = http.createServer((req, res) => {
      try {
        const u = new URL(req.url, 'http://localhost');
        let rel = decodeURIComponent(u.pathname);
        if (rel.endsWith('/')) rel += 'index.html';
        const fp = path.resolve(rootDir, '.' + rel);
        if (!fp.startsWith(path.resolve(rootDir))) { res.writeHead(403); res.end(); return; }
        if (!fs.existsSync(fp) || fs.statSync(fp).isDirectory()) { res.writeHead(404); res.end('not found'); return; }
        const stat = fs.statSync(fp);
        const type = MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream';
        const range = req.headers.range;
        if (range) {
          const m = /bytes=(\d*)-(\d*)/.exec(range);
          const start = m && m[1] ? Number(m[1]) : 0;
          const end = m && m[2] ? Number(m[2]) : stat.size - 1;
          res.writeHead(206, {
            'Content-Range': `bytes ${start}-${end}/${stat.size}`,
            'Accept-Ranges': 'bytes', 'Content-Length': end - start + 1, 'Content-Type': type,
            'Access-Control-Allow-Origin': '*',
          });
          fs.createReadStream(fp, { start, end }).pipe(res);
        } else {
          res.writeHead(200, { 'Content-Length': stat.size, 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Access-Control-Allow-Origin': '*' });
          fs.createReadStream(fp).pipe(res);
        }
      } catch (e) { res.writeHead(500); res.end(String(e)); }
    });
    server.listen(0, '127.0.0.1', () => resolve({ server, url: `http://127.0.0.1:${server.address().port}` }));
  });
}

function smooth(t) { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); }

function sAt(keyframes, t) {
  if (!keyframes.length) return 0;
  if (t <= keyframes[0][0]) return keyframes[0][1];
  for (let i = 0; i < keyframes.length - 1; i++) {
    const [t0, s0] = keyframes[i], [t1, s1] = keyframes[i + 1];
    if (t <= t1) {
      if (t1 <= t0) return s1;
      if (s0 === s1) return s0;
      return s0 + (s1 - s0) * smooth((t - t0) / (t1 - t0));
    }
  }
  return keyframes[keyframes.length - 1][1];
}

const INIT_SCRIPT = `
(() => {
  if (window.__vcInstalled) return;
  window.__vcInstalled = true;
  let vt = 0, nextId = 1;
  const tasks = new Map();
  const animT0 = new WeakMap();
  const nativeAnimate = Element.prototype.animate;
  Element.prototype.animate = function (...args) {
    const a = nativeAnimate.apply(this, args);
    try { a.pause(); if (!animT0.has(a)) animT0.set(a, vt); } catch (e) {}
    return a;
  };
  performance.now = () => vt;
  window.requestAnimationFrame = cb => { const id = nextId++; tasks.set(id, cb); return id; };
  window.cancelAnimationFrame = id => { tasks.delete(id); };

  function syncAnims() {
    const list = document.getAnimations ? document.getAnimations() : [];
    for (const a of list) {
      try {
        if (!animT0.has(a)) { animT0.set(a, vt - (Number(a.currentTime) || 0)); a.pause(); }
        a.currentTime = Math.max(0, vt - animT0.get(a));
      } catch (e) {}
    }
  }
  function runBatch(advanceTime, dt) {
    const batch = [...tasks.values()];
    tasks.clear();
    for (const cb of batch) { try { cb(vt); } catch (e) { window.__vcLastError = String(e); } }
    syncAnims();
  }
  window.__vc = {
    get now() { return vt; },
    advance(ms) {
      // 每个输出帧只触发一次 rAF 批次（步长 = 真实帧间隔 ms），避免 30fps 拍摄时每帧画两遍 3D/WebGL 场景
      vt += Math.max(0, ms);
      runBatch(true, ms);
      syncAnims();
    },
    flush() { runBatch(false, 0); },
  };
})();
`;

async function main() {
  const opts = parseArgs(process.argv);
  if (!opts.site || !opts.timeline || !opts.out) {
    throw new Error('必须指定 --site --timeline --out');
  }
  const timeline = JSON.parse(fs.readFileSync(opts.timeline, 'utf-8'));
  const aspect = String(opts.aspect);
  const isVertical = aspect === '9:16';
  const cssW = Number(opts.cssWidth || (isVertical ? 540 : 1920));
  const cssH = Number(opts.cssHeight || (isVertical ? 960 : 1080));
  const dsf = Number(opts.dsf || (isVertical ? 2 : 1));
  const fps = Number(opts.fps);
  const duration = Number(opts.duration || timeline.duration);
  const totalFrames = Math.round(duration * fps);
  const outPath = path.resolve(String(opts.out));
  fs.mkdirSync(path.dirname(outPath), { recursive: true });

  // 静态服务
  let serverHandle = null, pageUrl;
  if (/^https?:\/\//.test(String(opts.site))) {
    pageUrl = String(opts.site);
  } else {
    serverHandle = await startStaticServer(path.resolve(String(opts.site)));
    pageUrl = serverHandle.url + '/index.html';
  }

  const layout = (timeline.layouts && (timeline.layouts[aspect] || timeline.layouts[isVertical ? 'vertical' : 'desktop'])) || {};
  const extraHide = (opts.extraHide ? String(opts.extraHide).split(',').filter(Boolean) : []).concat(layout.hide || []);
  const scrollSpanScreens = opts.scrollSpanScreens !== undefined ? Number(opts.scrollSpanScreens) : timeline.scroll_span_screens;

  // 字幕样式
  const subFontPx = Number(opts.subFontPx || (isVertical ? 17 : 32));
  const subBottomPct = Number(opts.subBottomPct || (isVertical ? 9.5 : 4.2));
  const subMaxWidthPct = isVertical ? 86 : 80;

  const chromePath = findChrome(opts);
  console.log(`[render] ${aspect} css=${cssW}x${cssH} dsf=${dsf} fps=${fps} frames=${totalFrames} dur=${duration}s`);
  console.log(`[render] chrome: ${chromePath}`);

  const browser = await chromium.launch({
    executablePath: chromePath,
    headless: true,
    args: [
      '--no-sandbox', '--disable-dev-shm-usage', '--autoplay-policy=no-user-gesture-required',
      '--force-color-profile=srgb', '--font-render-hinting=none', '--hide-scrollbars',
      '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
      '--enable-unsafe-swiftshader',
    ],
  });

  let ff = null;
  try {
    const context = await browser.newContext({
      viewport: { width: cssW, height: cssH },
      deviceScaleFactor: dsf,
      reducedMotion: 'no-preference',
    });
    const page = await context.newPage();
    page.on('pageerror', e => console.warn('[pageerror]', String(e).slice(0, 300)));
    page.on('console', m => { if (m.type() === 'error') console.warn('[console.error]', m.text().slice(0, 240)); });

    // 本地 mp4box 接管（跨域 Worker importScripts 需要 CORS 头）
    const mp4boxLocal = path.resolve(__dirname, '../assets/vendor/mp4box.all.min.js');
    if (fs.existsSync(mp4boxLocal)) {
      await page.route(/mp4box.*\.js/i, route => route.fulfill({
        path: mp4boxLocal, contentType: 'application/javascript',
        headers: { 'Access-Control-Allow-Origin': '*', 'Cross-Origin-Resource-Policy': 'cross-origin' },
      }));
    }

    await page.addInitScript(INIT_SCRIPT);
    await page.goto(pageUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.evaluate(() => (document.fonts ? document.fonts.ready.catch(() => {}) : Promise.resolve()));

    // 等影片解码完成（scrub.js 暴露 __film / film 时走精确判断，否则走预热兜底）
    const hasFilmHandle = await page.evaluate(() => Boolean((window.__film || window.film) || window.__filmReady !== undefined));
    const tStart = Date.now();
    if (hasFilmHandle) {
      while (Date.now() - tStart < Number(opts.readyTimeout)) {
        const ok = await page.evaluate(() => (window.__film || window.film) ? Boolean((window.__film || window.film).ready) : Boolean(window.__filmReady));
        if (ok) break;
        await page.evaluate(() => window.__vc && window.__vc.advance(8));
        await new Promise(r => setTimeout(r, 200));
      }
      const st = await page.evaluate(() => {
        const f = window.__film || window.film;
        return f ? { ready: f.ready, progress: f.progress, error: f.error } : { ready: window.__filmReady };
      });
      console.log(`[ready] film status: ${JSON.stringify(st)} (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);
      if (!st.ready) throw new Error('影片在超时前未解码完成，不出片（避免静帧冒充影片）');
    } else {
      const warmMs = Number(opts.warmupMs || 8000);
      console.log(`[ready] 未找到 window.__film，预热解码 ${warmMs}ms ...`);
      while (true) {
        const el = Date.now() - tStart;
        if (el >= warmMs) break;
        await new Promise(r => setTimeout(r, 250));
      }
    }

    // 注入字幕层与动态样式层
    await page.evaluate(({ subFontPx, subBottomPct, subMaxWidthPct, layoutCss, extraHide }) => {
      const box = document.createElement('div');
      box.id = '__ad_sub_box';
      box.style.cssText = `position:fixed;left:0;right:0;bottom:${subBottomPct}%;z-index:2147483646;display:none;justify-content:center;pointer-events:none;padding:0 4%;box-sizing:border-box;`;
      const inner = document.createElement('div');
      inner.id = '__ad_sub_inner';
      inner.style.cssText = `font-family:"PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif;font-weight:700;font-size:${subFontPx}px;line-height:1.42;letter-spacing:.02em;color:#fff;background:rgba(12,10,8,.52);padding:.34em .85em;border-radius:.5em;max-width:${subMaxWidthPct}%;text-align:center;box-shadow:0 4px 20px rgba(0,0,0,.25);text-shadow:0 1px 3px rgba(0,0,0,.7);backdrop-filter:blur(4px);`;
      box.appendChild(inner);
      (document.body || document.documentElement).appendChild(box);

      const lstyle = document.createElement('style');
      lstyle.id = '__ad_layout_css';
      lstyle.textContent = layoutCss || '';
      document.head.appendChild(lstyle);

      const hstyle = document.createElement('style');
      hstyle.id = '__ad_hide_css';
      document.head.appendChild(hstyle);
      window.__baseHide = extraHide || [];
      window.__lastHideKey = '';
      window.__adSetOverlay = (text, sceneHides) => {
        inner.textContent = text || '';
        box.style.display = text ? 'flex' : 'none';
        const all = window.__baseHide.concat(sceneHides || []);
        const key = all.join('|');
        if (key !== window.__lastHideKey) {
          window.__lastHideKey = key;
          hstyle.textContent = all.length ? `${all.join(',')}{visibility:hidden !important;opacity:0 !important;pointer-events:none !important;}` : '';
        }
      };
    }, { subFontPx, subBottomPct, subMaxWidthPct, layoutCss: layout.css || '', extraHide });

    // 防坑：overflow-x: hidden 会让 position:sticky 失效（stage 随滚动跑走），替换为 overflow-x: clip
    await page.evaluate(() => {
      for (const el of [document.documentElement, document.body, ...document.querySelectorAll('*')]) {
        const cs = getComputedStyle(el);
        if (cs.overflowX === 'hidden') {
          el.style.overflowX = 'clip';
        }
      }
    });

    // 计算滚动跨度与片头起始位置
    const metrics = await page.evaluate(() => ({
      innerH: window.innerHeight,
      maxScroll: Math.max(0, (document.documentElement.scrollHeight || document.body.scrollHeight) - window.innerHeight),
      spanScreensFromDom: window.__storyScrollScreens || null,
    }));
    const spanPx = scrollSpanScreens ? Number(scrollSpanScreens) * metrics.innerH : (metrics.spanScreensFromDom ? metrics.spanScreensFromDom * metrics.innerH : metrics.maxScroll);
    console.log(`[scroll] innerH=${metrics.innerH} maxScroll=${metrics.maxScroll} spanPx=${spanPx}`);

    // 起 ffmpeg（voice_wav 支持相对路径：相对 timeline.json 所在目录解析，便于整个 build 目录搬迁）
    let voiceWav = null;
    if (timeline.voice_wav) {
      const tlDir = path.dirname(path.resolve(opts.timeline));
      const cand = path.isAbsolute(timeline.voice_wav) ? timeline.voice_wav : path.resolve(tlDir, timeline.voice_wav);
      if (!fs.existsSync(cand)) {
        throw new Error(`找不到人声轨 ${cand}（拒绝静默产出无口播视频；如确需纯 BGM 请删除 timeline.voice_wav）`);
      }
      voiceWav = cand;
    } else {
      console.warn('[audio] timeline.voice_wav 未设置，本次成片将不含口播人声');
    }
    const bgm = opts.bgm ? path.resolve(String(opts.bgm)) : null;
    const voiceGain = Number(opts.voiceGain);
    const bgmGain = Number(opts.bgmGain);

    const ffArgs = ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-vcodec', 'mjpeg', '-i', 'pipe:0'];
    let filterComplex = '';
    if (voiceWav && bgm) {
      ffArgs.push('-i', voiceWav, '-stream_loop', '-1', '-i', bgm);
      filterComplex = `[1:a]volume=${voiceGain}[va];[2:a]volume=${bgmGain},afade=t=in:st=0:d=0.6,afade=t=out:st=${Math.max(0, duration - 1.2).toFixed(3)}:d=1.2[ba];[va][ba]amix=inputs=2:duration=first:normalize=0[aout]`;
    } else if (voiceWav) {
      ffArgs.push('-i', voiceWav);
      filterComplex = `[1:a]volume=${voiceGain}[aout]`;
    } else if (bgm) {
      ffArgs.push('-stream_loop', '-1', '-i', bgm);
      filterComplex = `[1:a]volume=${bgmGain},afade=t=out:st=${Math.max(0, duration - 1.2).toFixed(3)}:d=1.2[aout]`;
    }
    ffArgs.push('-map', '0:v');
    if (filterComplex) ffArgs.push('-filter_complex', filterComplex, '-map', '[aout]', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000');
    ffArgs.push(
      '-c:v', 'libx264', '-preset', String(opts.preset || 'medium'), '-crf', String(opts.crf),
      '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-r', String(fps),
      '-t', duration.toFixed(4), '-movflags', '+faststart', outPath,
    );

    ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
    let ffErr = '';
    ff.stderr.on('data', d => { ffErr = (ffErr + d.toString()).slice(-4000); });
    const ffDone = new Promise((resolve, reject) => {
      ff.on('error', reject);
      ff.on('close', code => (code === 0 ? resolve() : reject(new Error(`ffmpeg 退出码 ${code}:\n${ffErr}`))));
    });

    // QC 抽帧点：每个场景中点 + 片头片尾（先清理旧 jpg 防跨版本残留混淆）
    const qcDir = opts.qcDir ? path.resolve(String(opts.qcDir)) : outPath.replace(/\.mp4$/i, '') + '_qc';
    fs.mkdirSync(qcDir, { recursive: true });
    for (const f of fs.readdirSync(qcDir)) {
      if (f.endsWith('.jpg')) fs.unlinkSync(path.join(qcDir, f));
    }
    const qcTimes = new Set([0.5, duration - 0.4].map(t => Math.max(0, Math.min(totalFrames - 1, Math.round(t * fps)))));
    for (const sc of timeline.scenes || []) {
      const mid = (sc.start + sc.end) / 2;
      qcTimes.add(Math.max(0, Math.min(totalFrames - 1, Math.round(mid * fps))));
    }

    const dtMs = 1000 / fps;
    const keyframes = timeline.s_keyframes || [[0, 0], [duration, 1]];
    const subs = timeline.subtitles || [];
    let lastVtTarget = 0;
    const renderStart = Date.now();

    for (let i = 0; i < totalFrames; i++) {
      const t = i / fps;
      const s = sAt(keyframes, t);
      // 字幕查找（前一个已开始的最近一条）
      let subText = '';
      let sceneHides = [];
      for (const c of subs) {
        if (t >= c.start && t <= c.end) { subText = c.text; break; }
      }
      for (const sc of timeline.scenes || []) {
        if (t >= sc.start && t < sc.end) { sceneHides = sc.hide || []; break; }
      }

      const stepDt = Math.max(0, t * 1000 - lastVtTarget);
      lastVtTarget = t * 1000;

      // 1) 设定滚动目标 2) 推进虚拟时间 3) 真实等待位图解码微任务 4) dt=0 重绘
      await page.evaluate(({ y, stepDt }) => {
        try {
          const L = window.lenis || window.__lenis;
          if (L && typeof L.scrollTo === 'function') L.scrollTo(y, { immediate: true, force: true });
        } catch (e) {}
        window.scrollTo(0, y);
        if (window.__vc) window.__vc.advance(stepDt);
        else window.dispatchEvent(new Event('scroll'));
      }, { y: s * spanPx, stepDt });

      await page.evaluate(() => new Promise(res => setTimeout(() => {
        if (window.__vc) window.__vc.flush();
        res();
      }, 8)));

      await page.evaluate(({ text, sh }) => window.__adSetOverlay(text, sh), { text: subText, sh: sceneHides });

      const shot = await page.screenshot({ type: 'jpeg', quality: 95 });
      if (qcTimes.has(i)) {
        const sTag = s.toFixed(3).replace('.', '_');
        fs.writeFileSync(path.join(qcDir, `f${String(i).padStart(5, '0')}_t${t.toFixed(2)}_s${sTag}.jpg`), shot);
      }
      if (!ff.stdin.write(shot)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 60 === 0 || i === totalFrames - 1) {
        const el = (Date.now() - renderStart) / 1000;
        console.log(`[frame] ${i + 1}/${totalFrames} t=${t.toFixed(2)}s s=${s.toFixed(3)} (${el.toFixed(1)}s, ${(el / Math.max(1, i + 1) * 1000).toFixed(0)}ms/f)`);
      }
    }

    ff.stdin.end();
    await ffDone;
    console.log(`[done] ${outPath} (耗时 ${((Date.now() - renderStart) / 1000).toFixed(1)}s), QC 图在 ${qcDir}`);
  } finally {
    await browser.close();
    if (serverHandle) serverHandle.server.close();
  }
}

main().catch(e => { console.error(e); process.exit(1); });
