"""Refresh the data of the start page from the repositories on its cards.

contributions.json: the owner's commits per day. A commit counts when GitHub links its author to USER,
on the date written in the commit.
notes.json: the folders and notes of each repository, and the totals under the calendar.
recent.json: the notes changed last, and every note changed in the last 14 days. Moving or renaming a file does not count as a change.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USER = 'ykim2718'
RECENT = 10  # at least this many notes in recent.json
NEW_DAYS = 14  # and every note changed within this many days, as on the page
NAMES_ONLY = {'Snippets'}  # listed by folder name, without file counts and notes
CODE = set('.py .ipynb .js .ts .java .c .cpp .h .hpp .cs .f .f90 .for .pl .r .m .sql .sh .bash .ps1 .bat .cmd'.split())
NOT_OWN = {'node_modules', 'packages', 'build', 'dist'}  # folders of downloaded libraries and generated files
TITLES = {  # notes whose title is set by hand
    'AIML': {
        'Metrics/R2/R2-MAPE/r2-vs-mape-ko.md': 'Relationship Between R² and MAPE: Experiment and Derivation',
        'Prompt-Engineering/ChatGPT-Debugging/chatgpt-debugging-ko.md': 'How to Use ChatGPT for Debugging',
        'Prompt-Engineering/RM-AI-Prompt/literary-analysis-ko.md': 'RM AI Prompt: Literary Analysis of a Novel',
        'Prompt-Engineering/RM-AI-Prompt/math-problem-generation-ko.md': 'RM AI Prompt: Math Problem Generation for Middle and High School',
        'Prompt-Engineering/RM-AI-Prompt/youtube-lecture-extraction-ko.md': 'RM AI Prompt: Extracting Material from English YouTube Lectures',
    },
    'MLOps': {
        'Ubuntu/ubuntu-nomachine-remote-setup-ko.md': 'Ubuntu Remote Access Server Setup with NoMachine',
        'Workflow/Prefect/sow-ko.md': 'Statement of Work',
    },
    'SandBox4Python': {
        'yPython on Deep Learning/YOLO-Carparts/README.md': 'YOLO Training Material: 10 Tasks on Carparts-seg',
    },
}
ROOT = Path(__file__).resolve().parent.parent


def retry(what, call):
    """Run call, and try again after a pause when it fails for any reason, so one bad request does not end the job."""
    for pause in (5, 20, 60, None):
        try:
            return call()
        except Exception as e:
            detail = ' '.join(f"{type(e).__name__}: {getattr(e, 'stderr', None) or e}".split())  # one line, as GitHub's log needs
            if pause is None:
                print(f'::error::{what}: {detail}', flush=True)
                sys.exit(1)
            print(f'::warning::{what}: {detail}; trying again in {pause} s', flush=True)
            time.sleep(pause)


def get_json(request):
    with urllib.request.urlopen(request, timeout=40) as r:
        return json.load(r)


def git(folder, *args, text=None):
    return subprocess.run(['git', '-C', folder, '-c', 'core.quotePath=false', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], check=True, timeout=180,
                          input=text and text.encode(), capture_output=True).stdout.decode('utf-8', 'replace')  # bytes, so Windows keeps the line ends


def clone(repo, folder, *how):
    """History and file names, but no file contents. For NAMES_ONLY history only."""
    subprocess.run(['git', 'clone', '-q', '--bare', '--single-branch', *(how or ['--filter=' + ('tree:0' if repo in NAMES_ONLY else 'blob:none')]),
                    f'https://github.com/{USER}/{repo}.git', folder], check=True, timeout=180, capture_output=True, text=True)


def own_commits(repo):
    """Hashes of the commits on the default branch that GitHub links to USER."""
    headers = {'Accept': 'application/vnd.github+json'}
    if os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    found, page = set(), 1
    while True:
        url = f'https://api.github.com/repos/{USER}/{repo}/commits?author={USER}&per_page=100&page={page}'
        rows = get_json(urllib.request.Request(url, headers=headers))
        found.update(c['sha'] for c in rows)
        if len(rows) < 100:
            return found
        page += 1


def commit_dates(repo, folder):
    """Date of each of those commits. The API gives UTC only, so the local date comes from git."""
    own = own_commits(repo)
    dates = dict(line.split() for line in git(folder, 'log', '--format=%H %ad', '--date=short').splitlines())
    if own - dates.keys():
        raise RuntimeError(f'{len(own - dates.keys())} commits are missing from the clone')
    return [dates[h] for h in own]


def listing(repo, folder):
    """Files per top folder, and the title of every note."""
    if repo in NAMES_ONLY:
        names = git(folder, 'ls-tree', '-d', '--name-only', 'HEAD').splitlines()
        return {'n': {f: 0 for f in sorted(names, key=str.casefold) if f[0] != '.'}, 'd': {}, 'b': []}
    entries = [line.split('\t') for line in git(folder, 'ls-tree', '-r', 'HEAD').splitlines()]
    blobs = {f: meta.split()[2] for meta, f in entries if '/' in f and f[0] != '.' and meta.split()[1] == 'blob'}
    count = Counter(f.split('/')[0] for f in blobs)
    notes = {f: blob for f, blob in blobs.items() if f.endswith('.md')}
    if notes:  # one request for all the notes, instead of one per note when they are read below
        git(folder, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '-q', '--no-tags', '--no-write-fetch-head',
            '--filter=blob:none', '--stdin', 'origin', text='\n'.join(sorted(set(notes.values()))) + '\n')
    return {'n': {f: count[f] for f in sorted(count, key=str.casefold)},
            'd': {f: TITLES.get(repo, {}).get(f) or title(git(folder, 'cat-file', 'blob', blob), f) for f, blob in notes.items()},
            'b': [blob[:10] for blob in notes.values()]}  # shows update_log.py which notes changed


def files_by_kind(repo, folder):
    """How many code files, interactive charts and slide decks the folders hold."""
    if repo in NAMES_ONLY:  # its clone has no file lists, and asking for them one by one is slow
        clone(repo, folder := folder + '-files', '--depth=1', '--filter=blob:none')
    names = [f for f in git(folder, 'ls-tree', '-r', '--name-only', 'HEAD').splitlines() if '/' in f and f[0] != '.']
    names = [f for f in names if not NOT_OWN & set(f.split('/')[:-1])]
    own = [] if repo in NAMES_ONLY else names
    slides = [f for f in own if re.search(r'\.pptx?$|slides[^/]*\.html?$', f, re.I)]
    pages = [f for f in own if re.search(r'\.html?$', f, re.I) and f not in slides]
    return {'code': sum(Path(f).suffix.lower() in CODE for f in names),
            'charts': sum(is_chart(git(folder, 'cat-file', 'blob', 'HEAD:' + f)) for f in pages), 'slides': len(slides)}


def is_chart(html):
    """Whether the page draws a chart that the reader can move."""
    return bool(re.search('plotly|bokeh', html, re.I) or '<svg' in html and re.search(r'type="?range', html))


def title(text, path):
    """The first # heading without marks and pictographs, or the file name when there is none."""
    head = re.search(r'^# (.+)', text, re.M)
    words = re.sub(r'[*`\u2600-\u27bf\ufe0f\u200d\U0001f000-\U0001faff]', '', head.group(1).replace('$R^2$', 'R²')) if head else ''
    return ' '.join(words.split()) or Path(path).stem.replace('-', ' ')


