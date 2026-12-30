"""Draws the tech stack, activity and certification panels in the same style as the city.

usage: GITHUB_TOKEN=... python city/charts.py LOGIN OUTPUT_DIR
Edit certifications.json and tools.json to change those lists.
"""
import collections
import datetime as dt
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from city import HERE, INK, SOFT, fetch, mix, rect, svg, text, width

AUTHOR = 'Jackson Domingo'
REPOS = ['ArchaeoVault/ArchaeoVault', 'jacksontdomingo/ediealguero', 'jacksontdomingo/revivl']
LANGS = {'js': 'JavaScript', 'jsx': 'JavaScript', 'ts': 'TypeScript', 'tsx': 'TypeScript', 'css': 'CSS', 'scss': 'CSS', 'html': 'HTML',
         'py': 'Python', 'php': 'PHP', 'r': 'R', 'sql': 'SQL', 'java': 'Java', 'ipynb': 'Jupyter'}
SKIP = ('node_modules/', '/build/', '/dist/', '.min.', '/models/')
TEAL = '#1fa9b3'
HUES = {'JavaScript': TEAL, 'CSS': '#d6337c', 'HTML': '#c98500', 'Python': '#7c6cf0'}
OTHER = '#66789a'
DEFS = '<linearGradient id="sky" x1="0" y1="0" x2=".5" y2="1"><stop stop-color="#141a3c"/><stop offset=".5" stop-color="#0b1026"/><stop offset="1" stop-color="#070a16"/></linearGradient>'


def changes_by_language():
    """Number of file changes in my commits, by language."""
    seen = collections.Counter()
    with tempfile.TemporaryDirectory() as tmp:
        for i, repo in enumerate(REPOS):
            d = f'{tmp}/{i}'
            subprocess.run(['git', 'clone', '-q', '--bare', '--filter=blob:none', f'https://github.com/{repo}', d], check=True)
            log = subprocess.run(['git', '-C', d, 'log', '--all', '--no-merges', f'--author={AUTHOR}', '--format=@%H', '--name-only', '--no-renames'],
                                 check=True, capture_output=True, text=True).stdout
            for line in log.splitlines():
                if line and line[0] != '@' and not any(s in f'/{line}' for s in SKIP):
                    lang = LANGS.get(line.rsplit('.', 1)[-1].lower())
                    if lang:
                        seen[lang] += 1
    if not seen:
        raise SystemExit('No commits were found, so the old chart was kept.')
    return seen.most_common()


def panel(H, title, sub, alt, body):
    b = rect(0, 0, 1000, H, 'url(#sky)') + text(title, 36, 58, 40, INK, 'name') + text(sub, 36, 90, 22, SOFT)
    return svg(1000, H, alt, b + body, '', DEFS)


def bar(x, y, w, h, col):
    """Square at the baseline, rounded at the data end."""
    r = min(4, w / 2)
    return f'<path d="M{x:.1f} {y}h{w - r:.1f}q{r} 0 {r} {r}v{h - 2 * r}q0 {r} {-r} {r}h{-(w - r):.1f}z" fill="{col}" stroke="{mix(col, "#ffffff", .3)}" stroke-width=".8"/>'


def ring(cx, cy, r, w, a, b, col):
    """Donut slice between two angles, with a small gap at each end."""
    g = 1.5 / r
    a, b = a + g, b - g
    p = lambda q, t: f'{cx + q * math.sin(t):.2f} {cy - q * math.cos(t):.2f}'
    big = int(b - a > math.pi)
    return f'<path d="M{p(r, a)}A{r} {r} 0 {big} 1 {p(r, b)}L{p(r - w, b)}A{r - w} {r - w} 0 {big} 0 {p(r - w, a)}Z" fill="{col}"/>'


def percents(counts):
    raw = [100 * n / sum(counts) for n in counts]
    out = [int(v) for v in raw]
    for i in sorted(range(len(raw)), key=lambda i: out[i] - raw[i])[:100 - sum(out)]:
        out[i] += 1
    return out


