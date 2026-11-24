import time

_CACHE = {}
TTL_SECONDS = 60


def _key(product_id, user_key):
    return f"{product_id}:{user_key}"


def mark_viewed(product_id, user_key):
    now = time.time()
    k = _key(product_id, user_key)
    last = _CACHE.get(k)
    if last is not None and now - last < TTL_SECONDS:
        return False
    _CACHE[k] = now
    if len(_CACHE) > 20000:
        expired = [k2 for k2, t in _CACHE.items() if now - t >= TTL_SECONDS]
        for k2 in expired:
            _CACHE.pop(k2, None)
    return True