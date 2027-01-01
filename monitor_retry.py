"""Bounded retries for public source reads only. Never retry a data mismatch."""
from errno import errorcode
from functools import wraps
from ssl import SSLCertVerificationError
from time import sleep
from urllib.error import HTTPError, URLError


def describe(exc):
    if isinstance(exc, HTTPError):
        return f'HTTP {exc.code}'
    reason = getattr(exc, 'reason', exc)
    if isinstance(reason, OSError) and isinstance(reason.errno, int):
        # Safe for public logs, without exposing URLs or local paths.
        return f'{type(reason).__name__} ({errorcode.get(reason.errno, reason.errno)})'
    return type(reason).__name__ if isinstance(reason, Exception) else type(exc).__name__


def retry_read(fn):
    @wraps(fn)
    def read(*args, **kwargs):
        for attempt in range(2):
            try:
                return fn(*args, **kwargs)
            except (TimeoutError, ConnectionError, URLError) as exc:
                if attempt or isinstance(getattr(exc, 'reason', exc), SSLCertVerificationError):
                    raise
                if isinstance(exc, HTTPError) and exc.code not in (408, 502, 503, 504):
                    raise
                if isinstance(exc, HTTPError) and exc.headers and exc.headers.get('Retry-After'):
                    raise
                print('暫時無法連線，稍後重試一次', describe(exc))
                sleep(4)
    return read
