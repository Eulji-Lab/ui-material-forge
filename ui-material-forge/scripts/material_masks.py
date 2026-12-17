"""Conservative material extraction from a measured, sliced RGBA sprite.

The face is the connected field around the center. The rim follows its smoothed outer contour when confidence allows.
"""
import numpy as np
import rim_trace
from PIL import Image, ImageDraw, ImageFilter


def _connected(mask, seed):
    fill = Image.fromarray(mask.astype(np.uint8)).copy()
    ImageDraw.floodfill(fill, seed, 2)
    return np.asarray(fill) == 2


def _rim(horizontal_rgb, valid, distance, left, right):
    """Detect coherent contrasting rails. Transpose inputs for vertical rails."""
    h, w = valid.shape
    result = np.zeros((h, w), np.float32)
    if not (left or right) or w - left - right < 6:
        return result
    band = slice(left, w-right)
    rows = horizontal_rgb[:, band]
    line = np.median(rows, axis=1)
    close = np.max(np.abs(rows-line[:, None, :]), axis=2) < 24
    edge = np.minimum(np.arange(h), np.arange(h)[::-1]) < h * .25
    eligible = close & valid[:, band] & (distance[:, band] > 42)
    reliable = edge & (eligible.mean(axis=1) >= .75)
    # Fade before each cap so small rivets and carved corners keep their color.
    ramp = np.minimum(np.arange(rows.shape[1]), np.arange(rows.shape[1])[::-1])
    result[:, band] = reliable[:, None] * eligible * np.clip(ramp/4, 0, 1)
    return result


def _grain(luma, cx, cy):
    """Mirror a high-pass sample on both axes to close the repeating tile."""
    smooth = luma.filter(ImageFilter.GaussianBlur(1.4))
    region = (cx-8, cy-8, cx+8, cy+8)
    grain = (np.asarray(luma.crop(region), dtype=np.float32)
             - np.asarray(smooth.crop(region), dtype=np.float32))
    grain -= grain.mean()
    grain *= min(16, 20/max(float(grain.std()), .1))
    half = np.clip(np.rint(grain+128), 0, 255).astype(np.uint8)
    return Image.fromarray(np.pad(half, ((0,16),(0,16)), mode='symmetric'))


def extract(image, insets, *, curves=True):
    """Return (RGB weights/luminance, L texture, palette and coverage) or None."""
    w, h = image.size
    if not insets or (not curves and not any(insets)) or min(w, h) < 24:
        return None
    l,t,r,b = insets
    if min(insets)<0 or l+r>=w or t+b>=h:
        return None
    pixels = np.asarray(image.convert('RGBA'))
    rgb = pixels[:, :, :3].astype(np.float32)
    valid = pixels[:, :, 3] >= 250
    cx, cy = w//2, h//2
    dx, dy = max(6, w//8), max(6, h//6)
    mid = np.s_[cy-dy:cy+dy, cx-dx:cx+dx]
    sample = rgb[mid]
    if not valid[mid].all():
        return None
    center = np.median(sample, axis=(0,1))
    distance = np.max(np.abs(rgb-center), axis=2)
    # Reject noisy, patterned or illustrated centers and strong internal edges.
    spread = float(np.percentile(distance[mid], 95))
    noise = max(np.abs(np.diff(sample, axis=ax)).mean() for ax in (0,1))
    if spread > 55 or noise > 6 or distance[mid].max() > 80:
        return None
    tolerance = min(72, max(32, 2*spread+16))
    similar = (distance < tolerance) & valid
    if not similar[cy,cx]:
        return None
    face = _connected(similar, (cx,cy))
    if face.mean() < .2 or face[mid].mean() < .9:
        return None
    # Exclude the one-pixel outline adjacent to transparent antialiasing.
    interior = np.asarray(Image.fromarray(valid.astype('uint8')).filter(ImageFilter.MinFilter(3))) > 0
    interior[[0,-1],:] = False
    interior[:,[0,-1]] = False
    horizontal = _rim(rgb, interior, distance, l,r)
    vertical = _rim(rgb.transpose(1,0,2), interior.T, distance.T, t,b).T
    rim = np.maximum(horizontal, vertical)
    face_weight = face * interior * np.clip((tolerance-distance)/10, 0, 1)
    rim[face] = 0
    path = None
    if curves:
        rim,path = rim_trace.extend(face,interior,rgb,distance,rim,insets)
    if not np.any(rim > .5):
        return None
    luma = image.convert('L')
    weights = np.dstack((np.rint(255*face_weight), np.rint(255*rim), np.asarray(luma)))
    def color(samples):
        return np.rint(np.median(samples, axis=0)).astype(int).tolist()
    info = dict(top=color(sample[:dy].reshape(-1,3)), bottom=color(sample[dy:].reshape(-1,3)),
                rim=color(rgb[rim > .5]), coverage=dict(face=float(face_weight.mean()),
                                                       rim=float(rim.mean())))
    if path:
        info["rimPath"] = path
    # Avoid baking a button's central bevel transition into every repeated tile.
    return Image.fromarray(weights.astype(np.uint8)), _grain(luma,cx,max(8,cy-dy//2)), info
