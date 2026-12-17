"""Material Forge: observe a separated design, build measured scenes and replay offline."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import shutil

import material_export
import slice_compact

import numpy as np
from PIL import Image

import observe
import optimize
import pack
import shop


def save_json(path, value):
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)


def measure(source, target, tolerance, gap):
    image = Image.open(source).convert("RGBA")
    background, boxes = observe.detect(image, tolerance, gap)
    nodes = []
    assets = {}
    for index, rect in enumerate(boxes, 1):
        name = f"part-{index}"
        assets[name] = dict(crop=rect, insets=None)
        nodes.append(dict(id=name, family=name, rect=rect, z=index))
    try:
        location = os.path.relpath(source.resolve(), target.parent.resolve())
    except ValueError:  # Windows volumes cannot share a relative path.
        location = str(source.resolve())
    config = dict(schema=1, source=location,
                  sha256=shop.digest(source), background=background, tolerance=tolerance,
                  parts=assets, scenes={"reference":dict(size=list(image.size), nodes=nodes, bindings=[])})
    target.parent.mkdir(parents=True, exist_ok=True)
    save_json(target, config)
    print(target, image.size, len(boxes), "regions")


def inside(rect, size):
    x, y, w, h = rect
    if not (all(type(i) is int for i in rect) and min(x,y)>=0 and min(w,h)>0
            and x+w<=size[0] and y+h<=size[1]):
        raise ValueError(f"bad rectangle {rect} in {size}")


def load_recipe(path):
    spec = optimize.read(path)
    if spec["schema"] != 1:
        raise ValueError("unknown recipe format")
    source = path.parent/spec["source"]
    if shop.digest(source) != spec["sha256"]:
        raise ValueError("source changed; remeasure in a new recipe")
    original = Image.open(source).convert("RGBA")
    images, catalog = {}, {}
    for name, item in spec["parts"].items():
        if "file" in item:
            file = path.parent/item["file"]
            if shop.digest(file) != item["sha256"]:
                raise ValueError(f"changed layer {name}")
            tile = Image.open(file).convert("RGBA")
        else:
            rect = item["crop"]
            inside(rect,original.size)
            if rect[2:] == list(original.size):
                raise ValueError("whole source cannot serve as a UI part")
            tile = observe.extract(original, rect, spec["background"], spec["tolerance"])
        if not tile.getbbox():
            raise ValueError(f"empty part {name}")
        insets = item.get("insets")
        if insets:
            l,t,r,b = insets
            if (not all(type(v) is int and v>=0 for v in insets)
                    or l+r>=tile.width or t+b>=tile.height):
                raise ValueError(f"invalid insets {name}")
        images[name] = tile
        catalog[name] = dict(size=list(tile.size), insets=insets, lighting=item.get("lighting"),
                             version=pack._hash(tile.tobytes()))
    scenes = deepcopy(spec["scenes"])
    if scenes["reference"]["size"] != list(original.size):
        raise ValueError("reference canvas mismatch")
    for key, scene in scenes.items():
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", key) or key in {"constructor", "prototype"}:
            raise ValueError("use a simple scene identifier")
        scene.update(parts=catalog, verify_scales=True, status="candidate", source_sha256=spec["sha256"])
        parents = {n["id"]:n for n in scene["nodes"]}
        for node in scene["nodes"]:
            inside(node["rect"],scene["size"])
            ancestor = node.get("parent")
            seen = {node["id"]}
            while ancestor is not None:
                if ancestor in seen or ancestor not in parents:
                    raise ValueError(f"invalid parent of {node['id']}")
                seen.add(ancestor)
                ancestor = parents[ancestor].get("parent")
        for binding in scene.get("bindings", []):
            x,y,w,h = binding["rect"]
            px,py,pw,ph = parents[binding["parent"]]["rect"]
            inside(binding["rect"],(pw,ph))
            binding["absolute_rect"] = [px+x,py+y,w,h]
        pack._references(scene,images)
    return spec, original, scenes, images


def unpack(folder):
    manifest = optimize.read(folder/"trial.json")
    with Image.open(folder/"trial.png") as page:
        if "storage" in manifest:
            parts = optimize.restore(page,manifest)
        else:
            parts = pack._unpack(page,manifest["regions"])
            for name, image in parts.items():
                if pack._hash(image.tobytes()) != manifest["versions"][name]:
                    raise ValueError(f"changed part {name}")
    return manifest["scenes"], parts


def replay(folder, out):
    scenes, parts = unpack(folder)
    out.mkdir(parents=True,exist_ok=False)
    for name, scene in scenes.items():
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",name):
            raise ValueError("invalid scene name")
        pack._references(scene,parts)
        shop.render(scene,parts).save(out/f"{name}.png")


def _pack(path, out, spec, scenes, parts, chrome):
    report = dict(approved=False, source=spec["sha256"], recipe=shop.digest(path),
                  packing=pack.verify(scenes,parts,out/"trial"))
    save_json(out/"report.json",report)
    result = optimize.optimize(out/"trial/shared",out/"bundle",browser=chrome)
    if chrome and not result.get("chrome",{}).get("equal"):
        from atlas_chrome import check
        if not check(out/"trial/shared",out/"bundle",out/"fallback-check")["equal"]:
            raise ValueError("Chrome replay mismatch")
    return result


def build(path, out, chrome=False, *, compact=True, materials=True):
    spec, original, scenes, parts = load_recipe(path)
    full_parts = parts
    out.mkdir(parents=True,exist_ok=False)
    save_json(out/"input-snapshot.json",spec)
    audit = dict(enabled=compact, applied=False, limits=slice_compact.LIMITS)
    if compact:
        proposal, tiles, decisions = slice_compact.select(spec, scenes, parts)
        audit["parts"] = decisions
    if compact and any(d["selected"] for d in decisions.values()):
        # Compare equally optimized atlases. Smaller source strips alone do not
        # guarantee that the final texture or its on-disk bundle costs less.
        baseline = _pack(path,out/"lossless",spec,scenes,parts,chrome)
        candidate = _pack(path,out/"proposal",spec,proposal,tiles,chrome)
        before, after = baseline["result"], candidate["result"]
        keep = after["rgba8_bytes"] < before["rgba8_bytes"] and after["bytes"] <= before["bytes"]
        audit.update(applied=keep, before=before, candidate=after,
                     reason="smaller" if keep else "no-bundle-saving")
        if keep:
            scenes, parts = proposal, tiles
        chosen = out/("proposal" if keep else "lossless")
        result = candidate if keep else baseline
        for sub in ("trial","bundle","fallback-check"):
            if (chosen/sub).exists():
                shutil.copytree(chosen/sub,out/sub)
        shutil.copyfile(chosen/"report.json",out/"report.json")
    else:
        result = _pack(path,out,spec,scenes,parts,chrome)
        audit["reason"] = "no-eligible-parts" if compact else "disabled"
    save_json(out/"slices.json",audit)
    report = optimize.read(out/"report.json")
    replay(out/"bundle",out/"replay")
    metrics = {}
    for name, scene in scenes.items():
        image = shop.render(scene,parts)
        if image.tobytes() != Image.open(out/"replay"/f"{name}.png").tobytes():
            raise ValueError("bundle replay changed scene")
        preview = Image.new("RGBA",image.size,tuple(spec["background"]))
        preview.alpha_composite(image)
        preview.save(out/f"{name}.png")
        if name == "reference":
            diff = np.abs(np.asarray(original,dtype=int)-np.asarray(preview,dtype=int))
            metrics.update(mean_abs_rgba=diff.mean(axis=(0,1)).tolist(), max_error=int(diff.max()))
    # The base bundle remains independently replayable. Opt-in overlays use
    # the selected atlas geometry but sample grain from the original art.
    surfaces = material_export.export(spec, parts, out/"bundle", originals=full_parts,
                                      enabled=materials and compact)
    if chrome and surfaces["parts"]:
        import material_check
        surfaces["chrome"] = material_check.check(out/"bundle", out/"material-check")
    save_json(out/"materials.json", surfaces)
    metrics.update(materials=list(surfaces["parts"]), approved=False, slices_applied=audit["applied"], optimized=result["optimized"], browser_checked=chrome,
                   scenes=list(scenes), parts=len(parts), usage=report["packing"]["used_by"])
    save_json(out/"comparison.json",metrics)
    print(metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command",required=True)
    for op in ("observe","build","replay"):
        cmd = subs.add_parser(op)
        cmd.add_argument("input",type=Path)
        cmd.add_argument("--out",required=True,type=Path)
        if op=="observe":
            cmd.add_argument("--tolerance",type=int,default=12)
            cmd.add_argument("--gap",type=int,default=3)
        if op=="build":
            cmd.add_argument("--chrome",action="store_true")
            cmd.add_argument("--no-materials", action="store_true", help="omit optional material overlays")
            cmd.add_argument("--lossless",action="store_true",help="skip slice resampling")
    args = parser.parse_args()
    if args.command=="observe":
        measure(args.input,args.out,args.tolerance,args.gap)
    elif args.command=="build":
        build(args.input,args.out,args.chrome,compact=not args.lossless,materials=not args.no_materials)
    else:
        replay(args.input,args.out)


if __name__ == "__main__":
    main()
