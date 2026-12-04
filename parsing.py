"""Small, forgiving parsers for the messy cells in the marketplace exports."""
import datetime as dt
import math
import re

import numpy as np


def _isnull(v):
    return v is None or (isinstance(v, float) and math.isnan(v)) or v is getattr(np, "nan", None)


def to_number(v):
    """'₱1,482,367' / 'PHP300880.13' / 12 / '-' -> float or None."""
    if _isnull(v):
        return None
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = re.sub(r"[^0-9.\-]", "", str(v))
    try:
        return float(s)
    except ValueError:
        return None


def to_minutes(v):
    """datetime.time / '658.3min' / 76.32 / '01:54:31' -> minutes (float) or None."""
    if _isnull(v):
        return None
    if isinstance(v, dt.datetime):
        v = v.time()
    if isinstance(v, dt.time):
        return v.hour * 60 + v.minute + v.second / 60
    if isinstance(v, dt.timedelta):
        return v.total_seconds() / 60
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*min", s)
    if m:
        return float(m.group(1))
    m = re.match(r"^(\d+):(\d+):(\d+)", s)
    if m:
        h, mi, se = map(int, m.groups())
        return h * 60 + mi + se / 60
    try:
        return float(s)
    except ValueError:
        return None


def wmean(values, weights):
    """Weighted mean ignoring None values; None if nothing usable."""
    pairs = [(v, w) for v, w in zip(values, weights) if v is not None and w is not None and w > 0]
    if not pairs:
        return None
    tw = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / tw if tw else None


def find_col(df, *names):
    """Case/punctuation-insensitive column lookup. Returns the real column name or None."""
    norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
    lookup = {norm(c): c for c in df.columns}
    for n in names:
        if norm(n) in lookup:
            return lookup[norm(n)]
    return None


def is_hash_name(name):
    """Unnamed products arrive as 32-char hex ids; they are not client-presentable."""
    return isinstance(name, str) and bool(re.fullmatch(r"[0-9a-f]{32}", name.strip().lower()))
