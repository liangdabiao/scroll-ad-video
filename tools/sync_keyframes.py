"""将 timeline.json 的 s_keyframes 同步到网页 assets/keyframes.js（供页面 sToTime / sAtTime 使用）。"""
import json
import pathlib
import sys

case_dir = pathlib.Path(__file__).resolve().parent.parent
tl_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else case_dir / "build" / "timeline.json"
tl = json.loads(tl_path.read_text(encoding="utf-8"))
out = case_dir / "assets" / "keyframes.js"
out.write_text("window.__KF = " + json.dumps(tl["s_keyframes"]) + ";\n", encoding="utf-8")
print("updated", out)
