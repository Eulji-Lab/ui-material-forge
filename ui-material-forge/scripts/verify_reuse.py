"""Check a finished Forge build for reusable, independently editable surfaces."""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

import forge
import pack
import shop


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def material_page(bundle, report, chrome):
    hashes = {name: shop.digest(bundle / name) for name in ("materials.js", "material_runtime.js")}
    require(report["sha256"] == hashes, "material bundle changed")
    if chrome:
        probe = report.get("chrome", {})
        require(probe.get("passed") is True and not probe.get("errors")
                and probe.get("sha256") == hashes, "missing, stale or failed Chrome material check")
    # Read the exported texture without executing any JavaScript.
    script = (bundle / "materials.js").read_text(encoding="utf8").strip()
    data = json.loads(json.loads(script.removeprefix("window.forgeMaterials=JSON.parse(").removesuffix(");")))
    require(data["schema"] == 1 and data["parts"] == report["parts"], "material metadata mismatch")
    raw = base64.b64decode(data["png"].removeprefix("data:image/png;base64,"), validate=True)
    with Image.open(BytesIO(raw)) as page:
        require(list(page.size) == report["size"], "material page size mismatch")
        return page.convert("RGB")


def inspect_part(name, role, scenes, image, page, report, slices, chrome, require_compact):
    mat = report["parts"][name]
    l, t, r, b = caps = mat["insets"]
    require(all(type(v) is int and v >= 0 for v in caps)
            and l + r < image.width and t + b < image.height, "invalid slice margins")
    horizontal = l > 0 and r > 0 and t == b == 0
    vertical = t > 0 and b > 0 and l == r == 0
    require((horizontal or vertical) if role == 3 else min(caps) > 0, f"expected {role}-slice")
    uses = {}
    for key, scene in scenes.items():
        sizes = sorted({tuple(n["rect"][2:]) for n in scene["nodes"] if n["family"] == name})
        if sizes:
            require(scene["parts"][name]["insets"] == caps, f"slice mismatch in {key}")
            uses[key] = sizes
    require(len(uses) >= 2, "need two scenes using this part")
    sizes = {size for group in uses.values() for size in group}
    variants = {w / h if role == 3 else (w, h) for w, h in sizes}
    require(len(variants) >= 2, "need different target sizes (aspect ratios for 3-slice)")
    for key in ("mask", "tile"):
        forge.inside(mat[key], page.size)
    x, y, w, h = mat["mask"]
    require((w, h) == image.size, "mask size differs from sprite")
    face, rim, _ = page.crop((x, y, x+w, y+h)).split()
    require(face.getbbox() and rim.getbbox(), "missing face or rim coverage")
    if chrome:
        rows = [f for f in report["chrome"]["frames"] if f["name"] == name]
        require(sorted(f["scale"] for f in rows) == [1, 1.5, 2]
                and all(f["passed"] is True for f in rows), "missing or failed Chrome scales")
    decision = slices.get("parts", {}).get(name, {})
    compacted = bool(slices["applied"] and decision.get("selected"))
    if compacted:
        require(decision["size"] == list(image.size)
                and decision["original"][0] * decision["original"][1] > w*h, "stale compact size")
    require(not require_compact or compacted, "compaction not applied")
    return dict(slices=role, uses=uses, compacted=compacted)


def verify(root, three=(), nine=(), chrome=False, require_compact=False):
    require(three or nine, "specify at least one --three or --nine part")
    require(not set(three).intersection(nine), "conflicting slice roles")
    bundle = root / "bundle"
    scenes, images = forge.unpack(bundle)
    for key, scene in scenes.items():
        require(key.isascii() and key.replace("-", "").replace("_", "").isalnum(), "invalid scene id")
        pack._references(scene, images)
        current = shop.render(scene, images)
        with Image.open(root / "replay" / f"{key}.png") as saved:
            require(saved.size == current.size and saved.convert("RGBA").tobytes() == current.tobytes(),
                    f"replay mismatch: {key}")
    report = read(root / "materials.json")
    require(report.get("parts"), "no exported materials")
    page = material_page(bundle, report, chrome)
    slices = read(root / "slices.json")
    parts = {}
    for role, names in ((3, three), (9, nine)):
        for name in names:
            require(name in images and name in report["parts"], f"{name}: missing sprite or material")
            try:
                parts[name] = inspect_part(name, role, scenes, images[name], page, report,
                                           slices, chrome, require_compact)
            except ValueError as exc:
                raise ValueError(f"{name}: {exc}") from exc
    return dict(passed=True, chrome_verified=chrome, parts=parts, visual_approval=False)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    for option in ("--three", "--nine"):
        cli.add_argument(option, action="append", default=[], metavar="ID")
    cli.add_argument("--chrome", action="store_true", help="require existing build --chrome evidence")
    cli.add_argument("--require-compact", action="store_true")
    args = cli.parse_args()
    try:
        print(json.dumps(verify(args.build, args.three, args.nine, args.chrome, args.require_compact)))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print(json.dumps(dict(passed=False, error=str(exc))))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
