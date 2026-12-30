"""Save the public GitHub contribution calendar of every year to contributions.json."""
import json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER, FIRST_YEAR = 'ykim2718', 2016
OUT = Path(__file__).resolve().parent.parent / 'contributions.json'


def year_data(y):
    url = f'https://github.com/users/{USER}/contributions?from={y}-01-01&to={y}-12-31'
    with urllib.request.urlopen(url, timeout=40) as r:
        s = r.read().decode('utf-8')
    head = s[s.index('js-contribution-activity-description'):]
    total = int(re.search(r'([\d,]+)\s+contributions?\b', head).group(1).replace(',', ''))
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(\S+) contribution', s))
    days = {}
    for td in re.findall(r'<td[^>]*data-date=[^>]*>', s):
        attr = lambda a: re.search(rf'\s{a}="([^"]*)"', td).group(1)
        n = tips[attr('id')]
        days[attr('data-date')] = (0 if n == 'No' else int(n.replace(',', '')), attr('data-level'))
    dates = sorted(days)
    # Stop, and keep the previous file, if GitHub's page no longer reads as expected.
    if (dates[0], dates[-1]) != (f'{y}-01-01', f'{y}-12-31') or sum(n for n, _ in days.values()) != total:
        sys.exit(f'{y}: the calendar does not add up')
    levels = ''.join(days[d][1] for d in dates)
    counts = ','.join(str(days[d][0] or '') for d in dates).rstrip(',')
    return str(y), total, [levels, counts]


now = datetime.now(timezone.utc)
with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(year_data, range(FIRST_YEAR, now.year + 1)))
years = {y: d for y, total, d in rows if total}
if not years:
    sys.exit('no contributions found')
# The job runs just after midnight US Central; UTC-6 gives that date.
asof = (now - timedelta(hours=6)).strftime('%Y-%m-%d')
OUT.write_text(json.dumps({'asof': asof, 'years': years}, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
print(asof, {y: t for y, t, _ in rows if t})
