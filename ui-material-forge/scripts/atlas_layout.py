"""Deterministic single-page MaxRects search. Assets are never rotated or rescaled."""
import math


def _split(free, x, y, right, bottom):
    # Maximal empty rectangles can overlap one another. Cut *every* one
    # intersecting the placement and discard contained fragments.
    rest, fragments = [], []
    for a, b, c, d in free:
        if x >= c or y >= d or right <= a or bottom <= b:
            rest.append((a, b, c, d))
            continue
        if a < x:
            fragments.append((a, b, x, d))
        if b < y:
            fragments.append((a, b, c, y))
        if right < c:
            fragments.append((right, b, c, d))
        if bottom < d:
            fragments.append((a, bottom, c, d))
    # Larger fragments cannot be contained by later, smaller fragments.
    fragments.sort(key=lambda r: (r[2]-r[0])*(r[3]-r[1]), reverse=True)
    for box in fragments:
        a, b, c, d = box
        if not any(l <= a and t <= b and r >= c and u >= d for l, t, r, u in rest):
            rest.append(box)
    return rest


def _place(order, width, height, short_side):
    free = [(0, 0, width, height)]
    used = {}
    for name, w, h in order:
        best = None
        for l, t, r, b in free:
            dx, dy = r-l-w, b-t-h
            if dx < 0 or dy < 0:
                continue
            score = (min(dx, dy), max(dx, dy), t, l) if short_side else (t, l)
            if best is None or score < best:
                x, y, best = l, t, score
        if best is None:
            return None
        used[name] = x, y, w, h
        free = _split(free, x, y, x+w, y+h)
    return used


def _widths(order, area, limit):
    # A tight strip can only end at a sum of extents. Sample this set
    # evenly, keeping boundary widths for tall/wide packs and small pages.
    bits = 1
    mask = (1 << (limit+1)) - 1
    for _, w, _ in order:
        bits |= (bits << w) & mask
    lo = max(max(w for _, w, _ in order), (area+limit-1)//limit)
    hi = min(limit, max(lo, 2*math.isqrt(area)))
    widths = [i for i in range(lo, hi+1) if bits >> i & 1]
    step = max(1, math.ceil(len(widths)/96))
    return sorted(set(widths[::step]) | {limit})


def candidates(sizes, padding=4, limit=4096):
    """Return up to 12 distinct page extents and unpadded xywh regions."""
    if not sizes or type(padding) is not int or padding < 0 or type(limit) is not int or limit < 1:
        raise ValueError("expected assets, nonnegative padding and a positive page limit")
    items = []
    for name, (w, h) in sorted(sizes.items()):
        if type(w) is not int or type(h) is not int or min(w, h) < 1:
            raise ValueError(f"invalid dimensions: {name}")
        items.append((name, w+2*padding, h+2*padding))
    area = sum(w*h for _, w, h in items)
    if area > limit**2 or any(max(w, h) > limit for _, w, h in items):
        return []
    layouts = {}
    for transpose in (False, True):
        # Swap the search axes globally, never individual sprites.
        axes = [(n,h,w) for n,w,h in items] if transpose else items
        widths = _widths(axes, area, limit)
        for key in (lambda p: p[2], lambda p: p[1]*p[2], lambda p: max(p[1:])):
            order = sorted(axes, key=key, reverse=True)
            for width in widths:
                for short_side in (False, True):
                    result = _place(order, width, limit, short_side)
                    if not result:
                        continue
                    xsize = max(x+w for x,y,w,h in result.values())
                    ysize = max(y+h for x,y,w,h in result.values())
                    page = (ysize, xsize) if transpose else (xsize, ysize)
                    if page not in layouts:
                        regions = {}
                        for name, (x, y, _, _) in result.items():
                            if transpose:
                                x, y = y, x
                            regions[name] = [x+padding, y+padding, *sizes[name]]
                        layouts[page] = regions
    ranked = sorted(layouts, key=lambda s: (s[0]*s[1], max(s), s))
    return [(size, layouts[size]) for size in ranked[:12]]
