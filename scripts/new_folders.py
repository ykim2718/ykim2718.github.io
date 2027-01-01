"""List the folders that have no card yet, and check the cards that exist (SPEC.md 8 and OPERATIONS-SPEC.md 3.2).

Uses git only, so it runs without a key. Exits with 1 when a card breaks a rule.
"""
import json, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = {'#000', '#000000', '#ffffff', '#7d8aa0', '#1d2430', '#56b4e9', '#ff9f1c', '#1fc18e', '#ece133', '#e08fd0', '#3b86b5'}
TAGS = {'svg', 'title', 'desc', 'g', 'rect', 'path', 'circle', 'ellipse', 'text'}
ATTRIBUTES = {'cx', 'cy', 'd', 'fill', 'font-family', 'font-size', 'font-weight', 'height', 'opacity', 'r', 'role', 'rx', 'ry', 'stroke',
              'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin', 'stroke-width', 'text-anchor', 'transform', 'viewBox', 'width', 'x', 'y',
              '{http://www.w3.org/XML/1998/namespace}space'}


def folders(repo):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run(['git', 'clone', '-q', '--bare', '--depth=1', '--filter=blob:none',
                        f'https://github.com/ykim2718/{repo}.git', tmp], check=True, timeout=180)
        rows = subprocess.run(['git', '-C', tmp, 'ls-tree', '-d', '-z', 'HEAD'],
                              check=True, capture_output=True, encoding='utf-8').stdout.split('\0')
    # A submodule link is listed as a commit, not a tree. It holds no files to read, so it gets no card.
    return {name for meta, name in (row.split('\t') for row in rows if row) if name[0] != '.' and ' tree ' in meta}


def faults(repo, folder, what, spec):
    yield from text_faults(what)
    if f'| {repo} | {folder} | {what} |' not in spec:
        yield 'SPEC.md chapter 8 has no row with this description'
    file = ROOT / 'thumbs' / repo / f'{folder}.svg'
    if not file.exists():
        yield 'the picture is missing'
        return
    yield from picture_faults(file.read_text(encoding='utf-8'), folder, what)


def text_faults(what):
    if not what or len(what) > 60 or what.endswith('.') or not re.search('[A-Za-z]', what) or re.search(r'[<>|"\\`\n]', what):
        yield 'the description must be English, 60 characters or fewer, without a final period and without < > | " \\ or `'


def picture_faults(text, folder, what):
    if '<!' in text or '<?' in text or len(text) > 20000:
        yield 'the picture must be plain SVG of at most 20000 characters, without declarations and comments'
        return
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        yield f'the picture is not valid SVG: {e}'
        return
    if root.get('viewBox') != '0 0 400 400':
        yield 'the viewBox must be 0 0 400 400'
    if other := {e.tag.split('}')[-1] for e in root.iter()} - TAGS:
        yield f'elements not allowed: {sorted(other)}'
    if other := {a for e in root.iter() for a in e.keys()} - ATTRIBUTES:
        yield f'attributes not allowed: {sorted(other)}'
    if other := {e.get(a, 'none').lower() for e in root.iter() for a in ('fill', 'stroke')} - COLORS - {'none'}:
        yield f'colors not allowed: {sorted(other)}'
    said = [root.findtext('{http://www.w3.org/2000/svg}' + t) for t in ('title', 'desc')]
    if said != [folder, what]:
        yield f'title and desc must be the folder name and its description, not {said}'


def missing(cards):
    return [(r, f) for r in cards for f in sorted(folders(r) - cards[r].keys(), key=str.casefold)]


def read_cards(page):
    return json.loads(re.search(r'const FOLDERS=(\{.*?\});\n', page, re.S).group(1))


if __name__ == '__main__':
    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    spec = (ROOT / 'SPEC.md').read_text(encoding='utf-8')
    cards = read_cards(page)
    bad = [f'{r}/{f}: {why}' for r in cards for f, what in cards[r].items() for why in faults(r, f, what, spec)]
    for line in bad:
        print('BAD', line)
    new = [f'{r}/{f}' for r, f in missing(cards)]
    for line in new:
        print('NEW', line)
    print(f'{len(new)} new, {len(bad)} bad')
    sys.exit(bool(bad))
