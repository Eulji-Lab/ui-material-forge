"""Compare an independently packed atlas with the existing local WebGL renderer."""
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def check(original, candidate, out):
    """Serve only in-memory inputs, with a fresh renderer per layout."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    url = "http://127.0.0.1/"
    files = {url: (ROOT / "bench.html").read_bytes()}
    for label, directory in (("original", original), ("candidate", candidate)):
        for name in ("trial.png", "trial.json"):
            files[url+label+"/"+name] = (Path(directory)/name).read_bytes()
    sizes = {}
    for label in ("original", "candidate"):
        sizes[label] = {key: scene["size"] for key, scene in
                        json.loads(files[url+label+"/trial.json"])["scenes"].items()}
    if not sizes["original"] or sizes["original"] != sizes["candidate"]:
        raise ValueError("missing scenes or mismatched canvas sizes")
    for size in sizes["original"].values():
        if len(size) != 2 or any(type(n) is not int or n < 1 for n in size):
            raise ValueError(f"invalid canvas size: {size}")

    def serve(route):
        key = route.request.url
        if key not in files:
            return route.abort()
        mime = "image/png" if key.endswith(".png") else "application/json"
        route.fulfill(body=files[key], content_type="text/html; charset=utf-8" if key == url else mime)

    reference = {}
    report = dict(equal=True, frames={}, sha256={k[len(url):] or "bench.html":
                  hashlib.sha256(v).hexdigest() for k,v in files.items()})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        report["chrome"] = browser.version
        for label in ("original", "candidate"):
            page = browser.new_page()
            page.route("**/*", serve)
            page.goto(url)
            page.evaluate("""async label => {
                await load(label);
                window.calls=0;
                for (const name of ['drawArrays','drawElements','drawArraysInstanced',
                                    'drawElementsInstanced','drawRangeElements']) {
                    const drawCall=gl[name].bind(gl);
                    gl[name]=(...args)=>{ window.calls++; return drawCall(...args); };
                }
            }""", label)
            report["renderer"] = page.evaluate("renderer")
            for index, (name, (width, height)) in enumerate(sizes["original"].items()):
                data = page.evaluate("""key => {
                    window.calls=0;
                    const png=capture(key);
                    if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR) throw Error("WebGL error");
                    return {png,calls:window.calls};
                }""", name)
                # Scene IDs can contain separators, or differ only in letter case.
                stem = name if name in ("shop","inventory","enhance") else f"scene-{index}"
                path = out / f"{label}-{stem}.png"
                path.write_bytes(base64.b64decode(data["png"]))
                with Image.open(path) as image:
                    pixels = np.asarray(image.convert("RGBA"))
                if pixels.shape != (height,width,4) or not pixels[...,3].any():
                    raise ValueError(f"Missing frame: {path}")
                row = report["frames"].setdefault(name,{})
                row[label] = dict(draws=data["calls"], file=path.name, size=[width,height],
                                  rgba_sha256=hashlib.sha256(pixels.tobytes()).hexdigest())
                if data["calls"] != 1:
                    report["equal"] = False
                if label == "original":
                    reference[name] = pixels
                else:
                    delta = np.abs(pixels.astype(np.int16)-reference[name])
                    row["different_pixels"] = int(np.any(delta,axis=2).sum())
                    row["max_delta"] = int(delta.max())
                    if row["different_pixels"]:
                        report["equal"] = False
            page.close()
        browser.close()
    (out/"report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report
