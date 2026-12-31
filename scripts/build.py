"""Draws every SVG in assets/. Standard library only.

python scripts/build.py          redraw the artwork
python scripts/build.py --live   refresh only the two live panels from GitHub (needs GITHUB_TOKEN)
python scripts/build.py --dot    add a visitor's dot (run by the workflow)
"""
import datetime as dt, json, math, os, pathlib, re, sys, urllib.request

USER = "saiadithya-k"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT = json.loads((ROOT / "scripts/glyphs.json").read_text(encoding="utf-8"))
COBALT, INK, RED, GOLD, PINK, GREEN, WHITE = "#2338E0", "#10134A", "#FF4A2E", "#FFB71B", "#FF9FC6", "#00B07F", "#FFFFFF"
MINT = "#3BE8B0"
NIGHT = "#2A0D20"  # the loader ground, used in the top banner only
GROUNDS = ["#8A1045", "#0B5A43", "#4A1660", "#7A2E0B"]  # wine, forest, plum, chestnut
SILK = [RED, GOLD, PINK, GREEN, WHITE]


class Svg:
    def __init__(self, w, h, title, r=14):
        self.w, self.h, self.title, self.r = w, h, title, r
        self.body, self.css, self.defs, self.glyphs = [], [], [], {}

    gap = 0  # clear space under stacked tiles

    def add(self, *s):
        self.body.extend(s)

    def width(self, s, size, f):
        F = FONT[f]
        return sum(F["g"][c][0] + F["k"].get(s[i:i + 2], 0) for i, c in enumerate(s)) * size / 1000

    def text(self, x, y, s, size, f="r", fill=WHITE, anchor="start"):
        F, k = FONT[f], size / 1000
        s = "".join(c if c in F["g"] else "?" for c in s)
        x -= {"start": 0, "middle": .5, "end": 1}[anchor] * self.width(s, size, f)
        out, pen = [], 0
        for i, c in enumerate(s):
            adv, d = F["g"][c]
            if d:
                gid = self.glyphs.setdefault((f, c), (f"g{len(self.glyphs)}", d))[0]
                out.append(f'<use href="#{gid}" x="{pen}"/>')
            pen += adv + F["k"].get(s[i:i + 2], 0)
        return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({k:.4g})">{"".join(out)}</g>'

    def wrap(self, s, size, f, maxw):
        lines, cur = [], ""
        for w in s.split():
            t = (cur + " " + w).strip()
            if self.width(t, size, f) > maxw and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        return lines + [cur]

    def para(self, x, y, s, size, lead, maxw, f="r", fill=WHITE):
        ls = self.wrap(s, size, f, maxw)
        self.add(*[self.text(x, y + i * lead, l, size, f, fill) for i, l in enumerate(ls)])
        return y + (len(ls) - 1) * lead

    def stripes(self, x, y, w, h, band, secs, clip=None, slope=1.0, colours=SILK):
        """Endless regimental stripes. They shift by exactly one repeat, so the loop has no seam."""
        n = len(self.defs)
        period, run = band * len(colours), h * slope
        shape = clip or f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>'
        self.defs.append(f'<clipPath id="c{n}">{shape}</clipPath>')
        self.css.append(f'.s{n}{{animation:s{n} {secs}s linear infinite}}@keyframes s{n}{{to{{transform:translateX({period}px)}}}}')
        p, X, i = [], x - period - run, 0
        while X < x + w + run:
            p.append(f'<path fill="{colours[i % len(colours)]}" d="M{X:.1f} {y + h}h{band + .6}l{run:.1f} {-h}h{-band - .6}z"/>')
            X += band
            i += 1
        return f'<g clip-path="url(#c{n})"><g class="s{n}">{"".join(p)}</g></g>'

    def save(self, name):
        g = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.values())
        css = "".join(self.css) + "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h + self.gap}" width="{self.w}" height="{self.h + self.gap}" role="img"><title>{self.title}</title>'
            f'<style>{css}</style><defs><clipPath id="edge"><rect width="{self.w}" height="{self.h}" rx="{self.r}"/></clipPath>{"".join(self.defs)}{g}</defs>'
            f'<g clip-path="url(#edge)">{"".join(self.body)}</g></svg>\n', encoding="utf-8")


