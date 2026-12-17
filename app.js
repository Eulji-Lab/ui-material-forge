'use strict';
const $=s=>document.querySelector(s), ko=new URLSearchParams(location.search).get('lang')==='ko';
const tr=(en,kr)=>ko?kr:en;
if(ko){
  document.documentElement.lang='ko';
  document.querySelectorAll('[data-ko]').forEach(e=>e.textContent=e.dataset.ko);
  $('#lang').textContent='English'; $('#curve').href='curve/?lang=ko';
  $('#bg').ariaLabel='배경 전환'; $('#drag').ariaLabel='너비 조절';
}
function nav(){
  $('#lang').href=(ko?'?':'?lang=ko')+location.hash;
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.hash===(location.hash||'#workflow')));
}
nav(); addEventListener('hashchange',nav);
const sheet=new Image(), art=$('#art'), W=$('#width'), H=$('#height'), I=$('#intensity');
const titles={red:tr('Ruby button','루비 버튼'),blue:tr('Ocean button','바다 버튼'),ticket:tr('Ticket','승차권'),board:tr('Panel','패널')};
const colors=[
 ['Ruby','루비','#fc5244','#820e19'],['Ocean','바다','#42c8fd','#103778'],
 ['Jade','비취','#4ae8bc','#056356'],['Iris','붓꽃','#c78bfc','#5625a2'],
 ['Amber','호박','#ffce52','#ad5305'],['Pearl','진주','#fff2cd','#b58462']
];
const patterns=[['Grain','입자'],['Silk','비단'],['Weave','직물'],['Diamond','마름모']];
let id,fx,palette,texture,guides=false,ratio;
function button(parent,title,fn,visible=false){
  const b=document.createElement('button'); b.title=title;b.setAttribute('aria-label',title);
  if(visible)b.textContent=title;
  b.onclick=fn; $(parent).append(b); return b;
}
function mark(parent,index){
  [...$(parent).children].forEach((b,i)=>b.setAttribute('aria-pressed',String(index===i)));
}
function select(name){
  id=name;
  const slice=atlas.insets[id], board=id==='board', ticket=id==='ticket';
  $('#title').textContent=titles[id]||id;
  $('#controls').hidden=!slice; $('#material').hidden=!fx; $('#guide').hidden=!slice;
  $('#info').hidden=!!slice&&!!fx;
  $('#info').textContent=slice?tr('Enable WebGL 2 for materials.','재질에는 WebGL 2가 필요합니다.'):tr('Original sprite · Select a button or panel to edit materials.','원본 스프라이트 · 버튼이나 패널을 선택하면 재질을 편집할 수 있습니다.');
  $('#drag').hidden=!slice;
  $('#label').value=board||ticket?'':tr('Start Journey','여행 시작');
  H.max=board?440:200; H.min=board?200:70; H.value=board?320:ticket?162:148;
  W.min=180; W.value=board?420:ticket?460:404;
  I.value=25; palette=id==='blue'?1:board?1:ticket?5:0; texture=0;
  for(const b of document.querySelectorAll('[data-part]'))b.setAttribute('aria-pressed',String(id===b.dataset.part));
  paint();
}
// Add three seamless, padded tiles without changing the original atlas on disk.
async function makeMaterials(){
  const page=new Image();page.src=forgeMaterials.png;await page.decode();
  const c=document.createElement('canvas');c.width=page.width;c.height=page.height+36;
  const g=c.getContext('2d');g.drawImage(page,0,0);
  const parts={...forgeMaterials.parts};
  for(let n=1;n<=3;n++){
    const x0=(n-1)*36+2,y0=page.height+2;
    for(let i=-2;i<34;i++)for(let j=-2;j<34;j++){
      const x=i*Math.PI/16,y=j*Math.PI/16;
      const v=Math.round(128+110*[0,Math.sin(6*y+Math.sin(x)*2),Math.cos(x*4)*Math.cos(y*4),Math.pow(Math.cos(x)+Math.cos(y),4)/8-0.35][n]);
      g.fillStyle='rgb('+[v,v,v].join(',')+')';g.fillRect(x0+i,y0+j,1,1);
    }
    for(const [key,p] of Object.entries(forgeMaterials.parts))parts[key+n]={...p,tile:[x0,y0,32,32]};
  }
  return ForgeMaterials.create({schema:1,parts,png:c.toDataURL()});
}
function fit(){
  if(!id)return;
  const area=$('.space');
  ratio=Math.min(1,area.clientWidth/art.width,area.clientHeight/art.height);
  $('#object').style.width=art.width*ratio+'px';
}
const rgb=hex=>hex.slice(1).match(/../g).map(p=>parseInt(p,16));
function paint(){
  const [x,y,w,h]=atlas.rects[id],slice=atlas.insets[id];
  const [l,t,r,b]=slice||[0,0,0,0];
  const height=slice?+H.value:h, factor=t?.55:height/h;
  const L=Math.round(l*factor),R=Math.round(r*factor),T=Math.round(t*factor),B=Math.round(b*factor);
  W.min=Math.max(160,L+R+32);
  const width=slice?+W.value:w;
  art.width=width;art.height=height;
  const ctx=art.getContext('2d');ctx.imageSmoothingQuality='high';
  const sx=[x,x+l,x+w-r,x+w],sy=[y,y+t,y+h-b,y+h];
  const dx=[0,L,width-R,width],dy=[0,T,height-B,height];
  for(let a=0;a<3;a++)for(let j=0;j<3;j++){
    const sw=sx[a+1]-sx[a],sh=sy[j+1]-sy[j];
    if(sw&&sh)ctx.drawImage(sheet,sx[a],sy[j],sw,sh,dx[a],dy[j],dx[a+1]-dx[a],dy[j+1]-dy[j]);
  }
  const c=colors[palette];
  if(slice&&fx){
    const ok=fx.paint(ctx,id+(texture||''),{caps:[L,T,R,B],face:.94,rim:0,top:rgb(c[2]),bottom:rgb(c[3]),grain:I.value/130,period:texture===3?24:32,shine:.06});
    if(!ok){$('#info').hidden=false;$('#info').textContent=tr('Material unavailable. Showing original art.','재질을 사용할 수 없어 원화를 표시합니다.')}
  }
  if(slice&&$('#label').value){
    ctx.font='bold '+Math.min(42,Math.round(height*.26))+'px Moon, Georgia, serif';
    ctx.fillStyle='#fff5d4';ctx.shadowColor='#240909';ctx.shadowBlur=5;ctx.shadowOffsetY=2;
    ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillText($('#label').value,width/2,height*.51,width-(t?100:height*.64));
  }
  $('#lines').hidden=!slice||!guides;
  $('#lines').style.inset=[T/height,R/width,B/height,L/width].map(n=>n*100+'%').join(' ');
  $('#dimensions').value=(slice?(t?'9':'3')+'-slice  ·  ':'')+width+' × '+height+' px';
  $('#wo').value=width+' px';$('#ho').value=height+' px';$('#io').value=I.value+'%';
  $('#color').textContent=tr(...c);mark('#swatches',palette);mark('#textures',texture);fit();
}
async function init(){
  sheet.src='moonrail/assets/atlas.png'; await sheet.decode();
  try{fx=await makeMaterials()}catch(e){console.warn(e)}
  colors.forEach(([en,kr,top,bottom],n)=>{
    button('#swatches',tr(en,kr),()=>{palette=n;paint()}).style.background='linear-gradient('+top+','+bottom+')';
  });
  patterns.forEach((p,n)=>button('#textures',tr(...p),()=>{texture=n;paint()},true));
  for(const name of ['red','blue','ticket','board','mail','book','s0','wax']){
    const b=button('#tray',titles[name]||name,()=>select(name)); b.dataset.part=name;
    const [x,y,w,h]=atlas.rects[name],c=document.createElement('canvas');
    c.width=w;c.height=h;c.getContext('2d').drawImage(sheet,x,y,w,h,0,0,w,h);b.append(c);
  }
  for(const [name,[x,y,w,h]] of Object.entries(atlas.rects)){
    const b=button('#map',titles[name]||name,()=>{select(name);location.hash='bench';document.getElementById("bench").scrollIntoView()});
    b.dataset.part=name;
    b.style.cssText='left:'+100*x/sheet.width+'%;top:'+100*y/sheet.height+'%;width:'+100*w/sheet.width+'%;height:'+100*h/sheet.height+'%';
  }
  select('red'); await document.fonts.load('bold 36px Moon');paint();
  new ResizeObserver(fit).observe($('.space'));
  if(location.hash==='#examples'||location.hash==='#atlas'||location.hash==='#bench')$(location.hash).scrollIntoView();
}
$('#controls').oninput=paint;
$('#guide').onclick=e=>{guides=!guides;e.currentTarget.setAttribute('aria-pressed',guides);paint()};
$('#bg').onclick=e=>e.currentTarget.setAttribute('aria-pressed',$('.scene').classList.toggle('grid'));
$('#reset').onclick=()=>select(id);
$('#save').onclick=()=>{
  const a=document.createElement('a');a.download=id+'-'+art.width+'x'+art.height+'.png';a.href=art.toDataURL();a.click();
};
$('#drag').onpointerdown=e=>{
  const b=e.currentTarget,x=e.clientX,w=+W.value,scale=ratio;
  b.setPointerCapture(e.pointerId);
  b.onpointermove=p=>{if(b.hasPointerCapture(p.pointerId)){W.value=w+2*(p.clientX-x)/scale;paint()}};
};
$('#drag').onkeydown=e=>{
  if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();W.value=+W.value+(e.key==='ArrowRight'?10:-10);paint()}
};
const examples=[
 ['Moonrail','moonrail','18 sprites shared by the station and stamp album.','역과 우표 앨범이 같은 부품 18개를 공유합니다.'],
 ['Candy','candy','Six pieces for a portrait shop and its shorter layout.','세로형 상점과 높이가 다른 화면을 부품 6개로 조립했습니다.'],
 ['Orbit','orbit','Six pieces keep the sci-fi frame intact across two heights.','높이가 바뀌어도 SF 프레임이 유지되는 부품 6개를 확인하세요.']
];
function show(n){
  const [,key,en,kr]=examples[n],base='cases/'+key+'/';
  mark('#tabs',n);$('#about').textContent=tr(en,kr)+'  ';
  const link=document.createElement('a');link.href=n?base+'source.png':'moonrail/';
  link.textContent=n?tr('View source ↗','원본 보기 ↗'):tr('Play Moonrail ↗','게임 실행 ↗');
  link.style.color='var(--gold)';$('#about').append(link);$('#gallery').replaceChildren();
  for(const [path,title] of [[base+'reference.png',tr('Reference','기준 화면')],[base+'detail.png',tr('Second layout','응용 화면')],[(n?base:'moonrail/assets/')+'atlas.png',tr('Atlas','아틀라스')]]){
    const figure=document.createElement('figure'),a=document.createElement('a'),img=new Image();
    a.href=img.src=path;img.alt=title;a.append(img,title+' ↗');figure.append(a);$('#gallery').append(figure);
  }
}
examples.forEach(([name],i)=>button('#tabs',!i&&ko?'달빛 우편열차':name,()=>show(i),true));
show(0);init();



