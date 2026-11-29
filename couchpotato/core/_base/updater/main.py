import json
import os
import shutil
import sys
import tarfile
import time
import traceback
import zipfile
from datetime import datetime
from threading import RLock, Thread
import re

from couchpotato.api import addApiView
from couchpotato.core.event import addEvent, fireEvent, fireEventAsync
from couchpotato.core.helpers.encoding import sp
from couchpotato.core.helpers.variable import removePyc, tryInt
from couchpotato.core.logger import CPLog
from couchpotato.core.plugins.base import Plugin
from couchpotato.environment import Env
from dateutil.parser import parse
import git
import requests
import update_guard
import version
from six.moves import filter


log = CPLog(__name__)


class Updater(Plugin):

    available_notified = False
    _lock = RLock()
    last_check = 'updater.last_checked'

    def __init__(self):

        if Env.get('desktop'):
            self.updater = DesktopUpdater()
        elif os.environ.get('COUCHTOMATO_DOCKER'):
            self.updater = DockerUpdater()
        elif getattr(sys, 'frozen', False):
            self.updater = FrozenUpdater()
        elif os.path.isdir(os.path.join(Env.get('app_dir'), '.git')):
            git_default = 'git'
            git_command = self.conf('git_command', default = git_default)
            git_command = git_command if git_command != git_default and (os.path.isfile(git_command) or re.match('^[a-zA-Z0-9_/\\.\\-]+$', git_command)) else git_default
            self.updater = GitUpdater(git_command)
        else:
            self.updater = SourceUpdater()

        addEvent('app.load', self.logVersion, priority = 10000)
        addEvent('app.load', self.setCrons)
        addEvent('app.load', self.confirmUpdate, priority = 1000)
        addEvent('updater.info', self.info)

        addApiView('updater.info', self.info, docs = {
            'desc': 'Get updater information',
            'return': {
                'type': 'object',
                'example': """{
        'last_check': "last checked for update",
        'update_version': "available update version or empty",
        'version': current_cp_version
}"""}
        })
        addApiView('updater.update', self.doUpdateView)
        addApiView('updater.check', self.checkView, docs = {
            'desc': 'Check for available update',
            'return': {'type': 'see updater.info'}
        })

        addEvent('setting.save.updater.enabled.after', self.setCrons)

    def logVersion(self):
        info = self.info()
        log.info('=== VERSION %s, using %s ===', (info.get('version', {}).get('repr', 'UNKNOWN'), self.updater.getName()))

    def setCrons(self):

        fireEvent('schedule.remove', 'updater.check', single = True)
        if self.isEnabled():
            fireEvent('schedule.interval', 'updater.check', self.autoUpdate, hours = 24)
            self.autoUpdate()  # Check after enabling

    def autoUpdate(self):
        do_check = True

        try:
            last_check = tryInt(Env.prop(self.last_check, default = 0))
            now = tryInt(time.time())
            do_check = last_check < now - 43200

            if do_check:
                Env.prop(self.last_check, value = now)
        except:
            log.error('Failed checking last time to update: %s', traceback.format_exc())

        if do_check and self.isEnabled() and self.check() and self.automatic() and not self.updater.update_failed:

            if self.updater.doUpdate():
                # The "updated" notification waits until the new version has answered (confirmUpdate)
                fireEventAsync('app.restart')

                return True

        return False

    def check(self, force = False):
        if not force and self.isDisabled():
            return

        if self.updater.check():
            if not self.available_notified and self.conf('notification') and not self.automatic():
                info = self.updater.info()
                version_date = datetime.fromtimestamp(info['update_version']['date'])
                message = 'A new update with hash "%s" is available, this version is from %s' % (info['update_version']['hash'], version_date)
                if not self.updater.can_update:
                    message += '. ' + self.updater.how_to_update
                fireEvent('updater.available', message = message, data = info)
                self.available_notified = True
            return True

        return False

    def automatic(self):
        """ Automatic updates only where the updater can replace its own files (not inside a Docker image). """
        return bool(self.conf('automatic')) and self.updater.can_update

    def confirmUpdate(self):
        """ After an automatic update: report a rollback, or confirm the new version once its own API answers. """
        app_dir = Env.get('app_dir')

        rolled_back = update_guard.take_rollback(app_dir)
        if rolled_back:
            message = 'CouchTomato: the update to %s was rolled back to %s, because %s.' % (rolled_back['version'][:8], rolled_back['previous'][:8], rolled_back['reason'])
            log.error(message)
            fireEvent('updater.failed', message, data = rolled_back)

        if not update_guard.pending(app_dir):
            return

        def check_health():
            host = Env.setting('host', default = '0.0.0.0')
            if host.startswith('unix:'):
                answered = True
            else:
                host = '127.0.0.1' if host in ('', '0.0.0.0', '::') else host
                scheme = 'https' if Env.setting('ssl_cert') and Env.setting('ssl_key') else 'http'
                url_base = ('/' + Env.setting('url_base').strip('/')) if Env.setting('url_base') else ''
                url = '%s://%s:%s%s/api/%s/app.available' % (scheme, host, Env.setting('port', default = 5050), url_base, Env.setting('api_key'))

                answered = False
                for attempt in range(18):
                    try:
                        if requests.get(url, timeout = 10, verify = False).json().get('success'):
                            answered = True
                            break
                    except:
                        pass
                    time.sleep(10)

            if not answered:
                log.error('The updated version did not answer its own API; it will be rolled back if that lasts %s', update_guard._duration(update_guard.CONFIRM_SECONDS))
                return

            state = update_guard.confirm(app_dir)
            if state:
                log.info('Update to %s confirmed: the API answers', state['version'][:8])
                if self.conf('notification'):
                    fireEvent('updater.updated', 'CouchTomato: updated to %s, and it answers.' % state['version'][:8], data = state)

        Thread(target = check_health, name = 'updater.confirm').start()

    def info(self, **kwargs):
        self._lock.acquire()

        info = {}
        try:
            info = self.updater.info()
        except:
            log.error('Failed getting updater info: %s', traceback.format_exc())

        self._lock.release()

        return info

    def checkView(self, **kwargs):
        return {
            'update_available': self.check(force = True),
            'info': self.updater.info()
        }

    def doUpdateView(self, **kwargs):

        self.check()
        if not self.updater.can_update:
            # Docker / the installed app: "success" here would block the page waiting for a restart that never comes
            log.info(self.updater.how_to_update)
            return {'success': False, 'message': self.updater.how_to_update}
        if not self.updater.update_version:
            log.error('Trying to update when no update is available.')
            success = False
        else:
            success = self.updater.doUpdate()
            if success:
                fireEventAsync('app.restart')

            # Assume the updater handles things
            if not success:
                success = True

        return {
            'success': success
        }

    def doShutdown(self, *args, **kwargs):
        if not Env.get('dev') and not Env.get('desktop'):
            removePyc(Env.get('app_dir'), show_logs = False)

        return super(Updater, self).doShutdown(*args, **kwargs)