def figures():
    """The same 100 dots, arranged four ways. Each entry is (x, y, size) around a centre of 0, 0."""
    tau = math.tau
    see = []
    for i in range(48):  # the lid: two arcs that meet at the corners
        t = i / 24
        x = -160 + 320 * (t if t < 1 else 2 - t)
        y = 92 * (1 - (x / 160) ** 2) ** .8 if abs(x) < 160 else 0
        see.append((x, -y if t < 1 else y, .8))
    see += [(56 * math.cos(tau * i / 26), 56 * math.sin(tau * i / 26), .9) for i in range(26)]
    see += [(33 * math.cos(tau * i / 16), 33 * math.sin(tau * i / 16), .9) for i in range(16)]
    see += [(12.5 * math.cos(tau * i / 6), 12.5 * math.sin(tau * i / 6), 1) for i in range(6)]
    see += [(150, -86, 1), (150, 86, 1), (-150, -86, 1), (-150, 86, 1)]  # viewfinder corners
    half = [2, 4, 8, 5, 12, 9, 10]
    listen = [((c - 6.5) * 25, (r - (n - 1) / 2) * 20, 1.1) for c, n in enumerate(half + half[::-1]) for r in range(n)]
    X, levels = [-160, -62, 42, 156], [[0], [-74, 74], [-111, -37, 37, 111], [-130, -93, -56, -18, 18, 56, 93, 130]]
    decide = [(X[l], y, 1.7 if l < 3 else 1.35) for l in range(4) for y in levels[l]]
    for l in range(3):
        for j, y in enumerate(levels[l + 1]):
            y0 = levels[l][j // 2]
            for k in range(1, 7):
                u = k / 7
                e = u * u * (3 - 2 * u)
                decide.append((X[l] + (X[l + 1] - X[l]) * u, y0 + (y - y0) * e, .5))
    decide.append((-176, 0, .6))
    team, tag = [(0, 0, 1.2)] + [(24 * math.cos(tau * i / 15), 24 * math.sin(tau * i / 15), .75) for i in range(15)], [6] * 16
    for g in range(6):
        a = tau * g / 6
        gx, gy = 138 * math.cos(a), 116 * math.sin(a)
        team += [(gx, gy, 1.5)] + [(gx + 23 * math.cos(tau * i / 11), gy + 23 * math.sin(tau * i / 11), .75) for i in range(11)]
        team += [(gx * u, gy * u, .5) for u in (.38, .62)]
        tag += [g] * 14
    order = sorted(range(100), key=lambda i: (team[i][0], team[i][1]))
    tag, team = [tag[i] for i in order], [team[i] for i in order]
    by_x = lambda f: sorted(f, key=lambda p: (round(p[0], 1), p[1]))
    out = [by_x(see), by_x(listen), by_x(decide), team]
    assert all(len(f) == 100 for f in out), [len(f) for f in out]
    return out, tag


def hero(name, w, h, mobile):
    s = Svg(w, h, "Sai Adithya K. I build systems that see, listen, decide and work together.", 18)
    LOAD, T0, CYCLE = 1.9, 2.15, 14  # dots light up, then travel, then keep changing shape
    if mobile:
        cx, cy, k, x, y, size = w / 2, 412, .98, 28, 82, 52
    else:
        cx, cy, k, x, y, size = 628, 210, 1, 44, 156, 58
    # Grounds. Each new picture brings its own colour, opening from the centre of the dots.
    # The first colour appears again on top, so the loop can restart without a jump.
    reach = max(math.hypot(cx - a, cy - b) for a in (0, w) for b in (0, h)) + 4
    disc = lambda c, cls: f'<circle class="{cls}" cx="{cx}" cy="{cy}" r="{reach:.0f}" fill="{c}"/>'
    s.add(f'<rect width="{w}" height="{h}" fill="{NIGHT}"/>', disc(GROUNDS[0], "g g0"),
          *[disc(c, f"g g{i + 1}") for i, c in enumerate(GROUNDS[1:] + GROUNDS[:1])])
    s.css.append(f'.g{{transform-origin:{cx}px {cy}px;transform:scale(0)}}.g0{{transform:none;animation:g0 .95s {T0}s cubic-bezier(.65,0,.25,1) backwards}}@keyframes g0{{from{{transform:scale(0)}}}}')
    for i, at in enumerate((18, 43, 68, 93)):
        s.css.append(f'.g{i + 1}{{animation:g{i + 1} {CYCLE}s {T0 + 1.1:.2f}s infinite}}@keyframes g{i + 1}{{0%,{at}%{{transform:scale(0);animation-timing-function:cubic-bezier(.6,0,.3,1)}}{at + 6.9:.1f}%,100%{{transform:none}}}}')

    # words
    rise = lambda i: f'class="up" style="animation-delay:{T0 + .7 + i * .12:.2f}s"'
    s.add(f'<g {rise(0)}>', s.text(x - 2, y, "Sai Adithya K", size, "d"), '</g>')
    s.add(f'<g {rise(1)}>', s.text(x, y + 38, "AI and ML undergraduate, VIT Chennai", 18.5), '</g>')
    ry = y + (144 if not mobile else 134)
    s.defs.append(f'<clipPath id="roll"><rect x="0" y="{ry - 42}" width="{w}" height="58"/></clipPath>')
    s.add(f'<g {rise(2)}>', s.text(x, ry - 49, "I build systems that", 21, "r"), '<g clip-path="url(#roll)">')
    for i, l in enumerate(["see", "listen", "decide", "work together"]):
        s.add(f'<g class="w w{i}" style="animation-delay:{T0 + 1 + (i - 4) * CYCLE / 4 if i else T0 + 1:.2f}s">', s.text(x - 1, ry, l, 48, "d", GOLD), '</g>')
    s.add('</g></g>')
    s.css.append('.up{animation:up .7s cubic-bezier(.2,.8,.2,1) backwards}@keyframes up{from{transform:translateY(26px);opacity:0}}'
                 f'.w{{opacity:0;animation:w {CYCLE}s linear infinite}}.w0{{opacity:1}}'
                 '@keyframes w{0%,19.5%{transform:none;opacity:1;animation-timing-function:cubic-bezier(.6,0,.8,.4)}22%{transform:translateY(-60px);opacity:1}22.1%{transform:translateY(-60px);opacity:0}'
                 '96.9%{transform:translateY(60px);opacity:0}97%{transform:translateY(60px);opacity:1;animation-timing-function:cubic-bezier(.2,.7,.2,1)}100%{transform:none;opacity:1}}')

    # the counter under the loading grid
    n = 26
    ny = h / 2 + 132
    s.defs.append(f'<clipPath id="num"><rect x="0" y="{ny - 28}" width="{w}" height="36"/></clipPath>')
    s.add('<g class="cn" clip-path="url(#num)"><g class="cnt">', *[s.text(w / 2, ny + i * 40, str(round(100 * i / (n - 1))), 30, "d", WHITE, "middle") for i in range(n)], '</g></g>')
    s.css.append(f'.cnt{{transform:translateY({-40 * (n - 1)}px);animation:cnt {LOAD}s steps({n - 1},end) backwards}}@keyframes cnt{{from{{transform:none}}}}'
                 f'.cn{{opacity:0;animation:cn {T0 + .1}s}}@keyframes cn{{0%,92%{{opacity:1}}}}')

    # the dots
    figs, tag = figures()
    cols = [GOLD, PINK, MINT, RED, "#A9B8FF", GOLD, WHITE]
    for i in range(100):
        col, row = i // 10, i % 10
        v = "".join(f"--{n}:{f[i][0] * k:.0f}px,{f[i][1] * k:.0f}px;--{n}s:{f[i][2]};" for n, f in zip("abcd", figs))
        gx, gy = w / 2 - cx + (col - 4.5) * 19, h / 2 - cy - 22 + (row - 4.5) * 19
        d = (i * 37 % 100) / 100 * .35
        s.add(f'<g transform="translate({cx:.0f} {cy})"><g class="m" style="{v}--g:{gx:.1f}px,{gy:.1f}px;animation-delay:{T0 + 1 + d:.2f}s,{T0 + d * .6:.2f}s">'
              f'<circle r="5.6" fill="{cols[tag[i]]}" class="l" style="animation-delay:{(row * 10 + col) / 100 * LOAD:.2f}s"/></g></g>')
    P = lambda n: f'transform:translate(var(--{n})) scale(var(--{n}s))'
    s.css.append(f'.m{{{P("a")};animation:mv {CYCLE}s cubic-bezier(.65,0,.2,1) infinite,go .95s cubic-bezier(.6,0,.2,1) backwards}}'
                 f'@keyframes go{{from{{transform:translate(var(--g)) scale(1)}}}}'
                 f'@keyframes mv{{0%,18%,100%{{{P("a")}}}25%,43%{{{P("b")}}}50%,68%{{{P("c")}}}75%,93%{{{P("d")}}}}}'
                 '.l{animation:l .3s backwards}@keyframes l{from{opacity:.16}}')
    s.save(name)


def ribbon():
    s = Svg(830, 12, "Striped ribbon", 6)
    s.add(s.stripes(0, 0, 830, 12, 34, 7, None, 1, [RED, GOLD, PINK, GREEN, COBALT]))
    s.save("ribbon.svg")


# ---- project cards: each picture shows the problem that the project solves ----
def m_rail(s):
    s.add(f'<g stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"><path d="M-10 52H420"/><path d="M-10 104H168L250 52"/></g>',
          f'<g stroke="{INK}" stroke-width="2" opacity=".35">' + "".join(f'<path d="M{x} 44v16"/>' for x in range(8, 410, 20)) + "".join(f'<path d="M{x} 96v16"/>' for x in range(8, 170, 20)) + '</g>')
    car = lambda c: f'<rect width="26" height="17" rx="4" fill="{c}"/><rect x="5" y="4" width="6" height="6" fill="#fff"/><rect x="15" y="4" width="6" height="6" fill="#fff"/>'
    for i in range(3):
        s.add(f'<g transform="translate({-i * 29} 38)"><g class="a">{car(COBALT)}</g></g>')
    for i in range(3):
        s.add(f'<g transform="translate({96 - i * 29} 90)"><g class="b b{i}">{car(RED)}</g></g>')
    s.add(f'<path stroke="{INK}" stroke-width="4" d="M150 128V74"/><circle cx="150" cy="72" r="9" fill="{INK}"/><circle class="red" cx="150" cy="72" r="5.5" fill="{RED}"/><circle class="grn" cx="150" cy="72" r="5.5" fill="{MINT}"/>')
    s.css.append('.a{transform:translateX(330px);animation:a 7s linear infinite}@keyframes a{0%{transform:translateX(-40px)}45%,100%{transform:translateX(540px)}}'
                 '.red{animation:sig 7s step-end infinite}.grn{opacity:0;animation:sig2 7s step-end infinite}@keyframes sig{0%{opacity:1}44%{opacity:0}92%{opacity:1}}@keyframes sig2{0%{opacity:0}44%{opacity:1}92%{opacity:0}}'
                 '.b{transform-box:fill-box;transform-origin:center}')
    for i in range(3):  # wait, straight on to the ramp, climb, leave
        d, o = 58 + i * 29, i * 1.45
        T = lambda a, b, r=0: f'transform:translate({a}px,{b}px) rotate({r}deg)'
        s.css.append(f'.b{i}{{animation:b{i} 7s linear infinite}}@keyframes b{i}{{0%,46%{{{T(0, 0)}}}{50 + o:.2f}%{{{T(d, 0)}}}{51 + o:.2f}%{{{T(d + 8, -4, -32)}}}'
                     f'{56 + o:.2f}%{{{T(d + 80, -49, -32)}}}{57 + o:.2f}%{{{T(d + 90, -52)}}}{74 + o:.2f}%{{{T(d + 390, -52)}}}{74.05 + o:.2f}%,88%{{{T(-240, 0)}}}99%,100%{{{T(0, 0)}}}}}')


def m_block(s):
    s.add(f'<g stroke="{INK}" stroke-width="2.5" opacity=".55">' + "".join(f'<path d="M{x} 126L{x + 34} 14"/>' for x in (18, 48, 70, 150, 172, 262, 284, 306, 372)) + '</g>')
    for i, (y, w, col, bad, ok) in enumerate([(22, 52, COBALT, 58, 108), (58, 62, WHITE, 150, 199), (94, 40, RED, 262, 322)]):
        s.add(f'<rect x="{ok}" y="{y}" width="{w}" height="25" rx="4" fill="{col}" stroke="{INK}" stroke-width="2.5" class="k{i}"/>')
        s.css.append(f'.k{i}{{animation:k{i} 6s {i * .35}s cubic-bezier(.6,0,.2,1) infinite backwards}}@keyframes k{i}{{0%,18%,100%{{transform:translateX({bad - ok}px)}}32%,86%{{transform:none}}}}')


def m_crowd(s):
    s.add('<path fill="#1524A6" d="M0 128V112H150L236 34H410V128z"/>' + "".join(f'<path stroke="#fff" stroke-opacity=".5" stroke-width="2" d="M{152 + i * 12.3:.0f} {110 - i * 11.2:.0f}h12"/>' for i in range(7)))
    cols = [GOLD, PINK, WHITE, MINT]
    for i in range(44):
        a, r = i * 2.39996, 4.6 * math.sqrt(i)
        tx, ty = 172 + r * math.cos(a) * 1.15, 46 + r * math.sin(a)  # crush at the stairs
        px = 14 + (i % 22) * 18 + (i // 22) * 9                       # walk in two rows
        floor = 112 if px < 150 else 34 if px > 236 else 112 - (px - 150) * 78 / 86
        py = floor - 8 - (i // 22) * 12
        s.add(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="4.6" fill="{cols[i % 4]}" class="p" style="--x:{tx - px:.0f}px;--y:{ty - py:.0f}px;animation-delay:{(i % 11) * .06:.2f}s"/>')
    s.css.append('.p{animation:p 7s cubic-bezier(.6,0,.3,1) infinite backwards}@keyframes p{0%,72%,100%{transform:none}34%,46%{transform:translate(var(--x),var(--y))}}')


def m_flow(s):
    for i, h in enumerate([22, 30, 26, 38, 30, 24, 34, 28, 92, 40, 32, 26, 36, 28, 22, 30]):
        hot = i == 8
        s.add(f'<rect x="{29 + i * 22.5:.0f}" y="{118 - h}" width="14" height="{h}" rx="3" fill="{WHITE if hot else INK}" class="f{" hot" if hot else ""}" style="animation-delay:{0 if hot else -i * .37:.2f}s"/>')
    s.add(f'<circle cx="216" cy="28" r="20" fill="none" stroke="{WHITE}" stroke-width="4" class="ring"/><path stroke="{INK}" stroke-width="3" d="M20 119H390"/>')
    s.css.append('.f{transform-box:fill-box;transform-origin:bottom;animation:f 2.6s ease-in-out infinite alternate}@keyframes f{from{transform:scaleY(.55)}}'
                 '.f.hot{animation:hot 5s cubic-bezier(.3,1.3,.5,1) infinite}@keyframes hot{0%,20%,100%{transform:scaleY(.3)}38%,85%{transform:none}}'
                 '.ring{transform-box:fill-box;transform-origin:center;animation:ring 5s infinite}@keyframes ring{0%,36%{transform:scale(2);opacity:0}48%,82%{transform:none;opacity:1}92%,100%{opacity:0}}')


def m_hawk(s):
    man = lambda x, c, arms: f'<g transform="translate({x} 26)" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"><circle cy="8" r="6" fill="{c}" stroke-width="4"/><path d="M0 24V50L-10 78M0 50L10 78"/><path d="{arms}"/></g>'
    calm = "M-12 46L0 28L12 46"
    s.add(man(62, INK, calm), man(142, INK, calm), man(222, WHITE, "M-17 8L0 28L17 8"))
    s.add(f'<g class="box" fill="none" stroke="{GOLD}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"><path d="M190 32V18H204M240 18H254V32M254 98V112H240M204 112H190V98"/></g>')
    s.css.append('.box{animation:box 6s cubic-bezier(.7,0,.2,1) infinite}@keyframes box{0%,14%,100%{transform:translateX(-160px)}24%,38%{transform:translateX(-80px)}48%,90%{transform:none}}')
    for i, h in enumerate([18, 30, 24, 44, 70, 86, 62, 80, 46, 30, 22, 14]):
        s.add(f'<rect x="{284 + i * 9}" y="{65 - h / 2}" width="5" height="{h}" rx="2.5" fill="{INK}" class="v" style="animation-delay:{i * .07:.2f}s"/>')
    s.css.append('.v{transform-box:fill-box;transform-origin:center;animation:v 6s infinite backwards}@keyframes v{0%,46%,96%,100%{transform:scaleY(.14)}54%{transform:scaleY(1)}62%{transform:scaleY(.4)}70%{transform:scaleY(.95)}80%{transform:scaleY(.5)}}')


def m_resq(s):
    s.add('<g stroke="#fff" stroke-opacity=".16" stroke-width="9">' + "".join(f'<path d="M{x} 0V128"/>' for x in (60, 150, 250, 340)) + "".join(f'<path d="M0 {y}H410"/>' for y in (30, 100)) + '</g>')
    s.add(f'<path d="M60 100H250V30H340" fill="none" stroke="{GOLD}" stroke-width="5" stroke-dasharray="10 9" class="dash"/>',
          f'<circle cx="340" cy="30" r="9" fill="{RED}"/><circle cx="340" cy="30" r="22" fill="none" stroke="{RED}" stroke-width="4" class="sos"/>',
          f'<g transform="translate(340 30)"><g class="amb"><rect x="-17" y="-11" width="34" height="22" rx="5" fill="#fff"/><path stroke="{RED}" stroke-width="5" d="M0 -7V7M-7 0H7"/></g></g>')
    s.css.append('.amb{animation:amb 6s ease-in-out infinite}@keyframes amb{0%,8%,100%{transform:translate(-280px,70px);opacity:1}42%{transform:translate(-90px,70px)}58%{transform:translate(-90px,0)}74%,92%{transform:none;opacity:1}95%{transform:none;opacity:0}96%{transform:translate(-280px,70px);opacity:0}}'
                 '.dash{animation:dash 1s linear infinite}@keyframes dash{to{stroke-dashoffset:-19}}.sos{transform-box:fill-box;transform-origin:center;animation:sos 1.5s ease-out infinite}@keyframes sos{from{transform:scale(.4);opacity:1}to{transform:scale(1.5);opacity:0}}')


CARDS = [
    ("rail-copilot", "Rail co-pilot", GOLD, INK, m_rail, "When two trains want the same track, an agent decides who goes first.", "3.5% less delay than the usual rule, simulated on 4,337 real train services", "Reinforcement learning, graph neural network"),
    ("blockwise", "Blockwise", PINK, INK, m_block, "Plans railway track repairs around the trains, and says how likely the plan is to hold.", "Failed weeks cut to 8.5% from 69.5%, simulated", "Python, OR-Tools, FastAPI"),
    ("station-twin", "Station Twin", COBALT, WHITE, m_crowd, "A digital twin that sees a dangerous station crowd coming up to 15 minutes early.", "Acting on its forecast cut dangerous crowding by 32% in simulation", "Simulation, graph neural network, computer vision"),
    ("ifi", "Institutional Flow Intelligence", GREEN, INK, m_flow, "Watches the markets for signs of large institutional buying and selling.", "Six agents, seven detectors, 194 passing tests", "FastAPI, React, TimescaleDB, Redis Streams, Ollama"),
    ("hawkeye", "Hawkeye", RED, INK, m_hawk, "Surveillance that watches, listens and explains each alert. Co-developed.", "Vision, sound and motion fused in one score", "YOLOv8, YAMNet, OpenCV, FastAPI"),
    ("resqnet", "ResQNet", INK, WHITE, m_resq, "Turns an emergency call into a prioritised, mapped dispatch. Built with a team.", "Multilingual calls, live map, hospital beds", "Vue, Node.js, PostgreSQL, Socket.IO, MapLibre"),
]


def deck():
    """Six cards held in one spot. They fan out one by one, then each lifts in turn, as if pointed at."""
    W, H, CW, CH, R, CYCLE = 830, 336, 132, 196, 500, 13
    px, top = W / 2, 26
    py = top + CH / 2 + R
    s = Svg(W, H, "Six projects: " + ", ".join(c[1] for c in CARDS), 0)
    s.defs.append(f'<clipPath id="card"><rect width="{CW}" height="{CH}" rx="12"/></clipPath>')
    s.css.append(f'.d{{transform-origin:{px}px {py}px;transform:rotate(var(--r));animation:d {CYCLE}s infinite backwards}}'
                 '@keyframes d{0%,5%,100%{transform:rotate(0deg);animation-timing-function:cubic-bezier(.25,1.25,.4,1)}14%,86%{transform:rotate(var(--r));animation-timing-function:cubic-bezier(.6,0,.3,1)}92%{transform:rotate(0deg)}}'
                 f'.u{{animation:u {CYCLE}s infinite backwards}}@keyframes u{{0%,24%,34%,100%{{transform:none;animation-timing-function:cubic-bezier(.3,0,.2,1)}}27%,31%{{transform:translateY(-20px);animation-timing-function:cubic-bezier(.4,0,.4,1)}}}}')
    for i, (f, name, bg, fg, art, *_) in enumerate(CARDS):
        s.add(f'<g class="d" style="--r:{(i - 2.5) * 13.2:.1f}deg;animation-delay:{i * .17:.2f}s"><g class="u" style="animation-delay:{i * 1.15:.2f}s">'
              f'<g transform="translate({px - CW / 2} {top})"><rect x="-2" y="-2" width="{CW + 4}" height="{CH + 4}" rx="14" fill="{WHITE}"/><g clip-path="url(#card)"><rect width="{CW}" height="{CH}" fill="{bg}"/>'
              f'<g transform="translate({-[70, 40, 62, 92, 126, 126][i] * .52:.1f} 14) scale(.52)">')
        art(s)
        s.add('</g>')
        s.para(12, 108, name, 12.8 if len(name) > 20 else 16.5, 17 if len(name) > 20 else 21, 100, "d", fg)
        s.add(s.text(12, CH - 14, ["Rail traffic", "Track repair", "Crowd safety", "Market signals", "Surveillance", "Emergencies"][i], 12.5, "b", fg), '</g></g></g></g>')
    s.save("deck.svg")


def cards():
    for f, name, bg, fg, art, what, fact, tech in CARDS:
        s = Svg(410, 312, f"{name}. {what} {fact}. {tech}.")
        s.add(f'<rect width="410" height="312" fill="{bg}"/>')
        s.gap = 4
        art(s)
        s.add(s.text(24, 170, name, 23 if len(name) > 20 else 30, "d", fg))
        y = s.para(24, 197, what, 15.5, 21, 362, "r", fg)
        s.para(24, y + 28, fact, 15.5, 20, 362, "b", GOLD if fg == WHITE else fg)
        s.add(s.text(24, 294, tech, 13.5, "r", fg))
        s.save(f"card-{f}.svg")


def tiles():
    data = [("languages", "Languages", RED, "Python, Java, C, C++, JavaScript, TypeScript, SQL"),
            ("ml", "Machine learning", GOLD, "PyTorch, TensorFlow, Keras, Scikit-learn, YOLOv8, OpenCV, NumPy, Pandas"),
            ("agents", "LLMs and agents", PINK, "CrewAI, LangChain, Ollama, Gemini API, Hugging Face, Multi-agent systems"),
            ("backend", "Backend and web", MINT, "FastAPI, PostgreSQL, TimescaleDB, MySQL, Redis, React, Tailwind CSS, Docker, AWS, Linux")]
    for i, (f, head, c, items) in enumerate(data):
        s = Svg(410, 176, f"{head}: {items}")
        s.gap = 4
        s.add(f'<rect width="410" height="176" fill="{INK}"/>', s.stripes(0, 0, 14, 176, 16, 3 + i * .5, None, .2, [c, WHITE]))
        s.add(s.text(38, 44, head, 25, "d", c))
        # every skill starts at one spot under the heading and spreads to its own place
        x, y = 38, 62
        for j, item in enumerate(items.split(", ")):
            wd = s.width(item, 15, "r") + 20
            if x + wd > 394:
                x, y = 38, y + 34
            s.add(f'<g class="c" style="--o:{38 - x:.0f}px,{62 - y}px;animation-delay:{i * .25 + j * .13:.2f}s"><rect x="{x:.1f}" y="{y}" width="{wd:.1f}" height="28" rx="8" fill="{COBALT}"/>',
                  s.text(x + 10, y + 19, item, 15), '</g>')
            x += wd + 7
        s.css.append('.c{animation:c 12s infinite backwards}@keyframes c{0%,1%{transform:translate(var(--o)) scale(.8);opacity:0;animation-timing-function:cubic-bezier(.2,1.2,.4,1)}7%,92%{transform:none;opacity:1;animation-timing-function:cubic-bezier(.6,0,.4,1)}96%,100%{transform:translate(var(--o)) scale(.8);opacity:0}}')
        s.save(f"skill-{f}.svg")
    for f, label, bg, fg in (("email", "Email me", GOLD, INK), ("linkedin", "LinkedIn", COBALT, WHITE)):
        s = Svg(172, 50, label, 25)
        s.add(f'<rect width="172" height="50" fill="{bg}"/>', s.text(86, 32, label, 19, "b", fg, "middle"),
              '<path class="sh" fill="#fff" fill-opacity=".34" d="M-60 50l20 -50h24l-20 50z"/>')
        s.css.append('.sh{animation:sh 5.6s ease-in-out infinite}@keyframes sh{0%,60%{transform:none}100%{transform:translateX(250px)}}')
        s.save(f"btn-{f}.svg")


# ---- live panels ----
def live(days, total, repos, unit, today):
    s = Svg(410, 214, f"{total} {unit}")
    s.add(f'<rect width="410" height="214" fill="{COBALT}"/>', s.text(24, 46, f"{total:,}", 32, "d", GOLD),
          s.text(34 + s.width(f"{total:,}", 32, "d"), 45, unit, 15.5))
    top = sorted(v for v in days.values() if v)
    level = lambda v: 0 if not v else 1 + sum(v > top[int(len(top) * p)] for p in (.35, .7))
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 25 * 7)
    for wk in range(26):
        s.add(f'<g class="t" style="animation-delay:{wk * .09:.2f}s">')
        for d in range(7):
            day = start + dt.timedelta(days=wk * 7 + d)
            if day > today:
                continue
            z = [3, 8, 10.5, 13][level(days.get(day.isoformat(), 0))]
            x, y = 31 + wk * 13.95, 79 + d * 18.5
            s.add(f'<rect x="{x - z / 2:.1f}" y="{y - z / 2:.1f}" width="{z}" height="{z}" rx="1.5" fill="{SILK[wk % 5] if z > 3 else "#7F8CF5"}"/>')
        s.add('</g>')
    s.css.append('.t{animation:t 4.6s ease-in-out infinite backwards}@keyframes t{0%,24%,100%{transform:none}10%{transform:translateY(-6px)}}')
    s.save("live-activity.svg")
    s = Svg(410, 214, "Latest work: " + ", ".join(r[0] for r in repos[:3]))
    s.add(f'<rect width="410" height="214" fill="{GOLD}"/>', s.text(24, 46, "Latest work", 30, "d", INK))
    for i, (n, when) in enumerate(repos[:3]):
        while s.width(n, 19, "b") > 270:
            n = n[:-1]
        y, d = 90 + i * 36, dt.date.fromisoformat(when[:10])
        s.add(f'<circle cx="31" cy="{y - 6}" r="6" fill="{[RED, COBALT, INK][i]}" class="o" style="animation-delay:{i * .4}s"/>',
              s.text(50, y, n, 19, "b", INK), s.text(386, y, f"{d.day} {d:%b}", 16, "r", INK, "end"))
    s.css.append('.o{transform-box:fill-box;transform-origin:center;animation:o 2.4s ease-in-out infinite}@keyframes o{50%{transform:scale(1.5)}}')
    s.add(s.text(24, 197, f"Updated {today.day} {today:%b %Y}", 13.5, "r", INK))
    s.save("live-latest.svg")


def fetch():
    def call(url, data=None):
        r = urllib.request.Request("https://api.github.com/" + url, json.dumps(data).encode() if data else None,
                                   {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "readme-live-panels"})
        with urllib.request.urlopen(r, timeout=30) as f:
            return json.load(f)
    india = dt.timezone(dt.timedelta(hours=5, minutes=30))
    today = dt.datetime.now(india).date()
    res = call("graphql", {"query": '{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}' % USER})
    if res.get("errors"):
        raise SystemExit(res["errors"])
    cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    repos = [(r["name"], dt.datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")).astimezone(india).date().isoformat())
             for r in call(f"users/{USER}/repos?sort=pushed&per_page=30") if not r["fork"] and r["size"] and r["name"] != USER]
    live(days, cal["totalContributions"], repos, "contributions in the past year", today)


def buttons():
    for f, c in DOTS.items():
        s = Svg(64, 64, f"Add a {f} dot", 0)
        s.add(f'<circle class="b" cx="32" cy="32" r="21" fill="{c}"/>')
        s.css.append(f'.b{{transform-origin:32px 32px;animation:b 2.4s {list(DOTS).index(f) * .2:.1f}s ease-in-out infinite}}@keyframes b{{50%{{transform:scale(1.2)}}}}')
        s.save(f"dot-{f}.svg")


# ---- the bloom: 100 dots of mine, then one petal for each visitor. No background at all. ----
DOTS = {"gold": GOLD, "red": RED, "pink": PINK, "green": GREEN, "blue": "#5B6CFF"}  # each one shows on GitHub's light and dark pages
HEART = [(255, 183, 27), (255, 74, 46), (255, 111, 168), (91, 108, 255)]  # gold centre to blue edge


def wall():
    people = json.loads((ROOT / "scripts/dots.json").read_text(encoding="utf-8"))
    W, H, CYCLE = 830, 430, 18
    total = 100 + len(people)
    s = Svg(W, H, f"A flower of {total} dots. 100 are mine and {len(people)} were added by visitors.", 0)
    step = min(17, 196 / math.sqrt(total + 1.5))
    s.add(f'<g transform="translate({W / 2} {H / 2})"><g class="turn">')
    for i in range(total + 1):
        a, r = i * 2.399963, step * math.sqrt(i + .5)
        at = f"--o:{r * math.cos(a):.1f}px,{r * math.sin(a):.1f}px;animation-delay:{i / total * 2.6:.2f}s"
        if i == total:
            s.add(f'<g class="o" style="{at}"><circle class="next" r="{step * .5:.1f}" fill="none" stroke="{RED}" stroke-width="3"/></g>')
            continue
        if i < 100:
            u = i / 99 * (len(HEART) - 1)
            k = min(int(u), len(HEART) - 2)
            c = "#%02X%02X%02X" % tuple(round(p + (q - p) * (u - k)) for p, q in zip(HEART[k], HEART[k + 1]))
            size = step * (.3 + .12 * i / 99)
        else:
            c, size = DOTS[people[i - 100]["c"]], step * .47
        s.add(f'<g class="o" style="{at}"><circle class="p" r="{size:.1f}" fill="{c}" style="animation-delay:{4 + r / 196 * 1.5:.2f}s"/></g>')
    s.add('</g></g>')
    s.css.append('.turn{animation:turn 90s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}'
                 f'.o{{transform:translate(var(--o));animation:o {CYCLE}s infinite backwards}}'
                 '@keyframes o{0%,100%{transform:rotate(-150deg) translate(0px,0px) scale(0);animation-timing-function:cubic-bezier(.15,.8,.3,1)}9%,84%{transform:rotate(0deg) translate(var(--o)) scale(1);animation-timing-function:cubic-bezier(.7,0,.6,.4)}91%{transform:rotate(110deg) translate(0px,0px) scale(0)}}'
                 '.p{animation:p 4s ease-in-out infinite}@keyframes p{0%,44%,100%{transform:none}18%{transform:scale(1.5)}}'
                 '.next{animation:next 1.5s ease-in-out infinite}@keyframes next{50%{transform:scale(1.55);opacity:.4}}')
    s.save("wall.svg")
    # the line under the flower is ordinary README text, so it is always sharp and readable
    n = len(people)
    line = "No visitor petals yet. Yours can be the first." if not n else f'{n} visitor petal{"s" if n > 1 else ""} so far. Latest: <a href="https://github.com/{people[-1]["u"]}">{people[-1]["u"]}</a>'
    page = ROOT / "README.md"
    text = page.read_text(encoding="utf-8")
    head, rest = text.split("<!--petals-->", 1)
    page.write_text(head + "<!--petals-->" + line + "<!--/petals-->" + rest.split("<!--/petals-->", 1)[1], encoding="utf-8")


def add_dot():
    """Runs when someone opens a 'dot: colour' issue. One dot per person; a second visit changes its colour."""
    issue = json.loads(pathlib.Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))["issue"]
    colour, user = issue["title"].removeprefix("dot:").strip().lower(), issue["user"]["login"]
    if colour not in DOTS:
        raise SystemExit("Unknown colour, so nothing was added")
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", user):
        raise SystemExit("Unexpected user name, so nothing was added")
    path = ROOT / "scripts/dots.json"
    people = json.loads(path.read_text(encoding="utf-8"))
    old = next((p for p in people if p["u"] == user), None)
    if old:
        old["c"] = colour
    else:
        people.append({"u": user, "c": colour})
    path.write_text(json.dumps(people, indent=0) + "\n", encoding="utf-8")
    wall()


# ---- achievements, second version: four panels that open one by one ----
def a_hack(s):  # fifteen entries, four of them win
    win = [2, 5, 9, 13]
    for i in range(15):
        x, y = 24 + i % 5 * 84, 22 + i // 5 * 62
        s.add(f'<rect x="{x}" y="{y}" width="66" height="44" rx="6" fill="#C8301A"/><path stroke="#C8301A" stroke-width="5" stroke-linecap="round" d="M{x - 3} {y + 50}h72"/>')
        if i in win:
            d = f'style="animation-delay:{win.index(i) * .35:.2f}s"'
            s.add(f'<g class="hw" {d}><rect x="{x}" y="{y}" width="66" height="44" rx="6" fill="{GOLD}"/><path stroke="{GOLD}" stroke-width="5" stroke-linecap="round" d="M{x - 3} {y + 50}h72"/>'
                  f'<g transform="translate({x + 33} {y + 20})" fill="{INK}"><path d="M-9 -11H9V-4A9 9 0 0 1 -9 -4zM-2 4h4v7h-4zM-8 11H8v4H-8z"/><path d="M-9 -8h-5a6 6 0 0 0 7 8M9 -8h5a6 6 0 0 1 -7 8" fill="none" stroke="{INK}" stroke-width="2.5"/></g></g>')
    s.css.append('.hw{transform-box:fill-box;transform-origin:center;animation:hw 16s cubic-bezier(.3,1.5,.5,1) infinite backwards}@keyframes hw{0%,3%{transform:scale(0)}6%,97%{transform:none}100%{transform:scale(0)}}')


def a_dark(s):  # code that only a torch can show
    rows = [(0, [(70, PINK), (110, WHITE)]), (1, [(54, MINT), (90, GOLD), (40, WHITE)]), (2, [(120, WHITE), (60, RED)]), (2, [(48, GOLD), (84, MINT), (70, WHITE)]),
            (1, [(38, PINK), (130, WHITE)]), (1, [(96, MINT), (52, GOLD)]), (0, [(44, PINK)])]
    def code(lit):
        out = ""
        for r, (ind, parts) in enumerate(rows):
            x = 26 + ind * 30
            for w, c in parts:
                out += f'<rect x="{x}" y="{24 + r * 26}" width="{w}" height="12" rx="6" fill="{c if lit else "#20256B"}"/>'
                x += w + 10
        return out
    n = len(s.defs)
    s.defs.append(f'<clipPath id="c{n}"><circle class="to" r="62"/></clipPath>')
    s.add(code(False), '<circle class="to" r="62" fill="#2C3390"/>', f'<g clip-path="url(#c{n})">{code(True)}</g>', f'<circle class="to" r="62" fill="none" stroke="{GOLD}" stroke-width="4"/>')
    s.css.append('.to{transform:translate(84px,80px);animation:to 8s cubic-bezier(.5,0,.4,1) infinite}@keyframes to{0%,100%{transform:translate(70px,80px)}22%{transform:translate(230px,66px)}45%{transform:translate(330px,120px)}70%{transform:translate(170px,150px)}}')


def a_peak(s):  # three summits, and a flag on the third
    s.add(f'<path d="M150 206L262 28L390 206z" fill="#E08A00"/><path d="M262 28l-24 38l16 10l12-8l14 12l12-10z" fill="#fff"/>'
          f'<path d="M286 206L380 72L480 206z" fill="#C96F00"/><path d="M380 72l-20 29l13 8l11-7l14 9l5-6z" fill="#fff"/>'
          f'<path d="M-20 206L84 104L196 206z" fill="{INK}"/><path stroke="{INK}" stroke-width="5" stroke-linecap="round" d="M84 106V34"/>',
          f'<g class="fl"><path class="fw" fill="{RED}" d="M86 34C100 26 112 42 130 34V64C112 72 100 56 86 64z"/></g>')
    s.css.append('.fl{animation:fl 16s cubic-bezier(.3,1.2,.4,1) infinite}@keyframes fl{0%,50%{transform:translateY(44px)}58%,96%{transform:none}100%{transform:translateY(44px)}}'
                 '.fw{transform-origin:86px 49px;animation:fw 1.1s ease-in-out infinite alternate}@keyframes fw{from{transform:skewY(-7deg)}to{transform:skewY(7deg) scaleX(.93)}}')


def a_gates(s):  # many start, fewer pass each gate
    for x, label in ((164, "Mains"), (318, "Advanced")):
        s.add(f'<path d="M{x} 44V86M{x} 126V188" stroke="#fff" stroke-width="7" stroke-linecap="round"/>', s.text(x, 28, label, 15, "b", WHITE, "middle"))
    for i in range(30):
        stop = 146 if i % 5 not in (0, 3) else 300 if i % 5 == 0 else 330
        y0 = 48 + i * 47 % 136
        you = i == 13
        y1 = 106 + (0 if you else (i * 7 % 24) - 12)
        kind = "ge" if stop == 330 else "gb" if stop == 300 else "ga"
        s.add(f'<circle class="{kind}" r="{9 if you else 5}" fill="{GOLD if you else "#AEB8FF"}" style="--y:{y0}px;--z:{y1}px;animation-delay:{-i * .2:.1f}s"/>')
    P = lambda x, v: f'transform:translate({x}px,var(--{v}))'
    s.css.append(f'.ga,.gb,.ge{{{P(60, "y")};animation:ga 6s linear infinite}}.gb{{animation-name:gb}}.ge{{animation-name:ge}}'
                 f'@keyframes ga{{0%{{{P(12, "y")};opacity:0}}4%{{opacity:1}}40%{{{P(146, "y")};opacity:1}}52%,100%{{{P(146, "y")};opacity:0}}}}'
                 f'@keyframes gb{{0%{{{P(12, "y")};opacity:0}}4%{{opacity:1}}26%{{{P(118, "y")}}}36%{{{P(164, "z")}}}44%{{{P(200, "y")}}}66%{{{P(300, "y")};opacity:1}}76%,100%{{{P(300, "y")};opacity:0}}}}'
                 f'@keyframes ge{{0%{{{P(12, "y")};opacity:0}}4%{{opacity:1}}26%{{{P(118, "y")}}}36%{{{P(164, "z")}}}50%{{{P(230, "z")}}}68%{{{P(318, "z")}}}100%{{{P(486, "z")};opacity:1}}}}')


PANELS = [("4×", "Hackathon winner", "Four wins from more than 15 entered", RED, INK, a_hack), ("1st", "Code in the Dark", "Competitive programming", INK, WHITE, a_dark),
          ("3rd", "Code and Conquer", "Competitive programming", GOLD, INK, a_peak), ("JEE", "Advanced, rank 21,879", "Qualified Mains and Advanced", COBALT, WHITE, a_gates)]


# ---- live demo buttons: a dot stretches into a button, one after another ----
def live_buttons():
    train = lambda c: "".join(f'<rect x="{x}" y="-9" width="15" height="9" rx="2.5" fill="{c}"/>' for x in (-34, -17, 0))
    icons = {
        "rail-copilot": ("Rail co-pilot", GOLD, INK, train(RED)),
        "blockwise": ("Blockwise", PINK, INK, "".join(f'<rect x="{x}" y="-9" width="{w}" height="9" rx="2" fill="{c}"/>' for x, w, c in ((-40, 13, COBALT), (-20, 20, WHITE), (7, 11, RED)))),
        "station-twin": ("Station Twin", COBALT, WHITE, "".join(f'<circle cx="{x}" cy="-5" r="3.6" fill="{c}"/>' for x, c in ((-36, GOLD), (-25, PINK), (-14, WHITE), (-3, MINT), (8, GOLD)))),
        "resqnet": ("ResQNet", RED, INK, f'<rect x="-14" y="-14" width="25" height="14" rx="3.5" fill="{WHITE}"/><path stroke="{RED}" stroke-width="3" d="M-1.5 -11.5v9M-6 -7h9"/>'),
    }
    for i, (f, (name, bg, fg, icon)) in enumerate(icons.items()):
        W, H, R = 202, 64, 32
        s = Svg(W, H, f"Open {name} live", 0)
        s.gap = 8
        s.defs.append(f'<clipPath id="in"><rect x="24" y="0" width="{W - 48}" height="{H}"/></clipPath>')
        d = f'style="animation-delay:{i * .3:.1f}s"'
        s.add(f'<g fill="{bg}"><circle cx="{R}" cy="{R}" r="{R}"/><rect class="mid" {d} x="{R}" width="{W - 2 * R}" height="{H}"/><circle class="end" {d} cx="{W - R}" cy="{R}" r="{R}"/></g>',
              f'<circle class="ping" cx="{R}" cy="25" r="6" fill="none" stroke="{fg}" stroke-width="2"/><circle cx="{R}" cy="25" r="5" fill="{fg}"/>',
              f'<g class="in" {d}>', s.text(50, 31, name, 19, "b", fg),
              f'<path stroke="{fg}" stroke-opacity=".45" stroke-width="2" stroke-linecap="round" d="M30 52H{W - 30}"/><g clip-path="url(#in)"><g transform="translate(0 51)"><g class="go">{icon}</g></g></g></g>')
        ease = "animation-timing-function:cubic-bezier(.2,1.15,.35,1)"
        back = "animation-timing-function:cubic-bezier(.6,0,.4,1)"
        s.css.append(f'.mid{{transform-origin:{R}px 0;animation:mid 14s infinite backwards}}.end{{animation:end 14s infinite backwards}}.in{{animation:in 14s infinite backwards}}'
                     f'@keyframes mid{{0%,2%{{transform:scaleX(0);{ease}}}8%,93%{{transform:none;{back}}}97%,100%{{transform:scaleX(0)}}}}'
                     f'@keyframes end{{0%,2%{{transform:translateX({2 * R - W}px);{ease}}}8%,93%{{transform:none;{back}}}97%,100%{{transform:translateX({2 * R - W}px)}}}}'
                     '@keyframes in{0%,5%{opacity:0;transform:translateX(-14px)}9%,91%{opacity:1;transform:none}94%,100%{opacity:0;transform:translateX(-14px)}}'
                     '.ping{transform-box:fill-box;transform-origin:center;animation:ping 1.8s ease-out infinite}@keyframes ping{from{transform:scale(.8);opacity:1}to{transform:scale(2.5);opacity:0}}'
                     f'.go{{transform:translateX(110px);animation:go 4.5s {i * .5:.1f}s linear infinite}}@keyframes go{{from{{transform:translateX(0)}}to{{transform:translateX({W + 28}px)}}}}')
        s.save(f"live-{f}.svg")


def achievements(name, mobile):
    """Every panel is a full sheet. Sliding one sheet over the next opens and closes them, so nothing is resized."""
    small, full = (66, 296) if mobile else (120, 470)
    W, H = (410, full + 3 * small) if mobile else (full + 3 * small, 310)
    s = Svg(W, H, "Achievements: 4 times hackathon winner, 1st in Code in the Dark, 3rd in Code and Conquer, JEE Advanced rank 21,879.", 18)
    axis = "Y" if mobile else "X"
    s.defs.append(f'<clipPath id="sheet"><rect width="{W}" height="{H}" rx="18"/></clipPath>')
    for i, (big, what, note, bg, fg, art) in enumerate(PANELS):
        closed, opened = i * small + full - small, i * small
        if i:
            a = i * 25
            s.css.append(f'.p{i}{{transform:translate{axis}({closed}px);animation:p{i} 16s cubic-bezier(.65,0,.2,1) infinite}}@keyframes p{i}{{0%,{a - 4}%{{transform:translate{axis}({closed}px)}}{a}%,{95 + (3 - i)}%{{transform:translate{axis}({opened}px)}}{97 + (3 - i)}%,100%{{transform:translate{axis}({closed}px)}}}}')
        s.add(f'<g class="p{i}"><rect width="{W}" height="{H}" rx="18" fill="{bg}"/>')
        if mobile:
            s.add('<g transform="translate(0 76) scale(.9)">'); art(s); s.add('</g>')
            s.add(s.text(20, 46, big, 36, "d", fg), s.text(108, 32, what, 19, "b", fg), s.text(108, 53, note, 14.5, "r", fg))
        else:
            art(s)
            s.add(s.text(22, 276, big, 44, "d", fg), s.text(136, 257, what, 21, "b", fg), s.text(136, 281, note, 16, "r", fg))
        # a strip of light crosses each panel just after it opens
        a, lean = i * 25 + 1, H * .4
        s.add(f'<g clip-path="url(#sheet)"><path class="sh{i}" fill="#fff" fill-opacity=".34" d="M{-lean - 70:.0f} {H}l{lean:.0f} {-H}h56l{-lean:.0f} {H}z"/></g></g>')
        s.css.append(f'.sh{i}{{animation:sh{i} 16s ease-in-out infinite}}@keyframes sh{i}{{0%,{a}%{{transform:none}}{a + 8}%,100%{{transform:translateX({W + lean + 90:.0f}px)}}}}')
    s.save(name)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if "--live" in sys.argv:
        fetch()
    elif "--dot" in sys.argv:
        add_dot()
    else:
        hero("hero.svg", 830, 420, False)
        hero("hero-mobile.svg", 410, 560, True)
        ribbon()
        deck()
        cards()
        tiles()
        achievements("achievements.svg", False)
        achievements("achievements-mobile.svg", True)
        buttons()
        live_buttons()
        wall()
