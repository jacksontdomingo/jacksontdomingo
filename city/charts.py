"""Draws the language and certification charts in the same style as the city.

usage: python city/charts.py OUTPUT_DIR
Edit certifications.json to add or renew a certification.
"""
import collections
import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from city import AMBER, CYAN, HERE, INK, SOFT, mix, rect, svg, text

AUTHOR = 'Jackson Domingo'
REPOS = ['ArchaeoVault/ArchaeoVault', 'jacksontdomingo/ediealguero', 'jacksontdomingo/revivl']
LANGS = {'js': 'JavaScript', 'jsx': 'JavaScript', 'ts': 'TypeScript', 'tsx': 'TypeScript', 'css': 'CSS', 'scss': 'CSS', 'html': 'HTML',
         'py': 'Python', 'php': 'PHP', 'r': 'R', 'sql': 'SQL', 'java': 'Java', 'ipynb': 'Jupyter'}
SKIP = ('node_modules/', '/build/', '/dist/', '.min.', '/models/')
GRID = '#24305a'
DEFS = '<linearGradient id="sky" x1="0" y1="0" x2=".5" y2="1"><stop stop-color="#141a3c"/><stop offset=".5" stop-color="#0b1026"/><stop offset="1" stop-color="#070a16"/></linearGradient>'


def commits_by_language():
    """Number of my commits that touched each language."""
    seen = collections.defaultdict(set)
    with tempfile.TemporaryDirectory() as tmp:
        for i, repo in enumerate(REPOS):
            d = f'{tmp}/{i}'
            subprocess.run(['git', 'clone', '-q', '--bare', '--filter=blob:none', f'https://github.com/{repo}', d], check=True)
            log = subprocess.run(['git', '-C', d, 'log', '--all', '--no-merges', f'--author={AUTHOR}', '--format=@%H', '--name-only', '--no-renames'],
                                 check=True, capture_output=True, text=True).stdout
            commit = ''
            for line in log.splitlines():
                if line.startswith('@'):
                    commit = line
                elif line and not any(s in f'/{line}' for s in SKIP):
                    lang = LANGS.get(line.rsplit('.', 1)[-1].lower())
                    if lang:
                        seen[lang].add(commit)
    if not seen:
        raise SystemExit('No commits were found, so the old chart was kept.')
    return sorted(((k, len(v)) for k, v in seen.items()), key=lambda x: -x[1])


def panel(H, title, sub, alt, body):
    b = rect(0, 0, 1000, H, 'url(#sky)') + text(title, 36, 58, 40, INK, 'name') + text(sub, 36, 90, 22, SOFT)
    return svg(1000, H, alt, b + body, '', DEFS)


def bar(x, y, w, h, col):
    """Square at the baseline, rounded at the data end."""
    r = min(4, w / 2)
    return f'<path d="M{x:.1f} {y}h{w - r:.1f}q{r} 0 {r} {r}v{h - 2 * r}q0 {r} {-r} {r}h{-(w - r):.1f}z" fill="{col}" stroke="{mix(col, "#ffffff", .3)}" stroke-width=".8"/>'


def languages(rows):
    rows = rows[:6]
    top, y, b = max(n for _, n in rows), 122, ''
    for name, n in rows:
        b += text(name, 176, y + 19, 23, INK, 'bold', 'end') + bar(196, y, 700 * n / top, 24, '#1fa9b3') + text(str(n), 208 + 700 * n / top, y + 20, 23, INK, 'bold')
        y += 44
    b += rect(195, 112, 1.5, y - 122, SOFT)
    return panel(y + 14, 'Languages in my commits', 'Commits touching each language, in public projects',
                 'Commits by language: ' + ', '.join(f'{k} {n}' for k, n in rows), b)


def months(s):
    y, m = map(int, s.split('-'))
    return y * 12 + m - 1


def certifications(certs, today):
    now = today.year * 12 + today.month - 1 + today.day / 31
    certs = [c for c in certs if not c['expires'] or months(c['expires']) + 1 > now]
    lo = min(months(c['issued']) for c in certs)
    hi = max([months(c['expires']) for c in certs if c['expires']] + [int(now) + 6]) + 1
    X = lambda m: 400 + (m - lo) * 564 / (hi - lo)
    y, b, marks, issuer = 126, '', '', None
    label = lambda m: dt.date(m // 12, m % 12 + 1, 1).strftime('%b %Y')
    for c in certs:
        col = {'Google': '#1fa9b3', 'Microsoft': '#c98500'}.get(c['issuer'], '#8a7bff')
        if c['issuer'] != issuer:
            y += 8 if issuer else 0
            marks += rect(36, y + 5, 13, 13, col) + text(c['issuer'], 58, y + 19, 22, SOFT)
            issuer, y = c['issuer'], y + 36
        a, z = months(c['issued']), months(c['expires']) if c['expires'] else hi
        marks += text(c['name'], 36, y + 19, 22, INK, 'bold') + bar(X(a), y, X(z) - X(a), 24, col)
        dates = f'{label(a)} to {label(z)}' if c['expires'] else f'{label(a)}, no expiry date'
        if X(a) > 560:  # room beside the bar, clear of the Today line
            marks += text(dates, X(a) - 10, y + 18, 18, SOFT, 'reg', 'end')
        else:
            marks += text(dates, X(a) + 9, y + 18, 18, '#04121a', 'bold')
        y += 34
    for m in range(lo, hi):
        if m % 6 == 0:
            b += rect(X(m), 118, 1, y - 114, GRID) + text(label(m), X(m), y + 26, 19, SOFT, 'reg', 'middle')
    marks += rect(X(now) - 1, 112, 2, y - 108, INK) + text('Today', X(now), 106, 19, INK, 'bold', 'middle')
    return panel(y + 44, 'Certifications', f'{len(certs)} current, by issue and expiry date', 'Certifications: ' + '; '.join(c['name'] for c in certs), b + marks)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    certs = json.loads((HERE / 'certifications.json').read_text(encoding='utf-8'))
    (out / 'certifications.svg').write_text(certifications(certs, dt.date.today()), encoding='utf-8')
    rows = commits_by_language()
    print(rows)
    (out / 'languages.svg').write_text(languages(rows), encoding='utf-8')
