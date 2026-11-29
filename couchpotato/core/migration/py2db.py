"""Open a CouchPotato (Python 2) database in CouchTomato.

A CouchPotato data dir cannot be opened as it is: its ``database/_indexes/*.py`` files hold Python 2 code
(``from itertools import izip``) and every record was written with Python 2 ``marshal`` (byte strings, and ``R``
string references Python 3 cannot read). On the first start with such a data dir, ``upgrade()``:

1. reads every document through the ``id`` index alone, decoding records with :mod:`py2marshal`;
2. renames the old folder to ``database_py2_<timestamp>`` (kept, never deleted: the user's way back);
3. creates a fresh Python 3 database in ``database`` and inserts the documents with their original ``_id``
   (movies point at their profile, category and releases by ``_id``).

The plugins then add their indexes on startup and fill them from the documents, as for any new index.
"""
import os
import shutil
import time
import types
import marshal

from couchpotato.core.migration import py2marshal

__all__ = ['is_py2_database', 'read_documents', 'upgrade']


def is_py2_database(db_path):
    try:
        with open(os.path.join(db_path, 'id_buck'), 'rb') as f:
            return py2marshal.is_py2(f.read(8))
    except (IOError, OSError):
        return False


def _codernity_modules():
    import codernitydb3.index
    import codernitydb3.hash_index
    import codernitydb3.storage
    return codernitydb3.index, codernitydb3.hash_index, codernitydb3.storage


def read_documents(db_path, work_dir):
    """Every document of the Python 2 database at ``db_path``, as Python 3 dicts without ``_rev`` (``_id`` bytes).

    Only ``id_buck``, ``id_stor`` and the ``id`` index code are copied to ``work_dir`` and opened there, so the
    Python 2 code of the other indexes is never run and the original folder is never written to.
    """
    from CodernityDB.database import Database

    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    os.makedirs(os.path.join(work_dir, '_indexes'))
    for name in ('id_buck', 'id_stor'):
        shutil.copy2(os.path.join(db_path, name), os.path.join(work_dir, name))
    id_code = [n for n in os.listdir(os.path.join(db_path, '_indexes')) if n.endswith('.py') and n[2:-3] == 'id']
    if not id_code:
        raise ValueError('no id index in %s' % db_path)
    shutil.copy2(os.path.join(db_path, '_indexes', id_code[0]), os.path.join(work_dir, '_indexes', id_code[0]))

    # Read-only pass: swap marshal for the Python 2 reader in CodernityDB while this database is open.
    modules = _codernity_modules()
    saved = [m.marshal for m in modules]
    shim = types.SimpleNamespace(loads = py2marshal.loads, dumps = marshal.dumps)
    db = Database(work_dir)
    try:
        for m in modules:
            m.marshal = shim
        db.open()
        docs = []
        for doc in db.all('id'):
            doc = dict(doc)
            doc.pop('_rev', None)
            if isinstance(doc.get('_id'), str):   # the id index keys are bytes, as for a new Python 3 document
                doc['_id'] = doc['_id'].encode('ascii')
            docs.append(doc)
        return docs
    finally:
        try:
            db.close()
        except Exception:
            pass
        for m, original in zip(modules, saved):
            m.marshal = original


def upgrade(db_path, database_class, log = None):
    """Convert the Python 2 database at ``db_path`` in place (the original is kept beside it).

    Returns ``(documents copied, folder the original was moved to)``, or ``None`` when ``db_path`` is not a
    Python 2 database.
    """
    if not is_py2_database(db_path):
        return None

    say = (log.info if log else (lambda *a: None))
    parent = os.path.dirname(os.path.abspath(db_path))
    stamp = int(time.time())
    work_dir = os.path.join(parent, 'database_py2_read_%s' % stamp)
    kept = os.path.join(parent, 'database_py2_%s' % stamp)

    say('Found a CouchPotato (Python 2) database: copying it into a CouchTomato database.')
    try:
        docs = read_documents(db_path, work_dir)
    finally:
        shutil.rmtree(work_dir, ignore_errors = True)

    os.rename(db_path, kept)
    try:
        db = database_class(db_path)
        db.create()
        try:
            for doc in docs:
                db.insert(doc)
        finally:
            db.close()
    except Exception:
        # Put the original back so the next start can try again; nothing of it was changed.
        shutil.rmtree(db_path, ignore_errors = True)
        os.rename(kept, db_path)
        raise

    say('Copied %s documents from the CouchPotato database. The original is kept in %s.', (len(docs), kept))
    return len(docs), kept
