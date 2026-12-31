"""List the folders that have no card yet, and check the cards that exist (SPEC.md 7.2 and 8).

Uses git only, so it runs without a key. Exits with 1 when a card breaks a rule.
"""
import json, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = {'#000', '#000000', '#ffffff', '#7d8aa0', '#1d2430', '#56b4e9', '#ff9f1c', '#1fc18e', '#ece133', '#e08fd0', '#3b86b5'}
TAGS = {'svg', 'title', 'desc', 'g', 'rect', 'path', 'circle', 'ellipse', 'text'}


def folders(repo):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run(['git', 'clone', '-q', '--bare', '--depth=1', '--filter=blob:none',
                        f'https://github.com/ykim2718/{repo}.git', tmp], check=True, timeout=180)
        rows = subprocess.run(['git', '-C', tmp, 'ls-tree', '-d', '-z', 'HEAD'],
                              check=True, capture_output=True, encoding='utf-8').stdout.split('\0')
    # A submodule link is listed as a commit, not a tree. It holds no files to read, so it gets no card.
    return {name for meta, name in (row.split('\t') for row in rows if row) if name[0] != '.' and ' tree ' in meta}


def faults(repo, folder, what, spec):
    if not what or len(what) > 60 or what.endswith('.') or not re.search('[A-Za-z]', what):
        yield 'the description must be English, 60 characters or fewer, without a final period'
    if f'| {repo} | {folder} | {what} |' not in spec:
        yield 'SPEC.md chapter 8 has no row with this description'
    file = ROOT / 'thumbs' / repo / f'{folder}.svg'
    if not file.exists():
        yield 'the picture is missing'
        return
    text = file.read_text(encoding='utf-8')
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        yield f'the picture is not valid SVG: {e}'
        return
    if root.get('viewBox') != '0 0 400 400':
        yield 'the viewBox must be 0 0 400 400'
    if other := {e.tag.split('}')[-1] for e in root.iter()} - TAGS:
        yield f'elements not allowed: {sorted(other)}'
    if other := {c.lower() for c in re.findall(r'(?:fill|stroke)="(#[^"]*)"', text)} - COLORS:
        yield f'colors not allowed: {sorted(other)}'
    said = [root.findtext('{http://www.w3.org/2000/svg}' + t) for t in ('title', 'desc')]
    if said != [folder, what]:
        yield f'title and desc must be the folder name and its description, not {said}'


page = (ROOT / 'index.html').read_text(encoding='utf-8')
spec = (ROOT / 'SPEC.md').read_text(encoding='utf-8')
cards = json.loads(re.search(r'const FOLDERS=(\{.*?\});\n', page, re.S).group(1))
bad = [f'{r}/{f}: {why}' for r in cards for f, what in cards[r].items() for why in faults(r, f, what, spec)]
for line in bad:
    print('BAD', line)
new = [f'{r}/{f}' for r in cards for f in sorted(folders(r) - cards[r].keys(), key=str.casefold)]
for line in new:
    print('NEW', line)
print(f'{len(new)} new, {len(bad)} bad')
sys.exit(bool(bad))