def tech_stack(rows, areas):
    known = [(k, n) for k, n in rows if k in HUES]
    rest = sum(n for k, n in rows if k not in HUES)
    known += [('Other', rest)] if rest else []
    total, a, b, y = sum(n for _, n in known), 0, '', 232 - 19 * len(known)
    pct = percents([n for _, n in known])
    for (k, n), share in zip(known, pct):
        z = a + n / total * 2 * math.pi
        col = HUES.get(k, OTHER)
        b += ring(156, 240, 116, 40, a, z, col)
        b += rect(296, y + 4, 14, 14, col) + text(k, 318, y + 19, 23, INK, 'bold') + text(f'{share}%', 488, y + 19, 23, SOFT, 'reg', 'end')
        a, y = z, y + 40
    b += text('Code', 156, 249, 30, INK, 'name', 'middle')
    y = 126
    for area in areas:
        b += text(area['area'], 520, y + 18, 21, SOFT)
        x, y = 520, y + 30
        for t in area['tools']:
            w = width(t, 20, 'bold') + 22
            if x + w > 964:
                x, y = 520, y + 42
            b += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="34" rx="4" fill="#16214a" stroke="#33457a"/>' + text(t, x + 11, y + 24, 20, INK, 'bold')
            x += w + 8
        y += 52
    return panel(max(y + 10, 390), 'Tech stack', 'Code changes in my public projects, and the tools I work with',
                 'Tech stack. Code: ' + ', '.join(f'{k} {v}%' for (k, _), v in zip(known, pct)), b)


def activity(days):
    dates = [(dt.date.fromisoformat(d['date']), d['count']) for d in days]
    per, seen = collections.Counter(), collections.Counter()
    for d, n in dates:
        per[d.year, d.month] += n
        seen[d.year, d.month] += 1
    keys = sorted(per)
    if seen[keys[0]] < 15:  # skip a sliver of a month at the start
        keys = keys[1:]
    b, base, top = text('By month', 36, 134, 23, INK, 'bold') + text('Running total', 640, 134, 23, INK, 'bold'), 350, max(per[k] for k in keys)
    step = 560 / len(keys)
    for i, k in enumerate(keys):
        x, w, h, n = 36 + i * step, step - 12, 160 * per[k] / top, per[k]
        if n:
            r = min(4, h)
            b += f'<path d="M{x:.1f} {base}v{-(h - r):.1f}q0 {-r} {r} {-r}h{w - 2 * r:.1f}q{r} 0 {r} {r}v{h - r:.1f}z" fill="{TEAL}"/>'
        b += text(str(n), x + w / 2, base - h - 8, 19, INK, 'bold', 'middle') + text(dt.date(*k, 1).strftime('%b'), x + w / 2, base + 25, 19, SOFT, 'reg', 'middle')
    b += rect(36, base, 548, 1.5, SOFT)
    L, R, T, run, pts = 640, 940, 178, 0, []
    total = sum(n for _, n in dates)
    for i, (_, n) in enumerate(dates):
        run += n
        pts.append(f'{L + (R - L) * i / (len(dates) - 1):.1f} {base - (base - T) * run / total:.1f}')
    line = 'L'.join(pts)
    b += f'<path d="M{L} {base}L{line}L{R} {base}Z" fill="{TEAL}" opacity=".18"/><path d="M{line}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linejoin="round"/>'
    b += rect(L, base, R - L, 1.5, SOFT) + f'<circle cx="{R}" cy="{T}" r="5.5" fill="{TEAL}" stroke="{INK}" stroke-width="2"/>' + text(str(total), R, T - 14, 23, INK, 'bold', 'middle')
    b += text(f'{dates[0][0]:%b %Y}', L, base + 25, 19, SOFT) + text(f'{dates[-1][0]:%b %Y}', R, base + 25, 19, SOFT, 'reg', 'end')
    return panel(398, 'A year of building', 'GitHub contributions, month by month', 'GitHub contributions by month and as a running total', b)


def certifications(certs):
    groups = collections.defaultdict(list)
    for c in certs:
        groups[c['issuer']].append(c['name'])
    b, x, deepest = '', 36, 0
    for issuer, names in groups.items():
        b += text(issuer, x, 140, 21, SOFT)
        for start in range(0, len(names), 4):
            col = names[start:start + 4]
            for i, n in enumerate(col):
                b += rect(x, 163 + 36 * i, 9, 9, TEAL) + text(n, x + 20, 176 + 36 * i, 21, INK, 'bold')
            deepest = max(deepest, len(col))
            x += 58 + max(width(n, 21, 'bold') for n in col)
    return panel(170 + 36 * deepest, 'Certifications', f'{len(certs)} certifications from ' + ' and '.join(groups), 'Certifications: ' + '; '.join(c['name'] for c in certs), b)


if __name__ == '__main__':
    load = lambda n: json.loads((HERE / n).read_text(encoding='utf-8'))
    login, out = sys.argv[1], Path(sys.argv[2])
    (out / 'certifications.svg').write_text(certifications(load('certifications.json')), encoding='utf-8')
    (out / 'activity.svg').write_text(activity(fetch(login)), encoding='utf-8')
    (out / 'tech-stack.svg').write_text(tech_stack(changes_by_language(), load('tools.json')), encoding='utf-8')
