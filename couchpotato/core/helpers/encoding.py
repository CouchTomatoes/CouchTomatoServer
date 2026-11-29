from string import ascii_letters, digits
from urllib.parse import quote_plus
import os
import re
import traceback
import unicodedata

from chardet import detect
from couchpotato.core.logger import CPLog
import six


log = CPLog(__name__)


def jsonBytesDefault(o):
    # CodernityDB internally uses raw bytes for revision markers (_rev) that can end
    # up in documents returned to the API/templates. json.dumps() has no default
    # handling for bytes, so decode them here instead of chasing every call site.
    if isinstance(o, bytes):
        return o.decode('utf-8', 'replace')
    raise TypeError('Object of type %s is not JSON serializable' % o.__class__.__name__)


def toSafeString(original):
    valid_chars = "-_.() %s%s" % (ascii_letters, digits)
    cleaned_filename = unicodedata.normalize('NFKD', toUnicode(original)).encode('ASCII', 'ignore').decode('ASCII')
    valid_string = ''.join(c for c in cleaned_filename if c in valid_chars)
    return ' '.join(valid_string.split())


def simplifyString(original):
    string = stripAccents(original.lower())
    string = toSafeString(' '.join(re.split('\\W+', string)))
    split = re.split('\\W+|_', string.lower())
    return toUnicode(' '.join(split))


def _decodeBytes(original):
    try:
        return original.decode('utf-8')
    except UnicodeDecodeError:
        pass

    try:
        from couchpotato.environment import Env
        encoding = Env.get('encoding')
        if encoding:
            return original.decode(encoding)
    except Exception:
        pass

    try:
        detected = detect(original)
        if detected.get('encoding') and (detected.get('confidence') or 0) > 0.8:
            return original.decode(detected.get('encoding'))
    except Exception:
        pass

    return original.decode('utf-8', 'replace')


def toUnicode(original, *args):
    try:
        if isinstance(original, str):
            return original
        elif isinstance(original, (bytes, bytearray)) and not args:
            # Py2's unicode(bytes) decoded (as ascii) or raised into the fallbacks below.
            # Py3's str(bytes) never raises: it returns the "b'...'" repr, which every
            # caller then treated as text. Decode for real instead.
            return _decodeBytes(bytes(original))
        else:
            try:
                return six.text_type(original, *args)
            except:
                try:
                    from couchpotato.environment import Env
                    return original.decode(Env.get("encoding"))
                except:
                    try:
                        detected = detect(original)
                        try:
                            if detected.get('confidence') > 0.8:
                                return original.decode(detected.get('encoding'))
                        except:
                            pass

                        return ek(original, *args)
                    except:
                        raise
    except:
        log.error('Unable to decode value "%s..." : %s ', (repr(original)[:20], traceback.format_exc()))
        return 'ERROR DECODING STRING'


def ss(original, *args):

    u_original = toUnicode(original, *args)
    try:
        from couchpotato.environment import Env
        return u_original.encode(Env.get('encoding'))
    except Exception as e:
        log.debug('Failed ss encoding char, force UTF8: %s', e)
        try:
            return u_original.encode(Env.get('encoding'), 'replace')
        except:
            return u_original.encode('utf-8', 'replace')


def sp(path, *args):

    # Standardise encoding, normalise case, path and strip trailing '/' or '\'
    if not path or len(path) == 0:
        return path

    # convert windows path (from remote box) to *nix path
    if os.path.sep == '/' and '\\' in path:
        path = '/' + path.replace(':', '').replace('\\', '/')

    path = os.path.normpath(toUnicode(path, *args))

    # Remove any trailing path separators
    if path != os.path.sep:
        path = path.rstrip(os.path.sep)

    # Add a trailing separator in case it is a root folder on windows (crashes guessit)
    if len(path) == 2 and path[1] == ':':
        path = path + os.path.sep

    # Replace *NIX ambiguous '//' at the beginning of a path with '/' (crashes guessit)
    path = re.sub('^//', '/', path)

    return path


def ek(original, *args):
    if isinstance(original, str):
        try:
            from couchpotato.environment import Env
            return original.decode(Env.get('encoding'), 'ignore')
        except UnicodeDecodeError:
            raise

    return original


def isInt(value):
    try:
        int(value)
        return True
    except ValueError:
        return False


def stripAccents(s):
    return ''.join((c for c in unicodedata.normalize('NFD', toUnicode(s)) if unicodedata.category(c) != 'Mn'))


def tryUrlencode(s):
    if isinstance(s, dict):
        new = six.u('')
        for key, value in list(s.items()):
            new += six.u('&%s=%s') % (key, tryUrlencode(value))

        return new[1:]
    else:
        try:
            return quote_plus(ss(s))
        except:
            return s
