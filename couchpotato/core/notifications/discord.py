from couchpotato.core.logger import CPLog
from couchpotato.core.notifications.base import Notification
import json
import requests

log = CPLog(__name__)
autoload = 'Discord'


# The avatar Discord shows next to each message. It is fetched by Discord, so it must be a public
# URL: the icon that ships in this repo, served by GitHub.
DEFAULT_AVATAR = ('https://raw.githubusercontent.com/CouchTomatoes/CouchTomatoServer/main/'
                  'couchpotato/static/images/notify.couch.large.png')

# couchpota.to (the old default) is a parked domain that serves ads now; never hand it to Discord.
DEAD_AVATAR_HOSTS = ('couchpota.to',)


class Discord(Notification):
    required_confs = ('webhook_url',)

    def avatarUrl(self):
        url = (self.conf('avatar_url') or '').strip()
        if not url or any(host in url.lower() for host in DEAD_AVATAR_HOSTS):
            return DEFAULT_AVATAR
        return url

    def notify(self, message='', data=None, listener=None):
        for key in self.required_confs:
            if not self.conf(key):
                log.warning('Discord notifications are enabled, but '
                            '"{0}" is not specified.'.format(key))
                return False

        data = data or {}
        message = message.strip()

        if self.conf('include_imdb') and 'identifier' in data:
            template = ' http://www.imdb.com/title/{0[identifier]}/'
            message += template.format(data)

        headers = {'Content-Type': 'application/json'}
        payload = dict(content=message, username=self.conf('bot_name'), avatar_url=self.avatarUrl(),
                       tts=bool(self.conf('discord_tts')))
        try:
            r = requests.post(self.conf('webhook_url'), data=json.dumps(payload), headers=headers, timeout=30)
        except Exception as e:
            log.warning('Error sending to Discord: {0}'.format(e))
            return False

        if r.status_code >= 400:
            log.warning('Discord refused the message: HTTP {0} {1}'.format(r.status_code, r.text[:200]))
            return False
        return True


config = [{
    'name': 'discord',
    'groups': [
        {
            'tab': 'notifications',
            'list': 'notification_providers',
            'name': 'discord',
            'options': [
                {
                    'name': 'enabled',
                    'default': 0,
                    'type': 'enabler',
                },
                {
                    'name': 'webhook_url',
                    'description': (
                        'Your Discord authentication webhook URL.',
                        'Created under channel settings.'
                    )
                },
                {
                    'name': 'include_imdb',
                    'default': True,
                    'type': 'bool',
                    'descrpition': 'Include a link to the movie page on IMDB.'
                },
                {
                    'name': 'bot_name',
                    'description': 'Name of bot.',
                    'default': 'CouchTomato',
                    'advanced': True,
                },
                {
                    'name': 'avatar_url',
                    'description': 'URL to an image to use as the avatar for '
                                   'notifications.',
                    'default': DEFAULT_AVATAR,
                    'advanced': True,
                },
                {
                    'name': 'discord_tts',
                    'default': 0,
                    'type': 'bool',
                    'advanced': True,
                    'description': 'Send notification using text-to-speech.',
                },
                {
                    'name': 'on_snatch',
                    'default': 0,
                    'type': 'bool',
                    'advanced': True,
                    'description': 'Also send message when movie is snatched.',
                },
            ],
        }
    ],
}]