class BaseUpdater(Plugin):

    # Where updates come from. Source installs download this repo's branch; the git updater follows the
    # checkout's own origin, so these also name the repo in the version line and the changelog link.
    repo_user = 'CouchTomatoes'
    repo_name = 'CouchTomatoServer'
    branch = version.BRANCH

    version = None
    can_update = True     # False: the app can't replace itself (Docker); it only reports new versions
    how_to_update = ''
    update_failed = False
    update_version = None
    last_check = 0

    def doUpdate(self):
        pass

    def info(self):

        current_version = self.getVersion()

        return {
            'last_check': self.last_check,
            'update_version': self.update_version,
            'version': current_version,
            'repo_name': '%s/%s' % (self.repo_user, self.repo_name),
            'branch': current_version.get('branch', self.branch),
            'can_update': self.can_update,
            'how_to_update': self.how_to_update,
        }

    def getVersion(self):
        pass

    def check(self):
        pass


class GitUpdater(BaseUpdater):

    old_repo = 'RuudBurger/CouchPotatoServer'
    new_repo = 'CouchPotato/CouchPotatoServer'

    def __init__(self, git_command):
        if git_command and git_command != 'git':
            git.refresh(git_command)
        self.repo = git.Repo(Env.get('app_dir'))

        remote_name = 'origin'
        remote = self.repo.remote(remote_name)
        if self.old_repo in remote.url:
            log.info('Changing repo to new github organization: %s -> %s', (self.old_repo, self.new_repo))
            new_url = remote.url.replace(self.old_repo, self.new_repo)
            self.repo.git.remote('set-url', remote_name, new_url)

    def doUpdate(self):

        app_dir = Env.get('app_dir')
        try:
            previous = self.repo.head.commit.hexsha
            log.info('Updating to latest version')
            self.repo.remote().pull(ff_only = True)
            current = self.repo.head.commit.hexsha
            if current == previous:
                return False

            requirements_changed = bool(self.repo.git.diff('--name-only', previous, current, '--', 'requirements.txt'))
            if requirements_changed:
                log.info('requirements.txt changed, installing packages')
                if not update_guard.install_requirements(app_dir):
                    self.repo.git.reset('--hard', previous)
                    update_guard.mark_bad(app_dir, current)
                    message = 'CouchTomato: the update to %s was rolled back to %s, because installing its packages failed.' % (current[:8], previous[:8])
                    log.error(message)
                    fireEvent('updater.failed', message, data = {'version': current, 'previous': previous, 'reason': 'installing its packages failed'})
                    self.update_failed = True
                    return False

            update_guard.mark_pending(app_dir, previous, current, requirements_changed)
            return True
        except:
            log.error('Failed updating via GIT: %s', traceback.format_exc())

        self.update_failed = True

        return False

    def getVersion(self):

        if not self.version:

            hash = None
            date = None
            branch = self.branch

            try:
                output = self.repo.head.commit  # Yes, please
                log.debug('Git version output: %s', output.hexsha)

                hash = output.hexsha[:8]
                date = output.committed_date
                branch = self.repo.active_branch.name
            except Exception as e:
                log.error('Failed using GIT updater, running from source, you need to have GIT installed. %s', e)

            self.version = {
                'repr': 'git:(%s:%s % s) %s (%s)' % (self.repo_user, self.repo_name, branch, hash or 'unknown_hash', datetime.fromtimestamp(date) if date else 'unknown_date'),
                'hash': hash,
                'date': date,
                'type': 'git',
                'branch': branch
            }

        return self.version

    def check(self):

        if self.update_version:
            return True

        log.info('Checking for new version on github for %s', self.repo_name)
        if not Env.get('dev'):
            try:
                self.repo.remote().fetch()
            except git.GitCommandError as e:
                # Usually no network yet (boot) or GitHub unreachable: try again at the next check
                log.warning('Could not check GitHub for updates, will retry later: %s', (e.stderr or str(e)).strip())
                return False

        current_branch = self.repo.active_branch.name

        for branch in self.repo.remote('origin').refs:
            if current_branch == branch.remote_head:

                local = self.repo.head.commit
                remote = branch.commit

                log.debug('Versions, local:%s, remote:%s', (local.hexsha[:8], remote.hexsha[:8]))

                if update_guard.is_bad(Env.get('app_dir'), remote.hexsha):
                    log.info('Not updating to %s: it was rolled back before', remote.hexsha[:8])
                    break

                if local.committed_date < remote.committed_date:
                    log.info('New version on GitHub: %s (running %s)', (remote.hexsha[:8], local.hexsha[:8]))
                    self.update_version = {
                        'hash': remote.hexsha[:8],
                        'date': remote.committed_date,
                    }
                    return True

                # Say so: a silent check reads the same as a check that never ran
                log.info('Up to date: running %s, GitHub %s %s', (local.hexsha[:8], branch.remote_head, remote.hexsha[:8]))

        self.last_check = time.time()
        return False


