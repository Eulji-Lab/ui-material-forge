"""Rebuild Tideglass from the frozen generated sheet. No model call."""
import json
from pathlib import Path
import sys
import shutil

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import forge, observe, shop

OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
SOURCE = HERE / 'source.png'
NAMES = ['panel','button','slot','pearl','shell','compass']
CAPS = {'panel':[155,135,155,135], 'button':[147,0,147,0]}

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def extract(sheet):
    pixels = np.asarray(sheet.convert('RGB'),dtype=np.float32)
    green = pixels[:,:,1] - np.maximum(pixels[:,:,0],pixels[:,:,2])
    _,boxes = observe.detect(Image.fromarray((green<120).astype('uint8')*255),gap=10)
    if len(boxes)!=len(NAMES):
        raise ValueError("Recheck sprite positions")
    parts, preview = {}, []
    for name,(x,y,w,h) in zip(NAMES,boxes):
        # Allow anti-aliasing beyond detected bounds. Remove the green matte
        # while retaining the blue channel on the turquoise button.
        x-=4; y-=4; w+=8; h+=8
        rgb = pixels[y:y+h,x:x+w].copy()
        spill = green[y:y+h,x:x+w]
        alpha = np.clip((209-spill)/200,0,1)
        rgb[:,:,1] -= (1-alpha)*235
        rgb /= np.maximum(alpha[...,None],0.08)
        rgb[alpha==0]=0
        tile=Image.fromarray(np.dstack((rgb,alpha*255)).clip(0,255).astype('uint8'))
        bbox=tile.getbbox()
        tile=tile.crop(bbox)
        x+=bbox[0]; y+=bbox[1]
        w,h=tile.size
        print(name, x,y,w,h)
        tile.save(OUT/(name+'.png'))
        parts[name]=dict(file=name+'.png',sha256=shop.digest(OUT/(name+'.png')),insets=CAPS.get(name))
        preview.append((name,x,y,w,h))
    return parts,preview

def scene(size, entries):
    return dict(size=list(size),bindings=[],nodes=[
        dict(id=f'n{i}',family=k,z=i,rect=rect) for i,(k,*rect) in enumerate(entries)])

if shop.digest(SOURCE) != '52ef7bc1c47a59ae6481d7d33db6e29141ab046a84b7eb8cecca7c7ea2e1518b':
    raise ValueError('Sheet changed. Measure part order, key, caps and layouts again.')
sheet=Image.open(SOURCE)
parts,layout=extract(sheet)
detail=[('panel',28,28,780,538)]
for i,key in enumerate(NAMES[3:]):
    x=105+i*220
    detail.extend([('slot',x,136,186,186),(key,x+27,160,132,139)])
detail.append(('button',158,365,520,132))
# Measure against the full-resolution keyed sheet on the preview background.
# The untouched chroma source is kept separately for comparison.
base=Image.new('RGBA',sheet.size,(8,24,45,255))
for name,x,y,w,h in layout:
    with Image.open(OUT/parts[name]['file']) as piece:
        base.alpha_composite(piece,(x,y))
base.save(OUT/'baseline.png')
spec=dict(schema=1,source='baseline.png',sha256=shop.digest(OUT/'baseline.png'),background=[8,24,45,255],
          tolerance=12,parts=parts,scenes=dict(reference=scene(sheet.size,layout),detail=scene((836,594),detail)))
shutil.copyfile(SOURCE,OUT/'source.png')
forge.save_json(OUT/'recipe.json',spec)


check=OUT/'check'
forge.build(OUT/'recipe.json',check,chrome='--chrome' in sys.argv[3:])
bundle=check/'bundle'
manifest=read(bundle/'trial.json')
slices=read(check/'slices.json')
materials=read(check/'materials.json')
comparison=read(check/'comparison.json')
if not slices['applied'] or any(not slices['parts'][name]['selected'] or name not in materials['parts'] for name in CAPS):
    raise ValueError('Both measured surfaces must support compaction and materials')
if any(x or y for _,x,y in manifest.get('trim',{}).values()):
    raise ValueError('Check material coordinates after trim')
regions=manifest.get('storage',manifest['regions'])
rects={name:regions[manifest.get('trim',{}).get(name,[name])[0]] for name in NAMES}
for name in CAPS:
    if rects[name][2:]!=materials['parts'][name]['mask'][2:]:
        raise ValueError('Atlas and material geometry disagree')
(OUT/'atlas.js').write_text('window.tideAtlas = '+json.dumps(dict(rects=rects,insets=CAPS),indent=2)+';\n',encoding='utf8')
for filename in ['reference.png','detail.png']:
    shutil.copyfile(check/filename,OUT/filename)
shutil.copyfile(bundle/'trial.png',OUT/'atlas.png')
shutil.copyfile(bundle/'materials.js',OUT/'materials.js')
report=dict(source_sha256=shop.digest(SOURCE),baseline_sha256=spec['sha256'],before=slices['before'],after=slices['candidate'],
    parts=slices['parts'],limits=slices['limits'],materials={k:materials[k] for k in ('size','rgba8_bytes','png_bytes')},
    material_parts=list(materials['parts']),replay_equal=True,comparison_against_keyed_baseline=comparison,
    chrome=materials.get('chrome',{}).get('passed',False),probe_count=len(materials.get('chrome',{}).get('frames',[])))
forge.save_json(OUT/'report.json',report)

