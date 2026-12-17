"""Exercise the standalone material renderer with deliberately contrasting colors."""
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright


_PROBE = """({name,scale}) => {
  const {mask:[,,w,h], insets}=window.forgeMaterials.parts[name];
  // Increase the stretchable axes and limit the backing store on large sheets.
  const [l,t,r,b]=insets;
  const unit=Math.min(1, 512/Math.max(w,h));
  const width=Math.ceil(w*unit*(l+r ? 1.6 : 1));
  const height=Math.ceil(h*unit*(t+b ? 1.45 : 1));
  const canvas=document.createElement('canvas');
  canvas.width=Math.round(width*scale);
  canvas.height=Math.round(height*scale);
  const ctx=canvas.getContext('2d');
  function draw(options) {
    ctx.fillStyle='#101010';
    ctx.fillRect(0,0,canvas.width,canvas.height);
    const ok=window.probe.paint(ctx,name,{scale,caps:insets.map(n=>n*unit), ...options});
    if(!ok) throw Error('Material did not paint: '+name);
    return canvas.toDataURL().split(',')[1];
  }
  const plain={grain:0,shine:0,relief:0};
  const metal={...plain,face:0,rim:1,rimColor:[0,255,0]};
  return {
    face:draw({...plain,face:1,rim:0,top:[255,0,0],bottom:[0,0,255]}),
    rim:draw(metal),
    segment:draw({...metal,segment:[0,.5]}),
    combined:draw({face:1,rim:1})
  };
}"""


def _arc_check(edge, partial, part, scale):
    """Project observed rim pixels against the deformed closed path in float64."""
    rows, cols = edge.shape
    w, h = part["mask"][2:]
    unit = min(1, 512 / max(w,h))
    caps = part["insets"]
    path = np.array(part["rimPath"], dtype=float)
    if path.ndim != 2 or path.shape[1] != 2 or not 3 <= len(path) <= 160 or not np.isfinite(path).all():
        raise ValueError("Invalid rim path")
    for axis, (src, dst) in enumerate(((w,cols/scale),(h,rows/scale))):
        left, right = caps[axis], caps[axis+2]
        path[:,axis] = np.interp(path[:,axis], [0,left,src-right,src],
                                 [0,left*unit,dst-right*unit,dst])
    vectors = np.roll(path,-1,axis=0)-path
    lengths = np.hypot(*vectors.T)
    if not np.all(lengths > 0):
        raise ValueError("Degenerate rim segment")
    ends = np.cumsum(lengths)
    total = ends[-1]
    ys, xs = np.nonzero(edge)
    wrong = uncertain = differs = 0
    # Bound memory independently of the segment count and page dimensions.
    for start in range(0, len(xs), 32768):
        x, y = xs[start:start+32768], ys[start:start+32768]
        u, v = (x+.5)/scale, (y+.5)/scale
        best = np.full(len(x),np.inf)
        halves = np.full((2,len(x)),np.inf)
        phase = np.zeros(len(x))
        for (px,py),(dx,dy),length,end in zip(path,vectors,lengths,ends):
            a,b = u-px,v-py
            t = np.clip((a*dx+b*dy)/(length*length),0,1)
            d2 = (a-t*dx)**2+(b-t*dy)**2
            s = (end-length+t*length)/total
            np.copyto(phase,s,where=d2<best)
            np.minimum(best,d2,out=best)
            for dist,where in zip(halves,(s<=.5,s>.5)):
                np.minimum(dist,d2,out=dist,where=where)
        # Ignore subpixel ties only when the segment choices straddle the split.
        tie = np.abs(np.sqrt(halves[0])-np.sqrt(halves[1])) < .00025
        valid = ~tie & (np.abs(phase*2-np.rint(phase*2)) > 2e-6)
        expected = phase <= .5
        uncertain += int((~valid).sum())
        wrong += int((valid & (partial[y,x]!=expected)).sum())
        differs += int((valid & (expected!=((x+.5)/cols>(y+.5)/rows))).sum())
    return dict(segment_wrong_side=wrong, arc_length=float(total),
                arc_checked=len(xs)-uncertain, arc_ambiguous=uncertain,
                arc_vs_rectangle=differs)


