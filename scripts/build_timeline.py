#!/usr/bin/env python3
"""滚动效广告视频：整篇连续口播（edge-tts 单次合成）+ 精确字幕时间轴 + timeline.json + 人声轨。

为什么必须整篇一次合成：
  分场景分别调 TTS 会重置语调、并在幕间插入 lead_in+hold_after 的人为静音，
  听起来「一段一段不连贯」。连续模式把全部场景 narration 拼成一篇文稿一次合成，
  语调与换气自然连贯；再用 WordBoundary 对齐每个字的起止时间，把画面切幕与 s 锚点
  卡进句间自然停顿里——声音不停，画面跟着词走。

用法：
  python build_timeline.py script.json --workdir ./build

script.json 关键字段：
  voice, rate, scroll_span_screens, start_pad(默认0.35), tail_pad(默认0.3)
  s_anchors: 可选，[[s值, 时间引用, 秒偏移(可选)], ...]
    时间引用支持：
      "start" | "end"
      "<scene_id>.start" / "<scene_id>.end"               画面切幕区间
      "<scene_id>.speech_start" / "speech_end" / "speech_mid"  口播字词时间
    不填时按每幕 s_start..s_end 和 waypoints 在画面区间内映射。
  scenes: [{ id, narration, s_start, s_end, hold_after(仅末幕默认1.8), waypoints, hide, subtitle }]
"""
import argparse
import asyncio
import hashlib
import json
import pathlib
import re
import subprocess

import edge_tts

SENT_END = re.compile(r"(?<=[。！？!?])")
CLAUSE_SPLIT = re.compile(r"(?<=[，、；：,;:])")
END_PUNCT = "，。！？；：、,.!?;:"


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if p.returncode != 0:
        raise RuntimeError(f"命令失败: {' '.join(map(str, cmd))}\n{p.stderr[-800:]}")
    return p


def media_duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).stdout
    return float(out.strip())


async def tts_continuous(full_text, voice, rate, pitch, tts_dir):
    out_mp3 = tts_dir / "full_voice.mp3"
    meta_path = tts_dir / "full_voice.json"
    sig = hashlib.md5(f"{full_text}|{voice}|{rate}|{pitch}".encode()).hexdigest()
    if out_mp3.exists() and meta_path.exists():
        try:
            cached = json.loads(meta_path.read_text(encoding="utf-8"))
            if cached.get("sig") == sig:
                return out_mp3, cached["bounds"]
        except Exception:
            pass
    kw = {"boundary": "WordBoundary"}
    if pitch:
        kw["pitch"] = pitch
    for attempt in range(6):
        try:
            comm = edge_tts.Communicate(full_text, voice, rate=rate, **kw)
            bounds = []
            with open(out_mp3, "wb") as f:
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        bounds.append({
                            "text": chunk["text"],
                            "offset": chunk["offset"] / 10_000_000.0,
                            "duration": chunk["duration"] / 10_000_000.0,
                        })
            meta_path.write_text(json.dumps({"sig": sig, "bounds": bounds}, ensure_ascii=False), encoding="utf-8")
            return out_mp3, bounds
        except Exception as e:
            if attempt == 5:
                raise RuntimeError(f"连续 TTS 失败（6 次重试后）: {e}")
            await asyncio.sleep(2.0 * (attempt + 1))


def align_chars(text, bounds):
    """把 WordBoundary 对齐到原文每个字符，返回 (char_t0[], char_t1[])。标点在相邻词之间线性插值。"""
    n = len(text)
    t0 = [None] * n
    t1 = [None] * n
    norm_chars = [(i, ch.lower()) for i, ch in enumerate(text) if ch.isalnum()]
    norm_str = "".join(c for _, c in norm_chars)
    pos = 0
    last_orig = -1
    for b in bounds:
        bt = "".join(c.lower() for c in b["text"] if c.isalnum())
        if not bt:
            continue
        found = -1
        for p in range(pos, min(len(norm_str), pos + 20)):
            if norm_str.startswith(bt, p):
                found = p
                break
        if found < 0:
            continue
        m = len(bt)
        off, dur = b["offset"], max(0.01, b["duration"])
        for j in range(m):
            oi = norm_chars[found + j][0]
            t0[oi] = off + dur * (j / m)
            t1[oi] = off + dur * ((j + 1) / m)
            last_orig = oi
        pos = found + m

    assigned = [i for i in range(n) if t0[i] is not None]
    if not assigned:
        return None
    first_i, last_i = assigned[0], assigned[-1]
    for i in range(0, first_i):
        t0[i] = t1[i] = t0[first_i]
    for i in range(last_i + 1, n):
        t0[i] = t1[i] = t1[last_i]
    # 填充相邻已赋值区间之间的标点/空格
    for a, b in zip(assigned[:-1], assigned[1:]):
        if b - a > 1:
            ta, tb = t1[a], t0[b]
            if tb < ta:
                tb = ta
            for i in range(a + 1, b):
                u = (i - a) / (b - a)
                t0[i] = t1[i] = ta + (tb - ta) * u
    return t0, t1


