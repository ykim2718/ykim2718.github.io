"""Count the owner's commits per day in the repositories on the page's cards, into contributions.json.

A commit counts when GitHub links its author to USER, on the date written in the commit.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USER = 'ykim2718'
ROOT = Path(__file__).resolve().parent.parent


def retry(what, call):
    """Run call, and try again after a pause when GitHub refuses or drops the request."""
    for pause in (5, 20, 60, None):
        try:
            return call()
        except (OSError, subprocess.SubprocessError) as e:
            detail = getattr(e, 'stderr', None) or e
            if pause is None:
                sys.exit(f'::error::{what}: {detail}')
            print(f'::warning::{what}: {detail}; trying again in {pause} s', flush=True)
            time.sleep(pause)


def get_json(request):
    with urllib.request.urlopen(request, timeout=40) as r:
        return json.load(r)


def clone(repo, tmp):
    subprocess.run(['git', 'init', '-q', '--bare', tmp], check=True)
    subprocess.run(['git', '-C', tmp, 'fetch', '-q', '--filter=tree:0', f'https://github.com/{USER}/{repo}.git',
                    '+HEAD:refs/heads/main'], check=True, timeout=180, capture_output=True, text=True)


def own_commits(repo):
    """Hashes of the commits on the default branch that GitHub links to USER."""
    headers = {'Accept': 'application/vnd.github+json'}
    if os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    found, page = set(), 1
    while True:
        url = f'https://api.github.com/repos/{USER}/{repo}/commits?author={USER}&per_page=100&page={page}'
        rows = retry(f'{repo} commit list', lambda: get_json(urllib.request.Request(url, headers=headers)))
        found.update(c['sha'] for c in rows)
        if len(rows) < 100:
            return found
        page += 1


def commit_dates(repo):
    """Date of each of those commits. The API gives UTC only, so the local date comes from git."""
    own = own_commits(repo)
    if not own:
        return []
    with tempfile.TemporaryDirectory() as tmp:
        retry(f'{repo} clone', lambda: clone(repo, tmp))
        log = subprocess.run(['git', '-C', tmp, 'log', 'refs/heads/main', '--format=%H %ad', '--date=short'],
                             check=True, capture_output=True, text=True).stdout
    dates = dict(line.split() for line in log.splitlines())
    if own - dates.keys():
        sys.exit(f'{repo}: {len(own - dates.keys())} commits are missing from the clone')
    return [dates[h] for h in own]


def year_rows(y, per_day):
    first = date(y, 1, 1)
    n = [per_day[(first + timedelta(i)).isoformat()] for i in range((date(y + 1, 1, 1) - first).days)]
    # Four shades, split at the quartiles of the days that have commits.
    some = sorted(filter(None, n))
    cuts = [some[len(some) * k // 4] for k in (1, 2, 3)]
    levels = ''.join(str(1 + sum(v > c for c in cuts)) if v else '0' for v in n)
    return [levels, ','.join(str(v or '') for v in n).rstrip(',')]


page = (ROOT / 'index.html').read_text(encoding='utf-8')
repos = list(json.loads(re.search(r'DATA=(\{.*\});\n', page).group(1)))
with ThreadPoolExecutor(6) as pool:
    dates = dict(zip(repos, pool.map(commit_dates, repos)))
per_day = Counter(d for ds in dates.values() for d in ds)
if not per_day:
    sys.exit('no contributions found')
years = {str(y): year_rows(y, per_day) for y in sorted({int(d[:4]) for d in per_day})}
# The job runs just after midnight US Central; UTC-6 gives that date.
asof = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime('%Y-%m-%d')
(ROOT / 'contributions.json').write_text(
    json.dumps({'asof': asof, 'years': years}, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
print(asof, {r: len(ds) for r, ds in dates.items()}, sorted(Counter(d[:4] for d in per_day.elements()).items()))