def _measure(images, part=None, scale=1):
    # Neutral gray backing makes partially covered boundary pixels distinguishable.
    face, rim = images["face"], images["rim"]
    inside = np.abs(face-16).max(axis=2) > 12
    edge = np.abs(rim-16).max(axis=2) > 12
    partial = np.abs(images["segment"]-16).max(axis=2) > 12
    if part and part.get("rimPath"):
        stats = _arc_check(edge,partial,part,scale)
    else:
        # Legacy rectangle uses the top-left to bottom-right diagonal.
        rows, cols = edge.shape
        diagonal = (np.arange(cols)+.5)/cols - (np.arange(rows)[:,None]+.5)/rows
        wrong_side = edge & (np.abs(diagonal)>1e-5) & (partial != (diagonal>0))
        stats = dict(segment_wrong_side=int(wrong_side.sum()))
    y = np.nonzero(inside)[0]
    gradient = 0.0
    if y.size:
        # The blue fraction must increase down the surface even after a resize.
        red, blue = face[:,:,0][inside], face[:,:,2][inside]
        fraction = blue / np.maximum(1, red+blue)
        mid = (y.min()+y.max()) / 2
        if (y < mid).any():
            gradient = float(fraction[y >= mid].mean()-fraction[y < mid].mean())
    counts = dict(face_only=int((inside & ~edge).sum()), rim_only=int((edge & ~inside).sum()),
                  overlap=int((edge & inside).sum()), gradient=gradient,
                  segment=int(partial.sum()), segment_outside=int((partial & ~edge).sum()),
                  **stats,
                  remainder=int((edge & ~partial).sum()),
                  combined=int((np.abs(images["combined"]-16).max(axis=2)>2).sum()))
    counts["passed"] = (counts["face_only"] > 0 and counts["rim_only"] > 0
                        and counts.get("arc_checked",1)>0
                        and counts["segment_outside"] == counts["segment_wrong_side"] == 0
                        and counts["combined"] > 0 and gradient > 0)
    return counts


def check(bundle: Path, out: Path) -> dict:
    bundle, out = Path(bundle).resolve(), Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    scripts = [bundle/name for name in ("materials.js","material_runtime.js")]
    html = out/"probe.html"
    result = dict(passed=False, frames=[], errors=[])
    try:
        result["sha256"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in scripts}
        html.write_text('<!doctype html><meta charset="utf-8">' + ''.join(
            f'<script src="{p.as_uri()}"></script>' for p in scripts),encoding="utf8")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            result["chrome"] = browser.version
            page = browser.new_page()
            page.on("pageerror",lambda err:result["errors"].append(str(err)))
            page.goto(html.as_uri())
            names = page.evaluate("""async () => {
                window.probe=await ForgeMaterials.create(window.forgeMaterials);
                return Object.keys(window.forgeMaterials.parts);
            }""")
            if not names:
                raise ValueError("No materials to test")
            for index,name in enumerate(names):
                part = page.evaluate("name=>window.forgeMaterials.parts[name]",name)
                for scale in (1,1.5,2):
                    images, files = {}, {}
                    data = page.evaluate(_PROBE,dict(name=name,scale=scale))
                    for mode,png in data.items():
                        path = out/f"part-{index}-{scale}x-{mode}.png"
                        path.write_bytes(base64.b64decode(png))
                        files[mode] = path.name
                        with Image.open(path) as im:
                            images[mode] = np.asarray(im.convert("RGB"),dtype=np.int16)
                    result["frames"].append(dict(name=name,scale=scale,files=files,
                                                 **_measure(images,part,scale)))
            browser.close()
        if result["errors"] or not all(row["passed"] for row in result["frames"]):
            raise ValueError(f"Material probe failed, see {out/'report.json'}")
        result["passed"] = True
        return result
    except Exception as exc:
        result["errors"].append(str(exc))
        raise
    finally:
        (out/"report.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
