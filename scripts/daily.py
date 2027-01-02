"""Decide whether the daily update starts now (OPERATIONS-SPEC.md 3.1). daily.yml runs this every hour."""
import json, os, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HOUR = 4  # in Austin
LOG = Path(__file__).resolve().parent.parent / 'log.json'


def decide(now, log):
    """(start the update?, seconds to wait first). now is the time in Austin."""
    start = now.replace(hour=HOUR, minute=0, second=0, microsecond=0)
    if now < start:
        wait = start.timestamp() - now.timestamp()
        return (True, wait) if wait <= 3600 else (False, 0)
    done = any(e['kind'] == 'scheduled' and 'data' not in e.get('failed', [])
               and datetime.strptime(e['at'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc) >= start for e in log)
    return not done, 0


def running():
    """Whether an earlier run of daily.yml is still on the daily update. It writes log.json only near its end."""
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/daily.yml/runs?per_page=30"
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN']})
    try:
        with urllib.request.urlopen(request, timeout=40) as r:
            return any(run['id'] < int(os.environ['GITHUB_RUN_ID']) and run['status'] != 'completed' and run['event'] != 'push' for run in json.load(r)['workflow_runs'])
    except Exception as e:  # updating twice is better than not at all
        print(f'::warning::could not look for other runs: {e}', flush=True)
        return False


if __name__ == '__main__':
    now = datetime.now(ZoneInfo('America/Chicago'))
    due, wait = (True, 0) if os.environ['EVENT'] == 'push' else decide(now, json.loads(LOG.read_text(encoding='utf-8')))
    if due and not wait and os.environ['EVENT'] != 'push' and running():
        due = False
    print(f'{now:%Y-%m-%d %H:%M} in Austin:', f'start in {wait:.0f} s' if due else 'nothing to do', flush=True)
    time.sleep(wait)
    if due:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            out.write('due=yes\n')
