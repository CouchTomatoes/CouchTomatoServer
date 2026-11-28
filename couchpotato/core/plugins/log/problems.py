# Logs -> Problems (board #109): the errors and warnings of the last N hours, grouped so one failing
# site that logged 37 times shows as one card "37x" instead of 37 lines.
# Pure functions (no Env), so the grouping is unit-tested on its own: tests/test_log_problems.py.

import re
from datetime import datetime, timedelta

PROBLEM_TYPES = ('ERROR', 'WARNING', 'CRITICAL')
MAX_LINES_PER_GROUP = 20

_source_re = re.compile(r'^\s*\[([^\]]+)\]\s*')
_url_re = re.compile(r'(?:https?|ftp)://([^/\s:\'"]+)[^\s\'"]*?(?=[.,:;)]*(?:\s|$|[\'"]))', re.I)
_quoted_re = re.compile(r'"[^"]*"|\'[^\']*\'')
_hex_re = re.compile(r'\b0x[0-9a-f]+\b', re.I)  # object addresses: <... object at 0x108c7b550>
_number_re = re.compile(r'\d+')
_traceback_re = re.compile(r':?\s*Traceback \(most recent call last\):\s*$')


def parseTime(stamp, now):
    """The log writes 'MM-DD HH:MM:SS' with no year: take this year, or last year if that lands in the future."""
    try:
        when = datetime.strptime('%s %s' % (now.year, stamp), '%Y %m-%d %H:%M:%S')
    except ValueError:
        return None
    if when > now + timedelta(days = 1):
        when = when.replace(year = when.year - 1)
    return when


def splitMessage(message):
    """-> (source, title, detail). Source is the [module] tag, title the first line without it,
    detail the last line of a traceback (the exception itself) when there is one."""
    lines = [l for l in (message or '').replace('\r', '').split('\n') if l.strip()]
    first = lines[0] if lines else ''
    source = ''
    m = _source_re.match(first)
    if m:
        source = m.group(1)
        first = first[m.end():]
    title = _traceback_re.sub('', first).strip() or first.strip()
    detail = lines[-1].strip() if len(lines) > 1 else ''
    return source, title, detail


def groupKey(source, title):
    """Same problem, different URL path / id / quoted name -> same key."""
    text = _url_re.sub(lambda m: m.group(1), title)
    text = _quoted_re.sub('"…"', text)
    text = _hex_re.sub('0x#', text)
    text = _number_re.sub('#', text)
    return '%s|%s' % (source, text[:160])


def readableTitle(title):
    """Long URLs (query strings, masked keys) -> just the host; the full lines are behind "Show lines"."""
    return _url_re.sub(lambda m: m.group(1), title)


def shortSource(source):
    """'couchpotato.core.media._base.providers.torrent.magnetdl' -> 'torrent.magnetdl'."""
    parts = [p for p in source.split('.') if p and p not in ('couchpotato', 'core', 'main', '_base', 'base')]
    return '.'.join(parts[-2:]) if parts else source


def groupProblems(lines, now, hours = 24):
    """lines: [{'time', 'type', 'message'}] in any order. Returns groups, newest problem first:
    [{'key', 'type', 'source', 'title', 'detail', 'count', 'first', 'last', 'last_ago', 'lines': [...]}]"""
    since = now - timedelta(hours = hours)
    groups = {}
    for line in lines:
        kind = (line.get('type') or '').upper()
        if kind not in PROBLEM_TYPES:
            continue
        when = parseTime(line.get('time') or '', now)
        if when is None or when < since:
            continue
        source, title, detail = splitMessage(line.get('message'))
        key = groupKey(source, title)
        g = groups.get(key)
        if not g:
            g = groups[key] = {'key': key, 'type': kind, 'source': shortSource(source), 'title': readableTitle(title),
                               'detail': detail, 'count': 0, 'first': when, 'last': when, 'lines': []}
        g['count'] += 1
        if kind == 'ERROR' or kind == 'CRITICAL':
            g['type'] = 'ERROR'
        if when >= g['last']:
            g['last'] = when
            g['title'], g['detail'] = readableTitle(title), detail
        if when < g['first']:
            g['first'] = when
        g['lines'].append((when, line))

    result = []
    for g in groups.values():
        g['lines'].sort(key = lambda x: x[0])
        g['lines'] = [l for _, l in g['lines'][-MAX_LINES_PER_GROUP:]]
        g['last_ago'] = max(0, int((now - g['last']).total_seconds()))
        g['first'] = g['first'].strftime('%m-%d %H:%M:%S')
        g['last'] = g['last'].strftime('%m-%d %H:%M:%S')
        result.append(g)
    result.sort(key = lambda g: (g['last_ago'], -g['count']))
    return result