def split_chunks_with_spans(text, max_chars=17):
    """返回 [(chunk_text, char_start, char_end_exclusive)]，句号内不切跨句，长句按逗号切。"""
    out = []
    # 用 finditer 找句号结尾片段，保留原始下标
    sentences = []
    last = 0
    for m in re.finditer(r"[^。！？!?]*[。！？!?]+|[^。！？!?]+$", text):
        if m.group(0):
            sentences.append((m.group(0), m.start(), m.end()))
    for sent, s0, s1 in sentences:
        stripped = sent.strip()
        if not stripped:
            continue
        ls = s0 + (len(sent) - len(sent.lstrip()))
        if len(stripped) <= max_chars:
            out.append((stripped, ls, ls + len(stripped)))
            continue
        cur_text, cur_start = "", ls
        # 按子句切（含标点）
        clauses = []
        cpos = ls
        for cm in re.finditer(r"[^，、；：,;:]*[，、；：,;:]+|[^，、；：,;:]+$", text[ls:s1]):
            if cm.group(0):
                clauses.append((cm.group(0), cpos + cm.start()))
        for cl_text, cl_pos in clauses:
            cl = cl_text.strip()
            if not cl:
                continue
            real_cl_pos = cl_pos + (len(cl_text) - len(cl_text.lstrip()))
            while len(cl) > max_chars:
                if cur_text:
                    out.append((cur_text, cur_start, cur_start + len(cur_text)))
                    cur_text = ""
                out.append((cl[:max_chars], real_cl_pos, real_cl_pos + max_chars))
                cl = cl[max_chars:]
                real_cl_pos += max_chars
            if not cur_text:
                cur_start = real_cl_pos
            if cur_text and len(cur_text) + len(cl) > max_chars:
                out.append((cur_text, cur_start, cur_start + len(cur_text)))
                cur_text, cur_start = cl, real_cl_pos
            else:
                cur_text += cl
        if cur_text:
            out.append((cur_text, cur_start, cur_start + len(cur_text)))
    return out


def is_speech_char(ch):
    return ch.isalnum()


def build_subtitles(full_text, t0, t1, start_pad, scene_ranges, scenes_cfg, max_chars=17):
    cues = []
    for text, cs, ce in split_chunks_with_spans(full_text, max_chars):
        sp = [i for i in range(cs, ce) if is_speech_char(full_text[i])]
        if not sp:
            continue
        st = start_pad + t0[sp[0]]
        en = start_pad + t1[sp[-1]] + 0.06
        # 确定所属 scene
        scene_id = None
        for (s_id, a, b), sc in zip(scene_ranges, scenes_cfg):
            if a <= cs < b:
                scene_id = s_id
                break
        sc_cfg = next((s for s in scenes_cfg if s["id"] == scene_id), {})
        if not sc_cfg.get("subtitle", True):
            continue
        cues.append({"start": round(max(0.0, st), 3), "end": round(en, 3), "text": text, "scene": scene_id})
    cues.sort(key=lambda c: c["start"])
    for i in range(len(cues) - 1):
        if cues[i]["end"] > cues[i + 1]["start"]:
            cues[i]["end"] = round(max(cues[i]["start"] + 0.2, cues[i + 1]["start"] - 0.02), 3)
    return cues


def resolve_ref(ref, offset, B, scene_ids, scenes_speech, total_dur, start_s, end_s):
    offset = float(offset or 0.0)
    if ref == "start":
        return start_s + offset
    if ref == "end":
        return total_dur + offset
    if isinstance(ref, (int, float)):
        return float(ref) + offset
    if isinstance(ref, str) and ref.startswith("t:"):
        return float(ref[2:]) + offset
    if isinstance(ref, str) and "." in ref:
        sid, kind = ref.split(".", 1)
        if sid in scene_ids:
            i = scene_ids.index(sid)
            if kind == "start":
                return B[i] + offset
            if kind == "end":
                return B[i + 1] + offset
            vs, ve = scenes_speech[i]
            if kind == "speech_start":
                return vs + offset
            if kind == "speech_end":
                return ve + offset
            if kind == "speech_mid":
                return 0.5 * (vs + ve) + offset
    raise ValueError(f"未知 s_anchors 时间引用: {ref}")


