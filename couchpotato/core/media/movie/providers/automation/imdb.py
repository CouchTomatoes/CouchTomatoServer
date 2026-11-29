import traceback
import re

from bs4 import BeautifulSoup
from couchpotato import fireEvent
from couchpotato.core.helpers.encoding import ss
from couchpotato.core.helpers.rss import RSS
from couchpotato.core.helpers.variable import getImdb, splitString, tryInt
from couchpotato.core.logger import CPLog
from couchpotato.core.media._base.providers.base import MultiProvider
from couchpotato.core.media.movie.providers.automation.base import Automation


log = CPLog(__name__)

autoload = 'IMDB'


class IMDB(MultiProvider):

    def getTypes(self):
        return [IMDBWatchlist, IMDBAutomation, IMDBCharts]


class IMDBBase(Automation, RSS):

    interval = 1800

    # IMDb answers every chart page with a bot challenge (202 with a browser user agent, 403
    # without), so the charts come from TMDB. Same keys, so existing settings keep working.
    charts = {
        'theater': {
            'order': 1,
            'name': 'TMDB - Now Playing',
            'url': 'https://www.themoviedb.org/movie/now-playing',
            'tmdb': 'movie/now_playing',
            'limit': 20,
        },
        'boxoffice': {
            'order': 2,
            'name': 'TMDB - Trending This Week',
            'url': 'https://www.themoviedb.org/movie',
            'tmdb': 'trending/movie/week',
            'limit': 10,
        },
        'top250': {
            'order': 3,
            'name': 'TMDB - Top Rated',
            'url': 'https://www.themoviedb.org/movie/top-rated',
            # Not movie/top_rated: that ranks recent films on a few hundred votes. With 10k+ votes
            # this opens Shawshank, The Godfather, 12 Angry Men - close to IMDb's Top 250.
            'tmdb': 'discover/movie',
            'params': {'sort_by': 'vote_average.desc', 'vote_count.gte': 10000},
            'limit': 250,
        },
    }

    def getChartImdbs(self, chart, limit = None):
        return fireEvent('movie.tmdb_list', chart['tmdb'], limit = limit or chart['limit'], params = chart.get('params'), single = True) or []

    def getInfo(self, imdb_id):
        return fireEvent('movie.info', identifier = imdb_id, extended = False, adding = False, merge = True)

    def getFromURL(self, url):
        log.debug('Getting IMDBs from: %s', url)
        html = self.getHTMLData(url)

        try:
            split = splitString(html, split_on = "<div class=\"list compact\">")[1]
            html = splitString(split, split_on = "<div class=\"pages\">")[0]
        except:
            try:
                split = splitString(html, split_on = "<div id=\"main\">")

                if len(split) < 2:
                    log.error('Failed parsing IMDB page "%s", unexpected html.', url)
                    return []

                html = BeautifulSoup(split[1], 'lxml')
                for x in ['list compact', 'lister', 'list detail sub-list']:
                    html2 = html.find('div', attrs = {
                        'class': x
                    })

                    if html2:
                        html = html2.contents
                        html = ''.join([str(x) for x in html])
                        break
            except:
                log.error('Failed parsing IMDB page "%s": %s', (url, traceback.format_exc()))

        html = ss(html)
        imdbs = getImdb(html, multiple = True) if html else []

        return imdbs


BLOCKED_NOTE = ('IMDb watchlist import found no movies. IMDb blocks automated access to watchlists, '
                'so use the Trakt or Letterboxd watchlist import instead (Settings > Automation > Watchlists).')


class IMDBWatchlist(IMDBBase):

    enabled_option = 'automation_enabled'

    def getIMDBids(self):

        movies = []

        watchlist_enablers = [tryInt(x) for x in splitString(self.conf('automation_urls_use'))]
        watchlist_urls = splitString(self.conf('automation_urls'))

        index = -1
        for watchlist_url in watchlist_urls:

            try:
                # Get list ID
                ids = re.findall('(?:list/|list_id=)([a-zA-Z0-9\\-_]{11})', watchlist_url)
                if len(ids) == 1:
                    watchlist_url = 'http://www.imdb.com/list/%s/?view=compact&sort=created:asc' % ids[0]
                # Try find user id with watchlist
                else:
                    userids = re.findall('(ur\\d{7,9})', watchlist_url)
                    if len(userids) == 1:
                        watchlist_url = 'http://www.imdb.com/user/%s/watchlist?view=compact&sort=created:asc' % userids[0]
            except:
                log.error('Failed getting id from watchlist: %s', traceback.format_exc())

            index += 1
            if not watchlist_enablers[index]:
                continue

            start = 0
            while True:
                try:

                    w_url = '%s&start=%s' % (watchlist_url, start)
                    imdbs = self.getFromURL(w_url)

                    for imdb in imdbs:
                        if imdb not in movies:
                            movies.append(imdb)

                        if self.shuttingDown():
                            break

                    log.debug('Found %s movies on %s', (len(imdbs), w_url))

                    if len(imdbs) < 225:
                        break

                    start = len(movies)

                except:
                    log.error('Failed loading IMDB watchlist: %s %s', (watchlist_url, traceback.format_exc()))
                    break

        if not movies and any(watchlist_enablers):
            log.warning(BLOCKED_NOTE)

        return movies


