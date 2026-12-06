#!/usr/bin/env python3
"""Usage: python3 -I scripts/make_usage_gif.py  (needs Pillow, ffmpeg, Roboto + JetBrains Mono fonts)

Generate docs/assets/strata-local-usage.gif: a step-by-step terminal walkthrough of how to use the local
minion (strata-local + RustingStrata 1.6.0 + Qwen4-35B-A3B). `status` and `ask` output come from real runs on the
RX 9070 XT (2026-12-06), trimmed, LAN IP masked; `start`/`stop` lines are strata-local's own messages."""
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_GIF = os.path.join(HERE, "..", "docs", "assets", "strata-local-usage.gif")
PREVIEW_DIR = os.environ.get("GIF_PREVIEW_DIR")  # optional: one PNG per scene for checking
W, H = 1200, 680
S = 2  # supersampling
FPS = 10
FRAMES = 34  # per scene

FONT_BOLD = "/usr/share/fonts/TTF/Roboto-Bold.ttf"
FONT_REG = "/usr/share/fonts/TTF/Roboto-Regular.ttf"
FONT_MONO = "/home/danimanx/.local/share/fonts/fonts/JetBrains-Mono-Nerd-Font-Complete.ttf"
for name, fb in (("FONT_REG", "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"),
                 ("FONT_BOLD", "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"),
                 ("FONT_MONO", "/usr/share/fonts/liberation/LiberationMono-Regular.ttf")):
    if not os.path.exists(globals()[name]):
        globals()[name] = fb

BG = "#0d1117"
PANEL = "#161b22"
TERM = "#0a0e14"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
GREEN = "#3fb950"
BLUE = "#79c0ff"
ORANGE = "#f0883e"
PURPLE = "#d2a8ff"
RED = "#f85149"
YELLOW = "#e3b341"


def fnt(path, size):
    return ImageFont.truetype(path, size * S)


F_TITLE = fnt(FONT_BOLD, 24)
F_SUB = fnt(FONT_REG, 13)
F_STEP = fnt(FONT_MONO, 13)
F_H = fnt(FONT_BOLD, 20)
F_BODY = fnt(FONT_REG, 15)
F_TERM = fnt(FONT_MONO, 14)
F_NOTE_MONO = fnt(FONT_MONO, 14)
F_SMALL = fnt(FONT_MONO, 11)


def rrect(d, box, r, fill, outline=None, width=2):
    d.rounded_rectangle([v * S for v in box], radius=r * S, fill=fill, outline=outline, width=width * S)


def txt(d, pos, s, font, fill=TEXT, anchor="la"):
    d.text((pos[0] * S, pos[1] * S), s, font=font, fill=fill, anchor=anchor)