def recent_notes(repo, folder, titles):
    """The notes changed last, newest first. The English and Korean files of a note are one note."""
    files = [f for f in titles if not f.endswith('README.md')]
    now_at, changed, added = {f: f for f in files}, {}, {}  # name at that point of the history -> name today
    for line in git(folder, 'log', '-M50%', '-l0', '--name-status', '--format=@%at %ad', '--date=short', '--', '*.md').splitlines():
        if line.startswith('@'):
            when = line[1:].split()
        elif line:
            status, *names = line.split('\t')
            today = now_at.get(names[-1])
            if today:
                if status != 'R100':  # a new name alone is not a change
                    changed.setdefault(today, (int(when[0]), when[1]))
                if status[0] == 'R':  # also when the text was edited in the same commit
                    now_at[names[0]] = now_at.pop(names[-1])
                elif status == 'A':  # older files of the same name are other notes
                    added[now_at.pop(names[-1])] = when[1]
    notes = {}
    for f, when in changed.items():
        notes.setdefault(re.sub(r'(-ko)?\.md$', '', f), []).append((when, f))
    rows = []
    for versions in sorted(notes.values(), key=max, reverse=True):
        f = min((f for _, f in versions), key=lambda f: f.endswith('-ko.md'))
        (time_, day), _ = max(versions)
        first = min(added.get(f, when[1]) for when, f in versions)
        rows.append((time_, {'repo': repo, 'title': titles[f], 'path': f, 'date': day, 'added': first}))
    return rows


