"""Read Python 2 ``marshal`` data on Python 3.

CouchPotato (Python 2) stored every database record and index header with ``marshal.dumps``. Python 3's ``marshal``
cannot read all of it: Python 2 (marshal version 2) writes repeated strings as ``t`` (interned) + ``R`` (reference to
the n-th interned string), and Python 3 dropped ``R``. Python 2 ``str`` also comes back as ``bytes``.

``loads`` decodes the Python 2 format and returns Python 3 objects: ``str`` (Py2 byte strings are decoded as UTF-8,
falling back to Latin-1) and ``unicode`` become ``str``; dict keys likewise.
"""
import struct

__all__ = ['loads', 'load_prefix', 'is_py2']


def _text(raw):
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('latin-1')


class _Reader(object):

    def __init__(self, data):
        self.data = data
        self.pos = 0
        self.interned = []

    def take(self, n):
        if self.pos + n > len(self.data):
            raise ValueError('py2 marshal data is truncated')
        chunk = self.data[self.pos:self.pos + n]
        self.pos += n
        return chunk

    def int32(self):
        return struct.unpack('<i', self.take(4))[0]

    def read(self):
        code = self.take(1)
        if code == b'0':
            return _NULL
        if code == b'N':
            return None
        if code == b'F':
            return False
        if code == b'T':
            return True
        if code == b'S':
            return StopIteration
        if code == b'.':
            return Ellipsis
        if code == b'i':
            return self.int32()
        if code == b'I':
            return struct.unpack('<q', self.take(8))[0]
        if code == b'l':
            n = self.int32()
            size = abs(n)
            value = 0
            for i in range(size):
                value |= struct.unpack('<H', self.take(2))[0] << (15 * i)
            return -value if n < 0 else value
        if code == b'f':
            return float(self.take(ord(self.take(1))).decode('ascii'))
        if code == b'g':
            return struct.unpack('<d', self.take(8))[0]
        if code == b'x':
            real = float(self.take(ord(self.take(1))).decode('ascii'))
            return complex(real, float(self.take(ord(self.take(1))).decode('ascii')))
        if code == b'y':
            return complex(*struct.unpack('<dd', self.take(16)))
        if code == b's':
            return _text(self.take(self.int32()))
        if code == b't':
            value = _text(self.take(self.int32()))
            self.interned.append(value)
            return value
        if code == b'R':
            return self.interned[self.int32()]
        if code == b'u':
            return self.take(self.int32()).decode('utf-8')
        if code in (b'(', b'[', b'<', b'>'):
            items = [self.read() for _ in range(self.int32())]
            return {b'(': tuple, b'[': list, b'<': set, b'>': frozenset}[code](items)
        if code == b'{':
            result = {}
            while True:
                key = self.read()
                if key is _NULL:
                    return result
                result[key] = self.read()
        raise ValueError('py2 marshal: unsupported type code %r at byte %d' % (code, self.pos - 1))


_NULL = object()


def load_prefix(data):
    """Decode one value from the start of ``data``; returns ``(value, bytes_used)``."""
    reader = _Reader(bytes(data))
    return reader.read(), reader.pos


def loads(data):
    return load_prefix(data)[0]


def is_py2(header):
    """True when ``header`` (the start of an index ``*_buck`` file) was written by Python 2.

    Both write the index properties as a marshalled dict. Python 2 writes its keys as ``s``/``t``/``R``; Python 3
    writes ``z``/``Z``/``a``/``A``/``u``, often with the 0x80 reference flag set.
    """
    return len(header) > 1 and header[:1] == b'{' and header[1:2] in (b's', b't', b'R')