# Each scene: title, accent, right-panel bullets, command typed in the terminal, output lines (text, color).
SCENES = [
    {
        "title": "Check the minion",
        "accent": BLUE,
        "cmd": "strata-local status",
        "out": [
            ("Motor local: ACTIVO en http://127.0.0.1:8080", GREEN),
            ("  modelos: qwen4-35b-a3b", TEXT),
            ("  motor: RustingStrata (PID 5562, vulkan)", TEXT),
            ("  LAN: http://<lan-ip>:8080/v1  (chat: http://<lan-ip>:8080/)", MUTED),
            ("RAM disponible: 57 GB (mínimo para arrancar: 16 GB)", TEXT),
            ("Ollama cargado:", TEXT),
            ("  NAME    ID    SIZE    PROCESSOR    UNTIL", MUTED),
        ],
        "notes": [
            "ACTIVO = Qwen4 is serving on :8080",
            "Shows LAN URL + built-in web chat",
            "Warns if Quartus or memtester run",
            "Ollama must be empty (VRAM is exclusive)",
        ],
    },
    {
        "title": "Start it for a batch",
        "accent": GREEN,
        "cmd": "strata-local start",
        "out": [
            ("Descargando qwen2.5-coder-14b-fpga de Ollama para liberar VRAM...", MUTED),
            ("RustingStrata (vulkan, Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf,", TEXT),
            ("               ctx 131072, kv q8) PID 5562", TEXT),
            ("Esperando a que http://127.0.0.1:8080 responda...", MUTED),
            ("Listo en http://127.0.0.1:8080 (rusting)", GREEN),
        ],
        "notes": [
            "Unloads Ollama, loads shard 1 (+ shard 2)",
            "128K context, KV q8, MTP 2 (calibrated)",
            "Refuses during Quartus / memtester",
            "Refuses with < 16 GB RAM free",
        ],
    },
    {
        "title": "Ask with real files",
        "accent": GREEN,
        "cmd": 'strata-local ask --sum -f scripts/apibench.py "What does it do? 3 bullets"',
        "out": [
            ("- Purpose: A/B benchmarks any OpenAI-compatible local server with a", TEXT),
            ("  short code-gen prompt and a ~24 KB code-summary prompt.", TEXT),
            ("- Reports: prompt/completion tokens, TTFT, prefill and decode tok/s", TEXT),
            ("  from streamed SSE chunks and the server's usage metadata.", TEXT),
            ("- Interface: python3 apibench.py URL MODEL CTX_FILE [n]; stdlib only.", TEXT),
            ("  Risks: no HTTP error handling; 600 s timeout hardcoded.", TEXT),
            ("real 0m3.5s   (decode ~95-130 tok/s, prefill ~1.5k tok/s)", YELLOW),
        ],
        "notes": [
            "Always pass the real file with -f",
            "--sum   files / logs",
            "--rtl   RTL inventory",
            "--iac   Terraform / Helm",
            "--rust  nih-plug (+ -f)",
            "git diff | ... --review",
        ],
    },
    {
        "title": "Pick the effort",
        "accent": PURPLE,
        "cmd": 'strata-local ask --xhigh -f rtl/core_top.sv "why does this FSM latch?"',
        "out": [
            ("# effort levels (Qwen4):", MUTED),
            ("  (default)   no thinking     fastest: summaries, boilerplate", TEXT),
            ("  --think     effort high     a harder single-file question", TEXT),
            ("  --xhigh     effort xhigh    deepest local reasoning, slowest", TEXT),
            ("# agents (Hermes, codewhale --profile strata): reasoning_effort=low", MUTED),
            ("# timing / CDC / bus protocols  ->  NOT local: codewhale or Claude", ORANGE),
        ],
        "notes": [
            "Start without thinking; raise only if needed",
            "Thinking text is stripped from the answer",
            "max_tokens >= 4096 for thinking modes",
            "No local model does cycle-level timing",
        ],
    },
    {
        "title": "Verify, then escalate",
        "accent": ORANGE,
        "cmd": "verilator --lint-only rtl/core_top.sv && cargo clippy -- -D warnings",
        "out": [
            ("# every local answer is a DRAFT -> check it with real tools:", MUTED),
            ("  FPGA   verilator --lint-only · iverilog · quartus_sh", TEXT),
            ("  IaC    terraform fmt -check · terraform validate · tflint", TEXT),
            ("  Rust   cargo fmt --check · cargo clippy · cargo test", TEXT),
            ("# wrong twice, multi-file or > 128K tokens:", MUTED),
            ('  codewhale exec --auto --sandbox read-only "<focused prompt>"', ORANGE),
        ],
        "notes": [
            "Claude confirms every finding",
            "Local wrong twice -> escalate",
            "codewhale = deepseek-flash (remote)",
            "0 cloud tokens for the local part",
        ],
    },
    {
        "title": "Stop before Quartus",
        "accent": RED,
        "cmd": "strata-local stop && quartus_sh --flow compile core",
        "out": [
            ("RustingStrata detenido (PID 5562).", GREEN),
            ("# quartus_sh now runs with that RAM free", MUTED),
            ("", TEXT),
            ("# while Quartus compiles: qwen-rtl --audit -f mod.sv (VRAM only)", MUTED),
            ("# after the build: strata-local start again", MUTED),
            ("# problems? strata-local logs  |  STRATA_ENGINE=inkling strata-local start", YELLOW),
        ],
        "notes": [
            "Frees RAM: n-gram shard + page cache",
            "Kills by PID (never pkill -f strata)",
            "Inkling-2-Mini is the fallback engine",
            "LAN off? STRATA_BIND=127.0.0.1",
        ],
    },
]


