"""将 timeline.json 的时间轴数据同步到网页 assets/keyframes.js。

本案例网页的切幕时刻与关键词高亮都通过 __KF / __SCENES / __SUBS / __DURATION 动态计算，
重跑 build_timeline.py 后执行本脚本即可保持网页与配音严格同步。
"""
import json
import pathlib
import sys

case_dir = pathlib.Path(__file__).resolve().parent.parent
tl_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else case_dir / "build" / "timeline.json"
tl = json.loads(tl_path.read_text(encoding="utf-8"))

js = (
    "window.__KF = " + json.dumps(tl["s_keyframes"]) + ";\n"
    + "window.__SCENES = " + json.dumps(tl["scenes"], ensure_ascii=False) + ";\n"
    + "window.__SUBS = " + json.dumps(tl["subtitles"], ensure_ascii=False) + ";\n"
    + f"window.__DURATION = {tl['duration']};\n"
)
out = case_dir / "assets" / "keyframes.js"
out.write_text(js, encoding="utf-8")
print("updated", out)