class SourceUpdater(BaseUpdater):

    def __init__(self):

        # Create version file in cache
        self.version_file = os.path.join(Env.get('cache_dir'), 'version')
        if not os.path.isfile(self.version_file):
            self.createFile(self.version_file, json.dumps(self.latestCommit()))

    def doUpdate(self):

        try:
            download_data = self.sourceUrl()
            destination = os.path.join(Env.get('cache_dir'), self.update_version.get('hash')) + '.' + download_data.get('type')

            extracted_path = os.path.join(Env.get('cache_dir'), 'temp_updater')
            destination = fireEvent('file.download', url = download_data.get('url'), dest = destination, single = True)

            # Cleanup leftover from last time
            if os.path.isdir(extracted_path):
                self.removeDir(extracted_path)
            self.makeDir(extracted_path)

            # Extract
            if download_data.get('type') == 'zip':
                zip_file = zipfile.ZipFile(destination)
                zip_file.extractall(extracted_path)
                zip_file.close()
            else:
                tar = tarfile.open(destination)
                tar.extractall(path = extracted_path)
                tar.close()

            os.remove(destination)

            if self.replaceWith(os.path.join(extracted_path, os.listdir(extracted_path)[0])):
                self.removeDir(extracted_path)

                # Write update version to file
                self.createFile(self.version_file, json.dumps(self.update_version))

                return True
        except:
            log.error('Failed updating: %s', traceback.format_exc())

        self.update_failed = True
        return False

    def replaceWith(self, path):
        path = sp(path)
        app_dir = Env.get('app_dir')
        data_dir = Env.get('data_dir')

        # Get list of files we want to overwrite
        removePyc(app_dir)
        existing_files = []
        for root, subfiles, filenames in os.walk(app_dir):
            for filename in filenames:
                existing_files.append(os.path.join(root, filename))

        for root, subfiles, filenames in os.walk(path):
            for filename in filenames:
                fromfile = os.path.join(root, filename)
                tofile = os.path.join(app_dir, fromfile.replace(path + os.path.sep, ''))

                if not Env.get('dev'):
                    try:
                        if os.path.isfile(tofile):
                            os.remove(tofile)

                        dirname = os.path.dirname(tofile)
                        if not os.path.isdir(dirname):
                            self.makeDir(dirname)

                        shutil.move(fromfile, tofile)
                        try:
                            existing_files.remove(tofile)
                        except ValueError:
                            pass
                    except:
                        log.error('Failed overwriting file "%s": %s', (tofile, traceback.format_exc()))
                        return False

        for still_exists in existing_files:

            if data_dir in still_exists:
                continue

            try:
                os.remove(still_exists)
            except:
                log.error('Failed removing non-used file: %s', traceback.format_exc())

        return True

    def removeDir(self, path):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
        except OSError as inst:
            os.chmod(inst.filename, 0o777)
            self.removeDir(path)

    def getVersion(self):

        if not self.version:
            try:
                f = open(self.version_file, 'r')
                output = json.loads(f.read())
                f.close()

                log.debug('Source version output: %s', output)
                self.version = output
                self.version['type'] = 'source'
                self.version['repr'] = 'source:(%s:%s % s) %s (%s)' % (self.repo_user, self.repo_name, self.branch, output.get('hash', '')[:8], datetime.fromtimestamp(output.get('date', 0)))
            except Exception as e:
                log.error('Failed using source updater. %s', e)
                return {}

        return self.version

    def check(self):

        current_version = self.getVersion()

        try:
            latest = self.latestCommit()

            if latest.get('hash') != current_version.get('hash') and latest.get('date') >= current_version.get('date'):
                self.update_version = latest

            self.last_check = time.time()
        except:
            log.error('Failed updating via source: %s', traceback.format_exc())

        return self.update_version is not None

    def sourceUrl(self):
        """ GitHub's own tarball of the branch; this used to be asked of the CouchTomato API. """
        return {
            'url': 'https://codeload.github.com/%s/%s/tar.gz/%s' % (self.repo_user, self.repo_name, self.branch),
            'type': 'tar.gz',
        }

    def latestCommit(self):
        try:
            url = 'https://api.github.com/repos/%s/%s/commits?per_page=1&sha=%s' % (self.repo_user, self.repo_name, self.branch)
            data = self.getCache('github.commit', url = url)
            commit = json.loads(data)[0]

            return {
                'hash': commit['sha'],
                'date': int(time.mktime(parse(commit['commit']['committer']['date']).timetuple())),
            }
        except Exception as e:
            # Offline or GitHub unreachable; urlopen already logged why
            log.warning('Failed getting latest commit from github: %s', e)

        return {}