def read_repo(repo):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = os.path.join(tmp, 'repo')
        clone(repo, folder)
        listed = listing(repo, folder)
        return commit_dates(repo, folder), recent_notes(repo, folder, listed['d']) if listed['d'] else [], listed, files_by_kind(repo, folder)


def year_rows(y, per_day):
    first = date(y, 1, 1)
    n = [per_day[(first + timedelta(i)).isoformat()] for i in range((date(y + 1, 1, 1) - first).days)]
    # Four shades, split at the quartiles of the days that have commits.
    some = sorted(filter(None, n))
    cuts = [some[len(some) * k // 4] for k in (1, 2, 3)]
    levels = ''.join(str(1 + sum(v > c for c in cuts)) if v else '0' for v in n)
    return [levels, ','.join(str(v or '') for v in n).rstrip(',')]


page = (ROOT / 'index.html').read_text(encoding='utf-8')
cards = json.loads(re.search(r'const FOLDERS=(\{.*?\});\n', page, re.S).group(1))
with ThreadPoolExecutor(6) as pool:
    found = dict(zip(cards, pool.map(lambda repo: retry(repo, lambda: read_repo(repo)), cards)))
dates = {r: ds for r, (ds, *_) in found.items()}
per_day = Counter(d for ds in dates.values() for d in ds)
if not per_day:
    sys.exit('no contributions found')
years = {str(y): year_rows(y, per_day) for y in sorted({int(d[:4]) for d in per_day})}
# The job runs at 4 AM US Central; UTC-6 gives that date in summer too.
asof = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime('%Y-%m-%d')
(ROOT / 'contributions.json').write_text(
    json.dumps({'asof': asof, 'years': years}, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
since = (date.fromisoformat(asof) - timedelta(NEW_DAYS)).isoformat()
ranked = sorted((row for _, rows, *_ in found.values() for row in rows), key=lambda row: row[0], reverse=True)
recent = [row for i, row in enumerate(ranked) if i < RECENT or row[1]['date'] >= since]
(ROOT / 'recent.json').write_text(
    json.dumps([note for _, note in recent], ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
repos = {r: listed for r, (_, _, listed, _) in found.items()}
total = {'posts': sum(len({re.sub(r'(-ko)?\.md$', '', f) for f in listed['d']}) for listed in repos.values()),
         **{k: sum(files[k] for *_, files in found.values()) for k in ('code', 'charts', 'slides')}}
(ROOT / 'notes.json').write_text(
    json.dumps({'asof': asof, 'total': total, 'repos': repos}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
for r in cards:
    for f in repos[r]['n'].keys() - cards[r].keys():
        print(f'::warning::{r}/{f} is a new folder without a description and picture yet', flush=True)
    for f in cards[r].keys() - repos[r]['n'].keys():
        print(f'::warning::{r}/{f} is gone: remove its description and picture', flush=True)
print(asof, total, {r: len(ds) for r, ds in dates.items()}, sorted(Counter(d[:4] for d in per_day.elements()).items()))
