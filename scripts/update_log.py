"""Add this run of the workflow, and the new versions of the page, to log.json (SPEC.md 2.5 and OPERATIONS-SPEC.md 3.4).

What a run changed is the difference between the data at BASE, where the run started, and the data now.
With --check it adds the result of the operations checks to the entry of the run instead (3.10).
"""
import json, os, re, subprocess, sys
from datetime import datetime, timezone

from new_folders import ROOT, read_cards

FILE = ROOT / 'log.json'
KEEP = 300  # entries
NAMES = 10  # per line
KINDS = {'schedule': 'scheduled', 'workflow_dispatch': 'manual', 'push': 'push'}
STEPS = {'UPDATE': 'data', 'CARDS': 'folder cards', 'EXCERPTS': 'excerpts'}


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], check=True, capture_output=True, encoding='utf-8').stdout


def show(commit, name):
    """The file at that commit, or None when it was not there yet."""
    done = subprocess.run(['git', '-C', str(ROOT), 'show', f'{commit}:{name}'], capture_output=True, encoding='utf-8')
    return done.stdout if done.returncode == 0 else None


def posts(data):
    """{post: (title, contents of its files)}. The English and Korean files of a post are one post."""
    found = {}
    for repo, listed in data['repos'].items():
        for i, (path, title) in enumerate(listed['d'].items()):
            korean = path.endswith('-ko.md')
            old = found.get(key := repo + '/' + re.sub(r'(-ko)?\.md$', '', path), (title, {}))
            found[key] = (old[0] if korean else title, {**old[1], korean: listed['b'][i] if 'b' in listed else None})
    return found


def changes(base, head):
    """[(count, one thing, what happened, names)] between two commits."""
    def both(name):
        old, new = show(base, name), show(head, name)
        return (json.loads(old), json.loads(new)) if old and new else None

    rows = []
    if pair := both('notes.json'):
        old, new = map(posts, pair)
        known = all('b' in listed for data in pair for listed in data['repos'].values())
        for what, keys, source in (('added', new.keys() - old.keys(), new),
                                   ('changed', {k for k in new.keys() & old.keys() if known and new[k][1] != old[k][1]}, new),
                                   ('removed', old.keys() - new.keys(), old)):
            rows.append((len(keys), 'post', what, sorted((source[k][0] for k in keys), key=str.casefold)))
    old, new = (read_cards(show(c, 'index.html')) for c in (base, head))
    cards = sorted(f'{r}/{f}' for r in new for f in new[r].keys() - old.get(r, {}).keys())
    rows.append((len(cards), 'folder card', 'added', cards))
    if pair := both('excerpts.json'):
        old, new = pair
        rows.append((sum(old.get(k) != v for k, v in new.items()), 'excerpt', 'written', []))
        rows.append((len(old.keys() - new.keys()), 'excerpt', 'removed', []))
    if pair := both('contributions.json'):
        old, new = (sum(int(n or 0) for _, counts in data['years'].values() for n in counts.split(',')) for data in pair)
        rows.append((max(0, new - old), 'contribution', 'added', []))
    return [row for row in rows if row[0]]


def started_by(event):
    """Who started a daily update: claude, github or person."""
    return {'by': os.environ.get('BY') or 'github'} if event == 'schedule' else {}


def run_entry(at, event, base, head, failed):
    """The entry of one run, or None for a run after a push that changed nothing."""
    rows = changes(base, head)
    if event == 'push' and not rows and not failed:
        return None
    entry = {'at': at, 'kind': KINDS[event], **started_by(event), 'n': sum(row[0] for row in rows),
             'changes': [{'text': f"{n} {thing}{'' if n == 1 else 's'} {what}", 'names': names[:NAMES]} for n, thing, what, names in rows]}
    return {**entry, 'failed': failed} if failed else entry


def new_versions(after):
    """The versions of the page above this number, each at the commit that brought it."""
    found = {}
    for line in git('log', '--format=%H %ct %s', 'HEAD', '--', 'index.html').splitlines():  # newest first
        commit, seconds, subject = line.split(' ', 2)
        version = re.search(r'id="ver">Version (\d+)', show(commit, 'index.html'))
        if not version or int(version[1]) <= after:
            break
        at = datetime.fromtimestamp(int(seconds), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        found[int(version[1])] = {'at': at, 'kind': 'page', 'version': int(version[1]), 'text': re.sub(r' \(Version \d+\)$', '', subject)}
    return list(found.values())


def add_check(log, at, event, record, cause, changed):
    """Put the record in the entry of this run. A run without an entry gets one only when the record says something new."""
    if cause:
        record = {**record, 'cause': cause}
    entry = next((e for e in log if e['at'] == at and e['kind'] == KINDS[event]), None)
    if entry:
        entry['check'] = record
    elif changed:
        log.append({'at': at or record['at'], 'kind': KINDS[event], **started_by(event), 'n': 0, 'changes': [], 'check': record})


def read():
    return json.loads(FILE.read_text(encoding='utf-8')) if FILE.exists() else []


def store(log):
    log += new_versions(max((e['version'] for e in log if e['kind'] == 'page'), default=0))
    log.sort(key=lambda e: e['at'], reverse=True)
    FILE.write_text(json.dumps(log[:KEEP], ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__' and '--check' in sys.argv:
    log = read()
    add_check(log, os.environ['AT'], os.environ['EVENT'], json.loads(os.environ['RECORD']), os.environ.get('CAUSE'), os.environ['CHANGED'] == 'yes')
    store(log)
elif __name__ == '__main__':
    failed = [name for step, name in STEPS.items() if os.environ[step] == 'failure']
    entry = run_entry(os.environ['AT'], os.environ['EVENT'], os.environ['BASE'], 'HEAD', failed)
    print(entry or 'nothing changed')
    store(read() + ([entry] if entry else []))
