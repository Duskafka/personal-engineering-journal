#!/usr/bin/env python3
"""ASCII-art animations as SVG (stdlib only): the loading arts in assets/loading/.

Draw each frame as a grid of characters in Python; render() turns the frames into an SVG that animates
with CSS keyframes alone (no script), so it plays inside a GitHub <img>. Every <text> gets
textLength = characters x cell width, so the art lines up whatever monospace font the viewer has.

Usage:
  python scripts/loading_art.py   # rewrite assets/loading/*.svg from ARTS
To add a loading art: write a function returning (title, description, frames, seconds), add it to ARTS, run.
The title is the alt text of the loading comment (journal.py loading_body).
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "loading"
LOADING_CSS = ".a{fill:#C8803C}.s{fill-opacity:.8}"  # a: accent (orange), s: soft gray; plain text is gray


def grid():
    """One frame: {(row, col): (char, css class)}. Cells not set are blank."""
    return {}


def put(g, r, c, s, cls=""):
    """Write text s at row r, column c. Spaces are transparent: they leave what is under them."""
    for i, ch in enumerate(s):
        if ch != " ":
            g[(r, c + i)] = (ch, cls)


def _pct(i, n):
    return f"{i * 100 / n:.3f}".rstrip("0").rstrip(".")


def render(title, desc, frames, seconds, cols=24, rows=9, font=16, cell=10, line=18, pad=8,
           fill="#8B949E", css=LOADING_CSS):
    """SVG of frames played in a loop over `seconds`. Defaults are the loading art size: 24x9 cells, 256x178.

    A cell with the same character in every frame is drawn once. The rest is grouped one of two ways, and the
    shorter output wins: by the set of frames a character shows in (hand-drawn art, where little changes), or
    by frame (generated effects, where nearly every cell changes every frame)."""
    n = len(frames)
    seen = {}  # (r, c, char, cls) -> frames it shows in
    for f, g in enumerate(frames):
        for (r, c), (ch, cls) in g.items():
            assert 0 <= r < rows and 0 <= c < cols, (title, r, c)
            seen.setdefault((r, c, ch, cls), set()).add(f)
    by_set, by_frame = {}, {}  # (frames, cls) -> {row: {col: char}}
    for (r, c, ch, cls), fs in seen.items():
        by_set.setdefault((frozenset(fs), cls), {}).setdefault(r, {})[c] = ch
        if len(fs) < n:
            for f in fs:
                by_frame.setdefault((frozenset((f,)), cls), {}).setdefault(r, {})[c] = ch
    static = {k: v for k, v in by_set.items() if len(k[0]) == n}
    return min((_svg(title, desc, groups, n, seconds, cols, rows, font, cell, line, pad, fill, css)
                for groups in (by_set, {**static, **by_frame})), key=len)


def _svg(title, desc, groups, n, seconds, cols, rows, font, cell, line, pad, fill, css):
    w, h = pad * 2 + cols * cell, pad * 2 + rows * line
    anims, texts = {}, []
    for (fs, cls), cells_by_row in sorted(groups.items(), key=lambda kv: (len(kv[0][0]) < n, min(kv[0][0]),
                                                                          kv[0][1])):
        classes = [cls] if cls else []
        if len(fs) < n:
            name = anims.setdefault(fs, f"k{len(anims)}")
            classes = ["f", name] + classes
        for r, cells in sorted(cells_by_row.items()):
            lo, hi = min(cells), max(cells)
            s = "".join(cells.get(c, " ") for c in range(lo, hi + 1))
            s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            cl = f' class="{" ".join(classes)}"' if classes else ""
            texts.append(f'<text x="{pad + lo * cell}" y="{pad + r * line + line - font // 4}" '
                         f'textLength="{(hi - lo + 1) * cell}"{cl}>{s}</text>')
    rules = [f"text{{font:bold {font}px ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace;"
             f"white-space:pre;fill:{fill}}}", css, f".f{{opacity:0;animation:{seconds:g}s step-end infinite}}"]
    for fs, name in anims.items():
        steps, prev = [], None
        for i in range(n):
            v = int(i in fs)
            if v != prev:
                steps.append(f"{_pct(i, n)}%{{opacity:{v}}}")
                prev = v
        rules.append(f".{name}{{animation-name:{name}}}@keyframes {name}{{{''.join(steps)}}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" xml:space="preserve">\n<title>{title}</title>\n'
            f"<!-- ASCII-art loading animation: {desc}. {n} steps x {seconds / n:g}s.\n"
            f"     Every text has textLength = characters x {cell}px, so the art lines up whatever monospace font "
            "the viewer has. -->\n"
            "<style>\n" + "\n".join(rules) + "\n</style>\n" + "\n".join(texts) + "\n</svg>\n")


def coffee():
    frames = []
    for f in range(6):
        g = grid()
        put(g, 2, 4, ".______________.")
        for r in (3, 4, 5, 6):
            put(g, r, 4, "|")
        put(g, 3, 19, "|__"), put(g, 4, 19, "|  |"), put(g, 5, 19, "|  |"), put(g, 6, 19, "|__|")
        put(g, 7, 4, "\\______________/"), put(g, 8, 2, "'------------------'")
        if f <= 3:
            put(g, 0, 11, "|", "a"), put(g, 1, 11, "|", "a")
        for r, start in ((6, 1), (5, 2), (4, 3), (3, 4)):
            if f >= start:
                put(g, r, 5, "~" * 14, "a")
        if f == 4:
            put(g, 0, 8, "(   (", "s"), put(g, 1, 9, ")   )", "s")
        if f == 5:
            put(g, 0, 9, ")   )", "s"), put(g, 1, 8, "(   (", "s")
        frames.append(g)
    return "커피가 채워지는 머그잔", "coffee pours into the mug row by row, then steam rises", frames, 3


def keyboard():
    word, keys = "CREATE", (("QWERTY", 4, 3), ("ASDFG", 5, 4), ("ZXCVB", 6, 5))
    frames = []
    for f in range(8):
        g = grid()
        typed = word[:min(f, len(word))]
        pressed = word[f - 1] if 1 <= f <= len(word) else ""
        put(g, 1, 3, ">"), put(g, 1, 5, typed, "a")
        if f < 7:
            put(g, 1, 5 + len(typed), "_")
        put(g, 3, 1, ".--------------------."), put(g, 8, 1, "'--------------------'")
        for r in range(4, 8):
            put(g, r, 1, "|"), put(g, r, 22, "|")
        for letters, r, c in keys:
            for i, k in enumerate(letters):
                put(g, r, c + 3 * i, f"[{k}]", "a" if k == pressed else "")
        put(g, 7, 4, "[______________]")
        frames.append(g)
    return "한 글자씩 눌리는 키보드", "keys are pressed one by one and CREATE is typed above", frames, 3


def hourglass():
    top = {1: (8, 8), 2: (9, 6), 3: (10, 4)}  # row: (first col, width)
    bottom = {5: (10, 4), 6: (9, 6), 7: (8, 8)}
    frames = []
    for f in range(6):
        g = grid()
        put(g, 0, 6, ".__________."), put(g, 8, 6, "'----------'")
        put(g, 1, 7, "\\        /"), put(g, 2, 8, "\\      /"), put(g, 3, 9, "\\    /"), put(g, 4, 10, ")  (")
        put(g, 5, 9, "/    \\"), put(g, 6, 8, "/      \\"), put(g, 7, 7, "/        \\")
        drained = min(f, 3)  # top rows emptied from the top, bottom rows filled from the bottom
        for r in (1, 2, 3)[drained:]:
            put(g, r, top[r][0], ":" * top[r][1], "a")
        for r in (7, 6, 5)[:drained]:
            put(g, r, bottom[r][0], ":" * bottom[r][1], "a")
        if 1 <= f <= 2:
            for r in range(4, 8 - drained):
                put(g, r, 11, "::" if r == 4 else "''", "a")
        frames.append(g)
    return "모래가 떨어지는 모래시계", "sand runs from the top bulb into the bottom one", frames, 3


def bulb():
    frames = []
    fill = {5: (9, 5), 4: (8, 7), 3: (8, 7), 2: (9, 5)}
    for f in range(6):
        g = grid()
        put(g, 1, 9, "_____"), put(g, 2, 8, "/     \\"), put(g, 3, 7, "|       |"), put(g, 4, 7, "|       |")
        put(g, 5, 8, "\\     /"), put(g, 6, 9, "|   |"), put(g, 7, 9, "|===|"), put(g, 8, 10, "'-'")
        rows = (5, 4, 3, 2)[:min(f, 4)]
        if 4 not in rows:
            put(g, 4, 10, "/\\/", "s")
        for r in rows:
            put(g, r, fill[r][0], "*" * fill[r][1], "a")
        if f >= 4:
            put(g, 0, 5, "\\     |     /", "a")
        if f >= 5:
            put(g, 3, 3, "--", "a"), put(g, 3, 18, "--", "a")
        frames.append(g)
    return "불이 켜지는 전구", "the bulb fills with light from the bottom, then shines", frames, 3


def notebook():
    lines = ((3, "~~~~ ~~~~~~~"), (4, "~~~~~~ ~~~"), (5, "~~~ ~~~~~~~"))
    frames = []
    for f in range(8):
        g = grid()
        put(g, 1, 1, ".--------------------."), put(g, 7, 1, "'--------------------'")
        for r in range(2, 7):
            put(g, r, 1, "o"), put(g, r, 22, "|")
        written = min(f, 6)  # half lines written so far
        pen = None
        for i, (r, text) in enumerate(lines):
            n = len(text) if written >= 2 * (i + 1) else (len(text) // 2 if written == 2 * i + 1 else 0)
            put(g, r, 4, text[:n].rstrip(), "a")
            if written > 2 * i or i == 0:
                pen = (r, 4 + len(text[:n].rstrip()) + 1)
        if f < 7 and pen:
            put(g, pen[0], pen[1], "<==]")
        frames.append(g)
    return "글씨가 써지는 노트", "a pencil writes the lines of a notebook one by one", frames, 3


def db():
    frames = []
    fills = {2: (7,), 4: (7, 6), 6: (7, 6, 5), 8: (7, 6, 5, 4)}
    for f in range(10):
        g = grid()
        put(g, 2, 5, "_" * 13), put(g, 3, 4, "(" + "_" * 13 + ")"), put(g, 8, 4, "\\" + "_" * 13 + "/")
        for r in range(4, 8):
            put(g, r, 4, "|"), put(g, r, 18, "|")
        rows = fills[max(k for k in (0, 2, 4, 6, 8) if k <= f)] if f >= 2 else ()
        for r in rows:
            put(g, r, 6, "[=] [=] [=]", "a")
        if f < 8:
            put(g, f % 2, 10, "[=]", "a")
        frames.append(g)
    return "데이터가 쌓이는 DB", "records drop into the database and fill it row by row", frames, 3


def kafka():
    frames = []
    for f in range(5):
        g = grid()
        put(g, 1, 0, ".---."), put(g, 1, 19, ".---."), put(g, 7, 0, "'---'"), put(g, 7, 19, "'---'")
        for r in range(2, 7):
            put(g, r, 0, "|   |"), put(g, r, 19, "|   |")
        put(g, 4, 2, "P"), put(g, 4, 21, "C")
        put(g, 8, 5, "topic: journal", "s")
        for r, offset in ((2, 0), (4, 2), (6, 4)):  # three partitions, out of step
            cells = {c: ("-", "s") for c in range(5, 19)}
            for i in range(-1, 4):
                s = 5 + (f + offset) % 5 + 5 * i
                if 5 <= s and s + 2 <= 18:
                    for j, ch in enumerate("[#]"):
                        cells[s + j] = (ch, "a")
            for c, (ch, cls) in cells.items():
                put(g, r, c, ch, cls)
        frames.append(g)
    return "Kafka 토픽을 지나가는 메시지", "messages flow through three partitions from producer to consumer", frames, 1.5


def terminal():
    cmd = "./gradlew test"
    states = [("", True), ("", False), ("", True)] + [(cmd[:i], True) for i in range(1, len(cmd) + 1)]
    frames = []
    for f in range(25):
        g = grid()
        put(g, 1, 0, ".----------------------."), put(g, 3, 0, "|----------------------|")
        put(g, 7, 0, "'----------------------'")
        for r in (2, 4, 5, 6):
            put(g, r, 0, "|"), put(g, r, 23, "|")
        put(g, 2, 2, "o o o", "s"), put(g, 4, 2, "$")
        typed, cursor = states[f] if f < len(states) else (cmd, False)
        put(g, 4, 4, typed, "a")
        if cursor:
            put(g, 4, 4 + len(typed), "_")
        if f >= len(states) + 1:
            put(g, 5, 2, "> Task :test", "s")
        if f >= len(states) + 2:
            put(g, 6, 2, "BUILD SUCCESSFUL", "a")
        frames.append(g)
    return "명령이 입력되는 터미널", "a command is typed into a terminal and the build succeeds", frames, 3


ARTS = {"coffee": coffee, "keyboard": keyboard, "hourglass": hourglass, "bulb": bulb, "notebook": notebook,
        "db": db, "kafka": kafka, "terminal": terminal}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in ARTS.items():
        (OUT / f"{name}.svg").write_text(render(*make()), encoding="utf-8", newline="\n")
        print(f"assets/loading/{name}.svg")
