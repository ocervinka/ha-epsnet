"""Draws simplified front views of the supported modules as SVG (0.8 px per mm).

Terminals, LEDs and buttons follow the makers' connection diagrams. A shape with
``data-on="<channel key>"`` shows that input or output: the page lights it while
the channel is on. ``data-for="<keys>"`` names further inputs and outputs the
shape belongs to without showing their state (a terminal several of them
share), and ``class="body"`` is the module's outline, which stands for those
that have no part of their own.

The drawings live in the editor page's script, between the comment "Front views
of the module types" and the end of ``PICTURES``. Change a drawing here, then:

    python tools/module_pictures.py                  # writes them into the page's script
                                                     # and docs/modules/<model>.svg
    python tools/module_pictures.py --preview DIR    # DIR/preview.html

The files in docs/modules are the copies the README shows: one grey that reads
on light and dark pages, without the terminal names.

The preview shows every drawing large and small, on a light and a dark page,
with every second input and output on, styled by the page's own rules.
"""
import json
import pathlib
import re
import sys

SCRIPT = pathlib.Path(__file__).parent.parent / "custom_components/epsnet/frontend/editor.js"
DOCUMENTS = pathlib.Path(__file__).parent.parent / "docs/modules"
BLOCK_START = "// Front views of the module types"
BLOCK_END = "\n};\n"

H = 80  # canvas height
S = 'stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"'
THIN = 'stroke="currentColor" stroke-width="1" stroke-linecap="round"'


def on(key, also=()):
    """The input or output a shape shows; ``also``: others it belongs to."""
    if isinstance(key, (list, tuple)):
        key, also = key[0], tuple(key[1:])
    return (f' data-on="{key}"' if key else "") + (f' data-for="{" ".join(also)}"' if also else "")


def also(*keys):
    """A shape that belongs to these inputs and outputs and shows the state of none."""
    return (None, *keys)


BODY = ' class="body"'


def rect(x, y, w, h, r=2, fill=0.0, stroke=True, extra=""):
    f = f'fill="currentColor" fill-opacity="{fill}"' if fill else 'fill="none"'
    s = S if stroke else 'stroke="none"'
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" {f} {s}{extra}/>'


def led(x, y, key=None, colour="", r=1.5):
    """An indicator light; lit in its colour while its channel is on."""
    cls = f"led {colour}".strip()
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" class="{cls}" {THIN}{on(key)}/>'


def button(x, y, key=None, r=2.4):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" class="btn" {THIN}{on(key)}/>'


def line(x1, y1, x2, y2, extra=THIN):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" {extra}/>'


def label(x, y, text, anchor="end"):
    """A terminal's name, written along the terminal (read from the right)."""
    return (f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" '
            f'transform="rotate(-90 {x:g} {y:g})">{text}</text>')


def dial(x, y):
    return [f'<circle cx="{x:g}" cy="{y:g}" r="2.6" fill="none" {THIN}/>',
            line(x - 1.5, y + 1.5, x + 1.5, y - 1.5)]


def seven_segment(x, y):
    return [rect(x, y, 10, 14, 1, 0.14, stroke=False),
            f'<path d="M{x+3:g} {y+3.5:g}h4v3.5h-4zM{x+3:g} {y+7:g}v3.5h4v-3.5" fill="none" '
            f'stroke="currentColor" stroke-width="1.1" stroke-linejoin="round"/>']


def rj45(x, y):
    return [rect(x, y, 13, 11, 1, 0.0), rect(x + 3, y + 3, 7, 5, 0.6, 0.35, stroke=False)]


def terminal_row(x, y, w, names, top):
    """A terminal block with its strip of names: (name, channel key) per terminal."""
    block_y = y if top else y + 10
    strip_y = y + 9 if top else y
    out = [rect(x, block_y, w, 9, 1.5, 0.16)]
    step = w / len(names)
    for i, entry in enumerate(names):
        name, key = entry if isinstance(entry, tuple) else (entry, None)
        cx = x + step * (i + 0.5)
        out.append(f'<circle cx="{cx:.2f}" cy="{block_y + 4.5:g}" r="1.5" class="term" {THIN}{on(key)}/>')
        if name:
            # names read towards the terminal: upwards on the top row, downwards below
            if top:
                out.append(label(cx + 0.8, strip_y + 8.5, name, "start"))
            else:
                out.append(label(cx + 0.8, strip_y + 1.5, name, "end"))
    return out


