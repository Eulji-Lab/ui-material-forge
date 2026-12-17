"""Offline candidate-only atlas round trip. No release or approval path."""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image


PAD = 4


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _references(scene, parts):
    nodes = {node["id"]: node for node in scene["nodes"]}
    if not nodes or len(nodes) != len(scene["nodes"]):
        raise ValueError("empty scene or duplicate node")
    used = set()
    for node in nodes.values():
        key = node["family"]
        if key not in scene["parts"] or key not in parts:
            raise ValueError(f"missing part: {key}")
        if parts[key].mode != "RGBA" or list(parts[key].size) != list(scene["parts"][key]["size"]):
            raise ValueError(f"invalid RGBA part size: {key}")
        used.add(key)
    ids = set(nodes)
    for binding in scene.get("bindings", []):
        if binding["id"] in ids or binding["parent"] not in nodes:
            raise ValueError(f"invalid binding: {binding['id']}")
        ids.add(binding["id"])
        left, top, _, _ = nodes[binding["parent"]]["rect"]
        x, y, w, h = binding["rect"]
        if list(binding["absolute_rect"]) != [left+x, top+y, w, h]:
            raise ValueError(f"binding offset: {binding['id']}")
    return used


def _layout(parts):
    """Height-sorted shelves with a transparent border on every side."""
    area = sum((im.width + 2*PAD)*(im.height + 2*PAD) for im in parts.values())
    edge = max(math.isqrt(area), max(im.width for im in parts.values()) + 2*PAD)
    width = 1 << (edge-1).bit_length()
    x = y = bottom = 0
    regions = {}
    for name in sorted(parts, key=lambda k: (-parts[k].height, k)):
        w, h = parts[name].size
        if x + w + 2*PAD > width:
            x, y = 0, bottom
        regions[name] = [x+PAD, y+PAD, w, h]
        bottom = max(bottom, y+h+2*PAD)
        x += w+2*PAD
    return (width, 1 << (bottom-1).bit_length()), regions


def _unpack(page, regions):
    boxes, parts = [], {}
    for key, (x, y, w, h) in regions.items():
        a, b, c, d = x-PAD, y-PAD, x+w+PAD, y+h+PAD
        if min(w, h) <= 0 or min(a, b) < 0 or c > page.width or d > page.height:
            raise ValueError(f"out of bounds: {key}")
        if any(a < r and c > l and b < end and d > t for l, t, r, end in boxes):
            raise ValueError(f"overlapping region: {key}")
        boxes.append((a, b, c, d))
        parts[key] = page.crop((x, y, x+w, y+h))
    return parts


def _trial(scenes, parts, out, page_size, regions):
    import shop

    out.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", page_size)
    for key, rect in regions.items():
        page.paste(parts[key], rect[:2])
    manifest = dict(status="local_trial_only", approved=False, renderer="shop.render",
                    padding=PAD, regions=regions, scenes=scenes,
                    versions={k: _hash(parts[k].tobytes()) for k in regions})
    metadata, atlas = out / "trial.json", out / "trial.png"
    page.save(atlas)
    metadata.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf8")

    saved = json.loads(metadata.read_text(encoding="utf8"))
    with Image.open(atlas) as image:
        restored = _unpack(image, saved["regions"])
    if restored.keys() != regions.keys() or saved["scenes"].keys() != scenes.keys():
        raise ValueError("missing atlas or scene entry")
    for key, im in restored.items():
        if im.size != parts[key].size or im.tobytes() != parts[key].tobytes():
            raise ValueError(f"changed pixels: {key}")
    rendered = {}
    scaled = {}
    for name, scene in scenes.items():
        replay = saved["scenes"][name]
        _references(replay, restored)
        before = shop.render(scene, parts)
        after = shop.render(replay, restored)
        if before.mode != "RGBA" or after.mode != "RGBA" or before.size != after.size or (
                before.tobytes() != after.tobytes()):
            raise ValueError(f"replay mismatch: {name}")
        rendered[name] = _hash(after.tobytes())
        if len(scenes) > 1 or scene.get("verify_scales"):
            for scale in (1.5, 2):
                actual = shop.render(replay, restored, scale)
                reference = shop.render(scene, parts, scale)
                if actual.tobytes() != reference.tobytes():
                    raise ValueError(f"scaled replay mismatch: {name} at {scale}")
                key = f"{name}-{scale}x"
                scaled[key] = _hash(actual.tobytes())
                actual.save(out / f"{key}.png")
    return dict(page_size=page_size, part_count=len(regions), render_rgba_sha256=rendered,
                scaled_rgba_sha256=scaled,
                stored_pixels=sum(w*h for x, y, w, h in regions.values()),
                bytes=atlas.stat().st_size+metadata.stat().st_size,
                sha256={f.name: _hash(f.read_bytes()) for f in (atlas, metadata)})


def verify(scenes, parts, out):
    """Compare one shared page with one page per screen, holding page size fixed."""
    if not scenes:
        raise ValueError("no scenes")
    out = Path(out)
    refs = {name: _references(scene, parts) for name, scene in scenes.items()}
    common = {k: parts[k] for k in set.union(*refs.values())}
    page_size, regions = _layout(common)
    shared = _trial(scenes, common, out / "shared", page_size, regions)
    separate = {}
    for index, (name, keys) in enumerate(refs.items()):
        # Retain identical coordinates and page dimensions for the control.
        subset = {k: rect for k, rect in regions.items() if k in keys}
        separate[name] = _trial({name: scenes[name]}, common, out / f"single-{index}",
                                page_size, subset)
    return dict(status="local_trial_only", approved=False, shared=shared, separate=separate,
                overlap_pairs=0, crop_identity=True, render_identity=True,
                used_by={k: sorted(n for n in refs if k in refs[n]) for k in regions},
                duplicate_pixels=sum(v["stored_pixels"] for v in separate.values())
                                 - shared["stored_pixels"],
                bytes_separate_minus_shared=sum(v["bytes"] for v in separate.values())
                                            - shared["bytes"])
