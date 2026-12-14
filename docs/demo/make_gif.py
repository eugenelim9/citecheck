"""Render demo.gif from the REAL transcript.txt produced by run_demo.sh.

Verdicts, HTTP status and exit code are read from the captured JSON. The grey "what the agent did" labels describe
the input file (agent-citations.json) and are the only hand-written text.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "demo.gif"

text = HERE.joinpath("transcript.txt").read_text(encoding="utf-8")
cmd = text.splitlines()[0].lstrip("$ ").strip()
report = json.loads(text[text.index("{"): text.rindex("}") + 1])
code = int(text.rsplit("[exit ", 1)[1].split("]")[0])
inputs = json.loads(HERE.joinpath("agent-citations.json").read_text(encoding="utf-8"))["citations"]

labels = [
    "real quote",
    "agent changed a digit: 1591 -> 1951",
    "agent added a \"not\"",
    "agent invented the sentence",
]

W, H, PAD, LH = 1000, 560, 22, 24
try:
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
    bold = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
except OSError:
    font = bold = ImageFont.load_default()
BG, FG, DIM, GRN, RED = (24, 26, 31), (220, 222, 228), (130, 136, 150), (110, 200, 120), (235, 95, 90)

lines = []
frames, durations = [], []


def snap(ms):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((PAD, 10), "citecheck: real run on rfc-editor.org/rfc/rfc2606.txt (JSON trimmed to verdict)", fill=DIM, font=font)
    y = 44
    for t, color, f in lines[-20:]:
        d.text((PAD, y), t, fill=color, font=f)
        y += LH
    frames.append(img)
    durations.append(ms)


def short(s, n=84):
    return s if len(s) <= n else s[: n - 1] + "…"


snap(700)
lines.append(("# 4 citations an agent wrote about RFC 2606. Does the page contain each quote?", DIM, font))
lines.append(("$ ", FG, bold))
for i in range(0, len(cmd) + 1, 4):
    lines[-1] = ("$ " + cmd[:i], FG, bold)
    snap(60)
lines[-1] = ("$ " + cmd, FG, bold)
snap(700)
lines.append(("", FG, font))
for label, inp, res in zip(labels, inputs, report["citations"]):
    ok = res["verdict"] == "supported"
    lines.append((f"# {label}", DIM, font))
    lines.append((f"  '{short(inp['excerpt'])}'", FG, font))
    lines.append((f'  verdict: {res["verdict"]}   (HTTP {res["http_status"]})', GRN if ok else RED, bold))
    lines.append(("", FG, font))
    snap(2400)
lines.append((f"exit {code}  (the CLI reports; the GitHub Action fails the PR on unsupported/unreachable)", DIM, font))
lines.append(("Evidence presence only: a match is not proof the claim is true.", DIM, font))
snap(4000)

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
print(OUT, len(frames), "frames", OUT.stat().st_size, "bytes")
for label, res in zip(labels, report["citations"]):
    print(label, "->", res["verdict"])