def din(width, top, bottom, panel, frames=1):
    """A DIN-rail module, 90 mm high: terminal blocks, their names, the raised front."""
    x0, y0, h = 3, 4, 72
    out = [rect(x0, y0, width, h, 2.5, 0.07, extra=BODY)]
    for groups, y, is_top in ((top, y0 + 1, True), (bottom, y0 + h - 20, False)):
        gap = 2
        total = width - 4 - gap * (len(groups) - 1)
        x = x0 + 2
        for names in groups:
            w = total / len(groups)
            out += terminal_row(x, y, w, names, is_top)
            x += w + gap
    out.append(rect(x0, y0 + 20, width, 32, 1.2, 0.10))
    if frames == 2:
        out.append(line(x0 + width / 2, y0 + 20, x0 + width / 2, y0 + 52))
    out += panel(x0, y0 + 20)
    return width + 6, out


# -- the modules ----------------------------------------------------------------

def sa2_04m():
    def panel(x, y):
        out = [led(x + 7, y + 5.5, None, "g")]
        for i in range(4):
            cy = y + 5.5 + i * 7
            out += [led(x + 16, cy, f"re{i + 1}", "g"), button(x + 30, cy, f"sw{i + 1}")]
        return out
    top = ["BUS+", "BUS+", "BUS-", "BUS-", "", "", ("45", "re4"), "46", ("48", "re4")]
    bottom = [(str(10 * r + n), f"re{r}" if n != 6 else None) for r in (1, 2, 3) for n in (5, 6, 8)]
    return din(42, [top], [bottom], panel)


def sa2_012m():
    # where the manual puts each light and button of a group of six
    spots = [(0, 0), (1, 1), (0, 2), (0, 4), (1, 5), (0, 6)]

    def panel(x, y):
        out = [led(x + 5, y + 4.5, None, "g")]
        for half in (0, 1):
            for i, (col, row) in enumerate(spots):
                n = half * 6 + i + 1
                cy = y + 4.5 + row * 3.6
                bx = x + half * 42
                out += [led(bx + 13 + col * 5.5, cy, f"re{n}", "g", 1.3),
                        button(bx + 24 + col * 6.5, cy + 1.2, f"sw{n}", 2.2)]
        return out

    def com(n):
        return [f"COM{n}", f"COM{n}"]
    top_left = ["BUS+", "", "BUS-", "", "L", "L", "", "N", "N"]
    top_right = [("128", "re12"), "COM3", ("118", "re11"), "COM3", ("108", "re10"), "COM3",
                 ("98", "re9"), "COM3", "COM3"]
    bottom_left = com(1) + [("18", "re1"), "COM1", ("28", "re2"), "COM1", ("38", "re3"), "COM1", ("48", "re4")]
    bottom_right = com(2) + [("58", "re5"), "COM2", ("68", "re6"), "COM2", ("78", "re7"), "COM2", ("88", "re8")]
    return din(84, [top_left, top_right], [bottom_left, bottom_right], panel, frames=2)


def da2_22m():
    def panel(x, y):
        out = [led(x + 10, y + 5, "out1", "g"), led(x + 21, y + 5, None, "g"), led(x + 32, y + 5, "out2", "g"),
               button(x + 10, y + 13, "sw1", 2.2), button(x + 32, y + 13, "sw2", 2.2)]
        for cx in (x + 6.5, x + 14.5, x + 27.5, x + 35.5):
            out += dial(cx, y + 25)
        return out
    therm = ("THERM", also("temperature"))
    top = ["BUS+", "BUS+", "BUS-", "BUS-", "", "", "", therm, therm]
    bottom = ["", ("IN1", "in1"), ("IN2", "in2"), "", ("OUT1", "out1"), ("OUT2", "out2"), "", "L", "N"]
    return din(42, [top], [bottom], panel)


def im2_140m():
    def panel(x, y):
        return [led(x + 8, y + 6, None, "g"), led(x + 15, y + 6, None, "a")]
    top = ["BUS+", "BUS-", "+12V", "GND"] + [(f"IN{i}", f"in{i}") for i in (14, 13, 12, 11, 10)]
    bottom = [(f"IN{i}", f"in{i}") for i in range(1, 10)]
    return din(42, [top], [bottom], panel)


