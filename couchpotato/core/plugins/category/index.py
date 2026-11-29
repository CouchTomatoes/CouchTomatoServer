from CodernityDB.tree_index import TreeBasedIndex


class CategoryIndex(TreeBasedIndex):
    # 2: the key is always an int. A category saved with order as text ('0') made every insert, and later every
    # reindex, fail with "struct.error: required argument is not an integer".
    _version = 2

    def __init__(self, *args, **kwargs):
        kwargs['key_format'] = 'i'
        super(CategoryIndex, self).__init__(*args, **kwargs)

    def make_key(self, key):
        return key

    def make_key_value(self, data):
        if data.get('_t') == 'category':
            try:
                return int(data.get('order', -99)), None
            except (TypeError, ValueError):
                return -99, None


class CategoryMediaIndex(TreeBasedIndex):
    # 2: keys are bytes. A str key crashed every db.insert/update of a movie with a category_id
    # ("struct.error: argument for 's' must be a bytes object"), e.g. re-adding a movie that is already in the library.
    _version = 2

    def __init__(self, *args, **kwargs):
        kwargs['key_format'] = '32s'
        super(CategoryMediaIndex, self).__init__(*args, **kwargs)

    def make_key(self, key):
        return key if isinstance(key, bytes) else str(key).encode('utf-8')

    def make_key_value(self, data):
        if data.get('_t') == 'media' and data.get('category_id'):
            return self.make_key(data.get('category_id')), None