class DockerUpdater(SourceUpdater):
    """ Inside the official Docker image the code is part of the image, so the app never overwrites itself:
    a self-update would vanish on the next container re-create. It still checks GitHub and says how to update.
    The image's commit and date are baked in at build time (docker-version.json), so the version is exact. """

    can_update = False
    how_to_update = 'Running in Docker: update by pulling the new image (docker compose pull && docker compose up -d).'
    baked_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))), 'docker-version.json')

    def __init__(self):
        if os.path.isfile(self.baked_file):
            self.version_file = self.baked_file
        else:
            super(DockerUpdater, self).__init__()

    def doUpdate(self):
        log.info(self.how_to_update)
        return False

    def getVersion(self):
        output = super(DockerUpdater, self).getVersion()
        if output and output.get('type') != 'docker':
            output['type'] = 'docker'
            output['repr'] = output['repr'].replace('source:', 'docker:', 1)
        return output


def versionTuple(tag):
    """ 'v4.0.83' -> (4, 0, 83); anything else -> None """
    match = re.match(r'^v?(\d+)\.(\d+)\.(\d+)$', (tag or '').strip())
    return tuple(int(x) for x in match.groups()) if match else None


class FrozenUpdater(BaseUpdater):
    """ A built app (the macOS .dmg, Linux AppImage, Windows installer/zip — PyInstaller, sys.frozen).
    It can't replace itself: its Python and pip packages are frozen inside it, and on macOS rewriting
    the signed .app would break its signature. So it reports the version it was built as (baked into
    build-version.json by packaging/couchtomato.spec), checks GitHub Releases for a newer one and says
    where to download it. """

    can_update = False
    releases_url = 'https://github.com/%s/%s/releases/latest' % (BaseUpdater.repo_user, BaseUpdater.repo_name)
    how_to_update = 'This is the installed app: download the new version from ' + releases_url

    def __init__(self):
        # The bundle root: version.py and build-version.json are both put there by the spec
        self.baked_file = os.path.join(os.path.dirname(os.path.abspath(version.__file__)), 'build-version.json')

    def doUpdate(self):
        log.info(self.how_to_update)
        return False

    def getVersion(self):
        if not self.version:
            output = {}
            try:
                with open(self.baked_file, 'r') as f:
                    output = json.loads(f.read())
            except Exception as e:
                log.error('Built app has no readable build-version.json: %s', e)

            tag = output.get('version')
            sha = output.get('hash') or ''
            output['type'] = 'app'
            output['repr'] = 'app:(%s:%s) %s%s' % (
                self.repo_user, self.repo_name, tag or 'dev build', (' %s' % sha[:8]) if sha else '')
            if output.get('date'):
                output['repr'] += ' (%s)' % datetime.fromtimestamp(output['date'])
            self.version = output

        return self.version

    def latestRelease(self):
        try:
            url = 'https://api.github.com/repos/%s/%s/releases/latest' % (self.repo_user, self.repo_name)
            release = json.loads(self.getCache('github.release', url = url))
            return {
                'version': release['tag_name'],
                'hash': release['tag_name'],
                'date': int(time.mktime(parse(release['published_at']).timetuple())),
                'url': release.get('html_url') or self.releases_url,
            }
        except Exception as e:
            log.warning('Failed getting the latest release from github: %s', e)

        return {}

    def check(self):
        current = versionTuple(self.getVersion().get('version'))
        try:
            latest = self.latestRelease()
            newest = versionTuple(latest.get('version'))
            # A dev build (no release version) is never told to "update" to an older release
            if current and newest and newest > current:
                self.update_version = latest
                self.how_to_update = 'This is the installed app: download %s from %s' % (latest['version'], latest['url'])
            self.last_check = time.time()
        except:
            log.error('Failed checking for a new release: %s', traceback.format_exc())

        return self.update_version is not None


class DesktopUpdater(BaseUpdater):

    def __init__(self):
        self.desktop = Env.get('desktop')

    def doUpdate(self):
        try:
            def do_restart(e):
                if e['status'] == 'done':
                    fireEventAsync('app.restart')
                elif e['status'] == 'error':
                    log.error('Failed updating desktop: %s', e['exception'])
                    self.update_failed = True

            self.desktop._esky.auto_update(callback = do_restart)
            return
        except:
            self.update_failed = True

        return False

    def info(self):
        return {
            'last_check': self.last_check,
            'update_version': self.update_version,
            'version': self.getVersion(),
            'branch': self.branch,
        }

    def check(self):
        current_version = self.getVersion()
        try:
            latest = self.desktop._esky.find_update()

            if latest and latest != current_version.get('hash'):
                self.update_version = {
                    'hash': latest,
                    'date': None,
                    'changelog': self.desktop._changelogURL,
                }

            self.last_check = time.time()
        except:
            log.error('Failed updating desktop: %s', traceback.format_exc())

        return self.update_version is not None

    def getVersion(self):
        return {
            'repr': 'desktop: %s' % self.desktop._esky.active_version,
            'hash': self.desktop._esky.active_version,
            'date': None,
            'type': 'desktop',
        }