def c_ir_0303m():
    def panel(x, y):
        out = [rect(x + 4, y + 3, 20, 5, 0.8, 0.0), led(x + 7, y + 12.5, None, "g", 1.3),
               rect(x + 12, y + 10.5, 9, 4, 2, 0.18, extra=' class="btn"' + on("man"))]
        for i, cx in enumerate((x + 6, x + 14, x + 22)):
            out += [led(cx, y + 19.5, f"do{i + 1}", "g", 1.3), button(cx, y + 26, None, 2.1)]
        return out
    def di(n):  # the terminal is also the input's press events, tamper and analog reading
        return (f"DI{n}", (f"di{n}", f"click{n}", f"press{n}", f"tamper{n}", f"ai{n}", f"ouf{n}", f"vld{n}"))
    top = ["CIB+", "CIB-", "GND", di(1), di(2), di(3)]
    bottom = ["COM1", ("DO1", "do1"), ("DO2", "do2"), "", ("DO3", "do3"), "COM2"]
    return din(28, [top], [bottom], panel)


def cu2_01m():
    def panel(x, y):
        out = [led(x + 23, y + 5, None, "g"), led(x + 31, y + 5, None, "r")]
        out += rj45(x + 6, y + 9) + seven_segment(x + 22, y + 10)
        out += [led(x + 12.5, y + 26, None, "a"), button(x + 27, y + 28, None, 1.8)]
        return out
    top_left = ["+27V", "GND", "GND", "", "BUS1+", "BUS1-", "", "BUS2+", "BUS2-"]
    top_right = ["TLC2+", "TLC2-", "GND", "", "", "GND", "RxD", "TxD", "RTS"]
    bottom_left = [""] * 9
    bottom_right = ["PSM1", "PSM2", "GND", "IN1", "IN2", "IN3", "IN4", "GND", "OUT1"]
    return din(84, [top_left, top_right], [bottom_left, bottom_right], panel, frames=2)


def foxtrot_cp():
    def panel(x, y):
        out = rj45(x + 12, y + 10)
        out += [led(x + 34, y + 8, None, "g"), led(x + 34, y + 14, None, "r"), led(x + 34, y + 20, None, "a")]
        out += seven_segment(x + 42, y + 6)
        out.append(button(x + 47, y + 26, None, 1.8))
        for i in range(5):
            out += [led(x + 60 + i * 5, y + 6, None, "", 1.1), led(x + 60 + i * 5, y + 26, None, "", 1.1)]
        return out
    blank = [""] * 9
    return din(84, [blank, blank], [blank, blank], panel)


def im2_40b():
    x0, y0, s = 12, 20, 40
    out = []
    top = ["BUS+", "BUS-", "+12V", "GND", "GND", "THERM", "THERM"]
    bottom = ["GND", ("IN4", "in4"), ("IN3", "in3"), "GND", ("IN2", "in2"), ("IN1", "in1")]
    out.append(rect(x0, y0, s, s, 7, 0.07, extra=BODY))
    out.append(rect(x0 + 5, y0 + 1.5, 30, 5, 1, 0.16))
    for i, name in enumerate(top):
        cx = x0 + 7.2 + i * 4.3
        of = on(also("temperature")) if name == "THERM" else ""
        out.append(f'<circle cx="{cx:g}" cy="{y0 + 4:g}" r="1.3" class="term" {THIN}{of}/>')
        out.append(label(cx + 0.9, y0 + 7.5, name, "end"))
    for i, entry in enumerate(bottom):
        name, key = entry if isinstance(entry, tuple) else (entry, None)
        cx = x0 + 7 + i * 5.2
        out.append(line(cx, y0 + s - 3, cx, y0 + s + 9,
                        'class="wire" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"' + on(key)))
        out.append(label(cx + 0.9, y0 + s - 4.5, name, "start"))
    out.append(led(x0 + 27, y0 + 20, None, "g"))
    return 64, out


