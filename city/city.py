"""Draws the last year of GitHub contributions as a neon city.

Each tower is a day and each lit floor is one contribution. Uses only the
standard library. Run daily by .github/workflows/city.yml.

usage: GITHUB_TOKEN=... python city/city.py LOGIN OUTPUT.svg
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / 'glyphs.json').read_text(encoding='utf-8'))
NIGHT, INK, SOFT = '#070b18', '#eef6ff', '#8fa9c0'
CYAN, PINK, AMBER, RED = '#3fe3ea', '#ff3d94', '#ffb545', '#ff5340'


def f(v):
    s = '%.2f' % v
    return s.rstrip('0').rstrip('.')


def mix(c, to, k):
    a, b = ([int(q[i:i + 2], 16) for i in (1, 3, 5)] for q in (c, to))
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def width(s, size, face, track=0):
    return sum(G[face][c][0] + track for c in s) * size / 1000


def glyphs(s, face, track=0):
    o, pen = '', 0
    for c in s:
        if G[face][c][1]:
            o += f'<path d="{G[face][c][1]}" transform="translate({pen})"/>'
        pen += G[face][c][0] + track
    return o


def text(s, x, y, size, fill, face='reg', anchor='start', tf=''):
    x -= {'start': 0, 'middle': .5, 'end': 1}[anchor] * width(s, size, face)
    return f'<g fill="{fill}" transform="{tf} translate({f(x)} {f(y)}) scale({size / 1000:.4f})">{glyphs(s, face)}</g>'


def rect(x, y, w, h, fill, extra=''):
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" {extra}/>'


def boxes(rs):
    return ''.join(f'M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z' for x, y, w, h in rs)


def fill(rs, col, op=1):
    return f'<path d="{boxes(rs)}" fill="{col}" opacity="{op}"/>' if rs else ''


BASE = ('<filter id="g1" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="5"/></filter>'
        '<filter id="g2" x="-30%" y="-90%" width="160%" height="280%"><feGaussianBlur stdDeviation="16"/></filter>'
        '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="34"/></filter>')


def svg(W, H, title, body, css, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>{title}</title>'
            f'<style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{BASE}{defs}<clipPath id="frame"><rect width="{W}" height="{H}" rx="6"/></clipPath></defs>'
            f'<g clip-path="url(#frame)">{body}</g></svg>\n')


def rain(W, H, n, seed, op):
    r, d = random.Random(seed), ''
    for _ in range(n):
        x, y, l = r.uniform(-40, W + 60), r.uniform(0, H), r.uniform(9, 24)
        for yy in (y, y - H):
            d += f'M{f(x)} {f(yy)}l{f(-l * .16)} {f(l)}'
    return f'<path class="rain" d="{d}" stroke="#bfe9ff" stroke-width=".9" opacity="{op}" fill="none"/>'


def rain_css(H, s):
    return f'.rain{{animation:rain {s}s linear infinite}}@keyframes rain{{from{{transform:translate({f(H * .16)}px,0)}}to{{transform:translate(0,{H}px)}}}}'


BLINK = '.blink{animation:blink 2.4s steps(2,jump-none) infinite}@keyframes blink{to{opacity:.15}}'


class Iso:
    """Oblique projection: u runs along weeks, v along weekdays, height is straight up."""

    def __init__(s, u, v, o, gap=.16):
        s.u, s.v, s.o, s.gap = u, v, o, gap

    def p(s, w, d, h=0):
        return s.o[0] + w * s.u[0] + d * s.v[0], s.o[1] + w * s.u[1] + d * s.v[1] - h

    def poly(s, *pts):
        return 'M' + 'L'.join('%s %s' % tuple(map(f, s.p(*q))) for q in pts) + 'Z'

    def quad(s, w, d, h=0):
        e = 1 - s.gap
        return s.poly((w, d, h), (w + e, d, h), (w + e, d + e, h), (w, d + e, h))


def stats(days):
    n = [x['count'] for x in days]
    best = run = cur = 0
    for v in n:
        run = run + 1 if v else 0
        best = max(best, run)
    for v in reversed(n[:-1] if n[-1] == 0 else n):
        if not v:
            break
        cur += 1
    pk = max(days, key=lambda x: x['count'])
    return dict(total=sum(n), best=best, cur=cur, peak=pk['count'], day=dt.date.fromisoformat(pk['date']))


LV = ['#2a8f9f', CYAN, PINK, AMBER]


def city(days):
    W, H, s = 1000, 640, stats(days)
    iso = Iso((15.4, 5.5), (-13, 8.5), (140, 172))
    P = iso.poly
    off = (dt.date.fromisoformat(days[0]['date']).weekday() + 1) % 7
    cells = [((i + off) // 7, (i + off) % 7, x) for i, x in enumerate(days)]
    last = cells[-1][0] + 1
    step, pod, e = min(8.4, 104 / max(s['peak'], 1)), 6, 1 - iso.gap
    defs = '<linearGradient id="sky" x1="0" y1="0" x2=".5" y2="1"><stop stop-color="#141a3c"/><stop offset=".5" stop-color="#0b1026"/><stop offset="1" stop-color="#070a16"/></linearGradient>'
    b = rect(0, 0, W, H, 'url(#sky)')
    b += f'<g filter="url(#soft)"><ellipse cx="200" cy="200" rx="200" ry="60" fill="{PINK}" opacity=".2"/><ellipse cx="560" cy="330" rx="330" ry="70" fill="{CYAN}" opacity=".16"/><ellipse cx="820" cy="480" rx="170" ry="60" fill="{AMBER}" opacity=".15"/></g>'
    R = last + .5
    b += f'<path d="{P((-.6, -.6), (R, -.6), (R, 7.5), (-.6, 7.5))}" fill="#0a1022"/><path d="{P((-.6, 7.5), (R, 7.5), (R, 7.5, -12), (-.6, 7.5, -12))}" fill="#060914"/><path d="{P((R, -.6), (R, 7.5), (R, 7.5, -12), (R, -.6, -12))}" fill="#04060e"/>'
    b += f'<path d="{"".join(iso.quad(w, d) for w, d, x in cells)}" fill="#17223f"/>'
    glow = ''
    for w, d, x in cells:
        if x['level'] >= 2:
            px, py = iso.p(w + .4, d + .6)
            glow += f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="20" ry="8" fill="{LV[x["level"] - 1]}"/>'
    b += f'<g filter="url(#g1)" opacity=".34">{glow}</g>'
    # one tower per active day, one lit floor per contribution
    for w, d, x in cells:
        n = x['count']
        if not n:
            continue
        lv = max(x['level'], 1) - 1
        c, h, delay = LV[lv], pod + n * step, f'animation-delay:{f(w * .024 + d * .03)}s'
        faces = ((iso.u, iso.p(w, d + e), mix(c, NIGHT, .78), 0, 3), ((-iso.v[0], -iso.v[1]), iso.p(w + e, d + e), mix(c, NIGHT, .88), .38, 2))
        for (ux, uy), (ox, oy), wall, dim, k in faces:
            lit = boxes([((i + .22) / k, -pod - (j + 1) * step + step * .28, .6 / k, step * .5) for j in range(n) for i in range(k)])
            b += f'<g transform="matrix({f(ux * e)} {f(uy * e)} 0 1 {f(ox)} {f(oy)})"><g class="s" style="{delay}"><rect y="{f(-h)}" width="1" height="{f(h)}" fill="{wall}"/><path d="{lit}" fill="{mix(mix(c, "#ffffff", .25), NIGHT, dim)}"/></g></g>'
        top = f'<path d="{iso.quad(w, d, h)}" fill="{mix(c, NIGHT, .25)}" stroke="{mix(c, "#ffffff", .35)}" stroke-width=".9"/>'
        if lv == 3:
            px, py = iso.p(w + e / 2, d + e / 2, h)
            top += f'<path d="M{f(px)} {f(py)}v-15" stroke="#c9d6ea" stroke-width="1.2"/><circle class="blink" cx="{f(px)}" cy="{f(py - 16)}" r="2.3" fill="{RED}"/>'
        b += f'<g class="t" style="{delay};--h:{f(h)}px">{top}</g>'
    # monorail along the front of the year
    D, Z, A, B = 8.7, 20, -9, last + 14
    for w in range(1, last, 4):
        b += f'<path d="{P((w, D + .2, Z), (w + .3, D + .2, Z), (w + .3, D + .2, -10), (w, D + .2, -10))}" fill="#1a2547"/>'
    b += f'<path d="{P((A, D, Z), (B, D, Z), (B, D + .4, Z), (A, D + .4, Z))}" fill="#33457a"/><path d="{P((A, D + .4, Z), (B, D + .4, Z), (B, D + .4, Z - 5), (A, D + .4, Z - 5))}" fill="#1d2950"/>'
    t, z, F, K = '', Z + 1, D + .55, D - .15
    for i in range(3):
        a = i * 3.1
        q = a + 2.95
        t += f'<path d="{P((a, F, z), (q, F, z), (q, F, z + 13), (a, F, z + 13))}" fill="#e6eef8"/><path d="{P((a, K, z + 13), (q, K, z + 13), (q, F, z + 13), (a, F, z + 13))}" fill="#fff"/><path d="{P((q, K, z), (q, F, z), (q, F, z + 13), (q, K, z + 13))}" fill="#9db0c9"/>'
        t += f'<path d="{P((a, F, z + 2), (q, F, z + 2), (q, F, z + 4), (a, F, z + 4))}" fill="{RED}"/><path d="' + ''.join(P((a + .25 + k * .9, F, z + 6), (a + .9 + k * .9, F, z + 6), (a + .9 + k * .9, F, z + 11), (a + .25 + k * .9, F, z + 11)) for k in range(3)) + '" fill="#ffc861"/>'
    b += f'<g class="mono">{t}</g>'
    # month names lie on the ground in front of the track
    seen, lw, n = None, -9, math.hypot(*iso.u)
    for w, d, x in cells:
        m = dt.date.fromisoformat(x['date'])
        if d == 0 and m.month != seen:
            if (seen is not None or m.day < 8) and w - lw > 2 and w < 51:
                px, py = iso.p(w, 10.3)
                b += text(m.strftime('%b'), 0, 13, 19, SOFT, 'bold', tf=f'matrix({f(iso.u[0] / n)} {f(iso.u[1] / n)} -.55 .9 {f(px)} {f(py)})')
                lw = w
            seen = m.month
    end = dt.date.fromisoformat(days[-1]['date'])
    plural = lambda v: f'{v} day' + ('' if v == 1 else 's')
    b += text(f'{s["total"]} contributions', 966, 74, 62, INK, 'name', 'end')
    b += text(f'in the year to {end:%B} {end.day}, {end.year}', 966, 106, 24, SOFT, 'reg', 'end')
    b += text('Every lit floor is one contribution', 966, 136, 24, CYAN, 'reg', 'end')
    y = 536
    for a, q in ((plural(s['cur']), 'current streak'), (plural(s['best']), 'longest streak'), (f'{s["peak"]} in a day', f'on {s["day"]:%B} {s["day"].day}')):
        b += text(a, 36, y, 27, INK, 'bold') + text(q, 160, y, 27, SOFT)
        y += 35
    b += rain(W, H, 90, 9, .2)
    dx, dy = iso.u
    L = last + 22
    css = (rain_css(H, 1.6) + BLINK +
           '.s{transform-box:fill-box;transform-origin:50% 100%;animation:g .8s cubic-bezier(.2,.8,.3,1) backwards}.t{animation:r .8s cubic-bezier(.2,.8,.3,1) backwards}'
           '@keyframes g{from{transform:scaleY(0)}}@keyframes r{from{transform:translateY(var(--h))}}'
           f'.mono{{animation:m 16s linear infinite}}@keyframes m{{from{{transform:translate({f(-14 * dx)}px,{f(-14 * dy)}px)}}to{{transform:translate({f(L * dx)}px,{f(L * dy)}px)}}}}')
    return svg(W, H, f'{s["total"]} contributions in the last year, drawn as a neon city', b, css, defs)


QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  weeks { contributionDays { date contributionCount contributionLevel } } } } } }"""
LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']


def parse(reply):
    if reply.get('errors'):
        raise SystemExit(f'GitHub returned an error: {reply["errors"]}')
    weeks = reply['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    days = [dict(date=d['date'], count=d['contributionCount'], level=LEVELS.index(d['contributionLevel'])) for w in weeks for d in w['contributionDays']]
    if len(days) < 300 or not any(d['count'] for d in days):
        raise SystemExit('The contribution data looks incomplete, so the old image was kept.')
    return sorted(days, key=lambda d: d['date'])


def fetch(login):
    req = urllib.request.Request('https://api.github.com/graphql',
                                 json.dumps({'query': QUERY, 'variables': {'login': login}}).encode(),
                                 {'Authorization': f'Bearer {os.environ["GITHUB_TOKEN"]}', 'User-Agent': login})
    with urllib.request.urlopen(req, timeout=30) as r:
        return parse(json.load(r))


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(city(fetch(sys.argv[1])), encoding='utf-8')
