"""Deterministic lossless atlas compaction for local trial bundles."""
import json
import argparse
import shutil
import tempfile
from pathlib import Path

from PIL import Image

import atlas_layout
import pack
import shop

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "runs/study/trial/shared"
OUT = ROOT / "runs/optimized"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def trim(parts):
    tiles, offsets, seen = {}, {}, {}
    for name, image in sorted(parts.items()):
        # Include nonzero hidden RGB too, so bytes survive a round trip.
        box = image.getbbox(alpha_only=False) or (0, 0, 1, 1)
        tile = image.crop(box)
        identity = tile.size, pack._hash(tile.tobytes())
        owner = seen.setdefault(identity, name)
        tiles.setdefault(owner, tile)
        offsets[name] = [owner, *box[:2]]
    return tiles, offsets


def restore(page, data):
    tiles = pack._unpack(page, data["storage"])
    result = {}
    for name, (_, _, w, h) in data["regions"].items():
        key, x, y = data["trim"][name]
        tile = tiles[key]
        if x < 0 or y < 0 or x+tile.width > w or y+tile.height > h:
            raise ValueError("invalid trim: " + name)
        image = Image.new("RGBA", (w,h))
        image.paste(tile, (x,y))
        if pack._hash(image.tobytes()) != data["versions"][name]:
            raise ValueError("damaged part: " + name)
        result[name] = image
    return result


def save(path, source, tiles, offsets, layout):
    path.mkdir(parents=True, exist_ok=True)
    size, storage = layout
    page = Image.new("RGBA", size)
    for key, rect in storage.items():
        page.paste(tiles[key], rect[:2])
    data = dict(source, storage=storage, trim=offsets, format="trimmed-v1")
    page.save(path/"trial.png", optimize=True)
    (path/"trial.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",",":")),encoding="utf8")
    return restore(Image.open(path/"trial.png"),read(path/"trial.json"))


def size_of(directory, regions):
    with Image.open(directory/"trial.png") as page:
        area = page.width*page.height
        return dict(size=page.size, rgba8_bytes=area*4,
                    occupancy=sum(w*h for _,_,w,h in regions.values())/area,
                    bytes=sum((directory/name).stat().st_size for name in ("trial.png","trial.json")))


def verify_render(scenes, restored, reference):
    results = {}
    for name, scene in scenes.items():
        pack._references(scene, restored)
        for scale in (1, 1.5, 2):
            tag = name if scale == 1 else f"{name}-{scale}x"
            digest = pack._hash(shop.render(scene, restored, scale).tobytes())
            if digest != reference[tag]:
                raise ValueError(f"screen changed: {tag}")
            results[tag] = digest
    return results


def add_art(parts, manifest, before):
    directory = ROOT/"runs/rarity"
    recipe = read(directory/"layout.json")
    manifest["rarity"] = recipe
    paths = [directory/recipe["base"]]
    paths += [directory/node["path"] for row in recipe["overlays"].values() for node in row]
    paths += [ROOT/f"runs/viewer/item-{i}.png" for i in range(1,13)]
    before["bytes"] += (directory/"layout.json").stat().st_size
    page_area = before["rgba8_bytes"]//4
    used = int(round(before["occupancy"]*page_area))
    for path in paths:
        if path.name in parts:
            raise ValueError("duplicate name: " + path.name)
        image = Image.open(path).convert("RGBA")
        parts[path.name] = image
        manifest["regions"][path.name] = [0,0,*image.size]
        manifest["versions"][path.name] = pack._hash(image.tobytes())
        page_area += image.width*image.height
        used += image.width*image.height
        before["bytes"] += path.stat().st_size
    before.update(rgba8_bytes=page_area*4, occupancy=used/page_area,
                  additional_textures=len(paths))


def verify_art(parts, recipe):
    for tier, nodes in recipe["overlays"].items():
        result = parts[recipe["base"]].copy()
        for node in nodes:
            result.alpha_composite(parts[node["path"]], tuple(node["at"]))
        expected = Image.open(ROOT/f"runs/rarity/tier-{tier}.png").convert("RGBA")
        if result.size != expected.size or result.tobytes() != expected.tobytes():
            raise ValueError(f"changed rarity {tier}")


def optimize(source=SOURCE, out=OUT, browser=True, with_art=False):
    manifest = read(source/"trial.json")
    reference = read(source.parent.parent/"report.json")["packing"]["shared"]
    for filename, value in reference["sha256"].items():
        if shop.digest(source/filename) != value:
            raise ValueError("trial changed: "+filename)
    parts = pack._unpack(Image.open(source/"trial.png"), manifest["regions"])
    before = size_of(source, manifest["regions"])
    if with_art:
        add_art(parts, manifest, before)
    tiles, offsets = trim(parts)
    layouts = atlas_layout.candidates({k:v.size for k,v in tiles.items()}, pack.PAD)
    out.mkdir(parents=True, exist_ok=True)
    report = dict(original=before, logical=len(parts), unique=len(tiles),
                  approved=False, candidates=[size for size,_ in layouts])
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        temp = Path(tmp)
        selected = source
        for layout in layouts:
            if layout[0][0]*layout[0][1]*4 > before["rgba8_bytes"]:
                break
            restored = save(temp, manifest, tiles, offsets, layout)
            after = size_of(temp, layout[1])
            if after["bytes"] > before["bytes"]:
                continue
            if with_art:
                verify_art(restored, read(temp/"trial.json")["rarity"])
            report["pillow"] = verify_render(manifest["scenes"], restored,
                reference["render_rgba_sha256"] | reference["scaled_rgba_sha256"])
            if browser:
                from atlas_chrome import check
                report["chrome"] = check(source, temp, out/"web")
                frozen = ROOT/"runs/review/v2/chrome.json"
                if frozen.exists():
                    previous = read(frozen)
                    if previous["inputs"]["/shared/trial.png"] == reference["sha256"]["trial.png"] and previous["inputs"]["/shared/trial.json"] == reference["sha256"]["trial.json"]:
                        if previous["frames"] != {k:v["original"]["rgba_sha256"] for k,v in report["chrome"]["frames"].items()}:
                            raise ValueError("baseline WebGL output changed")
                if not report["chrome"]["equal"]:
                    break
            selected = temp
            report["result"] = after
            break
        if selected == source:
            if with_art:
                raise ValueError("no equivalent combined atlas, keep the original assets")
            report["result"] = before
        report["optimized"] = selected != source
        for filename in ("trial.png","trial.json"):
            shutil.copyfile(selected/filename, out/filename)
    report["outputs"] = {name:shop.digest(out/name) for name in ("trial.png","trial.json")}
    (out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(before, "->", report["result"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Pillow comparison only")
    parser.add_argument("--with-art", action="store_true", help="Also pack icon and tier assets")
    args = parser.parse_args()
    output = OUT if not args.offline else OUT/"offline"
    optimize(out=output, browser=not args.offline)
    if args.with_art:
        optimize(out=output/"combined", browser=not args.offline, with_art=True)