def wall_switch(plates):
    x0, y0, s = 4, 4, 72
    out = [rect(x0, y0, s, s, 5, 0.07, extra=BODY)]
    inner, pad = s - 16, 8
    w = inner / plates
    for i in range(plates):
        n = i + 1
        px = x0 + pad + i * w
        out.append(rect(px, y0 + pad, w, inner, 2, 0.10))
        # the halves of a plate are its two buttons: shown while pressed
        out.append(rect(px + 1.5, y0 + pad + 1.5, w - 3, inner / 2 - 2, 1.5, 0.0, stroke=False,
                        extra=f' class="press" data-on="up{n}"'))
        out.append(rect(px + 1.5, y0 + pad + inner / 2 + 0.5, w - 3, inner / 2 - 2, 1.5, 0.0, stroke=False,
                        extra=f' class="press" data-on="down{n}"'))
        bar = 'stroke-width="2.2" stroke-linecap="round"'
        cx, cy = px + w / 2, y0 + s / 2
        out.append(line(cx, cy - 4, cx, cy + 4, f'stroke="currentColor" {bar}'))
        # one light, green or red
        # behind the one window sit a green and a red light, side by side: both can be on
        half = 'stroke-width="1.5" stroke-linecap="round"'
        out.append(line(cx - 0.9, cy - 4, cx - 0.9, cy + 4, f'class="glow g" {half} data-on="green{n}"'))
        out.append(line(cx + 0.9, cy - 4, cx + 0.9, cy + 4, f'class="glow r" {half} data-on="red{n}"'))
    return 80, out


def c_rc_0011r():
    x0, y0, w, h = 3, 1, 88, 78
    dx, dy, dw, dh = x0 + 17, y0 + 13, 54, 50
    out = [rect(x0, y0, w, h, 6, 0.07, extra=BODY),
           rect(dx, dy, dw, dh, 2, 0.5, extra=on(also("temperature", "humidity")))]
    for i in range(5):  # the five buttons along the bottom of the display
        cx = dx + dw * (i + 0.5) / 5
        out.append(f'<rect x="{cx - 3.2:g}" y="{dy + dh - 9:g}" width="6.4" height="5.5" rx="1.2" '
                   f'fill="none" {THIN} class="btn" data-on="button{i + 1}"/>')
    return 94, out


def c_it_0200i():
    x0, y0, s = 14, 4, 62
    out = [rect(x0 - 11, y0 + 24, 11, 13, 2, 0.2), rect(x0 + s, y0 + 24, 7, 13, 2, 0.2),
           rect(x0 + 24, y0 + s, 13, 11, 2, 0.2), rect(x0, y0, s, s, 6, 0.07, extra=BODY)]
    for cx, cy in ((8, 8), (s - 8, 8), (8, s - 8), (s - 8, s - 8)):
        out += [f'<circle cx="{x0 + cx}" cy="{y0 + cy}" r="2.6" fill="none" {THIN}/>',
                line(x0 + cx - 1.6, y0 + cy + 1.6, x0 + cx + 1.6, y0 + cy - 1.6)]
    return 86, out


MODELS = {
    "cu2-01m": ("CU2-01M", cu2_01m),
    "foxtrot-cp": ("CP-10XX", foxtrot_cp),
    "sa2-04m": ("SA2-04M", sa2_04m),
    "sa2-012m": ("SA2-012M", sa2_012m),
    "da2-22m": ("DA2-22M", da2_22m),
    "im2-140m": ("IM2-140M", im2_140m),
    "im2-40b": ("IM2-40B", im2_40b),
    "wsb2-20": ("WSB2-20", lambda: wall_switch(1)),
    "wsb2-40": ("WSB2-40", lambda: wall_switch(2)),
    "c-rc-0011r": ("C-RC-0011R", c_rc_0011r),
    "c-ir-0303m": ("C-IR-0303M", c_ir_0303m),
    "c-it-0200i": ("C-IT-0200I", c_it_0200i),
}

def compact(markup):
    """Leans on the defaults the page sets on the svg element."""
    markup = markup.replace(" " + S, "").replace(" " + THIN, ' stroke-width="1"')
    markup = markup.replace(' fill="none"', "").replace(' stroke="currentColor"', "")
    markup = markup.replace('fill="currentColor" fill-opacity', "fill-opacity")
    return re.sub(r"(\d)\.0(?=\D)", r"\1", markup)


def svg(width, parts, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {H}" width="{width}" '
            f'height="{H}"{extra}>' + "".join(parts) + "</svg>")


