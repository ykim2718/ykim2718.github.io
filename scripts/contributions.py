"""Refresh the data of the start page from the repositories on its cards.

contributions.json: the owner's commits per day. A commit counts when GitHub links its author to USER,
on the date written in the commit.
recent.json: the notes changed last. Moving or renaming a file does not count as a change.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USER = 'ykim2718'
RECENT = 10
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


def git(folder, *args):
    return subprocess.run(['git', '-C', folder, '-c', 'core.quotePath=false', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], check=True, timeout=180,
                          capture_output=True, encoding='utf-8').stdout


def clone(repo, folder, has_notes):
    """History only; with has_notes also the file names, but no file contents."""
    subprocess.run(['git', 'clone', '-q', '--bare', '--single-branch', '--filter=' + ('blob:none' if has_notes else 'tree:0'),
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


def recent_notes(repo, folder, titles):
    """The notes changed last, newest first. The English and Korean files of a note are one note."""
    files = [f for f in git(folder, 'ls-tree', '-r', '--name-only', 'HEAD').splitlines()
             if f.endswith('.md') and '/' in f and f[0] != '.' and not f.endswith('README.md')]
    now_at, changed = {f: f for f in files}, {}  # name at that point of the history -> name today
    for line in git(folder, 'log', '-M100%', '--name-status', '--format=@%at %ad', '--date=short', '--', '*.md').splitlines():
        if line.startswith('@'):
            when = line[1:].split()
        elif line:
            status, *names = line.split('\t')
            today = now_at.get(names[-1])
            if today and status == 'R100':
                now_at[names[0]] = now_at.pop(names[-1])
            elif today:
                changed.setdefault(today, (int(when[0]), when[1]))
    notes = {}
    for f, when in changed.items():
        notes.setdefault(re.sub(r'(-ko)?\.md$', '', f), []).append((when, f))
    rows = []
    for versions in sorted(notes.values(), key=max, reverse=True)[:RECENT]:
        f = min((f for _, f in versions), key=lambda f: f.endswith('-ko.md'))
        title = titles.get(f)
        if not title:
            text = git(folder, 'show', 'HEAD:' + f)
            head = re.search(r'^# (.+)', text, re.M)
            title = re.sub(r'[*`]', '', head.group(1)).strip() if head else Path(f).stem.replace('-', ' ')
        (time_, day), _ = max(versions)
        rows.append((time_, {'repo': repo, 'title': title, 'path': f, 'date': day}))
    return rows


def read_repo(repo):
    titles = data[repo]['d']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = os.path.join(tmp, 'repo')
        clone(repo, folder, bool(titles))
        return commit_dates(repo, folder), recent_notes(repo, folder, titles) if titles else []


def year_rows(y, per_day):
    first = date(y, 1, 1)
    n = [per_day[(first + timedelta(i)).isoformat()] for i in range((date(y + 1, 1, 1) - first).days)]
    # Four shades, split at the quartiles of the days that have commits.
    some = sorted(filter(None, n))
    cuts = [some[len(some) * k // 4] for k in (1, 2, 3)]
    levels = ''.join(str(1 + sum(v > c for c in cuts)) if v else '0' for v in n)
    return [levels, ','.join(str(v or '') for v in n).rstrip(',')]


page = (ROOT / 'index.html').read_text(encoding='utf-8')
data = json.loads(re.search(r'DATA=(\{.*\});\n', page).group(1))
with ThreadPoolExecutor(6) as pool:
    found = dict(zip(data, pool.map(lambda repo: retry(repo, lambda: read_repo(repo)), data)))
dates = {r: ds for r, (ds, _) in found.items()}
per_day = Counter(d for ds in dates.values() for d in ds)
if not per_day:
    sys.exit('no contributions found')
years = {str(y): year_rows(y, per_day) for y in sorted({int(d[:4]) for d in per_day})}
# The job runs just after midnight US Central; UTC-6 gives that date.
asof = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime('%Y-%m-%d')
(ROOT / 'contributions.json').write_text(
    json.dumps({'asof': asof, 'years': years}, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
recent = sorted((row for _, rows in found.values() for row in rows), key=lambda row: row[0], reverse=True)[:RECENT]
(ROOT / 'recent.json').write_text(
    json.dumps([note for _, note in recent], ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
print(asof, {r: len(ds) for r, ds in dates.items()}, sorted(Counter(d[:4] for d in per_day.elements()).items()))