class IMDBAutomation(IMDBBase):

    enabled_option = 'automation_providers_enabled'

    def getIMDBids(self):

        movies = []

        for name in self.charts:
            chart = self.charts[name]

            if self.conf('automation_charts_%s' % name):
                imdb_ids = self.getChartImdbs(chart)

                try:
                    for imdb_id in imdb_ids:
                        info = self.getInfo(imdb_id)
                        if info and self.isMinimalMovie(info):
                            movies.append(imdb_id)

                        if self.shuttingDown():
                            break

                except:
                    log.error('Failed loading chart results from %s: %s', (chart['tmdb'], traceback.format_exc()))

        return movies


class IMDBCharts(IMDBBase):

    def getChartList(self):
        # Nearly identical to 'getIMDBids', but we don't care about minimalMovie and return all movie data (not just id)
        movie_lists = []
        max_items = 10

        for name in self.charts:
            chart = self.charts[name].copy()
            cache_key = 'tmdb.chart_display_%s' % name  # not imdb.*: the old key cached empty lists for 3 days

            if self.conf('chart_display_%s' % name):

                cached = self.getCache(cache_key)
                if cached:
                    chart['list'] = cached
                    movie_lists.append(chart)
                    continue

                chart['list'] = []
                imdb_ids = self.getChartImdbs(chart, limit = max_items)

                try:
                    for imdb_id in imdb_ids:
                        info = self.getInfo(imdb_id)
                        chart['list'].append(info)

                        if self.shuttingDown():
                            break
                except:
                    log.error('Failed loading chart results from %s: %s', (chart['tmdb'], traceback.format_exc()))

                self.setCache(cache_key, chart['list'], timeout = 259200)

                if chart['list']:
                    movie_lists.append(chart)

        return movie_lists


config = [{
    'name': 'imdb',
    'groups': [
        {
            'tab': 'automation',
            'list': 'watchlist_providers',
            'name': 'imdb_automation_watchlist',
            'label': 'IMDB',
            'description': 'From any <strong>public</strong> IMDB watchlists. '
                           '<strong>Note:</strong> IMDb blocks automated access to watchlists, so this usually imports nothing. '
                           'Use the <strong>Trakt</strong> or <strong>Letterboxd</strong> watchlist import instead '
                           '(both sites can import your IMDb watchlist).',
            'options': [
                {
                    'name': 'automation_enabled',
                    'default': False,
                    'type': 'enabler',
                },
                {
                    'name': 'automation_urls_use',
                    'label': 'Use',
                },
                {
                    'name': 'automation_urls',
                    'label': 'url',
                    'type': 'combined',
                    'combine': ['automation_urls_use', 'automation_urls'],
                },
            ],
        },
        {
            'tab': 'automation',
            'list': 'automation_providers',
            'name': 'imdb_automation_charts',
            'label': 'TMDB charts',
            'description': 'Import movies from TMDB charts (IMDb blocks automated access to its own)',
            'options': [
                {
                    'name': 'automation_providers_enabled',
                    'default': False,
                    'type': 'enabler',
                },
                {
                    'name': 'automation_charts_theater',
                    'type': 'bool',
                    'label': 'Now Playing',
                    'description': 'TMDB <a href="https://www.themoviedb.org/movie/now-playing" target="_blank">Now Playing</a> in theaters',
                    'default': True,
                },
                {
                    'name': 'automation_charts_top250',
                    'type': 'bool',
                    'label': 'Top Rated',
                    'description': 'Highest rated on TMDB with 10,000+ votes, up to 250',
                    'default': False,
                },
                {
                    'name': 'automation_charts_boxoffice',
                    'type': 'bool',
                    'label': 'Trending',
                    'description': 'TMDB <a href="https://www.themoviedb.org/movie" target="_blank">trending this week</a>, top 10 (TMDB has no box-office chart)',
                    'default': True,
                },
            ],
        },
        {
            'tab': 'display',
            'list': 'charts_providers',
            'name': 'imdb_charts_display',
            'label': 'TMDB charts',
            'description': 'Display movies from TMDB charts (IMDb blocks automated access to its own)',
            'options': [
                {
                    'name': 'chart_display_enabled',
                    'default': True,
                    'type': 'enabler',
                },
                {
                    'name': 'chart_display_theater',
                    'type': 'bool',
                    'label': 'Now Playing',
                    'description': 'TMDB <a href="https://www.themoviedb.org/movie/now-playing" target="_blank">Now Playing</a> in theaters',
                    'default': False,
                },
                {
                    'name': 'chart_display_top250',
                    'type': 'bool',
                    'label': 'Top Rated',
                    'description': 'Highest rated on TMDB with 10,000+ votes, up to 250',
                    'default': False,
                },
                {
                    'name': 'chart_display_boxoffice',
                    'type': 'bool',
                    'label': 'Trending',
                    'description': 'TMDB <a href="https://www.themoviedb.org/movie" target="_blank">trending this week</a>, top 10 (TMDB has no box-office chart)',
                    'default': True,
                },
            ],
        },
    ],
}]