def block():
    """The drawings as the page's script holds them."""
    lines = ["// Front views of the module types, drawn for this page: [width, shapes] on a canvas 80 high.",
             "// A shape with data-on shows that input or output of the module; data-for names others it",
             '// belongs to (a terminal several share); class="body" is the outline, for those with no part.',
             "const PICTURES = {"]
    for name, draw in MODELS.values():
        width, parts = draw()
        lines.append(f"  {json.dumps(name)}: [{width}, '{compact(''.join(parts))}'],")
    return "\n".join(lines) + "\n};\n"


def in_script(text):
    """(start, end) of the drawings in the page's script."""
    start = text.index(BLOCK_START)
    return start, text.index(BLOCK_END, start) + len(BLOCK_END)


def documents():
    """The drawings as files for documents: {file name: its text}."""
    files = {}
    for key, (_name, draw) in MODELS.items():
        width, parts = draw()
        plain = re.sub(r"<text.*?</text>", "", "".join(parts))
        plain = re.sub(r'<(rect|line)[^>]*class="(press|glow[^"]*)"[^>]*/>', "", plain)
        plain = re.sub(r' (class|data-on|data-for)="[^"]*"', "", plain)
        files[f"{key}.svg"] = svg(width, [plain], ' color="#7d8590" fill="none"') + "\n"
    return files


def write():
    text = SCRIPT.read_text(encoding="utf-8")
    start, end = in_script(text)
    SCRIPT.write_text(text[:start] + block() + text[end:], encoding="utf-8")
    DOCUMENTS.mkdir(parents=True, exist_ok=True)
    for stale in DOCUMENTS.glob("*.svg"):
        stale.unlink()
    for name, markup in documents().items():
        (DOCUMENTS / name).write_text(markup, encoding="utf-8")


def preview(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    # the page's own rules for the drawings
    rules = "\n".join(re.findall(r"^\.picture[^{]*\{[^}]*\}", SCRIPT.read_text(encoding="utf-8"), re.M))
    cells = {"small": [], "live": []}
    for key, (name, draw) in MODELS.items():
        width, parts = draw()
        shapes = compact("".join(parts))
        seen = {}

        def light(match):  # every second input and output on, to see the lit look
            seen.setdefault(match.group(1), len(seen))
            return match.group(0) + (' data-lit="1"' if seen[match.group(1)] % 2 == 0 else "")

        for kind, markup, scale in (("small", shapes, 1), ("live", re.sub(r'data-on="([^"]*)"', light, shapes), 5)):
            cls = "picture" + ("" if kind == "small" else " big")
            cells[kind].append(
                f'<figure><svg class="{cls}" viewBox="0 0 {width} {H}" '
                f'style="height:{H * scale}px">{markup}</svg><figcaption>{name}</figcaption></figure>')
    page = f"""<!doctype html><meta charset="utf-8"><title>Module drawings</title>
<style>
body{{margin:0;font:14px system-ui,sans-serif}}
section{{padding:20px 24px;--primary-color:#03a9f4}}
.light{{background:#fff;color:#1f2328;--secondary-text-color:#5c6570}}
.dark{{background:#111418;color:#e1e4e8;--secondary-text-color:#aab2bd}}
h2{{font-size:14px;font-weight:600;margin:0 0 12px;opacity:.7}}
.row{{display:flex;flex-wrap:wrap;gap:18px 26px;align-items:flex-end;margin-bottom:22px}}
figure{{margin:0;text-align:center}}
figcaption{{font-size:11px;margin-top:5px;opacity:.75;font-family:ui-monospace,monospace}}
{rules}
</style>
"""
    for theme in ("light", "dark"):
        page += f'<section class="{theme}"><h2>Enlarged, every second input and output on</h2><div class="row">'
        page += "".join(cells["live"]) + '</div><h2>Size in the module card</h2><div class="row">'
        page += "".join(cells["small"]) + "</div></section>"
    page += ("<script>for (const el of document.querySelectorAll('[data-lit]')) "
             "el.classList.add('on');</script>")
    (out_dir / "preview.html").write_text(page)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"] and len(sys.argv) == 3:
        preview(pathlib.Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        write()
    else:
        sys.exit(__doc__)
