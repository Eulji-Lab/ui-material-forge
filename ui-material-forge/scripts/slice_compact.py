"""Bounded, optional resampling before lossless atlas packing."""
from copy import deepcopy

import numpy as np
from PIL import Image

import pack
import shop

LIMITS = dict(mean=1.0, peak=72, fraction_over_12=0.003)


def compact(image, insets, center):
    def spans(length, a, b, limit):
        mid = length - a - b
        if min(a,b)<0 or mid<=0:
            raise ValueError('invalid fixed caps')
        new = min(mid,limit) if limit else mid
        return [(0,a,0,a),(a,length-b,a,a+new),(length-b,length,a+new,a+new+b)]

    l,t,r,b = insets
    xs = spans(image.width,l,r,center[0])
    ys = spans(image.height,t,b,center[1])
    out = Image.new('RGBA',(xs[-1][-1],ys[-1][-1]))
    for x,X,u,U in xs:
        for y,Y,v,V in ys:
            if x==X or y==Y:
                continue
            region = image.crop((x,y,X,Y))
            if region.size!=(U-u,V-v):
                region = region.resize((U-u,V-v), Image.Resampling.LANCZOS)
            out.paste(region,(u,v))
    return out


def error(a, b):
    # Premultiply so hidden RGB cannot mask or exaggerate a visible change.
    diff = np.abs(np.asarray(a.convert('RGBa'),dtype=np.int16) -
                  np.asarray(b.convert('RGBa'),dtype=np.int16))
    return dict(mean=float(diff.mean()), peak=int(diff.max()),
                fraction_over_12=float((diff.max(axis=2)>12).mean()))


def acceptable(metrics):
    return all(metrics[k] <= v for k,v in LIMITS.items())


def evaluate(image, candidate, caps, uses):
    worst = dict.fromkeys(LIMITS, 0)
    for size, scale, soft in sorted(uses):
        a,b = (shop.stretch(im,size,caps,scale,soft_edge=soft) for im in (image,candidate))
        values = error(a,b)
        worst = {k:max(v,values[k]) for k,v in worst.items()}
        if not acceptable(worst):
            break
    return worst


def select(spec, scenes, parts):
    updated = deepcopy(scenes)
    reduced, decisions = parts.copy(), {}
    for name, image in parts.items():
        item = spec['parts'][name]
        caps = item.get('insets')
        mode = item.get('compact', True)
        row = decisions[name] = dict(selected=False, original=list(image.size))
        if mode is not True and mode is not False:
            if not isinstance(mode,list) or len(mode)!=2 or any(
                    v is not None and (type(v) is not int or v<=0) for v in mode):
                raise ValueError(f'invalid compact dimensions for {name}')
        if mode is False or not caps or not any(caps):
            row['reason'] = 'disabled' if mode is False else 'unsliced'
            continue
        horizontal, vertical = bool(caps[0] or caps[2]), bool(caps[1] or caps[3])
        limits = [48 if vertical else 64,64] if mode is True else mode
        limits = [v if active else None for v,active in zip(limits,(horizontal,vertical))]
        uses = {(image.size,1,False)}
        protected = bool(item.get('lighting'))
        for scene in scenes.values():
            style = scene.get('render',{}).get(name,{})
            protected |= bool(set(style)-{'soft_edge'})
            for node in scene['nodes']:
                if node['family']!=name:
                    continue
                x,y,w,h = node['rect']
                for scale in (1,1.5,2):
                    size = (int((x+w)*scale+.5)-int(x*scale+.5),
                            int((y+h)*scale+.5)-int(y*scale+.5))
                    uses.add((size,scale,style.get('soft_edge',False)))
        if protected:
            row['reason'] = 'custom-render'
            continue
        row.update(reason='no-reduction', attempts=[])
        for factor in ((1,2,4) if mode is True else (1,)):
            center = [v*factor if v else None for v in limits]
            candidate = compact(image,caps,center)
            if candidate.size==image.size:
                break
            worst = evaluate(image,candidate,caps,uses)
            row['attempts'].append(dict(size=list(candidate.size), worst=worst))
            if not acceptable(worst):
                row['reason'] = 'visual-error'
                continue
            reduced[name] = candidate
            row.update(selected=True, reason='within-budget', size=list(candidate.size))
            version = pack._hash(candidate.tobytes())
            for scene in updated.values():
                scene['parts'][name].update(size=list(candidate.size),version=version)
            break
    return updated,reduced,decisions
