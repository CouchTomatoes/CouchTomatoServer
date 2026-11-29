"""
Announcements: answers `cp.messages`, which the notification bar asks for every 12 hours
(notifications/core/main.py checkMessages). It used to be answered by the CouchPotato API's /messages/,
a fixed message file on api.couchpota.to, which is now a parked ad domain. The project's own GitHub
Releases feed takes its place: each new release becomes one notice in the same bar, linking its notes.

checkMessages shows every message whose `time` is newer than the last one it showed, so this returns:
  - on the very first check (last_check 0): only the newest release, not the whole history;
  - later: the releases published since, newest MAX_NEW at most, so a long-offline install is not flooded.
Drafts and pre-releases are never announced. A failed fetch returns [] and the next check tries again.
"""
import calendar
import json
import time

from couchpotato.core.event import addEvent
from couchpotato.core.logger import CPLog
from couchpotato.core.plugins.base import Plugin


log = CPLog(__name__)

autoload = 'Announcements'

RELEASES_URL = 'https://api.github.com/repos/CouchTomatoes/CouchTomatoServer/releases?per_page=10'
MAX_NEW = 3
TIMEOUT = (3, 15)  # short connect: a dead IPv6 route must not stall the first call (memory dead-ipv6)


def publishedTime(value):
    """ GitHub's '2026-11-28T22:56:01Z' as epoch seconds, or 0 when it can't be read """
    try:
        return calendar.timegm(time.strptime(value, '%Y-%m-%dT%H:%M:%SZ'))
    except (TypeError, ValueError):
        return 0


def toMessages(releases, last_check = 0):
    """ The notification-bar messages for a GitHub releases list, newest first """
    found = []
    for release in releases if isinstance(releases, list) else []:
        if not isinstance(release, dict) or release.get('draft') or release.get('prerelease'):
            continue
        published = publishedTime(release.get('published_at'))
        name = release.get('name') or release.get('tag_name')
        if not published or not name or published <= last_check:
            continue
        found.append({
            'time': published,
            'message': 'CouchTomato %s released: %s' % (name, release.get('html_url') or ''),
            'important': False,
        })

    found.sort(key = lambda m: m['time'], reverse = True)
    return found[:1] if not last_check else found[:MAX_NEW]


class Announcements(Plugin):

    releases_url = RELEASES_URL

    def __init__(self):
        addEvent('cp.messages', self.getMessages)

    def getMessages(self, last_check = 0):
        try:
            data = self.urlopen(self.releases_url, timeout = TIMEOUT, show_error = False,
                                headers = {'Accept': 'application/vnd.github+json'})
            if isinstance(data, bytes):
                data = data.decode('utf-8', 'replace')  # explicit; toUnicode() returned the b'...' repr before #151
            releases = json.loads(data) if data else []
        except Exception as e:
            log.debug('Announcements could not read the releases feed: %s', e)
            return []

        return toMessages(releases, last_check)
