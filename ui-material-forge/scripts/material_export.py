"""Export optional, file://-safe material overlays without mutating the base atlas."""
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

import atlas_layout
import material_masks


def export(spec, parts, bundle, *, originals=None, enabled=True):
    bundle = Path(bundle)
    records, pieces, skipped = {}, {}, {}
    for key, im in parts.items():
        item = spec["parts"][key]
        caps = item.get("insets")
        if not enabled:
            continue
        if not caps or not any(caps):
            # Unsliced artwork is opt-in so icons and illustrations are never
            # treated as empty, recolorable surfaces just because of their shape.
            if item.get("curved_rim") is not True:
                continue
            caps = [0,0,0,0]
        if item.get("material", True) is False:
            skipped[key] = "disabled"
            continue
        if item.get("lighting") or any(set(scene.get("render",{}).get(key,{}))-{"soft_edge"}
                                       for scene in spec["scenes"].values()):
            skipped[key] = "custom-render"
            continue
        curves = item.get("curved_rim", True)
        result = material_masks.extract(im, caps, curves=curves)
        if result is None:
            skipped[key] = "uncertain-mask"
            continue
        mask, tile, info = result
        # Use the undistorted grain if the neutral face was compacted.
        if originals and originals[key].size != im.size:
            original = material_masks.extract(originals[key], caps, curves=curves)
            if original is None:
                skipped[key] = "uncertain-original"
                continue
            tile = original[1]
        records[key] = dict(info, insets=caps)
        pieces["m:"+key] = mask
        pieces["t:"+key] = tile.convert("RGB")
    report = dict(enabled=enabled, parts=records, skipped=skipped, approved=False)
    if not records:
        return report
    layouts = atlas_layout.candidates({k:im.size for k,im in pieces.items()},padding=2)
    if not layouts:
        report.update(parts={},reason="page-limit")
        return report
    size, regions = layouts[0]
    page = Image.new("RGB",size)
    for tag, im in pieces.items():
        kind, key = tag.split(":",1)
        rect = regions[tag]
        records[key]["mask" if kind=="m" else "tile"] = rect
        padded = np.pad(np.asarray(im),((2,2),(2,2),(0,0)),
                        mode="wrap" if kind=="t" else "edge")
        page.paste(Image.fromarray(padded),(rect[0]-2,rect[1]-2))
    stream = io.BytesIO()
    page.save(stream,format="PNG",optimize=True)
    packed = stream.getvalue()
    data = dict(schema=1,parts=records,
                png="data:image/png;base64,"+base64.b64encode(packed).decode("ascii"))
    # Parse as JSON, not an object literal (asset IDs can be JS property names).
    encoded = json.dumps(data,separators=(",",":"))
    script = bundle/"materials.js"
    script.write_text("window.forgeMaterials=JSON.parse("+json.dumps(encoded)+");\n",encoding="utf8")
    runtime = bundle/"material_runtime.js"
    shutil.copyfile(Path(__file__).with_name(runtime.name),runtime)
    report.update(size=size,rgba8_bytes=size[0]*size[1]*4,png_bytes=len(packed),
                  file_bytes=sum(p.stat().st_size for p in (script,runtime)),
                  sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (script,runtime)})
    return report
