from functools import wraps
from threading import Thread
import json
import threading
import traceback
import urllib.request, urllib.parse, urllib.error

from couchpotato.core.helpers.encoding import jsonBytesDefault
from couchpotato.core.helpers.request import getParams
from couchpotato.core.logger import CPLog
from tornado.ioloop import IOLoop
from tornado.web import RequestHandler


log = CPLog(__name__)

# Captured on the main thread at import time (well before the IOLoop starts running
# and before any worker threads are spawned). Background threads must schedule
# callbacks onto *this* loop - calling IOLoop.current() from inside a worker thread
# returns a brand new, never-started loop instead of the running one, so callbacks
# scheduled that way silently vanish and API responses never get sent.
main_ioloop = IOLoop.current()


def renewMainIOLoop():
    # Call in the child right after a daemon fork. The loop above was made before the fork,
    # and on macOS/BSD its kqueue does not survive fork(), so server.listen() failed with
    # EBADF (Linux's epoll is inherited, but sharing it with the dead parent is no better).
    # Modules that import main_ioloop later (the plugins) get this fresh one.
    global main_ioloop
    import asyncio
    asyncio.set_event_loop(asyncio.new_event_loop())
    main_ioloop = IOLoop.current()
    return main_ioloop

api = {}
api_locks = {}
api_nonblock = {}

api_docs = {}
api_docs_missing = []


def run_async(func):
    @wraps(func)
    def async_func(*args, **kwargs):
        func_hl = Thread(target = func, args = args, kwargs = kwargs)
        func_hl.start()

    return async_func

@run_async
def run_handler(route, kwargs, callback = None):
    # Each route still runs one call at a time, but the wait happens HERE, in the
    # worker thread. Taking the lock on Tornado's loop thread froze the whole web
    # server while a second call to a busy route (e.g. a slow search) waited.
    lock = api_locks.get(route)
    if lock: lock.acquire()
    try:
        try:
            res = api[route](**kwargs)
        except:
            log.error('Failed doing api request "%s": %s', (route, traceback.format_exc()))
            res = {'success': False, 'error': 'Failed returning results'}
        callback(res, route)
    finally:
        if lock: lock.release()


# NonBlock API handler
class NonBlockHandler(RequestHandler):

    stopper = None

    def get(self, route, *args, **kwargs):
        self._auto_finish = False
        route = route.strip('/')
        start, stop = api_nonblock[route]
        self.stopper = stop

        start(self.sendData, last_id = self.get_argument('last_id', None))

    def sendData(self, response):
        if not self.request.connection.stream.closed():
            try:
                self.finish(response)
            except:
                log.debug('Failed doing nonblock request, probably already closed: %s', (traceback.format_exc()))
                try: self.finish({'success': False, 'error': 'Failed returning results'})
                except: pass

        self.removeStopper()

    def removeStopper(self):
        if self.stopper:
            self.stopper(self.sendData)

        self.stopper = None


def addNonBlockApiView(route, func_tuple, docs = None, **kwargs):
    api_nonblock[route] = func_tuple

    if docs:
        api_docs[route[4:] if route[0:4] == 'api.' else route] = docs
    else:
        api_docs_missing.append(route)


# Blocking API handler
class ApiHandler(RequestHandler):
    route = None

    def get(self, route, *args, **kwargs):
        self._auto_finish = False
        self.route = route = route.strip('/')
        if not api.get(route):
            self.write('API call doesn\'t seem to exist')
            self.finish()
            return

        # Create lock if it doesn't exist
        if route in api_locks and not api_locks.get(route):
            api_locks[route] = threading.Lock()

        try:

            kwargs = {}
            for x in self.request.arguments:
                kwargs[x] = urllib.parse.unquote(self.get_argument(x))

            # Split array arguments
            kwargs = getParams(kwargs)
            kwargs['_request'] = self

            # Remove t random string
            try: del kwargs['t']
            except: pass

            # Add async callback handler
            run_handler(route, kwargs, callback = self.taskFinished)

        except:
            log.error('Failed doing api request "%s": %s', (route, traceback.format_exc()))
            try:
                self.write({'success': False, 'error': 'Failed returning results'})
                self.finish()
            except:
                log.error('Failed write error "%s": %s', (route, traceback.format_exc()))

    post = get

    def taskFinished(self, result, route):
        main_ioloop.add_callback(self.sendData, result, route)

    def sendData(self, result, route):

        if not self.request.connection.stream.closed():
            try:
                # Check JSONP callback
                jsonp_callback = self.get_argument('callback_func', default = None)

                if jsonp_callback:
                    self.set_header('Content-Type', 'text/javascript')
                    self.finish(str(jsonp_callback) + '(' + json.dumps(result, default = jsonBytesDefault) + ')')
                elif isinstance(result, tuple) and result[0] == 'redirect':
                    self.redirect(result[1])
                else:
                    self.finish(result)
            except UnicodeDecodeError:
                log.error('Failed proper encode: %s', traceback.format_exc())
            except:
                log.debug('Failed doing request, probably already closed: %s', (traceback.format_exc()))
                try: self.finish({'success': False, 'error': 'Failed returning results'})
                except: pass


def addApiView(route, func, static = False, docs = None, **kwargs):

    if static: func(route)
    else:
        api[route] = func
        api_locks[route] = threading.Lock()

    if docs:
        api_docs[route[4:] if route[0:4] == 'api.' else route] = docs
    else:
        api_docs_missing.append(route)
