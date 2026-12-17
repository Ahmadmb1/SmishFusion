"""Per-message shared computations. No global text cache, no persistent storage.
The context is reset even if an analyzer or extension raises an exception.
Outside a message scope (e.g. ordinary batch scoring) functions run as before.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

_cache = ContextVar("smishfusion_message_cache", default=None)

@contextmanager
def processing_scope():
    token = _cache.set({})
    try:
        yield
    finally:
        _cache.reset(token)

def shared(fn):
    @wraps(fn)
    def run(text):
        cache = _cache.get()
        if cache is None or not isinstance(text, str):
            return fn(text)
        key = (fn, text)
        if key not in cache:
            cache[key] = fn(text)
        return cache[key]
    return run
