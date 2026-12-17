"""Trace the dominant closed inner rim in source pixel-edge coordinates."""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

MAX_VERTICES = 160


def _outline(field):
    # Directed boundary edges keep the filled pixels to their right in y-down space.
    solid = np.pad(field, 1)
    edges = {}
    for dx, dy, ox, oy in ((1,0,0,0),(0,1,1,0),(-1,0,1,1),(0,-1,0,1)):
        y,x = np.nonzero(solid & ~np.roll(solid, (dx,-dy), axis=(0,1)))
        if len(x) > 32000:
            return None
        for u,v in zip((x+ox-1).tolist(), (y+oy-1).tolist()):
            edges.setdefault((u,v),[]).append((u+dx,v+dy))
    if not edges:
        return None
    start = min(edges,key=lambda p:(p[1],p[0]))
    p = start
    points = []
    while True:
        points.append(p)
        choices = edges.pop(p,None)
        if not choices or len(choices)!=1:
            return None
        p = choices[0]
        if p == start:
            return np.array(points,dtype=float)


def _simplify(points, tolerance):
    keep = [0]
    stack = [(0,len(points)-1)]
    while stack:
        a,b = stack.pop()
        if a+1 < b:
            x,y = (points[a+1:b]-points[a]).T
            dx,dy = points[b]-points[a]
            dist = np.abs(x*dy-y*dx)
            i = dist.argmax()
            if dist[i] > tolerance*np.hypot(dx,dy):
                mid = a+1+int(i)
                stack.extend([(mid,b),(a,mid)])
                continue
        keep.append(b)
    return points[keep]


def split_at_caps(path, size, caps):
    # Linear deformation only holds within one slice. Insert every crossing.
    l,t,r,b = caps
    w,h = size
    out = []
    for p,q in zip(path,np.roll(path,-1,axis=0)):
        d = q-p
        cuts = {0.}
        for axis, pos in ((0,l),(0,w-r),(1,t),(1,h-b)):
            if d[axis]:
                u = (pos-p[axis])/d[axis]
                if 0 < u < 1:
                    cuts.add(float(u))
        for u in sorted(cuts):
            xy = (p+d*u).round(4).tolist()
            if not out or out[-1]!=xy:
                out.append(xy)
    if out and out[0]==out[-1]:
        out.pop()
    return out


def trace(face, caps):
    h,w = face.shape
    radius = min(4.,max(1.,min(w,h)/100))
    field = np.asarray(Image.fromarray(face.astype('uint8')*255).filter(
        ImageFilter.GaussianBlur(radius))) >= 128
    # Ignore enclosed holes such as a decorative dot in the face.
    points = _outline(field)
    if points is None or len(points)<24 or len(points)>8*(w+h):
        return None
    n = min(8,max(2,round(radius*2)))
    smooth = sum(np.roll(points,i,axis=0) for i in range(-n,n+1))/(2*n+1)
    start = int(np.sum(smooth**2,axis=1).argmin())
    smooth = np.roll(smooth,-start,axis=0)
    opposite = int(np.sum((smooth-smooth[0])**2,axis=1).argmax())
    smooth = np.vstack([smooth,smooth[0]])
    for tol in (.65,1.,1.5,2.):
        path = np.vstack([_simplify(smooth[:opposite+1],tol)[:-1],
                          _simplify(smooth[opposite:],tol)[:-1]])
        if len(path)<4:
            return None
        x,y = path.T
        area = (x@np.roll(y,-1)-y@np.roll(x,-1))/2
        if area < .85*face.sum() or area > 1.3*face.sum():
            return None
        result = split_at_caps(path,(w,h),caps)
        if len(result)<=MAX_VERTICES:
            return result
    return None


def extend(face, interior, rgb, distance, rail, caps):
    """Follow a coherent rim color near the face. Leave unrelated decoration intact."""
    path = trace(face,caps)
    if not path:
        return rail, None
    # A narrow outer band can also supply a palette for rims without straight sections.
    field = Image.fromarray(face.astype('uint8')*255)
    radius = max(3,min(10,round(min(face.shape)*.04)))
    near = np.asarray(field.filter(ImageFilter.MaxFilter(2*radius+1)))>0
    eligible = near & ~face & interior & (distance>42)
    known = rail>.5
    colors = rgb[known if known.any() else eligible]
    if len(colors)<12:
        return rail, None
    center = np.median(colors,axis=0)
    delta = np.max(np.abs(rgb-center),axis=2)
    close = eligible & (delta<36)
    # Metallic rails have a wide luminance range. For thick multi-tone rails
    # isolate the material by chroma, instead of recoloring the dark face bevel.
    single_axis = not (caps[0] or caps[2]) or not (caps[1] or caps[3])
    if single_axis and known.any() and np.ptp(center)>38 and np.std(colors.mean(axis=1))>28:
        chroma = center-center.mean()
        color = rgb-rgb.mean(axis=2,keepdims=True)
        strength = np.linalg.norm(color,axis=2)
        similarity = (color@chroma)/(np.linalg.norm(chroma)*np.maximum(strength,1))
        hue = np.clip((similarity-.945)/.045,0,1)*np.clip((strength-12)/13,0,1)
        if (hue[known]>.5).mean()>.44:
            # Grow from verified straight spans only, excluding detached gems.
            wide = ~face & interior & (distance>42) & (hue>.05)
            labels = Image.fromarray(wide.astype('uint8')).copy()
            for y,x in zip(*np.nonzero(wide & known)):
                if labels.getpixel((int(x),int(y)))==1:
                    ImageDraw.floodfill(labels,(int(x),int(y)),2)
            return (np.asarray(labels)==2)*hue, path
    if close.sum()<max(12,len(path)) or (not known.any() and close.sum()<.65*eligible.sum()):
        return rail,None
    # Do not paint isolated specks inside the face or expand through cap ornaments.
    closed = np.asarray(field.filter(ImageFilter.GaussianBlur(1.4))) < 128
    weight = close*closed*np.clip((36-delta)/12,0,1)
    return np.maximum(rail,weight), path

