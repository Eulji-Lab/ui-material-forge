"""Import measured shop data once and render standalone RGBA candidates."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

import panel

OUT = Path(__file__).resolve().parent / "runs" / "shop"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stretch(im, size, insets, scale=1, *, soft_edge=False):
    """Preserve cap proportions on a one-axis slice as its height changes."""
    w, h = size
    if size == im.size or list(size) == list(im.size):
        return im
    # Nonnegative weights avoid white ringing at hard alpha cutouts.
    resample = Image.Resampling.BILINEAR if soft_edge else Image.Resampling.LANCZOS
    if not insets or not any(insets):
        return im.resize((w, h), resample)
    l, t, r, b = insets
    scale_x = h / im.height if not (t or b) else scale
    scale_y = w / im.width if not (l or r) else scale

    def spans(original, target, before, after, scale):
        start, end = round(before * scale), target - round(after * scale)
        if start >= end or before + after >= original:
            raise ValueError(f"Invalid slice for {original} -> {target} ({before}, {after})")
        src, dst = [0, before, original-after, original], [0, start, end, target]
        return [(a, b, c, d) for a, b, c, d in zip(src, src[1:], dst, dst[1:]) if d > c]

    canvas = Image.new("RGBA", (w, h))
    for x0, x1, u0, u1 in spans(im.width, w, l, r, scale_x):
        for y0, y1, v0, v1 in spans(im.height, h, t, b, scale_y):
            tile = im.crop((x0, y0, x1, y1))
            canvas.paste(tile.resize((u1-u0, v1-v0), resample), (u0, v0))
    return canvas


def round_top(im, radius):
    """Wrap the original horizontal and vertical rail textures around an arc."""
    out = im.copy()
    y, x = np.mgrid[:radius, :radius]
    dx, dy = radius-x, radius-y
    distance = np.maximum(radius-np.hypot(dx, dy), 0)
    weight = (dx**2 / (dx**2 + dy**2))[..., None]
    lo = distance.astype(int)
    fraction = (distance-lo)[..., None]
    for side in (0, 1):
        rail = np.asarray(im if not side else ImageOps.mirror(im)).astype(float)
        def sample(index):
            return rail[im.height//2, index]*weight + rail[index, im.width//2]*(1-weight)
        corner = Image.fromarray(np.rint(sample(lo)*(1-fraction) + sample(lo+1)*fraction).astype('uint8'))
        if side:
            corner = ImageOps.mirror(corner)
        out.paste(corner, ((im.width-radius)*side, 0))
    return out


def protect_center(im, size, width):
    """Maintain the flower's aspect ratio while extending the two leaf clusters."""
    w, h = size
    source = (im.width-width)//2
    edge = (w-round(width*h/im.height))//2
    result = Image.new("RGBA", size)
    for start, end, a, b in ((0, source, 0, edge), (source, source+width, edge, w-edge),
                             (source+width, im.width, w-edge, w)):
        strip = im.crop((start, 0, end, im.height))
        result.paste(strip.resize((b-a, h), Image.Resampling.LANCZOS), (a, 0))
    return result


def render(scene, parts, scale=1):
    def px(n):
        return int(n*scale + .5)
    canvas = Image.new("RGBA", tuple(map(px, scene["size"])))
    cache = {}
    for node in sorted(scene["nodes"], key=lambda n: n["z"]):
        x, y, w, h = node["rect"]
        name = node["family"]
        style = scene.get("render", {}).get(name, {})
        h += style.get("bottom_extension", 0)
        w, h = px(x+w)-px(x), px(y+h)-px(y)
        x, y = px(x), px(y)
        key = name, w, h
        if key not in cache:
            im = parts[name]
            if "top_radius" in style:
                im = round_top(im, style["top_radius"])
            if "protect_center" in style:
                cache[key] = protect_center(im, (w, h), style["protect_center"])
            else:
                cache[key] = stretch(im, (w, h), scene["parts"][name]["insets"], scale, soft_edge=style.get("soft_edge", False))
            lighting = scene["parts"][name].get("lighting")
            if lighting:
                lighting = dict(lighting, margin=px(lighting["margin"]), radius=px(lighting["radius"]))
                cache[key] = panel.shade(lighting, cache[key])
        if "shadow" in style:
            blur, drop, opacity = style["shadow"]
            blur, drop = px(blur), px(drop)
            pad = 3*blur
            alpha = ImageOps.expand(cache[key].getchannel("A"), pad)
            shadow = Image.new("RGBA", alpha.size, (38, 18, 6))
            shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v*opacity/255))
            canvas.alpha_composite(shadow, (x-pad, y+drop-pad))
        canvas.alpha_composite(cache[key], (x, y))
    return canvas