async def main_async(args):
    cfg = json.loads(pathlib.Path(args.script).read_text(encoding="utf-8"))
    workdir = pathlib.Path(args.workdir)
    tts_dir = workdir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)
    scenes = cfg["scenes"]
    voice = cfg.get("voice", "zh-CN-XiaoxiaoNeural")
    rate = cfg.get("rate", "+10%")
    pitch = cfg.get("pitch", "")
    start_pad = float(cfg.get("start_pad", 0.35))

    # 1. 拼接整篇文稿，记录每幕字符区间
    parts, scene_ranges = [], []
    cur = 0
    join_sep = cfg.get("join_sep")
    for i, sc in enumerate(scenes):
        txt = sc["narration"].strip()
        if i > 0:
            prev_end = full_text_prev[-1] if (full_text_prev := "".join(parts)) else ""
            sep = join_sep if join_sep is not None else ("" if prev_end in END_PUNCT else "，")
            parts.append(sep)
            cur += len(sep)
        a = cur
        parts.append(txt)
        cur += len(txt)
        scene_ranges.append((sc["id"], a, cur))

    full_text = "".join(parts)
    (workdir / "narration_full.txt").write_text(full_text, encoding="utf-8")
    mp3, bounds = await tts_continuous(full_text, voice, rate, pitch, tts_dir)

    # 2. 解码为连续人声 wav（仅加片头 start_pad，幕间零人为插入静音）
    mp3_dur = media_duration(mp3)
    voice_wav = (workdir / "voice.wav").resolve()
    total_guess = start_pad + mp3_dur + float(cfg.get("tail_pad", 0.3)) + 2.0
    run([
        "ffmpeg", "-y", "-i", str(mp3), "-af", f"aresample=48000,adelay={int(round(start_pad*1000))}:all=1,apad",
        "-t", f"{total_guess:.3f}", "-ar", "48000", "-ac", "2", str(voice_wav),
    ])

    t0, t1 = align_chars(full_text, bounds)
    if t0 is None:
        raise RuntimeError("未能从 edge-tts 获取 WordBoundary，无法做连续对齐")

    # 诊断：首词边界与实际音频起点的偏差
    raw_bounds = json.loads((tts_dir / "full_voice.json").read_text(encoding="utf-8"))["bounds"]
    first_bound_off = raw_bounds[0]["offset"] if raw_bounds else 0.0
    last_bound_end = (raw_bounds[-1]["offset"] + raw_bounds[-1]["duration"]) if raw_bounds else mp3_dur

    # 3. 每幕实际口播起止（绝对时间，含 start_pad）
    scenes_speech = []
    for _, a, b in scene_ranges:
        sp = [i for i in range(a, b) if is_speech_char(full_text[i])]
        vs = start_pad + t0[sp[0]] if sp else start_pad
        ve = start_pad + t1[sp[-1]] if sp else vs
        scenes_speech.append((vs, ve))

    # 4. 画面切幕时间 B：卡在前一句说完与后一句开口之间的自然停顿里（默认后句开口前 0.08s 切）
    B = [0.0]
    for i in range(1, len(scenes)):
        vs_next = scenes_speech[i][0]
        ve_prev = scenes_speech[i - 1][1]
        gap = max(0.0, vs_next - ve_prev)
        pre_cut = min(float(scenes[i].get("pre_cut", 0.08)), gap * 0.5)
        b_i = vs_next - pre_cut
        if b_i < B[-1] + 0.6:  # 保底最小场景时长
            b_i = max(B[-1] + 0.3, 0.5 * (B[-1] + vs_next))
        B.append(b_i)
    last_hold = float(scenes[-1].get("hold_after", 1.8))
    tail_pad = float(cfg.get("tail_pad", 0.25))
    # 末尾要同时盖住最后一口语音与 mp3 尾部余量
    audio_end_est = start_pad + max(last_bound_end + 0.12, mp3_dur - 0.05)
    B.append(max(scenes_speech[-1][1] + last_hold, audio_end_est + tail_pad))
    total_dur = B[-1]

    # 用准确 total_dur 重出一次 voice.wav 长度
    run([
        "ffmpeg", "-y", "-i", str(mp3), "-af", f"aresample=48000,adelay={int(round(start_pad*1000))}:all=1,apad",
        "-t", f"{total_dur:.4f}", "-ar", "48000", "-ac", "2", str(voice_wav),
    ])

    # 5. s 关键帧：优先 s_anchors，否则按场景区间 + waypoints
    scene_ids = [s["id"] for s in scenes]
    s_keyframes = []
    if cfg.get("s_anchors"):
        # 严格按脚本列出顺序作为时间先后顺序（不按 ref 算出的时间重排，避免顺序颠倒导致 s 回退）
        dedup = []
        prev_t = -1.0
        for item in cfg["s_anchors"]:
            s_val = float(item[0])
            t_ref = resolve_ref(item[1], item[2] if len(item) > 2 else 0.0, B, scene_ids, scenes_speech, total_dur, 0.0, total_dur)
            t = max(0.0, t_ref)
            if prev_t >= 0 and t < prev_t + 0.02:
                t = prev_t + 0.02
            dedup.append((t, s_val))
            prev_t = t
        if not dedup or dedup[0][0] > 0.01:
            dedup.insert(0, (0.0, dedup[0][1] if dedup else 0.0))
        if dedup[-1][0] < total_dur - 0.01:
            dedup.append((total_dur, dedup[-1][1]))
        s_keyframes = [[round(t, 4), round(sv, 6)] for t, sv in dedup]
    else:
        for i, sc in enumerate(scenes):
            t0s, t1s = B[i], B[i + 1]
            s_start, s_end = float(sc["s_start"]), float(sc["s_end"])
            wp = sc.get("waypoints") or [[0.0, s_start], [0.78, s_end], [1.0, s_end]]
            for u, sv in wp:
                tk = round(t0s + float(u) * (t1s - t0s), 4)
                if s_keyframes and abs(s_keyframes[-1][0] - tk) < 1e-3:
                    s_keyframes[-1][1] = round(float(sv), 6)
                else:
                    s_keyframes.append([tk, round(float(sv), 6)])
        s_keyframes.append([round(total_dur, 4), s_keyframes[-1][1]])

    scenes_meta = []
    for i, sc in enumerate(scenes):
        vs, ve = scenes_speech[i]
        scenes_meta.append({
            "id": sc["id"], "start": round(B[i], 4), "end": round(B[i + 1], 4),
            "speech_start": round(vs, 4), "speech_end": round(ve, 4),
            "s_start": sc["s_start"], "s_end": sc["s_end"], "hide": sc.get("hide", []),
        })
        print(f"[scene] {sc['id']}: 画面 {B[i]:.2f}->{B[i+1]:.2f}s | 口播 {vs:.2f}->{ve:.2f}s")

    all_subs = build_subtitles(full_text, t0, t1, start_pad, scene_ranges, scenes)
    max_sub_end = max((c["end"] for c in all_subs), default=0)
    if max_sub_end > total_dur:
        total_dur = max_sub_end + 0.2

    # SRT
    srt_lines = []
    for i, c in enumerate(all_subs, 1):
        def fmt(t):
            ms = int(round(t * 1000))
            h, rem = divmod(ms, 3600000)
            m, rem = divmod(rem, 60000)
            s, ms = divmod(rem, 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        srt_lines.append(f"{i}\n{fmt(c['start'])} --> {fmt(c['end'])}\n{c['text']}\n")
    (workdir / "subtitles.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    timeline = {
        "duration": round(total_dur, 4),
        "scroll_span_screens": cfg.get("scroll_span_screens"),
        "s_keyframes": s_keyframes,
        "scenes": scenes_meta,
        "subtitles": all_subs,
        "voice_wav": "voice.wav",
        "layouts": cfg.get("layouts", {}),
        "meta": {"voice": voice, "rate": rate, "pitch": pitch, "tts_mode": "continuous",
                 "full_text": full_text, "mp3_dur": round(mp3_dur, 3),
                 "first_bound_offset": round(first_bound_off, 3)},
    }
    out_json = workdir / "timeline.json"
    out_json.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] 连续口播 {len(full_text)} 字, 首词边界 {first_bound_off:.3f}s | timeline: {out_json} (总时长 {total_dur:.2f}s, 字幕 {len(all_subs)} 条)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("script")
    p.add_argument("--workdir", default="./build")
    args = p.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
