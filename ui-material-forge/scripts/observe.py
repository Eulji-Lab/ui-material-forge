"""Propose measured xywh regions for isolated sprites on a flat canvas."""
import numpy as np
from PIL import Image, ImageDraw


def _foreground(pixels, background, tolerance):
    if not isinstance(tolerance, int) or not 0 <= tolerance <= 255:
        raise ValueError("tolerance must be an integer between 0 and 255")
    if background[3] == 0:
        # Preserve native antialiasing, even alpha=1, regardless of hidden RGB.
        return pixels[..., 3] != 0
    difference = np.abs(pixels.astype(np.int16) - np.asarray(background, dtype=np.int16))
    return (difference.max(axis=-1) > tolerance) & (pixels[..., 3] != 0)


def _runs(occupied, gap):
    indices = np.flatnonzero(occupied)
    if not indices.size:
        return []
    cuts = np.flatnonzero(np.diff(indices) > gap) + 1
    return [(int(row[0]), int(row[-1])+1) for row in np.split(indices, cuts)]


def detect(image, tolerance=12, gap=3):
    """Find rows, then columns, repeating inside each group. Never infer insets."""
    if not isinstance(gap, int) or gap < 1:
        raise ValueError("gap must be a positive integer")
    pixels = np.asarray(image.convert("RGBA"))
    edge = np.concatenate((pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]))
    if np.count_nonzero(edge[:, 3] == 0) > len(edge)/2:
        background = [0, 0, 0, 0]
    else:
        background = np.median(edge, axis=0).astype(int).tolist()
    if _foreground(edge, background, tolerance).mean() > .2:
        raise ValueError("manual observation required: no stable border color")

    def split(mask, x, y):
        rows = _runs(mask.any(axis=1), gap)
        cols = _runs(mask.any(axis=0), gap)
        if len(rows) > 1:
            for top, bottom in rows:
                yield from split(mask[top:bottom], x, y+top)
        elif len(cols) > 1:
            for left, right in cols:
                yield from split(mask[:, left:right], x+left, y)
        elif rows and cols:
            left, right = cols[0]
            top, bottom = rows[0]
            yield [x+left, y+top, right-left, bottom-top]

    boxes = list(split(_foreground(pixels, background, tolerance), 0, 0))
    if len(boxes) < 2:
        raise ValueError("manual observation required: insufficient separated regions")
    return background, boxes


def extract(image, rect, background, tolerance=12):
    """Clear only background connected to the exterior of a measured region."""
    x, y, w, h = rect
    if min(x, y) < 0 or min(w, h) < 1 or x+w > image.width or y+h > image.height:
        raise ValueError("region outside image")
    crop = image.crop((x, y, x+w, y+h)).convert("RGBA")
    if background[3] == 0:
        return crop
    pixels = np.array(crop)
    mask = _foreground(pixels, background, tolerance)
    # A one-pixel moat reaches every boundary component, including tight crops.
    padded = Image.fromarray(np.pad(mask.astype(np.uint8), 1)).copy()
    ImageDraw.floodfill(padded, (0, 0), 2)
    pixels[np.asarray(padded)[1:-1, 1:-1] == 2] = 0
    return Image.fromarray(pixels)