def import_shop(root):
    repairs = json.loads(Path(__file__).with_name("shop-repairs.json").read_text(encoding="utf8"))
    preview = root / "slot-restored-preview"
    layout = json.loads((preview / "layout.json").read_text(encoding="utf8"))
    data = json.loads((preview / "extraction.json").read_text(encoding="utf8"))
    if data["source_sha256"] != layout["source_sha256"] or data["source_sha256"] != digest(
            root / "design" / "image-whole-shop-source.png"):
        raise ValueError("Inconsistent source")
    features = layout["observations"]["preservation"]["features"]
    families = {name: f["id"] for f in features for name in f["nodes"]}
    children = {e["node"]: e["direct_children"] for e in data["events"] if e["phase"] == "prepare"}
    scene = dict(size=layout["rects"]["screen"][2:], source_sha256=data["source_sha256"],
                 status="candidate", nodes=[], parts={}, render=repairs["render"])

    def visit(name, parent, px, py):
        x, y, w, h = layout["rects"][name]
        x, y = x+px, y+py
        if name in families:
            scene["nodes"].append(dict(id=name, family=families[name], parent=parent,
                                       rect=[x, y, w, h], z=len(scene["nodes"])))
        for child in children[name]:
            visit(child, name, x, y)

    visit("screen", None, 0, 0)
    if len(scene["nodes"]) != 48 or len(families) != 48:
        raise ValueError("Incomplete shop tree")
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    for row in data["candidates"]:
        name = row["family"]
        src = preview / "candidates" / (name + ".png")
        if digest(src) != row["candidate_sha256"]:
            raise ValueError(f"Changed donor {name}")
        im = Image.open(src).convert("RGBA")
        if list(im.size) != row["donor_size"]:
            raise ValueError(f"Unexpected donor size {name}")
        if name in repairs:
            repair = repairs[name]
            if repair["donor_sha256"] != row["candidate_sha256"]:
                raise ValueError(f"Repair coordinates require remeasurement: {name}")
            for x, y, length in repair["clear_xy_width"]:
                im.paste((0, 0, 0, 0), (x, y, x+length, y+1))
        dst = OUT / "parts" / src.name
        if not dst.exists():
            im.save(dst)
        elif Image.open(dst).convert("RGBA").tobytes() != im.tobytes():
            raise ValueError(f"Existing part differs from imported data: {name}")
        scene["parts"][name] = dict(size=list(im.size), insets=row["insets"],
                                    donor_sha256=row["candidate_sha256"], sha256=digest(dst))
        scene["parts"][name]["lighting"] = panel.LIGHTING.get(name)
    (OUT / "shop.json").write_text(json.dumps(scene, indent=2), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, help="full-shop-layers experiment directory")
    args = parser.parse_args()
    if args.root:
        import_shop(args.root)
    scene = json.loads((OUT / "shop.json").read_text(encoding="utf8"))
    parts = {}
    for name, entry in scene["parts"].items():
        path = OUT / "parts" / (name + ".png")
        if digest(path) != entry["sha256"]:
            raise ValueError(f"Changed part {name}")
        parts[name] = Image.open(path).convert("RGBA")
    result = render(scene, parts)
    result.save(OUT / "shop.png")
    print(len(scene["nodes"]), "nodes", len(parts), "parts", result.size, digest(OUT / "shop.png"))


if __name__ == "__main__":
    main()
