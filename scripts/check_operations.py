"""Check the page against the limits in OPERATIONS-SPEC.md chapter 4, and respond as its chapter 3 says.

before: judge the new data before it is committed (3.5), and drop it when too many posts are gone.
after: judge the published page (3.6), put the last good version back when it is broken (3.7), and report in an issue (3.8).
It hands the result to the next step, which looks for the cause (3.9) and stores the record (3.10).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from new_folders import ROOT, missing, read_cards

SITE = os.environ.get('SITE', 'https://ykim2718.github.io/')
REPO = os.environ.get('GITHUB_REPOSITORY', 'ykim2718/ykim2718.github.io')
OWNER = 'ykim2718'
DATA = ['contributions.json', 'recent.json', 'notes.json', 'excerpts.json']
RESTORED = ['SPEC.md', 'index.html', 'manifest.json', 'thumbs', *DATA, 'scripts/contributions.py']
GOOD = 'passed'  # the tag on the last commit that passed C4 and C9
LABEL = 'operations'
NAMES = {'C1': 'daily update time', 'C2': 'age of the data', 'C3': 'response time', 'C4': 'publishing time', 'C5': 'loss of posts',
         'C6': 'posts without an excerpt', 'C7': 'folders without a card', 'C8': 'Claude token expiry', 'C9': 'drawn page', 'C10': 'failed steps'}
PAUSE = int(os.environ.get('PAUSE', 20))  # seconds between two looks


def run(*args, ok=(0,)):
    done = subprocess.run(args, cwd=ROOT, capture_output=True)
    if done.returncode not in ok:
        raise RuntimeError(f"{' '.join(args[:3])}: {done.stderr.decode('utf-8', 'replace').strip()[-300:]}")
    return done.stdout


def git(*args, **how):
    return run('git', *args, **how).decode('utf-8').strip()


def read_spec():
    """{criterion: (name, limit as written, numbers in it, response)} and the day the Claude token expires."""
    text = (ROOT / 'OPERATIONS-SPEC.md').read_text(encoding='utf-8')
    rows = re.findall(r'^\| (C\d+) \| (.+?) \| (.+?) \| .+ \| (.+?) \|$', text, re.M)
    limits = {c: (name, limit, [int(n) for n in re.findall(r'\d+', limit)], response) for c, name, limit, response in rows}
    if list(limits) != [f'C{i}' for i in range(1, 11)]:
        raise RuntimeError('OPERATIONS-SPEC.md chapter 4 must list C1 to C10')
    return limits, date.fromisoformat(re.search(r'^\| Claude 토큰 만료일 \| (\S+) \|$', text, re.M)[1])


def level(task):
    """How far the task may go on its own: L1, L2 or L3 (3.11)."""
    return re.search(rf'^\| {task} \| (L[123]) \|', (ROOT / 'OPERATIONS-SPEC.md').read_text(encoding='utf-8'), re.M)[1]


def versions():
    """The Version of SPEC.md and that of OPERATIONS-SPEC.md."""
    return (int(re.search(r'페이지 \| Version (\d+) \|', (ROOT / 'SPEC.md').read_text(encoding='utf-8'))[1]),
            int(re.search(r'운영 SPEC Version \| (\d+) \|', (ROOT / 'OPERATIONS-SPEC.md').read_text(encoding='utf-8'))[1]))


def posts(data):
    return data['total']['posts']


def before(limits):
    """Keep the old data when the new data has lost too many posts."""
    old, new = json.loads(git('show', 'HEAD:notes.json')), json.loads((ROOT / 'notes.json').read_text(encoding='utf-8'))
    lost = 100 * (posts(old) - posts(new)) / max(1, posts(old))
    said = f'{posts(old)} -> {posts(new)}'
    print('posts', said)
    if lost > limits['C5'][2][0] and os.environ['EVENT'] != 'workflow_dispatch':
        git('checkout', '--', *DATA)
        print(f'::warning::{lost:.1f}% of the posts are gone; the old data stays')
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            out.write(f'held={lost:.1f}% ({said})\n')


def fetch(name=''):
    request = urllib.request.Request(f'{SITE}{name}?check={time.time_ns()}', headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=30) as r:
        return r.read()


def main_has(name):
    return run('git', 'show', f'origin/main:{name}')


def published():
    """Whether the site serves what main holds now."""
    git('fetch', '-q', 'origin', 'main')
    try:
        return fetch() == main_has('index.html') and all(fetch(name) == main_has(name) for name in DATA)
    except OSError:
        return False


def wait_published(minutes):
    """Minutes until the site serves what main holds, or None when that takes longer than the limit."""
    start, asked = time.monotonic(), False
    while True:
        if published():
            return (time.monotonic() - start) / 60
        gone = (time.monotonic() - start) / 60
        if gone >= minutes:
            return None
        if gone >= min(3, minutes / 3) and not asked:
            asked = True
            run('gh', 'api', '-X', 'POST', f'repos/{REPO}/pages/builds')
        time.sleep(PAUSE)


def draw():
    """The page as Chrome draws it: field cards, recent posts, folder cards."""
    chrome = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        page = subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', f'--user-data-dir={profile}', '--virtual-time-budget=20000',
                               '--dump-dom', f'{SITE}?check={time.time_ns()}'], capture_output=True, timeout=90).stdout.decode('utf-8', 'replace')
    def part(start, end):
        return page.partition(start)[2].partition(end)[0]
    return (part('<div id="top">', '<section id="new"').count('<h2'), part('<section id="new"', '<div class="find"').count('<li'),
            part('<div id="docs">', '<footer').count('<article'))


def check_drawing(limit):
    """(good, what was seen). The page is broken only when three looks say so."""
    for look in range(3):
        if look:
            time.sleep(PAUSE)
        folders = sum(len(listed['n']) for listed in json.loads(main_has('notes.json'))['repos'].values())
        seen = draw()
        if seen == (*limit, folders):
            break
    return seen == (*limit, folders), f'분야 카드 {seen[0]}개, 최근 글 {seen[1]}개, 폴더 카드 {seen[2]}/{folders}개'


def daily_time(limit, now, log):
    """C1: when today's scheduled update was stored."""
    hour, minute = limit
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for entry in log:
        at = datetime.strptime(entry['at'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        if entry['kind'] == 'scheduled' and at >= today and 'data' not in entry.get('failed', []):
            seconds = git('log', '--reverse', '--format=%ct', f'-S"at": "{entry["at"]}"', 'origin/main', '--', 'log.json').split()[0]
            done = datetime.fromtimestamp(int(seconds), now.tzinfo)
            return (done.hour, done.minute) <= (hour, minute), f'{done:%H:%M}'
    return (now.hour, now.minute) <= (hour, minute), '아직 안 함'


def folder_days(now):
    """C7: days since the oldest folder without a card came into notes.json."""
    oldest = 0
    for repo, folder in missing(read_cards((ROOT / 'index.html').read_text(encoding='utf-8'))):
        since = now.timestamp()
        for line in git('log', '--format=%H %ct', 'origin/main', '--', 'notes.json').splitlines():  # newest first
            commit, seconds = line.split()
            if folder not in json.loads(git('show', f'{commit}:notes.json'))['repos'].get(repo, {}).get('n', {}):
                break
            since = int(seconds)
        oldest = max(oldest, (now.timestamp() - since) / 86400)
    return oldest


def judge(limits, expires):
    """{criterion: (good, measured)}. A check that cannot be made is a failure."""
    now = datetime.now(ZoneInfo('America/Chicago'))
    result = {}

    def check(c, call):
        try:
            result[c] = call(limits[c][2])
        except Exception as e:
            result[c] = False, f'검사하지 못함 ({type(e).__name__}: {e})'.replace('\n', ' ')[:200]

    def response(limit):
        times = []
        for _ in range(3):
            start = time.monotonic()
            fetch()
            times.append(time.monotonic() - start)
        return min(times) <= limit[0], f'{min(times):.1f}초'

    def publish(limit):
        took = wait_published(limit[0])
        return took is not None, '게시되지 않음' if took is None else f'{took:.0f}분'

    def age(limit):
        days = ((datetime.now(timezone.utc) - timedelta(hours=6)).date() - date.fromisoformat(json.loads(fetch('contributions.json'))['asof'])).days
        return days <= limit[0], f'{days}일'

    def no_excerpt(limit):
        have = json.loads(main_has('excerpts.json'))
        n = len({f"{repo}/{re.sub(r'(-ko)?[.]md$', '', path)}" for repo, listed in json.loads(main_has('notes.json'))['repos'].items()
                 for path in listed['d']} - have.keys())
        return n <= limit[0], f'{n}개'

    def waiting(limit):
        days = folder_days(now)
        return days < limit[0], f'{days:.1f}일'

    def token(limit):
        days = (expires - now.date()).days
        return days >= limit[0], f'{days}일'

    def steps(limit):
        failed = [s for s in ('UPDATE', 'CARDS', 'EXCERPTS', 'LOG') if os.environ.get(s) == 'failure']
        return len(failed) <= limit[0], f"{len(failed)}개 {' '.join(failed).lower()}".strip()

    check('C4', publish)  # first, as the others look at the published page
    git('merge', '-q', '--ff-only', 'origin/main')
    check('C1', lambda limit: daily_time(limit, now, json.loads((ROOT / 'log.json').read_text(encoding='utf-8'))))
    check('C2', age)
    check('C3', response)
    held = os.environ.get('HELD')
    check('C5', lambda limit: (not held, held or '한계 이내'))
    check('C6', no_excerpt)
    check('C7', waiting)
    check('C8', token)
    check('C9', check_drawing)
    check('C10', steps)
    return {c: result[c] for c in limits}


def roll_back(limits):
    """Put the page of the last good commit back in a new commit. Returns what was done, in Korean and English, and whether the page then passed."""
    if level('되돌리기') == 'L3':
        return '승인이 필요해 되돌리지 않음', 'not put back: needs approval', None
    tested = git('rev-parse', 'HEAD')
    git('fetch', '-q', 'origin', 'main', '--tags', '--force')
    if not git('tag', '-l', GOOD):
        return '되돌릴 commit이 없어 되돌리지 않음', 'not put back: no good version yet', None
    if git('diff', '--name-only', tested, 'origin/main', '--', *RESTORED):
        return '검사하는 사이에 새 내용이 올라와 되돌리지 않음', 'not put back: newer content arrived', None
    if not git('diff', '--name-only', GOOD, tested, '--', *RESTORED):
        return '마지막 합격 상태와 내용이 같아 되돌리지 않음', 'not put back: same as the last good version', None
    git('merge', '-q', '--ff-only', 'origin/main')
    git('checkout', GOOD, '--', *RESTORED)
    good = git('rev-parse', '--short', GOOD)
    git('commit', '-q', '-m', f'Put back the last page that passed the checks ({good})')
    git('push', '-q', 'origin', 'HEAD:main')
    run('gh', 'api', '-X', 'POST', f'repos/{REPO}/pages/builds')
    if wait_published(limits['C4'][2][0]) is not None and check_drawing(limits['C9'][2])[0]:
        return f'{good}의 내용으로 되돌렸고, 다시 검사해 합격함', f'put back {good}, which passed again', True
    return f'{good}의 내용으로 되돌렸지만 아직 불합격임. 직접 확인해야 함', f'put back {good}, still broken', False


def mark_good():
    """Move the tag to the commit that was checked."""
    git('tag', '-f', GOOD)
    git('push', '-q', '-f', 'origin', f'refs/tags/{GOOD}')


def report(limits, result, done):
    """Open, update or close the one issue about failed checks."""
    def gh(*args):
        return run('gh', *args, '--repo', REPO).decode('utf-8').strip()

    bad = [c for c in result if not result[c][0]]
    link = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{REPO}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    found = json.loads(gh('issue', 'list', '--label', LABEL, '--state', 'open', '--json', 'number,title') or '[]')
    if not bad:
        for issue in found:
            gh('issue', 'close', str(issue['number']), '--comment', f'모든 기준에 합격했습니다. [실행 기록]({link})')
        return
    title = '운영 검사 불합격: ' + ', '.join(bad)
    table = ['| # | 지표 | 한계값 | 측정값 | 대응 |', '|---|---|---|---|---|']
    table += [f'| {c} | {limits[c][0]} | {limits[c][1]} | {result[c][1].replace("|", "/")} | {limits[c][3]} |' for c in bad]
    text = '\n'.join(table + ([f'\n되돌리기: {done}'] if done else [])
                     + [f'\n[실행 기록]({link}) · [합격 기준](https://github.com/{REPO}/blob/main/OPERATIONS-SPEC.md#4-acceptance-criteria-합격-기준)'])
    if not found:
        gh('label', 'create', LABEL, '--force', '--color', 'c6613f', '--description', 'Failed operations checks')
        gh('issue', 'create', '--title', title, '--body', text, '--label', LABEL, '--assignee', OWNER)
    elif found[0]['title'] != title or done:
        gh('issue', 'edit', str(found[0]['number']), '--title', title)
        gh('issue', 'comment', str(found[0]['number']), '--body', text)


def after(limits, expires):
    result = judge(limits, expires)
    done, response, verified = '', '', None
    if result['C4'][0]:
        if result['C9'][0]:
            mark_good()
        elif '되돌리기' in limits['C9'][3]:
            try:
                done, response, verified = roll_back(limits)
            except Exception as e:
                done, response = f'되돌리지 못함 ({e})', 'could not put the last good version back'
    for c, (good, seen) in result.items():
        print('ok  ' if good else 'FAIL', c, limits[c][0], '|', limits[c][1], '|', seen)
    print(done)
    report(limits, result, done)
    hand_over(limits, result, response, verified)


def hand_over(limits, result, response, verified):
    """Give the record of this check to the next step, and say whether anything is new since the last record."""
    log = json.loads((ROOT / 'log.json').read_text(encoding='utf-8'))
    last = next((e['check'] for e in log if 'check' in e), {'failed': []})
    bad = [{'id': c, 'name': NAMES[c], 'seen': result[c][1]} for c in result if not result[c][0]]
    for f in bad:
        if f['id'] == 'C1':
            f['due'] = '{:02d}:{:02d}'.format(*limits['C1'][2])
    spec, operations = versions()
    record = {'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'spec': spec, 'operations': operations,
              'passed': len(result) - len(bad), 'failed': bad}
    if response:
        record['response'] = response
    if verified is not None:
        record['verified'] = verified
    changed = bool(response) or {f['id'] for f in bad} != {f['id'] for f in last['failed']}
    if out := os.environ.get('GITHUB_OUTPUT'):
        with open(out, 'a', encoding='utf-8') as file:
            file.write(f"record={json.dumps(record, ensure_ascii=False)}\nchanged={'yes' if changed else 'no'}\n"
                       f"diagnose={'yes' if changed and bad else 'no'}\n")


if __name__ == '__main__':
    spec = read_spec()
    before(spec[0]) if sys.argv[1] == 'before' else after(*spec)
