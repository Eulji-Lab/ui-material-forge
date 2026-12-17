'use strict';
const $ = selector => document.querySelector(selector);
const ko = new URLSearchParams(location.search).get('lang') === 'ko';
if (ko) {
  document.documentElement.lang = 'ko';
  document.title = '곡선 추적 · UI Material Forge';
  document.querySelectorAll('[data-ko]').forEach(el => el.textContent = el.dataset.ko);
  document.querySelectorAll('[data-aria]').forEach(el => el.setAttribute('aria-label', el.dataset.aria));
  $('#back').href = '../?lang=ko';
  Object.assign($('#language'), {href:'?lang=en', textContent:'English', lang:'en'});
}

const source = new Image();
source.src = 'source.png';
const widthInput = $('#width'), progressInput = $('#progress'), guides = $('#guides');
const scale = 2;
const base = document.createElement('canvas');
const ctx = base.getContext('2d');
const layer = document.createElement('canvas');
const overlay = layer.getContext('2d');
let material, path, lastWidth;

// Match the two fixed 32 px caps and the stretched center in ForgeMaterials.
function resize(width) {
  const {width:w, height:h} = source;
  const [left,,right] = forgeMaterials.parts.test.insets;
  path = forgeMaterials.parts.test.rimPath.map(([x,y]) => [
    x < left ? x : x > w-right ? width-w+x :
      left + (x-left)*(width-left-right)/(w-left-right), y
  ]);
  base.width = width*scale;
  base.height = h*scale;
  ctx.scale(scale,scale);
  ctx.drawImage(source,0,0,left,h,0,0,left,h);
  ctx.drawImage(source,left,0,w-left-right,h,left,0,width-left-right,h);
  ctx.drawImage(source,w-right,0,right,h,width-right,0,right,h);
  if (!material.paint(ctx,'test',{scale,face:1,rim:1,relief:0,grain:0,
      top:[36,62,91],bottom:[13,30,49],rimColor:[74,97,124]})) throw Error('Mask failed');
  layer.width = base.width;
  layer.height = base.height;
  lastWidth = width;
}

function drawGuide(c, points, fraction) {
  const p = [...points,points[0]];
  const lengths = points.map(([x,y],i) => Math.hypot(p[i+1][0]-x,p[i+1][1]-y));
  const total = lengths.reduce((a,b)=>a+b,0);
  if (guides.checked) {
    c.beginPath();
    p.forEach(([x,y]) => c.lineTo(x,y));
    c.strokeStyle = '#d6e9ffac';
    c.setLineDash([2,4]);
    c.lineWidth = 1;
    c.stroke();
    let remaining = total*fraction;
    for (let i=0;i<lengths.length;i++) {
      if (remaining <= lengths[i] || i===lengths.length-1) {
        const t = remaining/lengths[i];
        const [x,y] = p[i].map((v,j)=>v+(p[i+1][j]-v)*t);
        c.beginPath();
        c.arc(x,y,4,0,Math.PI*2);
        c.shadowColor = '#ffb643';
        c.shadowBlur = 14;
        c.fillStyle = '#fff6cc';
        c.fill();
        break;
      }
      remaining -= lengths[i];
    }
  }
  return total;
}

function render() {
  const width = +widthInput.value, fraction = +progressInput.value/100;
  const progress = progressInput.value+'%';
  $('output[for=width]').value = width+' px';
  $('output[for=progress]').value = progress;
  if (lastWidth !== width) resize(width);
  const h = source.height;
  for (const [id,part,points] of [
    ['#box','box',[[0,0],[width,0],[width,h],[0,h]]],
    ['#curve','test',path]
  ]) {
    const canvas = $(id), c = canvas.getContext('2d');
    canvas.width = 480*scale;
    canvas.height = (h+28)*scale;
    overlay.clearRect(0,0,layer.width,layer.height);
    overlay.drawImage(base,0,0);
    if (fraction && !material.paint(overlay,part,{scale,face:0,rim:1,grain:0,relief:0,
        shine:0,rimColor:[255,180,69],segment:[0,fraction]})) throw Error('Rim failed');
    c.scale(scale,scale);
    c.translate((480-width)/2,14);
    c.drawImage(layer,0,0,width,h);
    const perimeter = drawGuide(c,points,fraction);
    c.shadowBlur = 0;
    c.textAlign = 'center';
    c.fillStyle = '#fff1cd';
    c.font = '34px Georgia, serif';
    c.fillText(progress,width/2,91);
    c.fillStyle = '#bfcee0';
    c.font = '16px monospace';
    c.fillText(Math.round(perimeter*fraction)+' / '+Math.round(perimeter)+' px',width/2,117);
  }
}

function unavailable(error) {
  console.warn(error);
  $('.pair').hidden = true;
  $('section').hidden = true;
  $('[role=alert]').hidden = false;
}

async function start() {
  await source.decode();
  const {rimPath,...box} = forgeMaterials.parts.test;
  forgeMaterials.parts.box = box;
  material = await ForgeMaterials.create(forgeMaterials);
  $("#atlas").href = forgeMaterials.png;
  $('#info').textContent = ko ? '3슬라이스 · 윤곽점 '+rimPath.length+'개' : '3-slice · '+rimPath.length+' contour points';
  function update() {
    try {render()} catch (e) {unavailable(e)}
  }
  $('#tools').addEventListener('input',update);
  $('button').onclick = () => {
    widthInput.value = widthInput.defaultValue;
    progressInput.value = progressInput.defaultValue;
    guides.checked = guides.defaultChecked;
    update();
  };
  update();
}
start().catch(unavailable);



