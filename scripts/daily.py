"""Decide whether the daily update starts now (OPERATIONS-SPEC.md 3.1). daily.yml runs this every hour."""
import json, os, time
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


if __name__ == '__main__':
    now = datetime.now(ZoneInfo('America/Chicago'))
    due, wait = (True, 0) if os.environ['EVENT'] == 'push' else decide(now, json.loads(LOG.read_text(encoding='utf-8')))
    print(f'{now:%Y-%m-%d %H:%M} in Austin:', f'start in {wait:.0f} s' if due else 'nothing to do', flush=True)
    time.sleep(wait)
    if due:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            out.write('due=yes\n')