def render(si, t):
    sc = SCENES[si]
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    acc = sc["accent"]

    txt(d, (36, 24), "How to use the local minion — strata-local", F_TITLE)
    txt(d, (36, 56), "RustingStrata 1.6.0 + Qwen4-35B-A3B  ·  RX 9070 XT (Vulkan)  ·  :8080/v1  ·  128K ctx", F_SUB, MUTED)
    for i in range(len(SCENES)):
        px = 880 + i * 48
        rrect(d, (px, 28, px + 38, 42), 7, SCENES[i]["accent"] if i == si else BORDER)

    # Terminal window
    tb = (36, 92, 800, 600)
    rrect(d, tb, 12, TERM, outline=BORDER)
    rrect(d, (tb[0] + 1, tb[1] + 1, tb[2] - 1, tb[1] + 30), 11, PANEL)
    for k, c in enumerate((RED, YELLOW, GREEN)):
        cx = tb[0] + 20 + k * 20
        d.ellipse([(cx - 6) * S, (tb[1] + 10) * S, (cx + 6) * S, (tb[1] + 22) * S], fill=c)
    txt(d, ((tb[0] + tb[2]) / 2, tb[1] + 16), "bash — ~/PROCESOS/9070FpgaIAWorkflow", F_SMALL, MUTED, "mm")

    # Typed command (wrapped)
    cmd = sc["cmd"]
    type_end = 0.35
    shown = cmd[: int(len(cmd) * min(1.0, t / type_end))]
    x0, y = tb[0] + 20, tb[1] + 48
    maxc = 76
    lines = [shown[i:i + maxc] for i in range(0, max(len(shown), 1), maxc)] or [""]
    for li, ln in enumerate(lines):
        if li == 0:
            txt(d, (x0, y), "$ ", F_TERM, GREEN)
            txt(d, (x0 + 18, y), ln, F_TERM, TEXT)
        else:
            txt(d, (x0 + 18, y), ln, F_TERM, TEXT)
        y += 25
    if t < type_end + 0.05 and int(t * 20) % 2 == 0:
        last = lines[-1]
        cx = x0 + 18 + len(last) * 8.45
        rrect(d, (cx, y - 25, cx + 8, y - 6), 1, TEXT)

    # Output lines appear one by one
    if t >= type_end:
        y += 8
        n = len(sc["out"])
        k = int(n * min(1.0, (t - type_end) / 0.4)) + 1
        for ln, col in sc["out"][: min(k, n)]:
            txt(d, (x0, y), ln, F_TERM, col)
            y += 25
        if k > n:
            txt(d, (x0, y + 4), "$ ", F_TERM, GREEN)

    # Right panel: what this step means
    pb = (824, 92, 1164, 600)
    rrect(d, pb, 12, PANEL, outline=acc, width=3)
    rrect(d, (pb[0] + 1, pb[1] + 1, pb[2] - 1, pb[1] + 8), 4, acc)
    txt(d, (pb[0] + 20, pb[1] + 30), f"STEP {si + 1} / {len(SCENES)}", F_STEP, acc)
    txt(d, (pb[0] + 20, pb[1] + 56), sc["title"], F_H)
    yy = pb[1] + 108
    for note in sc["notes"]:
        d.ellipse([(pb[0] + 22) * S, (yy + 6) * S, (pb[0] + 30) * S, (yy + 14) * S], fill=acc)
        # wrap at ~30 chars
        mono = "--" in note or "|" in note
        if mono:
            txt(d, (pb[0] + 42, yy), note, F_NOTE_MONO, TEXT)
            yy += 38
            continue
        words, cur, wrapped = note.split(), "", []
        for w in words:
            if len(cur) + len(w) + 1 > 32:
                wrapped.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        wrapped.append(cur)
        for wl in wrapped:
            txt(d, (pb[0] + 42, yy), wl, F_BODY, TEXT)
            yy += 22
        yy += 16

    # Footer: the whole loop in one line
    rrect(d, (36, 616, 1164, 656), 10, "#11161d", outline=BORDER)
    flow = ["status", "start", "ask -f", "effort", "verify", "stop"]
    fx = 60
    for i, name in enumerate(flow):
        col = SCENES[i]["accent"] if i == si else MUTED
        txt(d, (fx, 636), name, F_STEP, col, "lm")
        fx += len(name) * 8.2 + 12
        if i < len(flow) - 1:
            txt(d, (fx, 636), "→", F_STEP, BORDER if i != si else col, "lm")
            fx += 26
    txt(d, (1144, 636), "local drafts · Claude verifies · codewhale escalates", F_SMALL, MUTED, "rm")

    return img.resize((W, H), Image.Resampling.LANCZOS)


def main():
    os.makedirs(os.path.dirname(OUT_GIF), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        idx = 0
        for si in range(len(SCENES)):
            for f in range(FRAMES):
                render(si, f / FRAMES).save(os.path.join(td, f"frame_{idx:04d}.png"))
                idx += 1
        pal = os.path.join(td, "palette.png")
        src = ["-framerate", str(FPS), "-i", os.path.join(td, "frame_%04d.png")]
        subprocess.run(["ffmpeg", "-y", *src, "-vf", "palettegen=stats_mode=diff", pal],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", *src, "-i", pal, "-lavfi", "paletteuse=dither=bayer:bayer_scale=3",
                        "-loop", "0", OUT_GIF], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if PREVIEW_DIR:
            for si in range(len(SCENES)):
                render(si, 0.99).save(os.path.join(PREVIEW_DIR, f"usage_{si}.png"))
    print(f"Generated {OUT_GIF} ({os.path.getsize(OUT_GIF)} bytes)")


if __name__ == "__main__":
    main()
